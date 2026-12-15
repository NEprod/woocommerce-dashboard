"""Hourly reconciliation regression tests with a real queue and mocked Shopify."""
import json
import os

import pytest

from app import db, automatic_publishing as publisher, shopify_drafts as drafts
from app.inventory import service as stock
from app.inventory.models import Item
from app.models import ShopifyPublishJob, ShopifyProductComparison
from test_automatic_publishing import authorise, execute, notices
from test_phase3_woo_publish_preview import preview_app
from test_product_bom import SimpleCost
from test_publishing_checkpoint_integration import cycle, history
from test_shopify_drafts import world
from test_shopify_full_bom_cost import source


def published(world):
    product, _, shared = world
    source(product, shared)
    scan = history(product)
    adapter = SimpleCost()
    authorise(adapter)
    assert execute(product, adapter) == 'verified'
    job = db.session.get(ShopifyPublishJob, product.id)
    job.scan_operation_id = scan.id
    db.session.commit()
    assert [v for _, v in adapter.cost_writes] == ['2.05']
    return product, job, adapter


@pytest.mark.parametrize('scenario', ['normal', 'missing_basis', 'manual', 'changed_image', 'unscanned'])
def test_hourly_component_price_change(world, notices, scenario):
    product, job, adapter = published(world)
    if scenario in {'missing_basis', 'manual', 'unscanned'}:
        job.production_basis_revision = None
    if scenario == 'unscanned':
        job.scan_operation_id = None
    if scenario == 'changed_image':
        from app.catalogue_images import _source_context, product_image_diagnostics
        image = _source_context(product)[0] / product_image_diagnostics(product)[0]['source_reference']
        os.utime(image, (1700000000, 1700000000))
    Item.query.filter_by(kind='material').one().pack_price = 899 * stock.SCALE // 100
    db.session.commit()
    plan, token = drafts.preview(product, adapter, settle_queue=False)
    assert plan['classification'] == 'update'
    if scenario == 'manual':
        assert drafts.confirm(token, True, adapter).state == 'verified'
    cycle(adapter)
    db.session.refresh(job)
    if scenario in {'changed_image', 'unscanned'}:
        assert job.state == 'attention' and 'collection update' in job.error
        assert len(adapter.cost_writes) == 1
        original = job.requested_revision
        _, fresh = drafts.preview(product, adapter)
        assert drafts.confirm(fresh, True, adapter).state == 'verified'
        cycle(adapter)
        db.session.refresh(job)
        assert job.requested_revision == original
        assert job.state == 'verified' and not job.error
        assert len(adapter.cost_writes) == 2
    else:
        assert job.state == 'verified'
        assert [v for _, v in adapter.cost_writes] == ['2.05', '1.98']
        if scenario != 'manual':
            assert job.trigger == 'inventory_cost'
            assert job.production_basis_revision == publisher.local_revision(product, include_costs=False)


@pytest.mark.parametrize('scenario', ['drift', 'already_fixed', 'conflict', 'incomplete', 'recovery', 'paused'])
def test_saved_update_needs_fresh_preflight(world, notices, scenario):
    product, job, adapter = published(world)
    iid, original = adapter.cost_writes[0]
    adapter.costs[iid] = '1.00'
    plan, _ = drafts.preview(product, adapter, settle_queue=False)
    assert plan['classification'] == 'update'
    comparison = ShopifyProductComparison.query.one()
    data = json.loads(comparison.summary_json)
    if scenario == 'conflict':
        data['conflicting_changes'] = True
    if scenario == 'incomplete':
        data['read_complete'] = False
    if scenario == 'recovery':
        job.state = 'recovery_required'
    if scenario == 'paused':
        job.state = 'paused'
    if scenario == 'already_fixed':
        adapter.costs[iid] = original
    comparison.summary_json = json.dumps(data)
    db.session.commit()
    run = cycle(adapter)
    if scenario == 'already_fixed':
        assert json.loads(run.data_json)['publication_counts'] == {'already_matched': 1}
    db.session.refresh(job)
    assert len(adapter.cost_writes) == (2 if scenario == 'drift' else 1)
    if scenario in {'drift', 'already_fixed'}:
        assert job.trigger == 'reconciliation' and job.state == 'verified'
        assert adapter.costs[iid] == original
    elif scenario in {'recovery', 'paused'}:
        assert job.state == ('recovery_required' if scenario == 'recovery' else 'paused')


def test_new_comparison_precedes_ordinary_rotation(world, notices):
    from app.models import Product
    product, job, adapter = published(world)
    other = Product.query.filter(Product.id != product.id).first()
    other_job = ShopifyPublishJob(product_id=other.id, source_identity='other',
        requested_revision='other', state='verified', trigger='scan',
        next_attempt=drafts.now(), updated_at=drafts.now())
    db.session.add(other_job)
    db.session.commit()
    adapter.costs[adapter.cost_writes[0][0]] = '1.00'
    drafts.preview(product, adapter, settle_queue=False)
    publisher.refresh_production_costs(fence=lambda: None, limit=1)
    db.session.refresh(job)
    assert job.state == 'pending' and job.trigger == 'reconciliation'
    assert other_job.production_checked_at is None
    publisher.refresh_production_costs(fence=lambda: None, limit=1)
    db.session.refresh(other_job)
    assert other_job.production_checked_at
    assert len(adapter.cost_writes) == 1


def test_new_conflict_after_queue_selection_blocks_automatic_write(world, notices):
    product, job, adapter = published(world)
    adapter.costs[adapter.cost_writes[0][0]] = '1.00'
    drafts.preview(product, adapter, settle_queue=False)
    publisher.refresh_production_costs(fence=lambda: None)
    db.session.refresh(job)
    assert job.state == 'pending'
    comparison = ShopifyProductComparison.query.one()
    comparison.summary_json = json.dumps(dict(json.loads(comparison.summary_json), conflicting_changes=True))
    db.session.commit()
    result = publisher.publish_one(job, owner='test', guard=lambda: None, fence=lambda: None,
                                   scheduled=True, adapter=adapter)
    assert result == 'attention' and 'Review & Sync' in job.error
    assert len(adapter.cost_writes) == 1
