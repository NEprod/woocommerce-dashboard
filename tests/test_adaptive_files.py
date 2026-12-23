import json
from datetime import timedelta
from uuid import uuid4
from zipfile import ZipFile
from urllib.parse import parse_qs, urlsplit

import pytest
from app import db, order_work as work
from app.inventory import adaptive, production_files, service as stock
from app.inventory.models import CostingSettings, Item, ProductionBatch
from app.models import Product, ShopifyOrder
from test_setup_flow import setup_app
from test_inventory import workshop, client_for
from test_metadata_editor_core import core, save
from test_order_fulfilment import fulfilment
from test_manufacturing import create_run
from test_shopify_orders import order, line, save as import_order


def sold(core, n, age=1, **kwargs):
    sku=db.session.get(Product,core[4]['Simple Collection/Blue Token']).sku
    raw=order(n)
    purchased=line(n)
    purchased.update(sku=sku,customAttributes=[],quantity=3,currentQuantity=3,unfulfilledQuantity=0)
    stamp=(work.now()-timedelta(days=age)).isoformat(timespec='seconds')+'Z'
    raw.update(test=False,createdAt=stamp,updatedAt=stamp,displayFulfillmentStatus='FULFILLED')
    raw.update(kwargs)
    raw['lineItems']['nodes']=[purchased]
    import_order(raw)


def seed(fulfilment):
    core=fulfilment[0]
    app,client=core[:2]
    part,_=create_run(client)
    production=dict(workflow=dict(adaptive=True),lines=dict(body=dict(op='add',item_id=part,quantity='1',unit='piece')))
    response=save(core,kind='shared',data={'production':production})
    assert response.status_code==200,response.json
    with app.app_context():
        db.session.add(CostingSettings(id=1,version=1,document=json.dumps(dict(tariff='0.25'))))
        db.session.commit()
        for n in range(3):
            sold(core,3000+n,n+1)
    return app,client,part


def test_forecast_reviews_repeat_sales_approval_and_no_duplicate(fulfilment):
    app,client,part=seed(fulfilment)
    with app.app_context():
        sold(fulfilment[0],4000,test=True)
        sold(fulfilment[0],4001,age=91)
        sold(fulfilment[0],4002,displayFinancialStatus='REFUNDED')
        data=adaptive.report()
        assert not data['skipped']
        row=data['rows'][0]
        assert row['orders']==3 and row['totals']=={7:9,14:9,30:9,90:9}
        assert row['plan']['output']==5 and row['plan']['count']==1
        assert row['plan']['saving']=='0.35'
        assert ProductionBatch.query.count()==0
    path='/production/adaptive'
    assert 'Suggested run' in client.get(path).text
    payload=dict(signature=row['signature'],request_id=uuid4().hex)
    assert client.post(path,data=payload|dict(action='dismiss')).status_code==303
    assert 'Suggested run' not in client.get(path).text
    client.post(path,data=dict(action='restore'))
    client.post(path,data=payload)
    with app.app_context():
        assert ProductionBatch.query.count()==0
    payload['confirmed']='yes'
    assert '/production/batch/' in client.post(path,data=payload).location
    assert 'changed' in client.post(path,data=payload,follow_redirects=True).text
    with app.app_context():
        assert ProductionBatch.query.one().planned_good==5 and not stock.balance(part)
        assert adaptive.report()['rows'][0]['plan'] is None


def test_pause_and_cap(fulfilment):
    app,client,part=seed(fulfilment)
    with app.app_context():
        item=db.session.get(Item,part)
        item.manufacturing=dict(item.manufacturing,seasonal=True)
        db.session.commit()
        assert adaptive.report()['rows'][0]['plan'] is None
    form=dict(action='planning',version=1,windows_root='Z:/Production',days=14,minimum_orders=3,cap=2,start='2020-01-01',end='2099-12-31')
    assert client.post('/production/costing/settings',data=form).status_code==303
    page = client.get('/production/costing/settings').text
    assert 'name="windows_root"' in page and r'value="Z:\Production"' in page
    with app.app_context():
        assert adaptive.report()['rows'][0]['plan']['output']==2
        assert json.loads(db.session.get(CostingSettings,1).document)['tariff']=='0.25'


