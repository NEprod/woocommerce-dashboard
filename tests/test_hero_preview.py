"""Preview-only coverage with a fictional shop and disposable instance."""
import json
from types import SimpleNamespace

import pytest

from app import hero_campaigns as heroes, hero_preview as preview, hero_shopify as prep
from app import hero_preview_queries as q
from app.shopify_connection import ShopifyError
from test_hero_shopify import preparation, hero_app, registry_app, field
from test_hero_campaigns import at

URL = '/hero-campaigns/shopify-preview'


def install(adapter, monkeypatch):
    obj = SimpleNamespace(id='gid://shopify/Metaobject/456', writes=0, uncertain=False,
                          values={'campaign_name': 'Original', 'heading': 'Original heading'},
                          live='{}', version=1, scopes=['write_files','write_metaobjects','read_metaobject_definitions','read_themes'])
    def source(key):
        return '{{ metaobjects.tlc_hero.preview.' + key + '.value }}'
    blocks = {k:dict(type='text', settings=dict(text=source(k))) for k in ('eyebrow', 'heading', 'body')}
    blocks['body']['settings']['text'] = '<p>{{ metaobjects.tlc_hero.preview.body | metafield_tag }}</p>'
    blocks['button'] = dict(type='button',settings=dict(link=source('cta_url'),label=source('cta_label')))
    draft = dict(type='hero', blocks=blocks, block_order=list(blocks),
                 settings=dict(custom_mobile_media=True,media_type_1='image',media_type_1_mobile='image',
                               image_1=source('desktop_image'),image_1_mobile=source('mobile_image')))
    obj.draft = json.dumps(dict(order=['first'], sections={'first':draft}))

    def theme(role, number, content):
        return dict(role=role, name=role, id='gid://shopify/OnlineStoreTheme/'+number,
                    files=dict(nodes=[dict(filename='templates/index.json',body=dict(content=content))]))

    original = adapter._read

    def read(config, query, variables):
        if query != q.CHECK:
            return original(config, query, variables)
        return dict(shop=dict(id=adapter.shop, primaryDomain=dict(host='shop.example.test')),
                    themes=dict(pageInfo=dict(hasNextPage=False), nodes=[
                        theme('MAIN','1',obj.live), theme('UNPUBLISHED','2',obj.draft)]),
                    metaobjectByHandle=dict(id=obj.id, handle='preview', type='tlc_hero',
                        updatedAt=str(obj.version),fields=[dict(key=k,value=v) for k,v in obj.values.items()],
                        definition=dict(id='definition',access=dict(storefront='PUBLIC_READ'),
                            fieldDefinitions=[dict(key=k,type=dict(name=v)) for k,v in preview.TYPES.items()])))

    def write(config, query, variables):
        assert query == q.UPDATE and variables['id'] == obj.id
        assert set(variables['input']) == {'values'}
        obj.writes += 1
        obj.version += 1
        obj.values = variables['input']['values']
        if obj.uncertain:
            raise ShopifyError('unknown')
        return dict(metaobjectUpdate=dict(metaobject=dict(id=obj.id),userErrors=[]))

    monkeypatch.setattr(adapter, '_read', read)
    monkeypatch.setattr(adapter, '_write', write)
    monkeypatch.setattr(adapter, 'test_connection', lambda config: dict(shop_id=adapter.shop, scopes=obj.scopes))
    return obj


@pytest.fixture
def pilot(preparation, monkeypatch):
    app, client, adapter, config, row, revision = preparation
    with app.app_context():
        prep.setup(adapter=adapter,config=config)
        prep.upload(row['id'],'desktop',revision,adapter=adapter,config=config)
        with heroes.edit(revision) as data:
            fallback = data['campaigns'][0]
            fallback.update(kind='fallback', cta_label='Browse', cta_url='/collections/test')
            data['staged'] = dict(fallback)
        obj = install(adapter,monkeypatch)
        monkeypatch.setattr(prep,'ShopifyAdapter',lambda:adapter)
        monkeypatch.setattr(prep,'shopify_settings',lambda:dict(domain=config.domain,token=config.token))
        yield app,client,obj


def run(action):
    preview.run(action, heroes.load()[1], preview.digest(preview.load()))


def test_form_check_send_restore(pilot):
    app, client, obj = pilot
    page = client.get(URL)
    assert page.status_code == 200 and not preview.load().get('remote')
    assert client.post(URL,data={'action':'send'}).status_code == 400
    for action in ('check','send','restore'):
        fields = {k:field(page,k) for k in ('csrf_token','revision','token')}
        if action=='send':
            assert client.post(URL,data=dict(fields,action=action)).status_code == 400
        page = client.post(URL,data=dict(fields,action=action,confirm='yes'),follow_redirects=True)
        assert page.status_code == 200
        if action=='send':
            assert obj.values['desktop_image']==obj.values['mobile_image']
            assert obj.values['cta_url']=='https://shop.example.test/collections/test'
            assert 'preview_theme_id=2' in page.text
    assert obj.writes == 2 and obj.values == {'campaign_name':'Original','heading':'Original heading'}


