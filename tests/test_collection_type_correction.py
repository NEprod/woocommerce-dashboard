"""Pre-variation collection corrections retain source ownership and identities."""
import json
import time

import pytest
from bs4 import BeautifulSoup

from app import db
from app.models import Product, Variation
from test_metadata_editor_core import core, payload, save


def test_unconfigured_type_is_editable_but_structural_mode_and_prefix_are_not(core):
    with core[0].app_context():
        product = db.session.get(Product, core[4]['Simple Collection/Blue Token'])
        collection_id = product.collection_id
    html = core[1].get(f'/collections/{collection_id}/metadata').text
    soup = BeautifulSoup(html, 'html.parser')
    control = soup.select_one('[data-field="collection_type"]')
    assert control is not None and not control.has_attr('disabled')
    assert control.find('option', string='Single Variable').has_attr('disabled')
    assert soup.select_one('[data-field="sku_prefix"]').has_attr('readonly')
    assert 'affects every product' in html


@pytest.mark.parametrize('setup', ['database', 'drivers', 'modifiers', 'image_attributes',
                                  'child_override', 'legacy_type', 'unindexed', 'symlink',
                                  'folder', 'marker', 'pending', 'single'])
def test_variation_or_structural_setup_blocks_both_editor_and_save(core, setup):
    app, client, root, _, ids, *_ = core
    name = 'Simple Collection/Blue Token'
    shared = root/'Simple Collection/product_info.json'
    data = json.loads(shared.read_text())
    if setup == 'database':
        with app.app_context():
            db.session.add(Variation(product_id=ids[name], sku='RETAINED-1', catalogue_status='missing'))
            db.session.commit()
    elif setup == 'drivers':
        data['attributes'] = {'Size': ['Small']}
    elif setup == 'modifiers':
        data['variation_modifiers'] = {'Size=Small': {'weight': 1}}
    elif setup == 'image_attributes':
        data['image_attributes'] = ['Size']
    elif setup == 'child_override':
        (root/'Simple Collection/Green Token/product_info.json').write_text(
            json.dumps({'attributes': {'Size': ['Small']}, 'variation_attributes': ['Size']}))
    elif setup == 'legacy_type':
        (root/'Simple Collection/Green Token/product_info.json').write_text('{"collection_type":"Simple"}')
    elif setup == 'unindexed':
        (root/'Simple Collection/Unindexed').mkdir()
    elif setup == 'symlink':
        (root/'Simple Collection/Linked').symlink_to(root/name, target_is_directory=True)
    elif setup == 'folder':
        (root/name/'Small').mkdir()
    elif setup == 'marker':
        marker = root/name/'.scanned'
        value = json.loads(marker.read_text())
        value['variation_count'] = 1
        marker.write_text(json.dumps(value))
    elif setup == 'pending':
        (root/name/'.scanned.pending').write_text('{}')
    elif setup == 'single':
        name = 'Single Variable'
    shared.write_text(json.dumps(data))
    with app.app_context():
        collection_id = db.session.get(Product, ids[name]).collection_id
    html = client.get(f'/collections/{collection_id}/metadata').text
    assert BeautifulSoup(html, 'html.parser').select_one('[data-field="collection_type"]').has_attr('disabled')
    before = shared.read_bytes()
    response = save(core, name, kind='shared', data={'collection_type': 'Variable Collection'})
    assert response.status_code == 400, response.json
    assert shared.read_bytes() == before and not core[5]


def test_variations_added_after_opening_invalidate_review(core):
    sku, body = payload(core, 'Simple Collection/Blue Token', kind='shared',
                        data={'collection_type': 'Variable Collection'})
    with core[0].app_context():
        db.session.add(Variation(product_id=core[4]['Simple Collection/Green Token'], sku='NEW-1'))
        db.session.commit()
    response = core[1].post(f'/edit_products/{sku}/save', json=body)
    assert response.status_code == 409 and not core[5]


@pytest.mark.parametrize('original,target', [('Simple', 'Variable Collection'), ('Variable Collection', 'Simple')])
def test_correction_real_scan_preserves_all_parent_ids_skus_sources_and_overrides(core, monkeypatch, original, target):
    from app.utils import scan_runner
    app, client, root, _, ids, *_ = core
    source = root/'Simple Collection/product_info.json'
    data = json.loads(source.read_text())
    data['collection_type'] = original
    source.write_text(json.dumps(data))
    children = {p: p.read_bytes() for p in (root/'Simple Collection').glob('*/product_info.json')}
    markers = {p: json.loads(p.read_text())['sku'] for p in (root/'Simple Collection').glob('*/.scanned')}
    with app.app_context():
        before = [(p.id, p.sku, p.source_relpath) for p in Product.query.order_by(Product.id)]
    monkeypatch.setattr('app.routes.start_scan', scan_runner.start_scan)
    monkeypatch.setattr('app.shopify_connection.ShopifyAdapter._request',
                        lambda *a, **k: pytest.fail('Local correction contacted Shopify'))
    response = save(core, kind='shared', data={'collection_type': target})
    assert response.status_code == 200, response.json
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        with app.app_context():
            progress = scan_runner.get_progress(response.json['run_id'])
        if progress['status'] in {'done', 'error'}:
            break
        time.sleep(.03)
    assert progress['status'] == 'done', progress
    assert json.loads(source.read_text())['collection_type'] == target
    assert all(p.read_bytes() == value for p, value in children.items())
    assert all(json.loads(p.read_text())['sku'] == sku for p, sku in markers.items())
    with app.app_context():
        db.session.expire_all()
        assert [(p.id, p.sku, p.source_relpath) for p in Product.query.order_by(Product.id)] == before
        product = db.session.get(Product, ids['Simple Collection/Blue Token'])
        assert product.collection_type == target
        assert not product.variations
    assert client.get(f'/edit_products/{ids["Simple Collection/Blue Token"]}/edit/override').status_code == 200
