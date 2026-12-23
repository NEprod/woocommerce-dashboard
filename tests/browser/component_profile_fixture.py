"""Only local fictional stock, equipment and sliced files."""
from zipfile import ZipFile
from material_presets_fixture import app, db, root, item, client
from app.inventory.models import Equipment

with app.app_context():
    for name, method in [('Fixture printer', '3D Printing'), ('Fixture laser', 'Laser Cutting, Laser Engraving')]:
        db.session.add(Equipment(name=name, category=method, active=True))
    db.session.commit()

item(client, 'material', 'BOARD', 'Laser panel', unit='sheet', profile_type='wood',
     profile_species='Birch', profile_board='Plywood', sheet_length='600', sheet_width='400', sheet_thickness='3')
item(client, 'material', 'PLAIN', 'Uncoloured', unit='g', profile_type='filament', filament_type='PLA')
for num, colour in enumerate(['112233','445566'],1):
    item(client, 'material', f'COLOUR-{num}', f'Shade {num}', unit='g', profile_type='filament',
         filament_type='PLA', profile_hex=colour, profile_brand='Fictional')
with ZipFile(root/'pair.3mf','w') as z:
    z.writestr('Metadata/plate_1.gcode','unused')
    z.writestr('Metadata/project_settings.config','{"filament_settings_id":["PLA","PLA"]}')
    z.writestr('Metadata/slice_info.config','<config><plate><metadata key="index" value="1"/>'
               '<metadata key="prediction" value="120"/>'
               '<filament id="1" type="PLA" color="#112233" used_g="20"/>'
               '<filament id="2" type="PLA" color="#445566" used_g="5"/></plate></config>')

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=7513, use_reloader=False)
