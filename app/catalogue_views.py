"""Rebuildable scan/worker presentation in the publishing queue, never JSON authority.

GET readers do not walk source folders, hash images, mutate evidence or queue work.
Unknown pre-upgrade health stays explicitly incomplete until bounded projection.
"""
import json
from functools import wraps
from datetime import datetime

from flask import current_app, g, has_request_context, request, url_for
from sqlalchemy import or_, update, func, case

from app import db, shopify_drafts as drafts
from app.models import Product, ShopifyPublishJob, ShopifyProductIdentity, ScheduledTask, ScheduledTaskRun, CatalogueOperation

KEY = 'catalogue_views'
DEFINITION = {'name': 'Saved Catalogue Views', 'description': 'Bounded derived status/source health for existing indexed products. Never scans folders or publishes.'}


def active():
    return has_request_context() and request.method == 'GET' and bool(getattr(g, '_saved_catalogue_read', False))


def saved_read_view(function):
    @wraps(function)
    def wrapped(*args, **kwargs):
        if not has_request_context() or request.method != 'GET':
            return function(*args, **kwargs)
        previous = getattr(g, '_saved_catalogue_read', False)
        g._saved_catalogue_read = True
        try:
            return function(*args, **kwargs)
        finally:
            g._saved_catalogue_read = previous
    return wrapped


def context_digest():
    """Shared policy/configuration only; remote mappings are product-bound."""
    if has_request_context() and hasattr(request, '_catalogue_context'):
        return request._catalogue_context
    from app.taxonomy_registry import load_configured_registry
    registry = load_configured_registry()
    try: config = drafts.configuration().fingerprint()
    except ValueError: config = None
    value = drafts.digest({'status_policy': 3, 'registry': registry.snapshot.digest if registry.available else registry.status,
        'config': config})
    if has_request_context(): request._catalogue_context = value
    return value


def product_contexts(products, *, context=None):
    """Batch persisted comparison dependencies, including missing mappings.

    No source walks, remote reads or writes. An unrelated new mapping cannot
    invalidate equality, but changing/removing a used mapping always does.
    """
    from sqlalchemy import tuple_
    from app.models import ShopifyProductComparison, ShopifyCollectionIdentity, ShopifyAttributeIdentity
    from app.shopify_comparison import mapping_digest, attribute_mapping_digest
    products = list(products)
    base = context if context is not None else context_digest()
    dependencies = {p.source_relpath: {'mappings': set(), 'attribute_mappings': set()} for p in products}
    for comparison in ShopifyProductComparison.query.filter(
            ShopifyProductComparison.source_identity.in_(list(dependencies))).all():
        data = json.loads(comparison.summary_json)
        for kind in ('mappings', 'attribute_mappings'):
            dependencies[comparison.source_identity][kind].update((comparison.store_id, key) for key in data.get(kind, {}))
    snapshots = {}
    for kind, model, fingerprint in (('mappings', ShopifyCollectionIdentity, mapping_digest),
                                    ('attribute_mappings', ShopifyAttributeIdentity, attribute_mapping_digest)):
        keys = sorted({key for dependency in dependencies.values() for key in dependency[kind]})
        rows = {}
        for offset in range(0, len(keys), 200):
            rows.update({(r.store_id, r.source_key): r for r in model.query.filter(
                tuple_(model.store_id, model.source_key).in_(keys[offset:offset + 200])).all()})
        snapshots[kind] = {key: fingerprint(rows.get(key)) for key in keys}
    return {p.id: drafts.digest({'context': base, **{kind: sorted(
        (store, key, snapshots[kind][(store, key)]) for store, key in dependencies[p.source_relpath][kind])
        for kind in snapshots}}) for p in products}


