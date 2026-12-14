import json
from zipfile import ZipFile

from app import db
from app.inventory.models import Item
from app.inventory.filament_matching import suggestions
from test_inventory import workshop, client_for, item
from test_setup_flow import setup_app


def filament(client,code,note,unit='g'):
    return str(item(client,'material',code,code,description=note,unit=unit))


def plate(colour, polymer='PLA', series='Basic'):
    return dict(materials=[dict(type=polymer,profile=f'Bambu {polymer} {series} @BBL X2D 0.4 nozzle - copy',
                                color=colour)])


def test_notes_and_alternative_colours(workshop):
    c=client_for(workshop)
    petg=filament(c,'PETGBLACK','Bambu Lab PETG Basic - Black - 1kg Refill - 30105 (Hex: #000000)')
    ivory=filament(c,'IVORY','Bambu Lab PLA Matte - Ivory White - 1kg (Hex: #FFFFF0) (Match Hex: #ffffff)','kg')
    filament(c,'PAPER','White paper (Hex: #FFFFFF)')
    filament(c,'SHEET','PLA Basic (Hex: #FFFFFF)','sheet')
    archived=filament(c,'OLD','Bambu Lab PLA Basic - White (Hex: #FFFFFF)')
    with workshop.app_context():
        db.session.get(Item,int(archived)).active=False
        db.session.commit()
        plates=[plate('#000000'),plate('#000000','PETG'),plate('#FFFFFF'),plate('#FFFFF0'),plate('#FFFFF0',series='Matte')]
        inventory=suggestions(plates)
        assert archived not in inventory
        matches=[p['materials'][0]['match'] for p in plates]
        assert [m['status'] for m in matches]==['missing','exact','alternative','suggested','exact']
        assert [m['id'] for m in matches]==['',petg,ivory,ivory,ivory]
        assert inventory[ivory]['hex']=='FFFFF0'


def test_ambiguous_and_conflicting_notes(workshop):
    c=client_for(workshop)
    for code in ['A1','A2']:
        filament(c,code,'Bambu Lab PLA Basic - Red - 1kg (HEX: #c12e1f)')
    filament(c,'BAD','PLA Basic (Hex: #C12E1F) PETG Basic')
    filament(c,'MULTI','PLA Basic (Hex: #C12E1F) #123456')
    filament(c,'SHORT','PLA Basic (Hex: #C12E1FF)')
    with workshop.app_context():
        p=plate('#C12E1F')
        suggestions([p])
        match=p['materials'][0]['match']
        assert match['status']=='ambiguous' and not match['id'] and len(match['candidates'])==2


def test_slicer_profile_preserves_slot_and_notes_stay_private(workshop,tmp_path):
    c=client_for(workshop)
    workshop.config['PRODUCTION_FILES_ROOT']=tmp_path
    note='Bambu Lab PLA Matte - Ivory White (Hex: #FFFFFF) Private purchase notes'
    matte=filament(c,'MATTE',note)
    basic=filament(c,'BASIC','Bambu Lab PLA Basic - White (Hex: #FFFFFF)')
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
