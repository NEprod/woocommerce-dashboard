"""Fictional slicer files and isolated workshop. No real printer or mounted files."""
import json
from zipfile import ZipFile
from production_bom_fixture import app, directory, client, item

root = directory / 'slices'
root.mkdir()
app.config['PRODUCTION_FILES_ROOT'] = root
for width in [1440,390]:
    brand = f'Example {width}'
    item(client, 'material', f'OTHER-{width}', 'Similar colour', unit='g',
         filament_type='PETG', profile_type='filament', profile_range='PETG Basic',
         profile_brand='Other', profile_hex='000001')
    with ZipFile(root/f'{width}.gcode.3mf','w') as z:
        z.writestr('Metadata/plate_1.gcode', 'unused')
        z.writestr('Metadata/project_settings.config', json.dumps({
            'filament_settings_id': [brand+' PETG Basic'], 'filament_vendor': [brand]}))
        z.writestr('Metadata/slice_info.config','<config><plate><metadata key="index" value="1"/>'
            '<metadata key="prediction" value="120"/><filament id="1" type="PETG" color="#000001" used_g="20"/></plate></config>')

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=7513, use_reloader=False)