def refresh_context():
    """Existing view worker invalidates only changed product dependencies."""
    value = context_digest()
    after = 0
    while True:
        products = Product.query.join(ShopifyPublishJob, ShopifyPublishJob.product_id == Product.id).filter(
            ShopifyPublishJob.view_pending.is_(False), Product.id > after).order_by(Product.id).limit(50).all()
        if not products:
            break
        for product_id, expected in product_contexts(products, context=value).items():
            db.session.execute(update(ShopifyPublishJob).where(ShopifyPublishJob.product_id == product_id,
                ShopifyPublishJob.view_pending.is_(False), or_(
                    func.json_extract(ShopifyPublishJob.view_json, '$.context').is_(None),
                    func.json_extract(ShopifyPublishJob.view_json, '$.context') != expected)).values(view_pending=True))
        after = products[-1].id
    db.session.commit()


def jobs_for(products):
    products = list(products)
    # The app context may outlive a request and its SQLAlchemy session.
    cache = getattr(request, '_catalogue_jobs', None) if has_request_context() else None
    if cache is None:
        cache = {}
        if has_request_context(): request._catalogue_jobs = cache
    ids = [p.id for p in products if p.id not in cache]
    if ids:
        cache.update({key: None for key in ids})
        cache.update({j.product_id: j for j in ShopifyPublishJob.query.filter(ShopifyPublishJob.product_id.in_(ids)).all()})
    return cache


def document(product):
    job = jobs_for([product]).get(product.id)
    try:
        return json.loads(job.view_json)['authored'] if job and job.view_json else {}
    except (ValueError, TypeError, KeyError):
        return {}


def display_title(product):
    job = jobs_for([product]).get(product.id)
    try:
        return (json.loads(job.view_json).get('display_title') if job and job.view_json else None) or product.title
    except (ValueError, TypeError):
        return product.title


def thumbnail(product):
    job = jobs_for([product]).get(product.id)
    return url_for('main.catalogue_product_image', product_id=product.id) if (
        job and job.image_available is True and product.catalogue_status == 'active') else None


def pending_count():
    return Product.query.outerjoin(ShopifyPublishJob, Product.id == ShopifyPublishJob.product_id).filter(
        Product.catalogue_status == 'active', or_(ShopifyPublishJob.projected_at.is_(None),
        ShopifyPublishJob.image_available.is_(None))).count()


def attention_check(job):
    """Cheap persisted-evidence binding; never inspect product folders at enqueue."""
    from app.models import ShopifyProductComparison
    identities = ShopifyProductIdentity.query.filter_by(product_id=job.product_id).all()
    comparisons = ShopifyProductComparison.query.filter_by(source_identity=job.source_identity).all()
    operation = db.session.get(CatalogueOperation, job.operation_id) if job.operation_id else None
    return drafts.digest({'revision': job.requested_revision, 'generation': job.generation, 'error': job.error,
        'context': product_contexts([db.session.get(Product, job.product_id)])[job.product_id],
        'identities': sorted((r.id, r.state, r.verification_state, r.media_evidence_json, r.shopify_product_id,
                              r.operation_id) for r in identities),
        'comparisons': sorted((r.id, r.summary_json) for r in comparisons),
        'operation': [operation.status, operation.recovery_state, operation.scope] if operation else None})


def attention_candidates(after=0):
    """Same bounded candidate policy for scheduled entry and worker continuation."""
    if CatalogueOperation.query.filter(CatalogueOperation.status.in_({'running', 'pending'})).first():
        return  # transient operation ownership is not a permanent rejection
    query = ShopifyPublishJob.query.filter(ShopifyPublishJob.state == 'attention',
        ShopifyPublishJob.owner.is_(None), ShopifyPublishJob.product_id > after,
        or_(
            or_((ShopifyPublishJob.requested_revision == 'unscanned') & (ShopifyPublishJob.trigger == 'bootstrap'),
                ShopifyPublishJob.error.startswith('Local source changed after its completed scan.')) &
            (func.json_extract(case((func.json_valid(ShopifyPublishJob.view_json), ShopifyPublishJob.view_json),
                                   else_='{}'), '$.state.state') == 'no_change'),
            ShopifyPublishJob.error.startswith('Publication requires a fully verified retained product.')))
    for job in query.order_by(ShopifyPublishJob.product_id).yield_per(25):
        if json.loads(job.view_json).get('attention_check') != attention_check(job):
            yield job


