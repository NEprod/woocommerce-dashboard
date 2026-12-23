import json
from zipfile import ZipFile

from app import db
from app.inventory.models import Item
from app.inventory.filament_matching import suggestions
from test_inventory import workshop, client_for, item
from test_setup_flow import setup_app


def filament(client, code, colour, polymer='PLA', series='Basic', **extra):
    data = dict(profile_type='filament', unit='g', filament_type=polymer,
                profile_range=series, profile_brand='Bambu Lab', profile_hex=colour)
    return str(item(client, 'material', code, code, **dict(data, **extra)))


def plate(colour, polymer='PLA', series='Basic'):
    return dict(materials=[dict(type=polymer,profile=f'Bambu {polymer} {series} @BBL X2D 0.4 nozzle - copy',
                                color=colour)])


def test_structured_colours_only(workshop):
    c = client_for(workshop)
    petg = filament(c, 'PETGBLACK', '000000', 'PETG', description='PLA #FFFFFF')
    ivory = filament(c, 'IVORY', 'FFFFF0', series='Matte', unit='kg', profile_aliases='#ffffff',
                     description='Match HEX: #999999')
    old = filament(c, 'OLD', '000000', description='PLA Basic #000000')
    archived = filament(c, 'ARCHIVED', '000000')
    paper = item(c,'material','PAPER','Paper',profile_type='paper',unit='g',description='PLA Basic #000000')
    filament(c, 'NOTES', '', description='PLA Basic #000000')
    with workshop.app_context():
        db.session.get(Item, int(old)).profile = None
        db.session.get(Item, int(archived)).active = False
        db.session.commit()
        plates = [plate('#000000'), plate('#000000','PETG'), plate('#FFFFFF',series='Matte'),
                  plate('#FFFFF0'), plate('#FFFFF0',series='Matte'), plate('#999999',series='Matte')]
        inventory = suggestions(plates)
        assert not {old, archived, str(paper)}.intersection(inventory)
        matches = [p['materials'][0]['match'] for p in plates]
        assert [m['status'] for m in matches] == ['missing','exact','alternative','missing','exact','missing']
        assert [m['id'] for m in matches] == ['',petg,ivory,'',ivory,'']
        assert inventory[ivory]['aliases'] == ['FFFFFF']


def test_ambiguous_and_conflicting_profiles(workshop):
    c = client_for(workshop)
    for code in ['A1','A2']:
        filament(c,code,'C12E1F')
    filament(c,'BAD','C12E1F',series='PETG Basic')
    with workshop.app_context():
        p=plate('#C12E1F')
        suggestions([p])
        match=p['materials'][0]['match']
        assert match['status']=='ambiguous' and not match['id'] and len(match['candidates'])==2


def test_slicer_profile_preserves_slot_and_notes_stay_private(workshop,tmp_path):
    c=client_for(workshop)
    workshop.config['PRODUCTION_FILES_ROOT']=tmp_path
    note='Bambu Lab PLA Matte - Ivory White (Hex: #FFFFFF) Private purchase notes'
    matte=filament(c,'MATTE','FFFFFF',series='Matte',description=note)
    basic=filament(c,'BASIC','FFFFFF')
    with ZipFile(tmp_path/'test.gcode.3mf','w') as z:
        z.writestr('Metadata/plate_2.gcode','unused')
        z.writestr('Metadata/project_settings.config',json.dumps(dict(filament_settings_id=[
            'Bambu PLA Matte','Bambu PLA Matte','Bambu PLA Basic @BBL X2D 0.4 nozzle - copy'])))
        z.writestr('Metadata/slice_info.config','<config><plate><metadata key="index" value="2"/>'
                   '<metadata key="prediction" value="9228"/><filament id="3" type="PLA" color="#FFFFFF" used_g="14.35"/></plate></config>')
    response=c.get('/production/files?file=test.gcode.3mf')
    assert response.status_code==200 and 'Private purchase notes' not in response.text
    slot=response.json['plates'][0]['materials'][0]
    assert slot['grams']=='14.35' and slot['match']['status']=='exact'
    assert slot['match']['id']==basic and set(slot['match']['candidates'])=={basic,matte}
    with workshop.app_context():
        assert db.session.get(Item,int(matte)).description==note


def test_material_type_required_and_existing_unclassified_values_survive(workshop):
    c = client_for(workshop)
    url = '/production/item/new/material'
    for missing in ({}, {'profile_type': ''}, {'profile_type': 'printed'}):
        assert c.post(url, data=dict(name='Untyped', unit='g', **missing)).status_code == 400
    mid = int(filament(c, 'PRIOR', 'ABCDEF', filament_colour='Blue', spool_grams='1000'))
    with workshop.app_context():
        row = db.session.get(Item, mid)
        row.profile = None
        db.session.commit()
        version = row.version
    path = f'/production/item/{mid}/edit'
    form = dict(name='Prior', code='PRIOR', active='yes', version=version, profile_type='')
    assert c.post(path, data=form).status_code == 303
    with workshop.app_context():
        row = db.session.get(Item, mid)
        assert row.profile is None and row.filament_colour == 'Blue' and row.spool_grams
        form.update(version=row.version, profile_type='filament', profile_range='Basic', profile_hex='ABCDEF')
    assert c.post(path, data=form).status_code == 303
    with workshop.app_context():
        p = plate('#ABCDEF')
        suggestions([p])
        assert p['materials'][0]['match']['id'] == str(mid)
        assert db.session.get(Item, mid).filament_colour == 'Blue'
