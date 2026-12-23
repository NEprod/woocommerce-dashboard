import json
import re
from zipfile import ZipFile

import pytest
from app import db
from app.inventory import presets, service as stock
from app.inventory.models import Item, MaterialPreset, Movement, WorkshopHistory
from test_inventory import workshop, setup_app, item, client_for, location, transact
from test_filament_matching import plate
from app.inventory.filament_matching import suggestions

URL = '/production/library/presets'
BASE = dict(profile_type='filament', unit='g', profile_brand='Bambu Lab', profile_range='PETG Basic',
            profile_finish='Gloss', filament_type='PETG', profile_nozzle='240', profile_bed='80',
            profile_diameter='1.75', profile_tare='245', spool_grams='1000', pack_qty='1000',
            pack_unit='g', pack_price='20', profile_dry_hours='4', profile_dry_temp='60')


def test_create_edit_archive_and_copy_without_identity(workshop):
    c = client_for(workshop)
    pid = item(c, 'material', 'BLACK', 'PETG Basic - Black', **BASE, profile_hex='#000000',
               profile_aliases='010101, #222222', filament_colour='Black', supplier_sku='SECRET',
               description='private notes')
    assert c.get(URL).status_code == 200
    path = URL + '/new?source=' + str(pid)
    page = c.get(path).text
    for text in ['value="240"', 'value="Bambu Lab PETG Basic"', 'value="20"', 'value="1.75"']:
        assert text in page
    for text in ['private notes','SECRET','010101','name="code"','name="filament_colour"']:
        assert text not in page
    data = dict(BASE, name='PETG Basic', profile_hex='#000000', profile_aliases='FFFFFF', code='BLACK')
    assert c.post(path, data=data).status_code == 303
    assert c.post(path, data=dict(data, name='petg   BASIC')).status_code == 400
    with workshop.app_context():
        preset = MaterialPreset.query.one()
        assert preset.defaults == BASE
        link = URL + '/' + str(preset.id)
        assert db.session.get(Item, pid).version == 1
    assert c.post(link, data=dict(data, version='1', profile_bed='75')).status_code == 303
    assert c.post(link, data=dict(data, version='1')).status_code == 400
    assert c.post(link, data=dict(action='archive', version='2')).status_code == 303
    assert 'data-defaults=' not in c.get('/production/item/new/material').text
    assert c.post(link, data=dict(action='restore', version='3')).status_code == 303
    assert 'data-defaults=' in c.get('/production/item/new/material').text
    assert client_for(workshop, 3).get(link).status_code == 403


def test_unclassified_and_sheet_presets(workshop):
    c = client_for(workshop)
    pid = item(c, 'material', 'WOOD', 'Poplar board', unit='sheet', sheet_length='600',
               sheet_width='400', sheet_thickness='3')
    with workshop.app_context():
        db.session.get(Item, pid).profile = None  # Simulate a pre-profile material.
        db.session.commit()
    path = URL + f'/new?source={pid}'
    assert 'Choose a type' in c.get(path).text
    assert 'value="600"' in c.get(path+'&type=wood').text
    data = dict(name='Poplar', profile_type='wood', unit='sheet', sheet_length='600',
                sheet_width='400', profile_species='Poplar')
    assert c.post(path, data=data).status_code == 400
    assert c.post(path, data=dict(data, sheet_thickness='3')).status_code == 303
    with workshop.app_context():
        assert db.session.get(Item, pid).profile is None
        assert presets.candidates(MaterialPreset.query.one()) == []


def test_review_atomicity_price_opt_in_stale_and_replay(workshop):
    c = client_for(workshop)
    ids = [item(c, 'material', 'PLA'+str(i), 'Colour '+str(i), **BASE, profile_hex=f'11111{i}')
           for i in range(2)]
    tub = location(c, 'STORE', 'Store')
    transact(c, 'receive', ids[0], qty='1000', cost='20', destination=tub)
    assert c.post(URL+'/new', data=dict(BASE, name='Update', profile_nozzle='245', pack_price='21')).status_code == 303
    with workshop.app_context():
        url = URL + f'/{MaterialPreset.query.one().id}/review'
    def preview(**extra):
        data = dict(material=[str(i) for i in ids], **extra)
        page = c.post(url, data=data)
        assert page.status_code == 200
        assert ('Pack price (GBP)' in page.text) == bool(extra)
        return dict(data, action='apply', review=re.search('name="review" value="([^"]+)"',page.text)[1])
    data = preview()
    assert c.post(url, data=dict(data, pricing='yes')).status_code == 400
    assert c.post(url, data=dict(data, material=str(ids[0]))).status_code == 400
    with workshop.app_context():
        db.session.get(Item, ids[1]).version += 1
        db.session.commit()
    assert c.post(url, data=data).status_code == 400
    with workshop.app_context():
        assert db.session.get(Item, ids[0]).profile['nozzle'] == '240'
    data = preview()
    assert c.post(url, data=data).status_code == 303
    assert c.post(url, data=data).status_code == 400
    with workshop.app_context():
        assert db.session.get(Item, ids[0]).pack_price == 20*stock.SCALE
    assert c.post(url, data=preview(pricing='yes')).status_code == 303
    with workshop.app_context():
        for i, pid in enumerate(ids):
            row = db.session.get(Item, pid)
            assert row.profile['nozzle'] == '245' and row.profile['hex'] == f'#11111{i}'
            assert row.identity.code == 'PLA'+str(i) and row.pack_price == 21*stock.SCALE
        assert Movement.query.count() == 1
        assert WorkshopHistory.query.filter_by(kind='purchase').count() == 2
        assert WorkshopHistory.query.filter_by(kind='preset').count() == 4
    assert 'Preset update' in c.get(f'/production/item/{ids[0]}/workshop').text


