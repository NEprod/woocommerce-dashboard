from sqlalchemy import event
from app import db
from app.inventory import service as stock
from app.inventory.models import Item, Movement, WorkshopChoice
from test_inventory import workshop, setup_app, client_for, item, location, transact


def test_library_choices_and_profile(workshop):
    c = client_for(workshop)
    url = '/production/library/settings'
    assert client_for(workshop, 3).get(url).status_code == 403
    choice = dict(action='add', field='brand', label='Sample Brand')
    assert c.post(url, data=choice).status_code == 303
    assert c.post(url, data=dict(choice, label=' sample  BRAND ')).status_code == 400
    assert 'Sample Brand' in c.get('/production/item/new/material').text
    pid = item(c, 'material', 'MINT', 'Green', unit='g', profile_type='filament',
               filament_type='PLA', filament_colour='Mint', profile_brand='Sample Brand',
               profile_hex='abc123', profile_range='Basic', profile_nozzle='211', profile_bed='60',
               profile_diameter='1.75', spool_grams='1000', pack_qty='1', pack_unit='kg', pack_price='20')
    with workshop.app_context():
        assert db.session.get(Item, pid).profile['hex'] == '#ABC123'
        assert Movement.query.count() == 0
        cid = WorkshopChoice.query.one().id
    for link in ['/production/library?brand=Sample+Brand&hex=abc123&type=filament',
                 '/production/items/materials?q=ABC123', '/production/library?q=PLA']:
        response = c.get(link)
        assert response.status_code == 200 and 'MINT' in response.text
    assert 'MINT' not in c.get('/production/library?type=wood').text
    assert c.post(url, data=dict(action='archive', choice=cid)).status_code == 303
    assert 'Sample Brand' not in c.get('/production/item/new/material').text
    assert 'Sample Brand' in c.get(f'/production/item/{pid}/edit').text
    assert '#ABC123' in c.get(f'/production/item/{pid}').text
    assert c.post(url, data=dict(action='restore', choice=cid)).status_code == 303


def test_no_automatic_classification_and_validation(workshop):
    c = client_for(workshop)
    mid = item(c, 'material', 'WOOD', 'Poplar', unit='sheet', category='Wood',
               sheet_length='600', sheet_width='400', sheet_thickness='3')
    with workshop.app_context():
        db.session.get(Item, mid).profile = None  # Simulate a pre-profile material.
        db.session.commit()
    assert 'WOOD' in c.get('/production/library?type=unclassified').text
    url = f'/production/item/{mid}/edit'
    values = dict(name='Poplar', active='yes', code='WOOD', category='Wood', version=1,
                  sheet_length='600', sheet_width='400', sheet_thickness='3',
                  profile_type='wood', profile_species='Poplar', profile_board='Plywood')
    for bad in [dict(profile_type='magnet'), dict(profile_hex='red;'), dict(profile_hex='FFF')]:
        assert c.post(url, data=dict(values, **bad)).status_code == 400
    assert c.post(url, data=values).status_code == 303
    assert c.post(url, data=dict(values, version=2, profile_type='acrylic')).status_code == 400
    with workshop.app_context():
        saved = db.session.get(Item, mid)
        assert saved.profile == dict(type='wood', species='Poplar', board='Plywood')
        assert saved.sheet_thickness == 3 * stock.SCALE
    assert '600 × 400 × 3 mm' in c.get('/production/library?type=wood').text
    assert c.post('/production/item/new/purchased', data=dict(name='Bolt', unit='piece',
                  active='yes', profile_type='fastener', profile_diameter='-1')).status_code == 400
    bolt = item(c, 'purchased', 'SCREW', 'Bolt', profile_type='fastener', profile_thread='M3')
    assert 'M3' in c.get(f'/production/item/{bolt}').text


def test_card_query_budget_and_balance_parity(workshop):
    c = client_for(workshop)
    ids = [item(c, 'material', f'RAW-{i}', f'Sample {i}', unit='g') for i in range(12)]
    tub = location(c, 'TUB', 'Sample location')
    transact(c, 'receive', ids[0], qty='200', destination=str(tub), cost='5')
    with workshop.app_context():
        assert stock.page_balances(ids) == {i: stock.balance(i) for i in ids}
        engine = db.engine
    statements = []
    def count(conn, cursor, query, *args):
        statements.append(query)
    event.listen(engine, 'before_cursor_execute', count)
    try:
        assert '200 g' in c.get('/production/items/materials').text
    finally:
        event.remove(engine, 'before_cursor_execute', count)
    assert len(statements) <= 8
    assert sum('sum(inventory_movement.qty)' in q for q in statements) == 1