def capture(product, *, scan_operation=None, context=None, settle_queue=True):
    """Project one product from local evidence, optionally leaving queue state alone."""
    from app.taxonomy_assignments import product_document
    from app.catalogue_images import resolve_product_catalogue_image
    from app.shopify_products import states_for
    job = db.session.get(ShopifyPublishJob, product.id, populate_existing=True)
    if not job:
        return False
    expected = job.requested_revision
    try:
        image = resolve_product_catalogue_image(product) is not None
    except (ValueError, OSError, RuntimeError):
        image = None
    try:
        authored = product_document(product)
        from app.metadata_workspace import current_title
        title = current_title(product, resolved=authored)
        adapter = current_app.url_map.bind('')
        state = states_for([product], fresh=True, url_builder=lambda endpoint, **values: adapter.build(endpoint, values))[product.id]
        if scan_operation and job.error is None and state['state'] == 'unavailable':
            # Ingestion just resolved a valid local revision. An older failed
            # comparison is not a failure of this scan. Keep the unavailable
            # write gate until the queued read completes, but explain the wait.
            state.update(label='Status refresh pending',
                message='Local scan completed; read-only Shopify comparison is pending. Previous verification failures remain in History. No publication occurred.')
        try: config = drafts.configuration().fingerprint()
        except ValueError: config = None
        data = {'version': 1, 'authored': authored, 'display_title': title, 'state': state, 'config': config,
            'context': product_contexts([product], context=context)[product.id]}
        previous = json.loads(job.view_json or '{}')
        proof = previous.get('checkpoint_validation')
        if proof and proof.get('revision') == expected: data['checkpoint_validation'] = proof
        if not settle_queue:
            # Badge refresh is not a queue decision, even when the evidence changed.
            data.update({key: previous[key] for key in ('attention_check', 'queue_no_changes', 'queue_draft_pause')
                         if key in previous})
        else:
            from app.automatic_publishing import settle_obsolete_attention, no_changes_settlement, draft_pause_settlement
            draft_attention = (job.state == 'attention' and (job.error or '').startswith(
                'Publication requires a fully verified retained product.'))
            if state['state'] == 'no_change' or draft_attention:
                settle_obsolete_attention(product)
                if job.state == 'attention' and not job.owner and not CatalogueOperation.query.filter(
                        CatalogueOperation.status.in_({'running', 'pending'})).first():
                    # Do not schedule the same conclusively ineligible evidence every
                    # five minutes. A scan/comparison/identity/context change reopens it.
                    data['attention_check'] = attention_check(job)
            settlement = no_changes_settlement(job)
            if settlement and state['state'] == 'no_change':
                data['queue_no_changes'] = settlement
            elif settlement:
                # A historical no-op never turns subsequent differences into scanned work.
                job.state = 'attention'
            paused = draft_pause_settlement(job)
            if paused:
                data['queue_draft_pause'] = paused
    except (ValueError, OSError, RuntimeError) as exc:
        from app.utils.operation_control import sanitize_operation_error
        data = {'version': 1, 'authored': {}, 'state': {'state': 'unavailable',
            'label': 'Verification Unavailable', 'message': sanitize_operation_error(exc)}, 'config': None}
    values = dict(view_json=json.dumps(data, ensure_ascii=False, default=str), image_available=image,
        projected_at=drafts.now(), view_revision=expected, view_pending=False)
    if scan_operation:
        values['scan_operation_id'] = scan_operation
    changed = db.session.execute(update(ShopifyPublishJob).where(ShopifyPublishJob.product_id == product.id,
        ShopifyPublishJob.requested_revision == expected).values(**values)).rowcount
    return changed == 1


def invalidate(*, product_id=None, source=None, all_products=False):
    query = update(ShopifyPublishJob)
    if not all_products:
        if product_id is not None: query = query.where(ShopifyPublishJob.product_id == product_id)
        elif source is not None: query = query.where(ShopifyPublishJob.source_identity == source)
        else: return
    db.session.execute(query.values(view_pending=True))
    db.session.execute(update(ScheduledTask).where(ScheduledTask.key == KEY).values(next_due=drafts.now()))


