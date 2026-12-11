"""Hero preparation cannot write live values, themes or existing file content."""
from io import BytesIO
import json
from pathlib import Path
import pytest
from PIL import Image
from werkzeug.datastructures import FileStorage
from app import hero_campaigns as heroes, hero_shopify as remote, hero_artwork as artwork
from app import hero_shopify_queries as q
from app.shopify_connection import ShopifyError, ShopifyConfiguration
from test_hero_campaigns import hero_app, campaign, values, picture
from test_taxonomy_workspace import registry_app, field


class Adapter:
    def __init__(self):
        self.defs={}; self.files={}; self.calls=[]; self.uploads=[]
        self.processing=False; self.uncertain=False; self.reject=False
        self.shop='gid://shopify/Shop/123'

    def test_connection(self,config):
        self.calls.append('identity')
        return {'shop_id':self.shop,'scopes':['write_files']}

    def _read(self,config,query,variables):
        self.calls.append(query)
        if query==q.DEFINITIONS:
            return {'shop':{'id':self.shop},'metafieldDefinitions':{'nodes':list(self.defs.values()),'pageInfo':{'hasNextPage':False}}}
        if query==q.READ_FILE:
            return {'node':next((f for f in self.files.values() if f['id']==variables['id']),None)}
        if query==q.FIND_FILE:
            name=variables['query'].split('"')[1]
            return {'files':{'nodes':[self.files[name]] if name in self.files else [],'pageInfo':{'hasNextPage':False}}}
        pytest.fail('Unexpected read operation')

    def _write(self,config,query,variables):
        self.calls.append(query)
        if query==q.CREATE_DEFINITION:
            d=variables['definition']; key=d['key']
            assert d['namespace']=='tlc_hero' and d['ownerType']=='SHOP'
            self.defs[key]={'id':'gid://shopify/MetafieldDefinition/'+str(len(self.defs)+1),
                'key':key,'type':{'name':d['type']},'access':d['access'],'validations':d.get('validations',[])}
            return {'metafieldDefinitionCreate':{'createdDefinition':self.defs[key],'userErrors':[]}}
        if query==q.STAGE:
            assert variables['input'][0]['resource']=='IMAGE'
            return {'stagedUploadsCreate':{'stagedTargets':[{'url':'https://storage.googleapis.com/fixture',
                'resourceUrl':'https://storage.googleapis.com/fixture/image.webp','parameters':[]}],'userErrors':[]}}
        if query==q.CREATE_FILE:
            d=variables['files'][0]; name=d['filename']
            assert d['duplicateResolutionMode']=='RAISE_ERROR'
            assert 'referencesToAdd' not in d
            if self.reject:
                raise ShopifyError('Uncertain fixture creation')
            w,h=self.uploads[-1]
            node={'id':'gid://shopify/MediaImage/'+str(len(self.files)+1),
                  'fileStatus':'PROCESSING' if self.processing else 'READY',
                  'image':None if self.processing else {'url':'https://cdn.shopify.com/files/'+name,'width':w,'height':h}}
            self.files[name]=node
            if self.uncertain: raise ShopifyError('Uncertain fixture creation')
            return {'fileCreate':{'files':[node],'userErrors':[]}}
        pytest.fail('Hero must never write values, products or themes')

    def upload_image(self,config,target,image,raw):
        assert image['mime']=='image/webp'
        with Image.open(BytesIO(raw)) as source: self.uploads.append(source.size)


@pytest.fixture
def preparation(hero_app,monkeypatch):
    app,client,*_=hero_app
    monkeypatch.setattr(remote,'active_platform',lambda:'shopify')
    monkeypatch.setattr(remote,'shopify_settings',lambda:{})
    adapter=Adapter(); config=ShopifyConfiguration('fixture.myshopify.com','fictional-token-0000000000')
    with app.app_context():
        image=BytesIO(); Image.new('RGB',(2200,700),'green').save(image,'PNG'); image.seek(0)
        preview,master=artwork.save(FileStorage(stream=image,filename='banner.png'))
        row=campaign(desktop=preview,desktop_source=master)
        with heroes.edit('new') as data: data['campaigns']=[row]
        _,revision=heroes.load()
    return app,client,adapter,config,row,revision