def test_plate_suggestions_never_guess_between_conflicting_records(workshop):
    from app.inventory.filament_matching import suggestions
    from test_filament_matching import plate
    c = client_for(workshop)
    attrs = dict(unit='g', profile_type='filament', profile_range='Basic',
                 profile_hex='122334', filament_type='PLA', profile_brand='Private')
    one = item(c, 'material', 'ONE', 'One', description='PETG #888888', **attrs)
    item(c, 'material', 'CONFLICT', 'Different', **dict(attrs, profile_range='PETG Basic'))
    with workshop.app_context():
        p = plate('#122334')
        p['materials'][0]['profile'] = 'Private PLA Basic'
        info = suggestions([p])
        assert 'Private' not in str(info)
        assert p['materials'][0]['match']['id'] == str(one)
    item(c, 'material', 'SECOND', 'Two', **attrs)
    with workshop.app_context():
        p = plate('#122334')
        p['materials'][0]['profile'] = 'Private PLA Basic'
        suggestions([p])
        match = p['materials'][0]['match']
        assert match['status'] == 'ambiguous' and not match['id']


def test_trial_snapshots_price_history_and_duplicate_guard(workshop):
    from app.inventory.models import Equipment, WorkshopHistory
    c = client_for(workshop)
    pid = item(c, 'material', 'WOOD-1', 'Birch', unit='sheet', profile_type='wood',
               profile_species='Birch', pack_qty='10', pack_price='20')
    with workshop.app_context():
        machine = next(e for e in Equipment.query.all() if 'Laser Cutting' in e.methods)
        trial = dict(request_key='1'*32, version='1', method='Laser Cutting',
                     machine=machine.id, preset='Fictional test', passes='1', power='45',
                     speed='20', speed_unit='mm/s', focus='-1.5', air='On', outcome='failed')
        trial[f'machine_version_{machine.id}'] = str(machine.version)
    url = f'/production/item/{pid}/workshop'
    assert 'Record Laser Cutting trial' in c.get(url).text
    for bad in [dict(power='101'), dict(passes='0.5'), dict(speed_unit='mph'),
                dict(method='3D Printing'), dict(version='0')]:
        assert c.post(url, data=dict(trial, **bad)).status_code == 400
    assert c.post(url, data=trial).status_code == 303
    assert c.post(url, data=trial).status_code == 400
    assert c.post(url, data=dict(trial, request_key='2'*32, outcome='passed')).status_code == 303
    assert c.post(f'/production/item/{pid}/edit', data=dict(name='Birch', version=1, active='yes',
                  pack_qty=10, pack_price=0)).status_code == 303
    text = c.get(url).text
    for expected in ['£20.00', '£0.00', 'Failed', 'Passed', '20 mm/s', 'Fictional test']:
        assert expected in text
    with workshop.app_context():
        assert Movement.query.count() == 0
        assert WorkshopHistory.query.count() == 3
        assert db.session.get(Item, pid).profile['species'] == 'Birch'


def test_machine_trial_invalidates_stale_form_and_protects_history(workshop):
    import pytest
    from sqlalchemy import text
    from sqlalchemy.exc import IntegrityError
    from app.inventory.models import Equipment
    c = client_for(workshop)
    pid = item(c, 'material', 'PLA-A', 'PLA', unit='g', profile_type='filament')
    with workshop.app_context():
        machine = next(e for e in Equipment.query.all() if '3D Printing' in e.methods)
        trial = dict(request_key='3'*32, version='1', method='3D Printing', machine=machine.id,
                     preset='Fictional', bed='55', nozzle='210', speed='90', nozzle_size='0.4',
                     layer='0.2', outcome='retest')
        field = f'machine_version_{machine.id}'
        trial[field] = str(machine.version)
        machine.version += 1
        db.session.commit()
    url = f'/production/item/{pid}/workshop'
    assert c.post(url, data=trial).status_code == 400
    trial[field] = str(int(trial[field])+1)
    assert c.post(url, data=trial).status_code == 303
    with workshop.app_context():
        for sql in ['DELETE FROM inventory_workshop_history',
                    "UPDATE inventory_workshop_history SET kind='changed'"]:
            with pytest.raises(IntegrityError):
                db.session.execute(text(sql))
            db.session.rollback()