def saved_states(products, *, url_builder=None):
    url_builder = url_builder or url_for
    products = list(products)
    contexts = product_contexts(products)
    jobs = jobs_for(products)
    rows = ShopifyProductIdentity.query.filter(ShopifyProductIdentity.product_id.in_([p.id for p in products])).all()
    active_operations = {op_id for op_id, in db.session.query(CatalogueOperation.id).filter(
        CatalogueOperation.id.in_([r.operation_id for r in rows if r.operation_id]),
        CatalogueOperation.status.in_({'running', 'pending'}))}
    try: config = drafts.configuration().fingerprint()
    except ValueError: config = None
    result = {}
    for product in products:
        current_context = contexts[product.id]
        job = jobs.get(product.id)
        try: saved = json.loads(job.view_json) if job and job.view_json else {}
        except (ValueError, TypeError): saved = {}
        state = {'product_id': product.id, 'state': 'unknown', 'label': 'Status projection pending',
            'remote_id': None, 'remote_status': 'Unknown', 'publication': 'Not verified', 'verified_at': None,
            'identity_url': None, 'store_id': None, 'shopify_url': None, 'intent': 'Unresolved',
            'intent_value': None, 'compared_at': None, 'change_count': None, 'change_summary': [],
            'blockers': [], 'revision_checked_at': None,
            'message': 'Saved source/status health is incomplete. Existing background projection or a completed collection scan is required.'}
        state.update(saved.get('state', {}))
        state['review_url'] = url_builder('commerce.drafts', product_id=product.id) if product.catalogue_status == 'active' else None
        state['projected_at'] = job.projected_at.isoformat() + 'Z' if job and job.projected_at else None
        identities = [row for row in rows if row.product_id == product.id]
        if len(identities) == 1:
            identity = identities[0]
            evidence = drafts.evidence(identity)
            state.update(remote_id=identity.shopify_product_id, store_id=identity.store_id,
                identity_url=url_builder('commerce.draft_identity', identity_id=identity.id))
            uncertain = (any(p.get('state') in {'pending', 'uncertain'} for p in evidence.get('package_assignments', {}).values())
                or any(p.get('state') in {'pending', 'uncertain'} for p in evidence.get('variant_native', {}).values())
                or evidence.get('native_dimensions', {}).get('state') in {'pending', 'uncertain'})
            if identity.operation_id in active_operations:
                state.update(state='processing', label='Processing', execution_pending=True)
            elif drafts.upload_pending(identity):
                state.update(state='processing', label='Uploading gallery', execution_pending=True,
                    message='Acknowledged uploads retained for the next authorised slice; no product Create attempted.')
            elif not uncertain and identity.state == 'creation_review_required':
                state.update(state='attention', label='Needs Attention', remote_status='Draft',
                    message='Existing Shopify Draft verified. Review the remaining changes; no new product or upload is needed.')
            elif uncertain or identity.state not in {'verified', 'remote_deleted', 'failed_before_create', 'processing', 'scoped_verified', 'attribute_review_required'}:
                state.update(state='recovery_required', label='Recovery Required', message='Retained remote operation requires safe recovery; no automatic retry.')
            elif identity.state == 'processing':
                state.update(state='processing', label='Processing', execution_pending=True)
        elif len(identities) > 1:
            state.update(state='recovery_required', label='Recovery Required', message='Multiple retained Shopify identities require review.')
        protected = state['state'] in {'recovery_required', 'processing'} or (
            len(identities) == 1 and identities[0].state == 'creation_review_required')
        view_current = bool(job and not job.view_pending and job.view_revision == job.requested_revision
            and saved.get('config') == config and saved.get('context') == current_context)
        compared_matching = state['state'] == 'no_change' and view_current
        if not protected and job:
            if job.state == 'recovery_required':
                state.update(state='recovery_required', label='Recovery Required', message=job.error or 'Original publishing receipt requires recovery.')
            elif job.state == 'attention' and job.requested_revision != 'unscanned' and config is not None:
                state.update(state='attention', label='Scan Required' if (job.error or '').startswith(
                    'Local source changed after its completed scan.') else 'Needs Attention', message=job.error or state['message'])
            elif job.owner:
                state.update(state='processing', label='Processing', execution_pending=True)
            elif job.state == 'paused' and not identities and state['intent_value'] is not True and state['state'] in {'unknown', 'create', 'draft'}:
                state.update(state='draft', label='Local Draft', message='Draft remains local; no automatic creation is requested.')
            elif (job.verified_revision != job.requested_revision and job.requested_revision != 'unscanned'
                    and not compared_matching and not (view_current and state['state'] == 'update')
                    and state['state'] not in {'attention', 'unavailable', 'local_changes'}):
                state.update(state='local_changes' if identities else 'create',
                    label='Status refresh pending' if identities else 'Needs Creating',
                    message='Queue revisions differ; a current comparison is required before claiming a Shopify difference.' if identities else
                            'Scanned local creation is pending; remote duplicate checks remain required.')
            if (job.view_pending or job.view_revision != job.requested_revision or saved.get('config') != config
                    or saved.get('context') != current_context):
                if state['state'] in {'no_change', 'update'}:
                    state.update(state='local_changes', label='Status refresh pending', message='Current saved status requires refresh; no new remote equality is claimed.')
            timestamp = state.get('compared_at') or state.get('verified_at')
            try:
                from app.shopify_comparison import MAX_AGE
                if timestamp and drafts.now() - datetime.fromisoformat(timestamp.removesuffix('Z')) > MAX_AGE:
                    state['evidence_stale'] = True
                    if state['state'] == 'no_change': state['label'] = 'Last check matched'
            except (ValueError, TypeError):
                pass
        result[product.id] = state
    return result