def test_full_resolution_source_and_separate_preview(preparation):
    app,_,_,_,row,_=preparation
    with app.app_context():
        with Image.open(BytesIO(artwork.read(row['desktop_source']))) as source:
            assert source.size==(2200,700) and not source.getexif()
        with Image.open(BytesIO(heroes.read_image(row['desktop']))) as preview:
            assert max(preview.size)==1600


def test_definition_setup_is_idempotent_and_refuses_conflicts(preparation):
    app,_,adapter,config,*_=preparation
    with app.app_context():
        remote.setup(adapter=adapter,config=config)
        assert len(adapter.defs)==8
        remote.setup(adapter=adapter,config=config)
        assert adapter.calls.count(q.CREATE_DEFINITION)==8
        adapter.defs['heading']['type']['name']='url'
        with pytest.raises(heroes.CampaignError,match='different definition'):
            remote.setup(adapter=adapter,config=config)
        assert adapter.calls.count(q.CREATE_DEFINITION)==8


def test_upload_new_file_once_without_changing_campaigns_or_live_values(preparation):
    app,_,adapter,config,row,revision=preparation
    with app.app_context():
        remote.setup(adapter=adapter,config=config)
        before=(heroes.root()/'campaigns.json').read_bytes()
        a=remote.upload(row['id'],'desktop',revision,adapter=adapter,config=config)
        b=remote.upload(row['id'],'desktop',revision,adapter=adapter,config=config)
        assert a['status']==b['status']=='ready' and a['id']==b['id']
        assert len(adapter.uploads)==adapter.calls.count(q.CREATE_FILE)==1
        assert adapter.uploads[0]==(2200,700)
        assert (heroes.root()/'campaigns.json').read_bytes()==before
        assert set(c for c in adapter.calls if c!='identity').issubset(q.READ_QUERIES|q.WRITE_QUERIES)
        assert len(remote.load()['assets'])==1


def test_processing_file_is_refreshed_not_reuploaded(preparation):
    app,_,adapter,config,row,revision=preparation
    adapter.processing=True
    with app.app_context():
        remote.setup(adapter=adapter,config=config)
        assert remote.upload(row['id'],'desktop',revision,adapter=adapter,config=config)['status']=='processing'
        name,node=next(iter(adapter.files.items()))
        node.update(fileStatus='READY',image={'url':'https://cdn.shopify.com/files/'+name,'width':2200,'height':700})
        remote.refresh(adapter=adapter,config=config)
        assert remote.load()['assets'][name]['status']=='ready'
        assert len(adapter.uploads)==1


@pytest.mark.parametrize('created',[True,False])
def test_uncertain_create_reconciles_or_blocks_without_duplicate(preparation,created):
    app,_,adapter,config,row,revision=preparation
    adapter.uncertain=created; adapter.reject=not created
    with app.app_context():
        remote.setup(adapter=adapter,config=config)
        with pytest.raises(ShopifyError): remote.upload(row['id'],'desktop',revision,adapter=adapter,config=config)
        assert next(iter(remote.load()['assets'].values()))['status']=='uncertain'
        if created:
            assert remote.upload(row['id'],'desktop',revision,adapter=adapter,config=config)['status']=='ready'
        else:
            with pytest.raises(heroes.CampaignError,match='blind retry'):
                remote.upload(row['id'],'desktop',revision,adapter=adapter,config=config)
        assert len(adapter.uploads)==adapter.calls.count(q.CREATE_FILE)==1


def test_stale_or_legacy_artwork_never_uploads_silently(preparation):
    app,_,adapter,config,row,revision=preparation
    with app.app_context():
        with pytest.raises(heroes.CampaignError,match='Campaign changed'):
            remote.upload(row['id'],'desktop','stale',adapter=adapter,config=config)
        assert not adapter.calls
        with heroes.edit(revision) as data: data['campaigns'][0].pop('desktop_source')
        _,revision=heroes.load()
        with pytest.raises(heroes.CampaignError,match='only a 1600px preview'):
            remote.upload(row['id'],'desktop',revision,adapter=adapter,config=config)
        assert not adapter.calls
        remote.setup(adapter=adapter,config=config)
        asset=remote.upload(row['id'],'desktop',revision,use_preview=True,adapter=adapter,config=config)
        assert asset['full_resolution'] is False and asset['width']==1600


