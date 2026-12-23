"""Fictional slicer files and isolated workshop. No real printer or mounted files."""
import json
from zipfile import ZipFile
from production_bom_fixture import app, directory, client, item, db
from app.inventory.models import CostingSettings
with app.app_context():
    db.session.merge(CostingSettings(id=1,document=json.dumps(dict(tariff='0.25'))))
    db.session.commit()

root = directory / 'slices'
root.mkdir()
app.config['PRODUCTION_FILES_ROOT'] = root
for width in [1440,390]:
    brand = f'Example {width}'
    item(client, 'material', f'OTHER-{width}', 'Similar colour', unit='g',
         filament_type='PETG', profile_type='filament', profile_range='PETG Basic',
         profile_brand='Other', profile_hex='000001')
    item(client, 'material', f'RUN-{width}', f'Run filament {width}', unit='g', pack_qty='1000', pack_price='20',
         filament_type='PLA', profile_type='filament', profile_range='Basic', profile_brand=brand, profile_hex='335566')
    with ZipFile(root/f'run-{width}.3mf','w') as z:
        z.writestr('Metadata/plate_1.gcode', 'unused')
        z.writestr('Metadata/project_settings.config', json.dumps({
            'printer_model':f'Example {width}', 'nozzle_diameter':['0.4'],
            'filament_settings_id': [brand+' PLA Basic'], 'filament_vendor': [brand]}))
        z.writestr('Metadata/slice_info.config','<config><plate><metadata key="index" value="1"/>'
            '<metadata key="prediction" value="3600"/><object name="A"/><object name="B"/>'
            '<filament id="1" type="PLA" color="#335566" used_g="20"/></plate></config>')
    with ZipFile(root/f'{width}.gcode.3mf','w') as z:
        z.writestr('Metadata/plate_1.gcode', 'unused')
        z.writestr('Metadata/project_settings.config', json.dumps({
            'filament_settings_id': [brand+' PETG Basic'], 'filament_vendor': [brand]}))
        z.writestr('Metadata/slice_info.config','<config><plate><metadata key="index" value="1"/>'
            '<metadata key="prediction" value="120"/><filament id="1" type="PETG" color="#000001" used_g="20"/></plate></config>')

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=7513, use_reloader=False)