def test_folder_metadata_and_mapping(workshop,tmp_path):
    client=client_for(workshop)
    root=tmp_path/'designs'
    workshop.config['PRODUCTION_FILES_ROOT']=root
    path='/production/files'
    assert client.get(path).status_code==400
    folder=root/'Santa & Co'
    folder.mkdir(parents=True)
    (root/'escape').symlink_to(tmp_path)
    (folder/'skip.txt').write_text('test')
    for name in ('A.psd','B.ai','C.lbrn2'):
        (folder/name).touch()
    file=folder/'x1.gcode.3mf'
    with ZipFile(file,'w') as z:
        z.writestr('Metadata/plate_2.gcode','ignored')
        z.writestr('Metadata/slice_info.config','<config><plate><metadata key="index" value="2"/><metadata key="prediction" value="9228"/><filament id="5" type="PLA" color="#A85722" used_g="8.54"/></plate></config>')
    assert len(client.get(path).json['entries'])==1
    assert len(client.get(path,query_string={'folder':folder.name}).json['entries'])==4
    for invalid in ['..','/etc','escape','Santa & Co/../escape']:
        assert client.get(path,query_string=dict(folder=invalid)).status_code==400
    relative=file.relative_to(root).as_posix()
    data=client.get(path,query_string=dict(file=relative)).json['plates'][0]
    assert data['minutes']=='153.800000' and data['materials'][0]['slot']==5
    assert data['materials'][0]['grams']=='8.54'
    with workshop.test_request_context():
        db.session.add(CostingSettings(id=1,document=json.dumps(dict(planning=dict(mac_root='/Volumes/TLC', windows_root=r'Z:\TLC')))))
        db.session.commit()
        assert production_files.windows_path(relative) == r'Z:\TLC\Santa & Co\x1.gcode.3mf'
        assert not production_files.windows_path('escape/A.ai')
        link=production_files.mac_link(relative)
        assert parse_qs(urlsplit(link['url']).query)['text']==['/Volumes/TLC/'+relative]
        assert not production_files.mac_link('/production-files/escape/A.ai')
    with ZipFile(file,'w') as z:
        z.writestr('Metadata/slice_info.config','<config/>')
    assert client.get(path,query_string=dict(file=relative)).status_code==400


def test_product_files_without_components(fulfilment,tmp_path):
    core=fulfilment[0]
    app,client=core[:2]
    app.config['PRODUCTION_FILES_ROOT']=tmp_path
    assert save(core,kind='shared',removals=[['production']]).status_code==200
    for kind,paths in [('shared',['Santa.psd','Cut.lbrn']),('override',['Name.ai','Layer.lbrn2','Large.psb'])]:
        for path in paths:
            (tmp_path/path).touch()
        response=save(core,kind=kind,data={'production':dict(workflow=dict(files=paths,personalised=True))})
        assert response.status_code==200,response.json
    with app.app_context():
        db.session.add(CostingSettings(id=1,document=json.dumps(dict(planning=dict(mac_root='/Volumes/TLC')))))
        db.session.commit()
        sold(core,7000)
        o=ShopifyOrder.query.filter_by(name='#TEST-7000').one()
        assert not work.requirements(o.lines[0].id)
        oid=o.id
    page=client.get(f'/production/orders/{oid}').text
    assert all(name in page for name in ['Cut.lbrn','Layer.lbrn2','Large.psb'])
    assert 'Santa.psd' in page and 'Name.ai' in page and 'shortcuts://run-shortcut?' in page
    with pytest.raises(ValueError):
        work.validate_policy({'files':['../invalid.ai']})


