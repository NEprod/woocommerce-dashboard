import json
from uuid import uuid4

import pytest

from app import db
from app.inventory import service as stock
from app.inventory.models import Equipment, Item
from app.inventory.profitability import estimate
from app.inventory.product_bom import validate
from test_inventory import workshop, client_for, item, row_id
from test_setup_flow import setup_app
from test_metadata_editor_core import core


def create_run(client, reference=''):
    pla = item(client, 'material', 'PLA', 'Black', unit='g', pack_qty='1000', pack_price='20')
    with client.application.app_context():
        machine = Equipment(name='Printer', category='3D Printing, Other', make_model='P1S',
                            watts='200', source='measured', active=True)
        db.session.add(machine)
        db.session.commit()
        mid = machine.id
    alternate = dict(machine=mid, duration='120', pieces=5, amounts={str(pla):'40'}, units={str(pla):'g'})
    response = client.post('/production/item/new/manufactured',data=dict(name='Angel set',code='SET',
        yield_qty='1',active='yes',material_id=pla,material_qty='10',material_unit='g',
        manufacturing_form='1',reference=reference,machine=mid,method='3D Printing',allowance='0',duration='60',
        alternatives=json.dumps([alternate])))
    return row_id(response), mid


def test_configuration_and_costing(workshop):
    client = client_for(workshop)
    part, mid = create_run(client)
    assert b'P1S' in client.get(f'/production/item/{part}').data
    with workshop.app_context():
        row = db.session.get(Item,part)
        config = dict(tariff='0.25',buffer='10',fee_percent='0',fee_fixed='0')
        doc = dict(lines=[dict(item_id=part,quantity='1',unit='piece')], selling_price='2')
        assert estimate(doc,config)['cost']=='0.22'
        doc['component_timing']='inherit'
        result = estimate(doc,config)
        assert result['cost']=='0.25'
        assert result['batches'][1]['cost']=='0.18'
        doc['equipment']=[dict(equipment_id=mid,minutes='10',ink_rate='0.01')]
        assert not estimate(doc,config)['complete']
        doc['component_timing']='both'
        assert estimate(doc,config)['cost']=='0.36'
        token=uuid4().hex
        key=f'{part}-{row.version}-1'
        plan=stock.reserve_batches(part,1,token,configuration=key)[0]
        assert plan.planned_good==5 and json.loads(plan.planned_recipe)[0]['quantity']=='40'
        assert plan.run_snapshot['duration']=='120'
        assert stock.reserve_batches(part,1,token,configuration=key)[0].id==plan.id
        assert not stock.balance(part)
        with pytest.raises(ValueError):
            stock.reserve_batches(part,1,uuid4().hex,configuration='bad')


def test_stock_settings():
    validate(dict(workflow=dict(adaptive=True,maintain=False,seasonal=True)))
    with pytest.raises(ValueError):
        validate(dict(workflow=dict(adaptive='yes')))


def test_product_cost_authority_and_alternative_isolation(core):
    from copy import deepcopy
    from app.inventory.models import CostingSettings
    from app.inventory.costing import variant_costs
    from app.inventory.product_bom import contract
    from app.models import Product
    from test_metadata_editor_core import save
    app, client, root, _, ids, *_ = core
    part, _ = create_run(client)
    path = 'Simple Collection/Blue Token'
    pid = ids[path]
    production = dict(workflow=dict(adaptive=True),costing=dict(component_timing='inherit'),
                      lines=dict(angel=dict(op='add',item_id=part,quantity='1',unit='piece')))
    assert save(core,path,kind='shared',data={'production':production}).status_code==200
    assert save(core,path,data={'production':dict(workflow=dict(adaptive=False))}).status_code==200
    with app.app_context():
        db.session.add(CostingSettings(id=1,version=1,document=json.dumps(dict(tariff='0.25',fee_percent='0',fee_fixed='0'))))
        db.session.commit()
        product = db.session.get(Product,pid)
        row = db.session.get(Item,part)
        assert contract(product)[product.sku]['value']=='0.25'
        assert variant_costs([dict(local_id=pid,sku=product.sku)])[product.sku]['cost']==25
        for index,expected in [(1,'0.25'),(0,'0.30')]:
            runs = deepcopy(row.manufacturing)
            runs['runs'][index]['duration']='120' if not index else '180'
            row.manufacturing = runs
            db.session.commit()
            assert contract(product)[product.sku]['value']==expected