def test_batch_review_uses_receipt_after_price_change(workshop):
    from test_inventory import manufactured
    c = client_for(workshop)
    place = location(c, 'TEST', 'Test')
    pla = item(c, 'material', 'BLUE', 'Blue', unit='g', pack_qty='1000', pack_price='20')
    transact(c, 'receive', pla, qty='1000', destination=str(place), cost='20')
    body = manufactured(c, [(pla, '220', 'g')])
    with workshop.app_context():
        ids = [b.id for b in stock.reserve_batches(body, 2, 'c'*32, planned_good=10)]
        db.session.commit()
        stock.complete_batch(ids[0], 8, 2, {pla: ('180', place)}, place, 'd'*32, actor='1')
        stock.complete_batch(ids[1], 0, 10, {pla: ('200', place)}, None, 'e'*32, actor='1')
        db.session.commit()
        db.session.get(Item, pla).pack_price = 50 * stock.SCALE
        db.session.commit()
    page = c.get(f'/production/batch/{ids[0]}').text
    assert '£3.60' in page and '-40 g' in page and '£0.45 per accepted piece' in page
    assert 'per accepted piece' not in c.get(f'/production/batch/{ids[1]}').text


def test_whole_run_comparisons_and_private_picker(workshop):
    from test_manufacturing import create_run
    c = client_for(workshop)
    component, _ = create_run(c)
    path = f'/production/item/{component}/compare-runs'
    page = c.get(path+'?target=6')
    assert page.status_code == 200 and '6 requested' in page.text and '80 g' in page.text
    assert c.get(path+'?target=0').status_code == 400
    assert client_for(workshop, 3).get('/production/library/find').status_code == 403
    assert len(c.get('/production/library/find?materials=yes').json['items']) == 1
    assert len(c.get('/production/library/find').json['items']) == 2
    with workshop.app_context():
        assert Movement.query.count() == 0


def test_replenishment_reads_are_bounded(workshop):
    from app.order_work import stock_health
    client = client_for(workshop)
    counts = []
    for i in range(12):
        item(client, 'material', f'RAW-{i}', f'Sample {i}', unit='g', minimum='2', reorder='8')
        if i not in (0, 11):
            continue
        with workshop.app_context():
            statements = []

            def count(conn, cursor, query, *args):
                statements.append(query)

            event.listen(db.engine, 'before_cursor_execute', count)
            try:
                health = stock_health()
            finally:
                event.remove(db.engine, 'before_cursor_execute', count)
            assert health['counts']['order'] == i + 1
            counts.append(len(statements))
    assert counts[0] == counts[1] <= 8


def test_batch_file_review_bound_to_frozen_paths_and_bytes(workshop, tmp_path):
    import re
    from test_manufacturing import create_run
    from app.inventory.models import WorkshopHistory
    c = client_for(workshop)
    workshop.config['PRODUCTION_FILES_ROOT'] = str(tmp_path)
    file = tmp_path / 'example.3mf'
    file.write_bytes(b'first')
    component, _ = create_run(c, reference=file.name)
    with workshop.app_context():
        batch = stock.reserve_batches(component, 1, 'f'*32)[0]
        db.session.commit()
        path = f'/production/batch/{batch.id}/files'
    assert f'href="{path}"' in c.get(path.removesuffix('/files')).text
    assert 'No versions recorded' in c.get(path).text
    assert client_for(workshop, 3).post(path).status_code == 403
    c = client_for(workshop)

    def check():
        response = c.post(path, data={'action': 'check'})
        assert response.status_code == 200
        return dict(action='save', review=re.search('name="review" value="([^"]+)"', response.text)[1])

    first = check()
    file.write_bytes(b'second')
    assert c.post(path, data=first).status_code == 400
    second = check()
    assert c.post(path, data=second).status_code == 303
    assert c.post(path, data=second).status_code == 400
    assert 'Unchanged' in c.post(path, data=dict(action='check')).text
    file.write_bytes(b'third')
    assert 'Files have changed' in c.post(path, data=dict(action='check')).text
    assert c.post(path, data=check()).status_code == 303
    file.unlink()
    assert c.post(path, data=dict(action='check')).status_code == 400
    assert 'example.3mf' in c.get(f'/production/item/{component}/workshop').text
    with workshop.app_context():
        assert WorkshopHistory.query.filter_by(kind='files').count() == 2
        assert Movement.query.count() == 0


