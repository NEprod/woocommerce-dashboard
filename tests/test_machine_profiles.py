import json
from zipfile import ZipFile

import pytest
from alembic import command

from app import db
from app.database import _alembic_config
from app.inventory.models import Equipment, MachineLog, CostingSettings, Item, WorkshopHistory
from test_inventory import workshop, client_for, item
from test_setup_flow import setup_app

SETTINGS = '/production/costing/settings'
PREVIEW = '/production/files/run-preview'
PROFILE = dict(action='equipment', asset_code='p-1', name='Bench printer', category='3D Printing',
               make_model='Example', profile='Normal', watts='200', nozzle_mm='0.40', hourly_rate='1.20')


def test_physical_profiles_service_and_migration(workshop):
    client = client_for(workshop)
    with workshop.app_context():
        config = _alembic_config(str(db.engine.url))
        ids = [e.id for e in Equipment.query.order_by(Equipment.id)]
        db.session.remove()
        db.engine.dispose()
    command.downgrade(config, '0036_material_presets')
    command.upgrade(config, 'head')
    with workshop.app_context():
        assert [e.id for e in Equipment.query.order_by(Equipment.id) if e.asset_code is None] == ids
    assert client.post(SETTINGS, data=PROFILE).status_code == 303
    for invalid in [dict(nozzle_mm='0.4'), dict(nozzle_mm='0'), dict(category='Laser Cutting'),
                    dict(make_model='Different'), dict(asset_code='?'), dict(hourly_rate='-2')]:
        assert client.post(SETTINGS, data=dict(PROFILE, **invalid)).status_code == 400
    assert client.post(SETTINGS, data=dict(PROFILE, nozzle_mm='0.6')).status_code == 303
    with workshop.app_context():
        first, second = Equipment.query.filter_by(asset_code='P-1').order_by(Equipment.id)
        assert first.nozzle_mm == '0.4' and second.nozzle_mm == '0.6'
        edit = dict(PROFILE, equipment_id=first.id, equipment_version=first.version)
    assert client.post(SETTINGS, data=dict(edit, asset_code='P-2')).status_code == 400
    assert client.post(SETTINGS, data=dict(edit, profile='Fine')).status_code == 303
    assert client.post(SETTINGS, data=edit).status_code == 400
    log = dict(action='machine_log', asset_code='P-1')
    for invalid in [dict(hours='-2'), dict(note=''), dict(asset_code='Unknown', hours='1')]:
        assert client.post(SETTINGS, data=dict(log, **invalid)).status_code == 400
    assert client.post(SETTINGS, data=dict(log, note='Cleaned', hours='0')).status_code == 303
    with workshop.app_context():
        assert MachineLog.query.one().hours == '0'
        db.session.remove()
        db.engine.dispose()
    with pytest.raises(RuntimeError, match='preserve machine profiles'):
        command.downgrade(config, '0036_material_presets')


def test_run_estimate_units_trials_and_missing_costs(workshop):
    client = client_for(workshop)
    client.post(SETTINGS, data=PROFILE)
    raw = item(client, 'material', 'RAW', 'Test PLA', unit='kg', pack_qty='1', pack_price='20')
    other = item(client, 'material', 'OTHER', 'Unknown', unit='g')
    with workshop.app_context():
        device = Equipment.query.filter_by(asset_code='P-1').one()
        mid = device.id
        data = dict(machine=mid, minutes='60', pieces=2, amounts={str(raw):'20'}, allowance='10')
    quote = client.post(PREVIEW, json=data).json
    assert quote['material']=='0.40' and 'total' not in quote
    assert any('tariff' in warning for warning in quote['warnings'])
    with workshop.app_context():
        from app.inventory.workshop_history import record
        record(db.session.get(Item,raw), 'trial', dict(machine_id=mid, machine_version=1,
                                                      item_version=1, outcome='passed'))
        record(db.session.get(Item,raw), 'trial', dict(machine_id=mid, machine_version=1,
                                                      item_version=1, outcome='failed'))
        db.session.add(CostingSettings(id=1,document=json.dumps(dict(tariff='0.25'))))
        db.session.commit()
    quote = client.post(PREVIEW, json=data).json
    assert (quote['allowance'],quote['electricity'],quote['total'],quote['piece']) == ('0.04','0.05','0.49','0.25')
    assert quote['extra']=='1.20' and quote['adjusted']=='0.85'
    assert any('failed' in warning for warning in quote['warnings'])
    assert all('passed' not in warning for warning in quote['warnings'])
    assert client.post(PREVIEW, json=dict(data, allowance=0)).json['total']=='0.45'
    unknown = client.post(PREVIEW, json=dict(data, amounts={str(other):'20'})).json
    assert 'total' not in unknown and unknown['electricity']=='0.05'
    for bad in [dict(pieces='1.2'),dict(minutes='0'),dict(machine='999999'),dict(allowance='101'),
                dict(amounts={}),dict(amounts={str(raw):'0.000001'})]:
        assert client.post(PREVIEW, json=dict(data, **bad)).status_code == 400
    with workshop.app_context():
        assert WorkshopHistory.query.filter_by(kind='trial').count()==2
        assert not Item.query.filter_by(kind='manufactured').count()


def test_changed_slice_and_per_plate_object_count(workshop,tmp_path):
    workshop.config['PRODUCTION_FILES_ROOT']=tmp_path
    c=client_for(workshop)
    path=tmp_path/'run.3mf'
    with ZipFile(path,'w') as z:
        z.writestr('Metadata/project_settings.config',json.dumps(dict(printer_model='Example',nozzle_diameter=['0.4'])))
        plates=[]
        for idx in [1,2]:
            z.writestr(f'Metadata/plate_{idx}.gcode','unused')
            plates.append(f'<plate><metadata key="index" value="{idx}"/><metadata key="prediction" value="90"/>'
                          '<filament id="1" type="PLA" color="#010203" used_g="12"/><object skipped="true"/>' +
                          '<object/>'*idx+'</plate>')
        z.writestr('Metadata/slice_info.config','<config>'+''.join(plates)+'</config>')
    data=c.get('/production/files?file=run.3mf').json
    assert [(p['nozzle'],p['object_count']) for p in data['plates']]==[('0.4',1),('0.4',2)]
    verify='/production/files?file=run.3mf&verify='+data['revision']
    assert c.get(verify).json['unchanged']
    path.write_bytes(b'changed')
    assert not c.get(verify).json['unchanged']