def test_wrong_store_never_reuses_file_receipts(preparation):
    app,_,adapter,config,*_=preparation
    with app.app_context():
        remote.setup(adapter=adapter,config=config)
        adapter.shop='gid://shopify/Shop/456'
        with pytest.raises(heroes.CampaignError,match='another Shopify store'):
            remote.refresh(adapter=adapter,config=config)


@pytest.mark.parametrize('url',['https://evil.example/tracker.webp','https://[','https://cdn.shopify.com:bad/file.webp'])
def test_invalid_remote_url_is_not_marked_ready(preparation,url):
    app,_,adapter,config,row,revision=preparation
    with app.app_context():
        remote.setup(adapter=adapter,config=config)
        remote.upload(row['id'],'desktop',revision,adapter=adapter,config=config)
        next(iter(adapter.files.values()))['image']['url']=url
        with pytest.raises(heroes.CampaignError,match='URL, dimensions'):
            remote.upload(row['id'],'desktop',revision,adapter=adapter,config=config)
        assert len(adapter.uploads)==1
        assert next(iter(remote.load()['assets'].values()))['status']=='uncertain'


def test_routes_get_is_local_csrf_confirmation_and_admin_access(preparation,monkeypatch):
    import requests
    from app import db
    from app.models import User
    app,client,*_=preparation
    monkeypatch.setattr(requests.sessions.Session,'request',lambda *a,**k:pytest.fail('GET cannot contact Shopify'))
    url='/hero-campaigns/shopify-preparation'; page=client.get(url)
    assert page.status_code==200 and b'prepare only' in page.data
    assert client.post(url,data={'action':'setup'}).status_code==400
    assert client.post(url,data={'csrf_token':field(page,'csrf_token'),'action':'setup'}).status_code==422
    with app.app_context(): User.query.one().is_admin=False; db.session.commit()
    assert client.get(url).status_code==403


def test_new_local_campaign_saves_master_but_never_contacts_shopify(hero_app,monkeypatch):
    import requests
    app,client,*_=hero_app
    monkeypatch.setattr(requests.sessions.Session,'request',lambda *a,**k:pytest.fail('Local save must stay local'))
    page=client.get('/hero-campaigns/new')
    response=client.post('/hero-campaigns/new',data={**values(page),'desktop':picture(),'mobile':picture('gold')})
    assert response.status_code==302
    with app.app_context():
        data,_=heroes.load(); row=data['campaigns'][0]
        assert row['desktop_source'] and row['mobile_source']
        assert artwork.read(row['desktop_source'])
        assert not (heroes.root()/'shopify-preparation.json').exists()


def test_source_symlinks_and_unsafe_receipts_fail_closed(preparation,tmp_path):
    app,client,_,_,row,_=preparation
    with app.app_context():
        external=tmp_path/'private'; external.write_bytes(b'private')
        path=heroes.root()/('source-'+row['desktop_source']+'.webp')
        path.unlink(); path.symlink_to(external)
        with pytest.raises(OSError): artwork.read(row['desktop_source'])
        (heroes.root()/'shopify-preparation.json').write_bytes(b'{invalid')
    assert client.get('/hero-campaigns/shopify-preparation').status_code==409
    assert external.read_bytes()==b'private'


def test_only_preparation_operations_are_registered():
    from app.shopify_connection import READ_QUERIES, WRITE_QUERIES
    assert q.READ_QUERIES.issubset(READ_QUERIES) and q.WRITE_QUERIES.issubset(WRITE_QUERIES)
    assert all(not any(term in query for term in ('metafieldsSet','fileUpdate','themeFiles','productUpdate'))
               for query in q.WRITE_QUERIES)