def test_batch_completion_retains_runtime_and_stock(workshop):
    from test_inventory import location, transact
    c=client_for(workshop)
    part,_=create_run(c)
    tub=location(c,'TUB','Storage')
    with workshop.app_context():
        row=db.session.get(Item,part)
        pla=row.materials[0].material_id
        key=f'{part}-{row.version}-1'
    transact(c,'opening',pla,qty='100',cost='2',destination=tub,reason='Initial stock')
    with workshop.app_context():
        batch=stock.reserve_batches(part,1,uuid4().hex,configuration=key)[0]
        db.session.commit()
        token=uuid4().hex
        for _ in range(2):
            tx=stock.complete_batch(batch.id,4,1,{pla:('40',tub)},tub,token,actor='1',runtime='123')
            db.session.commit()
            assert json.loads(tx.details)['runtime']=='123'
            assert stock.balance(part)==4*stock.SCALE
            assert stock.balance(pla)==60*stock.SCALE
        with pytest.raises(ValueError):
            stock.complete_batch(batch.id,4,1,{pla:('40',tub)},tub,token,actor='1',runtime='124')


def test_factory_equipment_methods_and_saved_other(workshop):
    from app.inventory.manufacturing import equipment_choices, validate_machine
    from types import SimpleNamespace
    with workshop.app_context():
        devices = equipment_choices()
        bambu = [d for d in devices if 'Bambu Lab X2D' in d['label']]
        assert len(bambu) == 2
        assert all(d['methods'] == ['3D Printing'] for d in bambu)
        assert any('Epson' in d['label'] and 'Paper Printing' in d['methods'] for d in devices)
        assert any('CO2 laser' in d['label'] and 'Laser Cutting' in d['methods'] for d in devices)
        saved = SimpleNamespace(manufacturing={'method':'Other'})
        assert validate_machine(saved, {'machine':bambu[0]['id']}).id == bambu[0]['id']
        assert Equipment(make_model='Bambu Lab X2D',category='Custom').methods == ['Custom']


def test_run_preview_and_frozen_files(workshop):
    from app.inventory.models import CostingSettings, ProductionBatch
    client = client_for(workshop)
    part, machine = create_run(client)
    with workshop.app_context():
        row = db.session.get(Item, part)
        pla = row.materials[0].material_id
        version = row.version
        alt = dict(row.manufacturing['runs'][1], plate='3', reference='angel.3mf', sliced='black.gcode.3mf')
        db.session.add(CostingSettings(id=1, document=json.dumps(dict(tariff='0.25')), version=1))
        db.session.commit()
    data = dict(name='Angel set', code='SET', active='yes', yield_qty='1', version=version,
                material_id=pla, material_qty='10', material_unit='g', manufacturing_form='1',
                method='3D Printing', machine=machine, duration='60', allowance='0',
                alternatives=json.dumps([alt]))
    assert client.post(f'/production/item/{part}/edit', data=data).status_code == 303
    params = dict(item_id=part, configuration=f'{part}-{version+1}-1', count=2)
    page = client.get('/production/batches/preview', query_string=params)
    assert page.status_code == 200
    for value in ['10 pieces', '240 machine minutes', '80 g required', 'Short by 80 g', '£1.80','angel.3mf','black.gcode.3mf']:
        assert value in page.text
    params['request_id'] = uuid4().hex
    for override in [dict(configuration=''), dict(planned_good=7), dict(configuration='stale')]:
        assert client.post('/production/batches/create', data=params | override).status_code == 400
    saved = client.post('/production/batches/create', data=params)
    assert saved.status_code == 303
    with workshop.app_context():
        assert ProductionBatch.query.count() == 2
        assert stock.balance(part) == stock.balance(pla) == 0
    alt.update(plate='4',reference='new.3mf')
    data.update(version=version+1,alternatives=json.dumps([alt]))
    assert client.post(f'/production/item/{part}/edit', data=data).status_code == 303
    for url in [saved.location, saved.location+'/complete']:
        page=client.get(url)
        assert 'angel.3mf' in page.text and 'new.3mf' not in page.text and '<dd>3</dd>' in page.text
    assert 'name="runtime" value="120"' in page.text
    assert 'name="good" value="5"' in page.text