def test_worker_reuses_approved_plan_pauses_on_edit(pilot,monkeypatch):
    app, _, obj = pilot
    run('check')
    run('send')
    run('enable')
    run('tick')
    assert obj.writes == 1
    with heroes.edit(heroes.load()[1]) as data:
        data['campaigns'][0]['heading']='Revised'
    with pytest.raises(heroes.CampaignError,match='Approved'):
        run('tick')
    assert not preview.load()['enabled'] and obj.writes == 1


@pytest.mark.parametrize('change',['live','draft','id','values','scopes','file'])
def test_block_unexpected_change(pilot,change):
    _,_,obj = pilot
    run('check')
    if change=='file':
        prep.ShopifyAdapter().files.clear()
    else:
        setattr(obj,change,dict(live=obj.draft,draft='{}',id='gid://shopify/Metaobject/321',
                                values={'campaign_name':'External'}, scopes=[])[change])
    with pytest.raises(heroes.CampaignError):
        run('send')
    assert not obj.writes


def test_uncertain_send_requires_reconciliation(pilot):
    _,_,obj=pilot
    run('check')
    obj.uncertain=True
    with pytest.raises(heroes.CampaignError):
        run('send')
    assert preview.load()['pending'] and not preview.load()['enabled']
    with pytest.raises(heroes.CampaignError):
        run('send')
    run('check')
    assert obj.writes==1 and preview.load()['previous']['campaign_name']=='Original'


def test_timed_promotions_and_fallback(pilot):
    data,_=heroes.load()
    fallback=data['campaigns'][0]
    promo=dict(fallback,kind='promotion',starts='2027-04-02',ends='2027-04-02',
               start_time='09:15', stop_time='14:30',id='1'*32)
    data['campaigns'].append(promo)
    heroes.validate(promo)
    for clock, expected in [('09:14',fallback),('09:15',promo),('14:29',promo),('14:30',fallback)]:
        assert heroes.schedule(data,at('2027-04-02T'+clock))['selected']==expected
    for day in ('2027-03-28','2027-10-31'):
        with pytest.raises(heroes.CampaignError,match='skipped or repeated'):
            heroes.validate(dict(promo,starts=day,ends=day,start_time='01:30'))


def test_explicit_external_review(pilot):
    _,client,obj=pilot
    run('check')
    obj.values['heading']='Edited in Shopify'
    with pytest.raises(heroes.CampaignError,match='externally'):
        run('check')
    assert 'Edited in Shopify' in client.get(URL).text
    run('accept')
    assert not obj.writes and not preview.load()['enabled']
    assert preview.load()['previous']['heading']=='Original heading'


def test_worker_rotation_priority_and_expiry(pilot, monkeypatch):
    app,_,obj=pilot
    with heroes.edit(heroes.load()[1]) as data:
        data['interval']=15
        for number in range(1,4):
            row=dict(data['staged'],id=str(number)*32,name='Launch '+str(number),heading='Launch '+str(number),
                     kind='promotion',starts='2027-04-02',ends='2027-04-02',featured=number==3,
                     start_time='09:45' if number==3 else '09:15',stop_time='10:00')
            data['campaigns'].append(row)
    # Reuse the same fictional image, with a separate receipt for each campaign.
    with prep.locked() as state:
        asset=next(iter(state['assets'].values()))
        for row in data['campaigns'][1:]:
            name=prep.filename_for(row,'desktop',asset['sha256'])
            node=dict(next(iter(prep.ShopifyAdapter().files.values())))
            node.update(id='gid://shopify/MediaImage/'+str(len(state['assets'])+1),
                        image=dict(node['image'],url='https://cdn.shopify.com/files/'+name))
            prep.ShopifyAdapter().files[name]=node
            state['assets'][name]=dict(asset,id=node['id'],campaign=row['id'],url=node['image']['url'])
    run('check')
    run('send')
    run('enable')
    schedule=heroes.schedule
    monkeypatch.delenv('TLC_SCHEDULER_READY_AT',raising=False)
    for clock, expected in [('09:14','A little magic'),('09:15','Launch 2'),('09:30','Launch 1'),
                            ('09:45','Launch 3'),('10:00','A little magic')]:
        monkeypatch.setattr(heroes,'schedule',lambda d: schedule(d,at('2027-04-02T'+clock)))
        monkeypatch.setattr(preview,'_next_poll',0)
        preview.worker_tick()
        assert obj.values['heading']==expected and preview.load()['enabled']
    assert obj.writes==5


def test_disabled_and_deployment_guards(pilot,monkeypatch):
    app,client,obj=pilot
    preview.worker_tick()
    assert not preview.load().get('remote')
    run('check')
    run('send')
    run('enable')
    monkeypatch.setitem(app.config,'TLC_DEPLOYMENT_PROOF',(SimpleNamespace(automation=False),))
    monkeypatch.setattr(preview,'_next_poll',0)
    monkeypatch.setattr(preview,'run',lambda *args: pytest.fail('Automatic Preview is blocked'))
    preview.worker_tick()
    assert obj.writes==1


def test_stale_review_and_permissions(pilot):
    from app import db
    from app.models import User
    app,client,obj=pilot
    stale=preview.digest(preview.load())
    run('check')
    with pytest.raises(heroes.CampaignError,match='Reload'):
        preview.run('send',heroes.load()[1],stale)
    User.query.one().is_admin=False
    db.session.commit()
    assert client.get(URL).status_code==403
    assert not obj.writes