def test_automatic_save_reuses_ids_for_text_dates_and_alt_changes(preparation):
    app,_,adapter,config,row,revision=preparation
    with app.app_context():
        remote.setup(adapter=adapter,config=config)
        remote.set_automatic(True,adapter=adapter,config=config)
        assert remote.automatic_saved(row['id'],revision,adapter=adapter,config=config)==[]
        original_id=next(iter(remote.load()['assets'].values()))['id']
        calls=len(adapter.calls)
        with heroes.edit(revision) as data:
            data['campaigns'][0].update(heading='New text for next year',alt='Updated image description',start_md='10-01')
        _,revision=heroes.load()
        assert remote.automatic_saved(row['id'],revision,adapter=adapter,config=config)==[]
        assert len(adapter.calls)==calls and len(adapter.uploads)==1
        assert next(iter(remote.load()['assets'].values()))['id']==original_id


def test_changed_image_uploads_new_file_without_replacing_previous(preparation):
    app,_,adapter,config,row,revision=preparation
    with app.app_context():
        remote.setup(adapter=adapter,config=config)
        remote.set_automatic(True,adapter=adapter,config=config)
        remote.automatic_saved(row['id'],revision,adapter=adapter,config=config)
        old_file=json.dumps(adapter.files,sort_keys=True)
        buffer=BytesIO(); Image.new('RGB',(2200,700),'gold').save(buffer,'PNG'); buffer.seek(0)
        preview,source=artwork.save(FileStorage(stream=buffer,filename='changed.png'))
        with heroes.edit(revision) as data:
            data['campaigns'][0].update(desktop=preview,desktop_source=source)
        data,revision=heroes.load()
        remote.automatic_saved(row['id'],revision,adapter=adapter,config=config)
        assert len(adapter.files)==len(adapter.uploads)==2
        for name,node in json.loads(old_file).items(): assert adapter.files[name]==node
        assert remote.current_asset(data['campaigns'][0],'desktop',remote.load())['sha256']==source


def test_prepared_legacy_file_needs_no_repeat_selection_or_preview_consent(preparation):
    app,_,adapter,config,row,revision=preparation
    with app.app_context():
        with heroes.edit(revision) as data: data['campaigns'][0].pop('desktop_source')
        _,revision=heroes.load()
        remote.setup(adapter=adapter,config=config)
        first=remote.upload(row['id'],'desktop',revision,use_preview=True,adapter=adapter,config=config)
        again=remote.upload(row['id'],'desktop',revision,adapter=adapter,config=config)
        assert first['id']==again['id'] and len(adapter.uploads)==1
        # Shopify's reference is retained independently of the local image bytes.
        (heroes.root()/(row['desktop']+'.webp')).unlink()
        again=remote.upload(row['id'],'desktop',revision,adapter=adapter,config=config)
        assert again['id']==first['id'] and len(adapter.uploads)==1


def test_upload_failure_after_save_keeps_local_changes_and_reports_pending(preparation,monkeypatch):
    app,client,adapter,config,row,revision=preparation
    monkeypatch.setattr(remote,'ShopifyAdapter',lambda:adapter)
    monkeypatch.setattr(remote,'shopify_settings',lambda:{'domain':config.domain,'token':config.token,'api_version':config.api_version})
    with app.app_context():
        remote.setup(adapter=adapter,config=config)
        remote.set_automatic(True,adapter=adapter,config=config)
    adapter.reject=True
    page=client.get('/hero-campaigns/'+row['id']+'/edit')
    response=client.post('/hero-campaigns/'+row['id']+'/edit',data={**values(page),'heading':'Locally saved despite upload failure'})
    assert response.status_code==302
    result=client.get(response.location)
    assert b'preparation pending' in result.data
    with app.app_context():
        data,_=heroes.load()
        assert data['campaigns'][0]['heading']=='Locally saved despite upload failure'
        assert next(iter(remote.load()['assets'].values()))['status']=='uncertain'


def test_paused_upload_on_save_is_entirely_local(preparation):
    app,_,adapter,config,row,revision=preparation
    with app.app_context():
        assert remote.automatic_saved(row['id'],revision,adapter=adapter,config=config)==[]
        assert not adapter.calls