def test_3mf_slot_vendor_range_alias_and_conflicts(workshop, tmp_path):
    c = client_for(workshop)
    workshop.config['PRODUCTION_FILES_ROOT'] = tmp_path
    def make(code, **kw):
        return str(item(c, 'material', code, code, **dict(BASE, profile_hex='000000',
                        profile_aliases='#010101, 123456', **kw)))
    target = make('BAMBU')
    make('OTHER',profile_brand='Other')
    make('MATTE',profile_range='PETG Matte')
    with ZipFile(tmp_path/'sample.gcode.3mf','w') as archive:
        archive.writestr('Metadata/plate_1.gcode','unused')
        archive.writestr('Metadata/project_settings.config', json.dumps(dict(
            filament_settings_id=['Generic PLA','PETG Basic'], filament_vendor=['Other','Bambu Lab'])))
        archive.writestr('Metadata/slice_info.config','<config><plate><metadata key="index" value="1"/>'
            '<metadata key="prediction" value="120"/><filament id="2" type="PETG" color="#010101" used_g="20"/></plate></config>')
    slot = c.get('/production/files?file=sample.gcode.3mf').json['plates'][0]['materials'][0]
    assert slot['match']['id'] == target and slot['match']['status'] == 'alternative'
    assert slot['match']['brand_match']
    with workshop.app_context():
        plates = [plate('#000000','PETG'), plate('#123456','PLA'), plate('#000000','PETG','HF'),
                  plate('#000000','PETG')]
        plates[-1]['materials'][0]['vendor'] = 'Other'
        suggestions(plates)
        assert [p['materials'][0]['match']['id'] for p in plates] == [target,'','','']
    make('SECOND')
    with workshop.app_context():
        p = plate('#000000','PETG')
        suggestions([p])
        assert p['materials'][0]['match']['status'] == 'ambiguous'
        assert Movement.query.count() == 0


@pytest.mark.parametrize('bad', ['#1234', '#000000', '#1234567', 'not-a-colour'])
def test_invalid_aliases(workshop,bad):
    c = client_for(workshop)
    assert c.post('/production/item/new/material', data=dict(BASE,name='Invalid',code='BAD',
        profile_hex='#000000',profile_aliases=bad)).status_code == 400


def test_custom_range_tiebreak_and_duplicate_review(workshop):
    c = client_for(workshop)
    for code, series in [('SET-A', 'Summer Print'), ('SET-B', 'Winter Print')]:
        item(c, 'material', code, code, **dict(BASE, profile_range=series, profile_hex='#123456'))
    with workshop.app_context():
        plates = [plate('#123456','PETG','Winter Print'), plate('#123456','PETG',''),
                  plate('#123456','PETG','Spring Print')]
        suggestions(plates)
        first, second, third = [p['materials'][0]['match'] for p in plates]
        assert not third['id'] and len(third['blocked']) == 2
        assert db.session.get(Item, int(first['id'])).name == 'SET-B'
        assert second['status'] == 'ambiguous' and not second['id']


def test_preset_upgrade_preserves_profiles_and_refuses_populated_downgrade(workshop):
    import sqlite3
    from alembic import command
    from app.database import _alembic_config
    c = client_for(workshop)
    pid = item(c, 'material', 'F-PRE', 'Prior', **BASE, profile_hex='112233')
    with workshop.app_context():
        url = str(db.engine.url)
        path = db.engine.url.database
        db.session.remove()
        db.engine.dispose()
    config = _alembic_config(url)
    command.downgrade(config, '0035_workshop_history')
    with sqlite3.connect(path) as conn:
        before = conn.execute('SELECT * FROM inventory_item WHERE id=?', (pid,)).fetchone()
    command.upgrade(config, 'head')
    with sqlite3.connect(path) as conn:
        assert conn.execute('SELECT * FROM inventory_item WHERE id=?', (pid,)).fetchone() == before
        assert conn.execute('SELECT * FROM inventory_material_preset').fetchall() == []
        assert conn.execute('PRAGMA integrity_check').fetchone() == ('ok',)
        assert not conn.execute('PRAGMA foreign_key_check').fetchall()
    assert c.post(URL+'/new', data=dict(BASE, name='Keep')).status_code == 303
    with pytest.raises(RuntimeError, match='preserve material presets'):
        command.downgrade(config, '0035_workshop_history')


def test_draft_keeps_unsaved_shared_fields_only(workshop):
    c = client_for(workshop)
    draft = c.post(URL+'/new', data=dict(BASE, action='draft', profile_hex='010203',
                  code='PRIVATE-CODE', name='Unsaved name', supplier_sku='PRIVATE-SKU'))
    assert draft.status_code == 200 and 'value="240"' in draft.text
    assert 'PRIVATE' not in draft.text and '010203' not in draft.text and 'Unsaved name' not in draft.text
    assert c.get(URL+'/options').json == {'presets': []}
    assert client_for(workshop, 3).get(URL+'/options').status_code == 403
    with workshop.app_context():
        assert MaterialPreset.query.count() == Item.query.count() == 0
