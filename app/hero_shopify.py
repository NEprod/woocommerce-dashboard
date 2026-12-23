"""Explicit hero preparation: definitions and new Files only, never live values.

Merchant-owned definitions deliberately allow the theme and merchant tooling to
read/write them independently of this app. No app deployment is needed. We do
not adopt conflicting definitions, mutate existing files, or write metafields.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
from io import BytesIO
import fcntl
import hashlib
import json
import os
import re
import stat
from urllib.parse import urlsplit, unquote
from PIL import Image
from app import hero_campaigns as heroes, hero_artwork as artwork
from app.commerce_config import active_platform, shopify_settings, CommerceConfigError
from app.shopify_connection import ShopifyAdapter, ShopifyConfiguration, ShopifyError
from app.utils.atomic_files import atomic_write_text
from app import hero_shopify_queries as q

FIELDS = [
    ('desktop_image','Desktop image','file_reference'),
    ('mobile_image','Mobile image','file_reference'),
    ('eyebrow','Introductory line','single_line_text_field'),
    ('heading','Main heading','single_line_text_field'),
    ('body','Main text','multi_line_text_field'),
    ('cta_label','CTA button text','single_line_text_field'),
    ('cta_url','CTA destination','url'),
    ('image_alt','Image description','single_line_text_field'),
]
NAMESPACE='tlc_hero'


def valid_url(url,filename):
    try:
        if not isinstance(url,str) or len(url)>2000 or any(c.isspace() or ord(c)<32 for c in url): return False
        parsed=urlsplit(url)
        return (parsed.scheme=='https' and parsed.hostname=='cdn.shopify.com' and not parsed.username
                and not parsed.password and parsed.port in (None,443)
                and unquote(parsed.path.rsplit('/',1)[-1])==filename)
    except (TypeError,ValueError): return False


def definition(key,label,kind):
    result=dict(ownerType='SHOP',namespace=NAMESPACE,key=key,name='TLC Hero · '+label,
        type=kind,description='Prepared by TLCDashboard. Definition setup does not change the live hero.',
        access={'storefront':'PUBLIC_READ'})
    if kind=='file_reference': result['validations']=[{'name':'file_type_options','value':'["Image"]'}]
    return result


def load():
    try:
        fd=os.open(heroes.root()/'shopify-preparation.json',os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    except FileNotFoundError:
        return {'version':1,'store':None,'definitions':{},'assets':{},'auto_upload':False}
    with os.fdopen(fd,'rb') as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            raise heroes.CampaignError('Hero preparation receipts must be a regular file.')
        raw=handle.read(heroes.LIMIT+1)
    try:
        data=json.loads(raw)
        data.setdefault('auto_upload',False)
        if (len(raw)>heroes.LIMIT or data['version']!=1 or not isinstance(data['definitions'],dict)
                or not isinstance(data['assets'],dict) or len(data['assets'])>500
                or type(data['auto_upload']) is not bool
                or data['store'] is not None and not isinstance(data['store'],dict)):
            raise ValueError()
        if data['store'] and (not re.fullmatch(r'gid://shopify/Shop/\d+',data['store'].get('id',''))
                or not re.fullmatch(r'[a-z0-9-]+\.myshopify\.com',data['store'].get('domain',''))):
            raise ValueError()
        for name,asset in data['assets'].items():
            if (not re.fullmatch(r'tlc-hero-[0-9a-f]{32}-(?:desktop|mobile)-[0-9a-f]{32}\.webp',name)
                    or not isinstance(asset,dict) or asset.get('role') not in ('desktop','mobile')
                    or not re.fullmatch('[0-9a-f]{32}',asset.get('campaign',''))
                    or not re.fullmatch('[0-9a-f]{64}',asset.get('sha256',''))
                    or asset.get('status') not in ('uploading','creating','processing','ready','failed','uncertain','retryable')):
                raise ValueError()
            if not name.startswith('tlc-hero-'+asset['campaign']+'-'+asset['role']+'-'):
                raise ValueError()
            if asset.get('id') and not re.fullmatch(r'gid://shopify/MediaImage/\d+',asset['id']):
                raise ValueError()
            if (type(asset.get('width')) is not int or type(asset.get('height')) is not int
                    or min(asset['width'],asset['height'])<1 or asset['width']*asset['height']>artwork.MAX_PIXELS):
                raise ValueError()
            if asset.get('url'):
                if not valid_url(asset['url'],name):
                    raise ValueError()
    except (TypeError,ValueError,KeyError,AttributeError):
        raise heroes.CampaignError('Hero preparation receipts are invalid. Restore a verified backup before remote preparation.') from None
    return data


def save(state):
    raw=json.dumps(state,ensure_ascii=False,indent=2)+'\n'
    if len(raw.encode())>heroes.LIMIT or len(state['assets'])>500:
        raise heroes.CampaignError('Hero preparation receipt storage is full. No remote files were removed.')
    atomic_write_text(heroes.root()/'shopify-preparation.json',raw)


@contextmanager
def locked():
    fd=os.open(heroes.root()/'.shopify-lock',os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'a') as lock:
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise heroes.CampaignError('Hero preparation is already running. Wait and refresh its receipts.') from None
        state=load()
        try: yield state
        finally: save(state)


def connection(adapter=None,config=None):
    if active_platform()!='shopify':
        raise heroes.CampaignError('Select the configured Shopify installation before preparing hero content.')
    adapter=adapter or ShopifyAdapter()
    config=config or ShopifyConfiguration.from_settings(shopify_settings()).validated()
    shop=adapter.test_connection(config)
    expected=shopify_settings().get('shop_id')
    if expected and shop['shop_id']!=expected:
        raise heroes.CampaignError('Shopify shop identity differs from the saved connection. Nothing was prepared.')
    return adapter,config,shop


def bind(state,shop,config):
    current={'id':shop['shop_id'],'domain':config.domain}
    if state['store'] and state['store']!=current:
        raise heroes.CampaignError('Hero receipts belong to another Shopify store. Do not reuse its file references.')
    state['store']=current


def definitions(adapter,config,shop):
    result=adapter._read(config,q.DEFINITIONS,{'after':None})
    remote=result.get('shop') or {}; page=result.get('metafieldDefinitions') or {}
    if remote.get('id')!=shop['shop_id'] or (page.get('pageInfo') or {}).get('hasNextPage') is not False:
        raise heroes.CampaignError('Hero definition identity / coverage could not be verified.')
    nodes=page.get('nodes')
    if not isinstance(nodes,list) or len(nodes)>30:
        raise heroes.CampaignError('Hero definition readback is incomplete.')
    known={}
    for key,label,kind in FIELDS:
        rows=[r for r in nodes if isinstance(r,dict) and r.get('key')==key]
        if len(rows)>1: raise heroes.CampaignError('Duplicate hero definitions need review.')
        if not rows: continue
        row=rows[0]
        if (row.get('type',{}).get('name')!=kind or row.get('access',{}).get('storefront')!='PUBLIC_READ'
                or kind=='file_reference' and not any(v.get('name')=='file_type_options' and
                    v.get('value')=='["Image"]' for v in row.get('validations',[]))):
            raise heroes.CampaignError('Existing tlc_hero.'+key+' has a different definition. It was not changed.')
        known[key]=row['id']
    return known


def setup(*,adapter=None,config=None):
    adapter,config,shop=connection(adapter,config)
    with locked() as state:
        bind(state,shop,config)
        known=definitions(adapter,config,shop)
        for key,label,kind in FIELDS:
            if key in known: continue
            result=adapter._write(config,q.CREATE_DEFINITION,{'definition':definition(key,label,kind)}).get('metafieldDefinitionCreate') or {}
            if result.get('userErrors') or not (result.get('createdDefinition') or {}).get('id'):
                raise heroes.CampaignError('Shopify did not confirm '+key+'. Re-run definition verification before retrying; values remain untouched.')
            state['definitions'][key]=result['createdDefinition']['id']; save(state)
        state['definitions']=definitions(adapter,config,shop)
        if len(state['definitions'])!=len(FIELDS):
            raise heroes.CampaignError('Not all hero definitions were verified. No values were written.')


def filename_for(row,role,digest):
    return f'tlc-hero-{row["id"]}-{role}-{digest[:32]}.webp'


def current_asset(row,role,state):
    digest=row.get(role+'_source') or row.get(role)
    asset=state['assets'].get(filename_for(row,role,digest)) if digest else None
    return asset if asset and asset['sha256']==digest else None


def snapshot(campaign_id,role,revision,use_preview,*,force_source=False):
    if role not in ('desktop','mobile'): raise heroes.CampaignError('Choose desktop or mobile artwork.')
    data,current=heroes.load()
    if current!=revision: raise heroes.CampaignError('Campaign changed. Reload and review the current artwork before uploading.')
    row=next((r for r in data['campaigns'] if r['id']==campaign_id),None)
    if not row or not row.get(role):
        raise heroes.CampaignError('Save the campaign artwork first.')
    source=row.get(role+'_source')
    digest=source or row[role]
    filename=filename_for(row,role,digest)
    retained=current_asset(row,role,load())
    if retained and not force_source:
        # Reusing a known Shopify file does not require reselecting or even
        # reopening its local source; the campaign already retains its hash/ID.
        return row,None,filename,digest,retained['width'],retained['height'],retained['full_resolution']
    if not row['alt'].strip():
        raise heroes.CampaignError('Save an image description before uploading new artwork.')
    if not source and not use_preview and not retained:
        raise heroes.CampaignError('This older artwork has only a 1600px preview. Select its original image again, or explicitly approve uploading the preview.')
    raw=artwork.read(source) if source else heroes.read_image(row[role])
    if len(raw)>artwork.MAX_BYTES: raise heroes.CampaignError('Hero image exceeds the 19 MB upload bound.')
    with Image.open(BytesIO(raw)) as image:
        width,height=image.size
        if image.format!='WEBP' or width*height>artwork.MAX_PIXELS:
            raise heroes.CampaignError('Hero source exceeds the supported upload format/dimensions.')
        image.verify()
    digest=hashlib.sha256(raw).hexdigest()
    return row,raw,filename,digest,width,height,bool(source)


def file_result(asset,node,filename):
    asset['status']='uncertain'
    if not isinstance(node,dict) or not re.fullmatch(r'gid://shopify/MediaImage/\d+',node.get('id','')):
        raise heroes.CampaignError('Shopify file identity is unconfirmed. Reconcile before another upload.')
    if asset.get('id') and node['id']!=asset['id']:
        raise heroes.CampaignError('Shopify returned a different file identity. Reconcile before another upload.')
    asset['id']=node['id']; asset['checked_at']=datetime.now(timezone.utc).isoformat()
    status=node.get('fileStatus')
    if status=='FAILED': asset['status']='failed'; return
    if status in ('UPLOADED','PROCESSING'):
        asset['status']='processing'; return
    image=node.get('image') or {}; url=image.get('url','')
    if (status!='READY' or not valid_url(url,filename)
            or image.get('width')!=asset['width'] or image.get('height')!=asset['height']):
        raise heroes.CampaignError('Uploaded file URL, dimensions or readiness could not be verified. No hero values were changed.')
    asset.update(status='ready',url=url)


def refresh_asset(adapter,config,asset,filename):
    if asset.get('id'):
        node=adapter._read(config,q.READ_FILE,{'id':asset['id']}).get('node')
    else:
        page=adapter._read(config,q.FIND_FILE,{'query':'filename:"'+filename+'"'}).get('files') or {}
        rows=page.get('nodes')
        if not isinstance(rows,list) or len(rows)>1 or (page.get('pageInfo') or {}).get('hasNextPage') is not False:
            raise heroes.CampaignError('File recovery is ambiguous. No duplicate file was created.')
        if not rows: return False
        node=rows[0]
    file_result(asset,node,filename)
    return True


def upload(campaign_id,role,revision,*,use_preview=False,adapter=None,config=None):
    row,raw,filename,digest,width,height,full=snapshot(campaign_id,role,revision,use_preview)
    adapter,config,shop=connection(adapter,config)
    if not {'write_files'} & set(shop['scopes']):
        raise heroes.CampaignError('The installed dashboard app needs write_files before it can upload artwork.')
    with locked() as state:
        bind(state,shop,config)
        known=definitions(adapter,config,shop)
        if len(known)!=len(FIELDS): raise heroes.CampaignError('Create and verify all hero metafield definitions first.')
        asset=state['assets'].get(filename)
        if asset:
            if refresh_asset(adapter,config,asset,filename): return asset
            if asset['status'] not in ('uploading','retryable'):
                raise heroes.CampaignError('Earlier file creation is unconfirmed. No blind retry or duplicate upload is allowed; check Files and reconcile later.')
        else:
            if len(state['assets'])>=500: raise heroes.CampaignError('Hero receipt storage is full.')
            asset={'campaign':row['id'],'role':role,'sha256':digest,'width':width,'height':height,
                   'full_resolution':full,'status':'uploading','alt':row['alt']}
            state['assets'][filename]=asset
        if raw is None:
            row,raw,_,_,_,_,_=snapshot(campaign_id,role,revision,use_preview,force_source=True)
        # A save checkpoint precedes every side effect with an uncertain outcome.
        asset['status']='uploading'; save(state)
        try:
            staged=adapter._write(config,q.STAGE,{'input':[{'filename':filename,'mimeType':'image/webp',
                'resource':'IMAGE','httpMethod':'POST','fileSize':str(len(raw))}]}).get('stagedUploadsCreate') or {}
            if staged.get('userErrors') or len(staged.get('stagedTargets') or [])!=1:
                raise heroes.CampaignError('Shopify did not provide one valid upload target.')
            target=staged['stagedTargets'][0]
            adapter.upload_image(config,target,{'filename':filename,'mime':'image/webp'},raw)
            asset['status']='creating'; save(state)
            result=adapter._write(config,q.CREATE_FILE,{'files':[{'originalSource':target['resourceUrl'],
                'contentType':'IMAGE','filename':filename,'duplicateResolutionMode':'RAISE_ERROR','alt':row['alt']}]}).get('fileCreate') or {}
            files=result.get('files') or []
            if len(files)==1:
                file_result(asset,files[0],filename)
                if result.get('userErrors'):
                    raise heroes.CampaignError('Shopify retained a file but also reported errors. Refresh its receipt before continuing.')
            elif result.get('userErrors'):
                asset['status']='failed'
                raise heroes.CampaignError('Shopify rejected the new file. Existing files and hero values were not changed.')
            else:
                raise heroes.CampaignError('File creation outcome is unconfirmed. Refresh/reconcile rather than uploading another copy.')
        except Exception:
            if asset['status']=='creating': asset['status']='uncertain'
            elif asset['status']=='uploading': asset['status']='retryable'
            raise
        return asset


def automatic_saved(campaign_id,revision,*,adapter=None,config=None):
    """Save hook: unchanged hashes reuse retained IDs without any remote request."""
    state=load()
    if not state['auto_upload']: return []
    config=config or ShopifyConfiguration.from_settings(shopify_settings()).validated()
    expected = shopify_settings().get('shop_id')
    store = state['store'] or {}
    if (active_platform() != 'shopify' or store.get('domain') != config.domain
            or expected and expected != store.get('id')):
        return ['The configured store changed. Verify Shopify preparation before reusing its image references.']
    data,current=heroes.load()
    if current!=revision:
        return ['Campaign changed again; artwork preparation is pending.']
    row=next((r for r in data['campaigns'] if r['id']==campaign_id),None)
    if not row: return ['Campaign is unavailable; artwork preparation is pending.']
    messages=[]
    for role in ('desktop','mobile'):
        if not row.get(role): continue
        asset=current_asset(row,role,state)
        if asset and asset['status']=='ready': continue
        try:
            result=upload(campaign_id,role,revision,adapter=adapter,config=config)
            if result['status'] not in ('ready','processing'):
                messages.append(role.title()+' artwork needs review in Shopify preparation.')
        except (heroes.CampaignError,ShopifyError,CommerceConfigError,OSError) as exc:
            messages.append(role.title()+' artwork preparation pending: '+str(exc))
    return messages


def set_automatic(enabled,*,adapter=None,config=None):
    if not enabled:
        with locked() as state: state['auto_upload']=False
        return
    adapter,config,shop=connection(adapter,config)
    with locked() as state:
        bind(state,shop,config)
        if len(definitions(adapter,config,shop))!=len(FIELDS) or 'write_files' not in shop['scopes']:
            raise heroes.CampaignError('Verify the eight definitions and write_files access before enabling upload-on-save.')
        state['auto_upload']=True


def refresh(*,adapter=None,config=None):
    adapter,config,shop=connection(adapter,config)
    with locked() as state:
        bind(state,shop,config)
        state['definitions']=definitions(adapter,config,shop)
        pending=[(name,a) for name,a in state['assets'].items() if a['status'] in ('creating','uncertain','processing')]
        if len(pending)>10: raise heroes.CampaignError('More than ten pending files require administrator review.')
        for name,asset in pending: refresh_asset(adapter,config,asset,name)


def review_staged(revision, *, adapter=None, config=None):
    """Read only the definitions and retained file IDs for the frozen version."""
    data, current = heroes.load()
    row = data.get('staged')
    if current != revision or not row:
        raise heroes.CampaignError('Review the staged version again before checking files.')
    adapter, config, shop = connection(adapter, config)
    with locked() as state:
        bind(state, shop, config)
        state['definitions'] = definitions(adapter, config, shop)
        if len(state['definitions']) != len(FIELDS):
            raise heroes.CampaignError('Review missing definitions with the shop owner.')
        for role in ('desktop', 'mobile'):
            if not row.get(role):
                continue
            asset = current_asset(row, role, state)
            if not asset or not asset.get('id'):
                raise heroes.CampaignError(role.title()+' has no retained file ID. Review preparation first.')
            asset['status'] = 'uncertain'
            refresh_asset(adapter, config, asset, filename_for(row, role, asset['sha256']))
            if asset['status'] != 'ready':
                raise heroes.CampaignError(role.title()+' file is not ready. Review its receipt.')


def local_review(campaigns, state, configured):
    """Local receipts are evidence of preparation only, never storefront activation."""
    problems = []
    store = state.get('store')
    matched = bool(store and configured and configured.get('domain')
                   and store.get('domain') == configured['domain']
                   and configured.get('shop_id') and configured['shop_id'] == store.get('id'))
    if not matched:
        problems.append('The configured shop and saved preparation receipts could not be matched.')
    missing = [name for key, name, _ in FIELDS if not state['definitions'].get(key)]
    if missing:
        problems.append('Missing definition receipts for ' + ', '.join(missing) + '.')
    if not any(c['enabled'] and c['kind'] == 'fallback' for c in campaigns):
        problems.append('No enabled fallback. A gap can leave the homepage without a banner.')
    rows = []
    for campaign in campaigns:
        if not campaign['enabled']:
            continue
        roles = {}
        for role in ('desktop', 'mobile'):
            if role == 'mobile' and not campaign.get(role):
                roles[role] = 'Uses desktop'
                continue
            asset = current_asset(campaign, role, state)
            if not asset:
                roles[role] = 'No matching receipt'
            elif asset['status'] == 'ready' and asset.get('id'):
                roles[role] = 'Prepared' if matched else 'Shop unverified'
            elif asset['status'] == 'ready':
                roles[role] = 'Missing file ID'
            else:
                roles[role] = asset['status'].capitalize()
        rows.append(dict(campaign=campaign, roles=roles))
    return rows, problems