def test_recommendation_respects_stock_and_runs(workshop):
    from app.inventory.manufacturing import recommend
    client = client_for(workshop)
    part, machine = create_run(client)
    with workshop.app_context():
        row = db.session.get(Item, part)
        row.minimum = row.reorder = 10 * stock.SCALE
        assert stock.production_recommendation(row)['suggestion'] is None
        row.manufacturing = dict(row.manufacturing, maintain=True)
        plan = stock.production_recommendation(row)['suggestion']
        assert plan['count']==2 and plan['pieces']==5
        assert recommend(row, 2 * stock.SCALE)['pieces']==1
        stock.reserve_batches(part, 1, uuid4().hex, configuration=plan['key'])
        assert stock.production_recommendation(row)['recommended']==1
        db.session.get(Equipment,machine).active=False
        assert recommend(row, 10 * stock.SCALE) is None


def test_replenishment_uses_selected_configuration(workshop):
    from app.order_work import plan_replenishment
    from app.inventory.models import ProductionBatch
    client = client_for(workshop)
    part, _ = create_run(client)
    with workshop.app_context():
        row = db.session.get(Item, part)
        row.minimum = row.reorder = 10 * stock.SCALE
        row.manufacturing = dict(row.manufacturing, maintain=True)
        db.session.commit()
        plan = plan_replenishment(part, uuid4().hex, actor='fixture')
        db.session.commit()
        assert plan.quantity == 10 * stock.SCALE
        batches = ProductionBatch.query.filter_by(component_id=part).all()
        assert len(batches) == 2
        assert all(b.planned_good == 5 and b.run_snapshot['duration']=='120' for b in batches)
        assert stock.balance(part)==0
        with pytest.raises(ValueError,match='No uncovered'):
            plan_replenishment(part,uuid4().hex,actor='fixture')


def test_recreate_is_separate_and_stock_neutral(workshop):
    from test_inventory import manufactured
    client = client_for(workshop)
    part, machine = create_run(client)
    with workshop.app_context():
        pla = db.session.get(Item, part).materials[0].material_id
    old = manufactured(client, [(pla, '60', 'g')], category='Parts', description='Original notes')
    url = f'/production/item/new/manufactured?replace={old}'
    cards = client.get('/production/items/components?runs=no').text
    assert 'Needs recreating' in cards and url in cards
    assert f'/production/item/{old}/edit' not in cards and 'Angel set' not in cards
    assert client.get(f'/production/item/new/manufactured?replace={part}').status_code == 400
    page = client.get(url).text
    for term in ['Printed body', 'Original notes', 'Parts', 'name="yield_qty" value="1"',
                 'name="material_qty" value=""', 'name="recipe_quantity_basis" value="batch"']:
        assert term in page
    data = dict(name='Printed body', code='', active='yes', source_version='1',
                recipe_quantity_basis='batch', yield_qty='2', material_id=pla, material_qty='22',
                material_unit='g', manufacturing_form='1', method='3D Printing',
                machine=machine, duration='30', alternatives='[]')
    for change in [dict(method=''), dict(source_version='0'), dict(code='BODY')]:
        assert client.post(url, data=data | change).status_code == 400
    new = row_id(client.post(url, data=data))
    assert new != old
    assert 'name="material_qty" value="22"' in client.get(f'/production/item/{new}/edit').text
    with workshop.app_context():
        original = db.session.get(Item, old)
        replacement = db.session.get(Item, new)
        assert original.materials[0].qty == 60 * stock.SCALE and original.yield_qty == 4
        assert original.identity.code == 'BODY' and original.version == 1
        assert replacement.identity.code != 'BODY' and not replacement.needs_recreating
        assert replacement.manufacturing['runs'][0]['amounts'] == {str(pla): '22'}
        assert stock.balance(old) == stock.balance(new) == 0
    status = f'/production/item/{old}/legacy-status'
    for version, active in [(1, False), (2, True)]:
        assert client.post(status, data=dict(version=version, confirmed='yes')).status_code == 303
        with workshop.app_context():
            assert db.session.get(Item, old).active is active
    with workshop.app_context():
        stock.reserve_batches(old, 1, uuid4().hex)
        db.session.commit()
    assert 'Clear stock and planned batches' in client.post(
        status, data=dict(version=3, confirmed='yes'), follow_redirects=True).text