def test_pack_comparison_keeps_mass_area_and_pieces_separate():
    from types import SimpleNamespace
    from app.inventory.library import comparable_price
    values = dict(kind='material', profile={'type': 'wood'}, unit='sheet', pack_unit='sheet',
                  pack_qty=2*stock.SCALE, pack_price=12*stock.SCALE,
                  sheet_width=400*stock.SCALE, sheet_length=600*stock.SCALE)
    assert comparable_price(SimpleNamespace(**values)) == '£25.00 per m²'
    extreme = dict(values, sheet_width=1, sheet_length=1, pack_price=stock.MAX_COST, pack_qty=1)
    assert comparable_price(SimpleNamespace(**extreme)).endswith('per m²')
    values.update(unit='piece', pack_unit='piece')
    assert not comparable_price(SimpleNamespace(**values))
    values.update(unit='g', pack_unit='kg', profile={'type': 'filament'})
    assert comparable_price(SimpleNamespace(**values)) == '£6.00 per kg'
    values.update(profile=None)
    assert not comparable_price(SimpleNamespace(**values))


def test_replenishment_warns_at_minimum_and_accounts_for_incoming(workshop):
    from app.order_work import plan_replenishment, stock_health
    c = client_for(workshop)
    place = location(c, 'STORE', 'Store')
    pid = item(c, 'material', 'TEST-LOW', 'Low', unit='g', minimum='200', reorder='800')
    transact(c, 'receive', pid, qty='200', destination=str(place), cost='4')
    html = c.get('/production/orders/replenishment?filter=low').text
    assert '>Low</a><br>low · g' in html and '>600 g' in html
    with workshop.app_context():
        row = stock_health()['rows'][0]
        assert row['health'] == 'low' and row['need'] == 600 * stock.SCALE
        assert Movement.query.count() == 1
        plan = plan_replenishment(pid, 'a' * 32, actor='test')
        db.session.commit()
        assert plan.quantity == 600 * stock.SCALE
        row = stock_health()['rows'][0]
        assert row['health'] == 'low' and row['need'] == 0
        assert Movement.query.count() == 1
    transact(c, 'receive', pid, qty='1', destination=str(place), cost='1')
    with workshop.app_context():
        assert stock_health()['rows'][0]['health'] == 'healthy'


def test_production_threshold_and_planned_output(workshop):
    from test_inventory import manufactured
    c = client_for(workshop)
    place = location(c, 'STOCK', 'Stock')
    raw = item(c, 'material', 'PLA-BASE', 'Base', unit='g')
    pid = manufactured(c, [(raw, '20', 'g')], minimum='2', reorder='6')
    transact(c, 'opening', pid, qty='2', destination=str(place), cost='1', reason='Initial count')
    assert 'Low stock' in c.get('/production/batches/create').text
    with workshop.app_context():
        component = db.session.get(Item, pid)
        plan = stock.production_recommendation(component)
        assert plan['below_minimum'] and plan['gap'] == 4 * stock.SCALE
        component.minimum = stock.SCALE
        assert stock.production_recommendation(component)['gap'] == 0
        component.minimum = 2 * stock.SCALE
        stock.reserve_batches(pid, 1, 'b' * 32)
        db.session.commit()
        assert stock.production_recommendation(component)['gap'] == 0


def test_manufactured_profile_uses_recipe_materials(workshop):
    from test_inventory import manufactured
    c = client_for(workshop)
    new = c.get('/production/item/new/manufactured').text
    assert 'Finished part specifications (optional)' in new
    for key in ('brand', 'range', 'hex', 'colour', 'finish'):
        assert f'name="profile_{key}"' not in new
    assert 'data-pick-colour' not in new
    assert 'name="profile_hex"' in c.get('/production/item/new/purchased').text
    first = item(c, 'material', 'PLAA', 'First', unit='g', profile_type='filament',
                 profile_brand='Example', filament_colour='Mint', profile_hex='112233')
    second = item(c, 'material', 'PLAB', 'Second', unit='g', profile_type='filament')
    from app.inventory.models import Equipment
    with workshop.app_context():
        printer = Equipment(name='Printer', category='3D Printing', active=True)
        db.session.add(printer)
        db.session.commit()
        run = dict(manufacturing_form='1', method='3D Printing', machine=printer.id, duration='10')
    part = manufactured(c, [(first, '20', 'g'), (second, '5', 'g')], profile_type='printed',
                        profile_hex='abcdef', profile_brand='Original', profile_weight='6', **run)
    url = f'/production/item/{part}/edit'
    html = c.get(url).text
    assert '#112233' in html and 'Mint' in html and 'value="#ABCDEF"' in html
    with workshop.app_context():
        record = db.session.get(Item, part)
        version = record.version
        saved = record.profile.copy()
    response = c.post(url, data=dict(version=version, code='BODY', name='Printed body',
                      active='yes', yield_qty='4', profile_type='printed',
                      material_id=[first,second], material_qty=['20','5'], material_unit=['g','g'], **run))
    assert response.status_code == 303
    with workshop.app_context():
        record = db.session.get(Item, part)
        assert record.profile == saved
        assert {r.material_id: r.qty for r in record.materials} == {first: 20 * stock.SCALE, second: 5 * stock.SCALE}
        assert Movement.query.count() == 0