def run_slice(run_id, owner):
    from app import scheduled_tasks as tasks
    run = db.session.get(ScheduledTaskRun, run_id)
    data = json.loads(run.data_json)
    tasks.renew(KEY, run_id, owner)
    context = context_digest()
    missing = Product.query.outerjoin(ShopifyPublishJob, Product.id == ShopifyPublishJob.product_id).filter(
        Product.catalogue_status == 'active', ShopifyPublishJob.product_id.is_(None)).limit(25).all()
    for product in missing:
        db.session.add(ShopifyPublishJob(product_id=product.id, source_identity=product.source_relpath or '',
            requested_revision='unscanned', state='attention', trigger='bootstrap', generation=1, priority=0, attempts=0,
            next_attempt=drafts.now(), updated_at=drafts.now(), view_pending=True,
            error='A completed collection scan is required before automatic publishing.'))
    tasks.fence(KEY, run_id, owner); db.session.commit()
    jobs = ShopifyPublishJob.query.filter_by(view_pending=True).order_by(ShopifyPublishJob.product_id).limit(25).all()
    for job in jobs:
        tasks.renew(KEY, run_id, owner)
        product = db.session.get(Product, job.product_id)
        if product: capture(product, context=context)
        tasks.fence(KEY, run_id, owner); db.session.commit()
        data['counts']['checked'] += 1
    # One bounded pass over retained Attention entries, including pre-upgrade
    # projections already marked current. This is the existing view worker, not
    # publisher eligibility or GET work; no scan or remote request is performed.
    from itertools import islice
    attention = list(islice(attention_candidates(data.get('attention_cursor', 0)), 25))
    for job in attention:
        tasks.renew(KEY, run_id, owner)
        product = db.session.get(Product, job.product_id)
        if product: capture(product, context=context)
        data['attention_cursor'] = job.product_id
        tasks.fence(KEY, run_id, owner); db.session.commit()
    remains = ShopifyPublishJob.query.filter_by(view_pending=True).count()
    tasks.save_progress(KEY, run_id, owner, data, pause=True) if remains or len(missing) == 25 or len(attention) == 25 else tasks.save_progress(
        KEY, run_id, owner, data, terminal='completed')