def test_component_batch_comparison(workshop, tmp_path):
    from app.inventory.models import CostingSettings
    client = client_for(workshop)
    part, _ = create_run(client)
    url = f'/production/item/{part}'
    page = client.get(url).text
    assert page.count('Electricity tariff is not configured') == 1
    assert page.count('Review required') >= 2
    workshop.config['PRODUCTION_FILES_ROOT'] = tmp_path
    (tmp_path / 'test file.3mf').touch()
    with workshop.app_context():
        row = db.session.get(Item, part)
        first, other = row.manufacturing['runs']
        row.manufacturing = dict(row.manufacturing, runs=[
            first, dict(other, plate='2', sliced='test file.3mf'),
            dict(other, pieces=10, draft=True),
        ])
        config = dict(tariff='0.25', planning=dict(mac_root='/Volumes/TLC'))
        db.session.add(CostingSettings(id=1, document=json.dumps(config)))
        db.session.commit()
    page = client.get(url).text
    table = page.split('class="table run-comparison"')[1].split('</table>')[0]
    assert '<details' not in table
    for value in ['1 piece', 'Pricing', '5 pieces', '10 pieces', 'Draft', '£0.18',
                  '£0.90', '40 g', 'Plate', '120']:
        assert value in table
    assert 'shortcuts://run-shortcut?' in page
    assert '/Volumes/TLC/test file.3mf' in page
    assert '/production/costing/settings#production-files' in page


def test_folder_setup_navigation(workshop):
    client = client_for(workshop)
    page = client.get('/settings').text
    assert '/production/costing/settings#production-files' in page
    assert 'WooCommerce connection' not in page.split('aria-label="Application settings"')[1].split('</nav>')[0]
    page = client.get('/production/costing/settings').text
    assert 'id="production-files"' in page and 'name="mac_root"' in page
    assert 'shortcuts://run-shortcut?' in page and 'text=choose-folder' in page
    assert 'Download Mac Shortcut' in page


def test_starter_compares_all_materials_and_power_without_a_size_cap(workshop):
    from app.inventory.manufacturing import comparisons
    from app.inventory.models import CostingSettings
    from test_inventory import printer_settings
    client = client_for(workshop)
    ids = [str(item(client, 'material', code, code, unit='g', pack_qty='1000', pack_price='20'))
           for code in ('First', 'Second')]
    machine = printer_settings(client)['machine']

    def option(pieces, second):
        return dict(machine=machine, duration='60', pieces=pieces,
                    amounts=dict(zip(ids, ['50', second])), units=dict.fromkeys(ids, 'g'))

    part = row_id(client.post('/production/item/new/manufactured', data=dict(
        name='Starter', code='START', yield_qty='1', active='yes', material_id=ids,
        material_qty=['40', '82.5'], material_unit=['g', 'g'], recipe_quantity_basis='batch',
        manufacturing_form='1', machine=machine, method='3D Printing', allowance='0', duration='60',
        alternatives=json.dumps([option(5, '47.5'), option(20, '1')]))))
    with workshop.app_context():
        db.session.add(CostingSettings(id=1, document=json.dumps(dict(tariff='0.25'))))
        db.session.commit()
        component = db.session.get(Item, part)
        single, five, twenty = comparisons(component)
        assert single['total'] == '2.50' and five['total'] == '2.00'
        assert (five['materials_each'], five['electricity_each'], five['total_each']) == ('£0.39', '£0.01', '£0.40')
        assert twenty['total'] == '1.07' and twenty['recommended']
        component.manufacturing['runs'][2]['amounts'][ids[1]] = '100'
        _, five, twenty = comparisons(component)
        assert twenty['total_each'] == '£0.1525' and twenty['total'] == '3.05'
        assert five['recommended'] and not twenty.get('recommended')
        five_run = component.manufacturing['runs'][1]
        five_run['amounts'][ids[1]] = '72.5'
        assert list(comparisons(component))[1]['recommended']  # Same outlay, more pieces.
        five_run['duration'] = '61'
        assert list(comparisons(component))[1]['recommended']  # Small extra spend.
        single_run, five_run, large_run = component.manufacturing['runs']
        single_run['amounts'][ids[1]] = '57.5'
        five_run.update(duration='60')
        five_run['amounts'][ids[1]] = '92.5'
        large_run['amounts'][ids[1]] = '97.5'
        one, five, twenty = comparisons(component)
        assert one['total'] == '2.00' and five['total'] == '2.90'
        assert five['recommended'] and not twenty.get('recommended')
        assert (five['extra_pieces'], five['extra_cost'], five['total_each']) == (4, '£0.90', '£0.58')
        large_run['amounts'][ids[1]] = '100'
        five_run['amounts'][ids[1]] = '97.5'
        assert list(comparisons(component))[1]['recommended']  # Exactly 50% extra.
        five_run['duration'] = '61'
        assert list(comparisons(component))[0]['recommended']  # Over budget before rounding.
        five_run.update(duration='60', pieces=2)
        assert list(comparisons(component))[0]['recommended']  # Too little unit saving.