def test_purchased_adhesive_keeps_pricing_and_stock_separate(workshop):
    from app.inventory import library
    assert set(library.PURCHASED) == set(library.PURCHASED_FIELDS)
    c = client_for(workshop)
    for kind in ('material', 'manufactured'):
        assert 'value="adhesive"' not in c.get('/production/item/new/'+kind).text
    pid = item(c, 'purchased', 'GLUE', 'B-7000', unit='ml', pack_qty='30', pack_price='6',
               profile_type='adhesive', profile_brand='Example', profile_adhesive_type='Flexible',
               profile_container_size='15 ml', profile_hex='112233', profile_length='80')
    assert 'B-7000' in c.get('/production/library?type=adhesive').text
    details = c.get(f'/production/item/{pid}').text
    assert 'Glue / adhesive' in details and '15 ml' in details and 'Flexible' in details
    with workshop.app_context():
        record = db.session.get(Item, pid)
        assert record.profile == dict(type='adhesive', brand='Example', adhesive_type='Flexible',
                                      container_size='15 ml')
        assert record.unit == 'ml' and record.pack_qty == 30 * stock.SCALE
        assert not Movement.query.count()


def test_purchased_older_details_survive_and_type_change_needs_consent(workshop):
    c = client_for(workshop)
    pid = item(c, 'purchased', 'TUBE', 'Tube', profile_type='assembly', profile_brand='Example')
    with workshop.app_context():
        record = db.session.get(Item, pid)
        saved = dict(record.profile, hex='#010203', width='40')
        record.profile = saved.copy()
        db.session.commit()
        version = record.version
    url = f'/production/item/{pid}/edit'
    page = c.get(url).text
    assert 'Previously saved details' in page and '#010203' in page
    values = dict(version=version, active='yes', name='Tube', code='TUBE', profile_type='assembly')
    assert c.post(url, data=values).status_code == 303
    with workshop.app_context():
        record = db.session.get(Item, pid)
        assert record.profile == saved
        values.update(version=record.version, profile_type='adhesive')
    assert c.post(url, data=values).status_code == 400
    assert c.post(url, data=dict(values, confirm_profile='yes')).status_code == 303
    with workshop.app_context():
        assert db.session.get(Item, pid).profile == dict(type='adhesive', brand='Example')
        assert not Movement.query.count()


def test_purchase_fields_only_keep_relevant_details():
    from app.inventory import library
    for code, keys in library.PURCHASED_FIELDS.items():
        inputs = {'profile_'+k: ('2' if k in library.NUMBERS else 'Example') for k in library.LABELS}
        inputs.update(profile_type=code, profile_hex='#123456')
        assert set(library.profile_from('purchased', inputs, None)) == set(keys) | {'type'}
        assert library.profile_from('purchased', {'profile_type':code}, None) == {'type':code}


