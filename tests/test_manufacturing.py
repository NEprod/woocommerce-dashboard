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


def create_run(client):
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
        manufacturing_form='1',machine=mid,method='3D Printing',allowance='0',duration='60',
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