def test_lightburn_notes_and_psd_header(workshop,tmp_path):
    import struct
    workshop.config['PRODUCTION_FILES_ROOT']=tmp_path
    client=client_for(workshop)
    path=tmp_path/'Wood.lbrn2'
    path.write_text('<LightBurnProject><CutSetting type="Scan"><index Value="1"/><SubLayer type="Cut"/></CutSetting>'
                    '<Shape Type="Text" Str="private"/><Notes Notes="TLC Minutes=12.5&#10;TLC Pieces=2&#10;TLC Thickness=3 mm"/></LightBurnProject>')
    result=client.get('/production/files',query_string=dict(project=path.name)).json
    assert result['minutes']=='12.5' and result['pieces']=='2'
    assert '3 mm' in str(result) and 'Scan + Cut' in str(result) and 'private' not in str(result)
    path.write_text('<LightBurnProject><Notes Notes="TLC Minutes=-1"/></LightBurnProject>')
    assert client.get('/production/files',query_string=dict(project=path.name)).status_code==400
    psd=tmp_path/'Test.psd'
    psd.write_bytes(b'8BPS'+struct.pack('>H6xHIIHH',1,3,900,1200,8,3))
    assert '1200 × 900 px' in client.get('/production/files',query_string=dict(project=psd.name)).json['lines'][0]


def test_product_override_and_reusable_parts(fulfilment):
    app, client, part = seed(fulfilment)
    core = fulfilment[0]
    assert save(core,data={'production':{'workflow':dict(adaptive=False)}}).status_code==200
    with app.app_context():
        assert adaptive.report()['rows']==[]
        row=db.session.get(Item,part)
        row.manufacturing=dict(row.manufacturing,adaptive=True)
        db.session.commit()
        assert adaptive.report()['rows'][0]['totals'][30]==9
    assert save(core,data={'production':{'workflow':dict(adaptive=True,personalised=True)}}).status_code==200
    with app.app_context():
        assert adaptive.report()['rows'][0]['totals'][30]==9
    assert save(core,data={'production':{'workflow':dict(stock_item_id=part,personalised=True)}}).status_code==200
    with app.app_context():
        assert adaptive.report()['rows'][0]['plan'] is None


def test_approval_stale_after_machine_edit(fulfilment):
    app,client,part=seed(fulfilment)
    with app.app_context():
        before=adaptive.report()['rows'][0]
        row=db.session.get(Item,part)
        row.version+=1
        db.session.commit()
    page=client.post('/production/adaptive',data=dict(confirmed='yes',request_id=uuid4().hex,
                     signature=before['signature']),follow_redirects=True)
    assert 'production details changed' in page.text
    with app.app_context():
        assert ProductionBatch.query.count()==0


def test_dashboard_upgrade_respects_repeat_demand_and_dismissal(fulfilment):
    app, client, part = seed(fulfilment)
    page = client.get('/')
    assert 'Batch savings from recent sales' in page.text
    assert '5 × 1 · £1.25' in page.text and '1 × 5 · £0.90' in page.text
    assert '£0.35' in page.text and f'#component-{part}' in page.text
    with app.app_context():
        signature = adaptive.report()['rows'][0]['signature']
        assert ProductionBatch.query.count() == 0
    client.post('/production/adaptive', data=dict(signature=signature, action='dismiss'))
    assert 'Batch savings from recent sales' not in client.get('/').text
    client.post('/production/adaptive', data=dict(action='restore'))
    with app.app_context():
        ShopifyOrder.query.update({'test': True})
        db.session.commit()
    assert 'Batch savings from recent sales' not in client.get('/').text


def test_windows_mapping_is_display_only():
    unc = r'\\Workshop\Production Files\Print'
    assert production_files.windows_root(unc) == unc
    assert production_files.windows_root('Z:/Print') == r'Z:\Print'
    for invalid in ['../file', r'Z:relative', r'\\?\C:\escape', r'\\user@host\secret',
                    r'Z:\..\escape', r'Z:\CON', r'Z:\file:stream', 'https://example.invalid']:
        with pytest.raises(ValueError):
            production_files.windows_root(invalid)