def test_batch_selection_saved_reordered_and_unavailable(core):
    from app.inventory.models import CostingSettings
    from app.inventory.product_bom import contract
    from app.inventory.profitability import finished_product_estimate
    from app.models import Product
    from test_metadata_editor_core import save
    app, client, _, _, ids, *_ = core
    part, machine = create_run(client)
    path = 'Simple Collection/Blue Token'
    shared = dict(lines=dict(body=dict(op='add', item_id=part, quantity='2', unit='piece')))
    assert save(core, path, kind='shared', data={'production':shared}).status_code == 200
    local = dict(mode='add', lines=dict(body=dict(op='modify', run_key=f'{part}:{machine}:5')))
    assert save(core, path, data={'production':local}).status_code == 200
    with app.app_context():
        db.session.add(CostingSettings(id=1, document=json.dumps(dict(tariff='0.25'))))
        db.session.commit()
        product = db.session.get(Product, ids[path])
        row = db.session.get(Item, part)
        result = finished_product_estimate(product, product.sku)
        assert result['material_component'] == '0.32' and result['electricity'] == '0.04'
        assert result['lines'][0]['run_each'] == '£0.18'
        assert contract(product)[product.sku]['value'] == '0.36'
        first, other = row.manufacturing['runs']
        row.manufacturing = dict(row.manufacturing, runs=[other, first])
        db.session.commit()
        assert contract(product)[product.sku]['value'] == '0.36'
        row.manufacturing = dict(row.manufacturing, runs=[first, dict(other, draft=True)])
        db.session.commit()
        blocked = contract(product)[product.sku]
        assert blocked['value'] is None and 'unavailable' in blocked['problem']


def test_selected_run_allowance_and_alternative_baseline(workshop):
    client = client_for(workshop)
    part, machine = create_run(client)
    with workshop.app_context():
        row = db.session.get(Item, part)
        row.manufacturing = dict(row.manufacturing, allowance='10')
        config = dict(tariff='0.25', fee_percent='0', fee_fixed='0')
        line = dict(item_id=part, quantity='1', unit='piece', run_key=f'{part}:{machine}:5')
        result = estimate(dict(lines=[line], other='1'), config)
        assert result['lines'][0]['run_each'] == '£0.196'
        assert result['cost'] == '1.20' and result['batches'][0]['spend'] == '1.27'
        assert result['batches'][1]['spend'] == '5.98'
        preview = estimate(dict(lines=[line], other='1', selling_price=''), config, preview_recommended=True)
        assert preview['selling_price'] is None
        assert preview['batches'][1]['profit'] == preview['suggested_profit']
        assert preview['batches'][1]['margin'] == preview['suggested_margin']
        assert not estimate(dict(lines=[line], equipment=[dict(equipment_id=machine, minutes='60')]), config)['complete']