def test_component_and_filament_pdfs_are_separate_private_and_atomic(workshop):
    from io import BytesIO
    from app.inventory.models import MaterialPreset, WorkshopAttachment
    c = client_for(workshop)
    pdf = b'%PDF-1.4\n%fictional\n%%EOF'
    def upload(body=pdf):
        return (BytesIO(body),'../../sample.pdf')
    cid = item(c,'purchased','GLUE','Glue',profile_type='adhesive',certificate_1=upload(),certificate_2=upload())
    edit = f'/production/item/{cid}/edit'
    file = f'/production/item/{cid}/certificate/'
    assert 'Download certificate 2' in c.get(f'/production/item/{cid}').text
    assert client_for(workshop,3).get(file+'1').status_code == 403
    result = c.get(file+'1')
    assert result.data == pdf and 'no-store' in result.headers['Cache-Control']
    assert 'attachment' in result.headers['Content-Disposition'] and '../' not in result.headers['Content-Disposition']
    values = dict(name='Glue',code='GLUE',active='yes',profile_type='adhesive',version=1)
    assert c.post(edit,data=dict(values,remove_certificate_1='yes',certificate_2=upload(b'bad'))).status_code == 400
    assert c.get(file+'1').data == pdf and c.get(file+'2').data == pdf
    assert c.post(edit,data=dict(values,certificate_1=upload(b'x'*(10*1024*1024+1)))).status_code==400
    assert c.post(edit,data=dict(values,remove_certificate_1='yes')).status_code == 303
    assert c.get(file+'1').status_code == 404 and c.get(file+'2').data == pdf
    assert c.post(edit,data=dict(values,remove_certificate_2='yes')).status_code == 400
    assert c.get(file+'2').data==pdf
    path = '/production/library/presets/'
    assert 'certificate_1' not in c.get('/production/item/new/material').text
    assert 'certificate_1' not in c.get('/production/item/new/manufactured').text
    assert 'certificate_1' not in c.get(path+'new?type=wood').text
    assert 'certificate_1' in c.get(path+'new?type=filament').text
    data = dict(profile_type='filament', name='Example PLA', unit='g', profile_brand='Example')
    assert c.post(path+'new',data=dict(data,profile_type='wood',unit='sheet',certificate_1=upload())).status_code==400
    assert c.post(path+'new',data=dict(data,certificate_1=upload(),certificate_2=upload())).status_code==303
    with workshop.app_context():
        preset = MaterialPreset.query.one()
        pid = preset.id
        assert not any('certificate' in k for k in preset.defaults)
        assert WorkshopAttachment.query.count()==3
    url = f'/production/preset/{pid}/certificate/'
    assert c.get(url+'1').data==pdf
    replacement=pdf.replace(b'fictional',b'changed')
    assert c.post(path+str(pid),data=dict(data,version=1,certificate_2=upload(replacement))).status_code==303
    assert c.get(url+'2').data==replacement and c.get(url+'1').data==pdf
    assert c.get(file+'2').data==pdf
    with workshop.app_context():
        assert not Movement.query.count()


def test_attachment_upgrade_preserves_component_and_blocks_loss(workshop):
    from alembic import command
    from app.database import _alembic_config
    from app.inventory.models import WorkshopAttachment
    from io import BytesIO
    import pytest

    c = client_for(workshop)
    pid = item(c, 'purchased', 'TEST-1', 'Part', profile_type='assembly', profile_part='A')
    with workshop.app_context():
        config = _alembic_config(str(db.engine.url))
        db.session.remove()
        db.engine.dispose()
    command.downgrade(config, '0037_machine_profiles')
    command.upgrade(config, 'head')
    with workshop.app_context():
        assert db.session.get(Item, pid).profile == {'type':'assembly', 'part':'A'}
    item(c, 'purchased', 'TEST-2', 'Glue', certificate_1=(BytesIO(b'%PDF-1.4\n%%EOF'), 'test.pdf'))
    with pytest.raises(RuntimeError, match='preserve attached PDFs'):
        command.downgrade(config, '0037_machine_profiles')
    with workshop.app_context():
        assert WorkshopAttachment.query.count() == 1


def test_new_purchases_require_type_and_generic_fields_belong_to_other(workshop):
    c = client_for(workshop)
    url = '/production/item/new/purchased'
    base = dict(name='Test', code='BUY', unit='piece', active='yes')
    for extra in ({}, {'profile_type':''}, {'profile_type':'filament'}):
        assert c.post(url, data={**base, **extra}).status_code == 400
    with workshop.app_context():
        assert Item.query.filter_by(name='Test').count() == 0
    other = item(c, 'purchased', 'BUY', 'Test', profile_type='other_part',
                 category='General', specification='Stored')
    glue = item(c, 'purchased', 'TUBE', 'Glue', profile_type='adhesive',
                category='General', specification='Ignored')
    with workshop.app_context():
        assert db.session.get(Item, glue).specification == ''
        record = db.session.get(Item, other)
        assert record.category == 'General' and record.specification == 'Stored'
        record.profile = None  # Simulate an older unclassified purchase.
        db.session.commit()
        base['version'] = record.version
    edit = f'/production/item/{other}/edit'
    assert c.post(edit, data=dict(base, profile_type='')).status_code == 303
    with workshop.app_context():
        record = db.session.get(Item, other)
        assert record.profile is None and record.specification == 'Stored'
        assert record.category == 'General'
