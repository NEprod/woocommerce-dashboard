"""Durable, bounded publishing events in the existing operation ledger.

SQLite compare-and-swap claims serialize delivery across workers. A crashed or
timed-out send is uncertain, not automatically retried. No browser GET sends.
"""
import json
import re
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import update

from app import db
from app.models import CatalogueOperation, Product, ShopifyProductIdentity
from app.utils.redaction import redact_diagnostic

KEY = "shopify_discord_events"
RETRYABLE = {"pending", "failed", "disabled", "uncertain"}


def scope_of(operation):
    try:
        value = json.loads(operation.scope or "{}")
        return value if isinstance(value, dict) else {}
    except (ValueError, TypeError):
        return {}


def now():
    return datetime.now(UTC).replace(tzinfo=None)


def read_only(operation):
    scope = scope_of(operation)
    return operation.operation_type == "shopify_status_refresh" or str(scope.get("mode", "")).startswith("read_only") or scope.get("mode") == "collection_mapping"


def complete(identity, data):
    if not identity or identity.state != "verified" or identity.verification_state != "verified":
        return False
    from app.shopify_package_assignments import completion
    if completion(data) not in {'none', 'accepted'}:
        return False
    if (data.get('plan', {}).get('customisations') or data.get('customisation_update')) and data.get('storefront_configuration', {}).get('state') != 'verified':
        return False
    from app.shopify_publication import complete as publication_complete
    if not publication_complete(data): return False
    verification = data.get("verification", {})
    if any(verification.get(k) != "verified" for k in ("identity", "fields", "media", "memberships", "attributes")):
        return False
    native = data.get("plan", {}).get("native", {})
    if native.get("pending_capability"):
        return False
    if native.get("enabled"):
        if data.get("kind") == "variable":
            proofs = data.get("variant_native", {})
            if not data['plan'].get('variants'):
                return False
            if any(not v.get('native', {}).get('unconfigured') and not v.get('native', {}).get('desired')
                   for v in data['plan'].get('variants', [])):
                return False  # authored but incomplete/invalid is not unconfigured
            wanted = [v for v in data["plan"].get("variants", []) if v.get('native', {}).get('desired')]
            return all(proofs.get(v["identity"], {}).get("state") == "verified" for v in wanted)
        if data['plan']['native'].get('desired'):
            return data.get("native_dimensions", {}).get("state") == "verified"
        return data['plan']['native'].get('unconfigured') is True
    return True


def operation_facts(operation, identity, data):
    """Reporting only: bind readback/package claims to this operation, not its lifetime identity."""
    scope = scope_of(operation)
    summary = scope.get('operation_summary') or {}
    mode = scope.get('mode') or summary.get('mode')
    if mode == 'package_correction':
        action = 'Package corrected'
    elif mode == 'automatic_preflight':
        action = 'Publication check — no write'
    elif mode == 'update' or (mode == 'variable' and data.get('plan', {}).get('remote_id')):
        action = 'Updated'
    else:
        action = 'Created'
    current = {key: proof for key, proof in data.get('package_assignments', {}).items()
        if proof.get('operation_id') == operation.id}
    current.update({key: proof for key, proof in (scope.get('package_assignments') or {}).items()
        if proof.get('operation_id') == operation.id})
    from app.shopify_package_assignments import completion
    package_completion = completion(data)
    package = ('uncertain' if any(p.get('state') in {'pending', 'uncertain'} for p in current.values()) else
        'rejected' if any(p.get('state') == 'rejected' for p in current.values()) else
        package_completion if package_completion in {'outstanding', 'rejected', 'uncertain'} else
        'accepted' if any(p.get('state') == 'accepted' for p in current.values()) else
        'none')
    verification = data.get('verification') or {}
    bound = bool(identity and identity.operation_id == operation.id and verification.get('operation_id') == operation.id)
    if not verification.get('operation_id') and identity and identity.operation_id == operation.id:
        try:
            bound = datetime.fromisoformat(verification.get('checked_at', '')) >= operation.started_at
        except (ValueError, TypeError):
            bound = False  # historical verification is not current operation evidence
    stages = [key for key in ('identity', 'fields', 'media', 'memberships', 'attributes')
        if bound and verification.get(key) == 'verified']
    diagnostic = summary.get('diagnostic') or {}
    return {'action': action, 'package': package, 'package_attempted': bool(current),
        'historical_package_accepted': any(p.get('state') == 'accepted' and p.get('operation_id') != operation.id
            for p in data.get('package_assignments', {}).values()),
        'verified_stages': stages, 'readback_complete': len(stages) == 5,
        'stage': diagnostic.get('stage') or summary.get('stage') or data.get('stage'),
        'diagnostic': diagnostic}


def product_result(operation):
    from app.shopify_drafts import evidence
    scope = scope_of(operation)
    summary = scope.get("operation_summary", {})
    identity = ShopifyProductIdentity.query.filter_by(operation_id=operation.id).first()
    data = evidence(identity) if identity else {}
    plan = data.get("plan", {})
    facts = operation_facts(operation, identity, data)
    package_state = facts['package']
    product = db.session.get(Product, identity.product_id or scope.get("product_id")) if identity else db.session.get(Product, scope["product_id"]) if scope.get("product_id") else None
    if not product and not scope.get("title") and not plan.get("title"):
        return None  # taxonomy-only operations are not product publishing
    if operation.recovery_state not in (None, "none") and identity and identity.state not in {"processing", "attribute_review_required", "scoped_verified"}:
        outcome = "recovery_required"
    elif operation.status == "succeeded" and complete(identity, data):
        outcome = "shopify_accepted" if package_state == 'accepted' else "verified_success"
    elif (operation.status == 'succeeded' and scope.get('mode') == 'publication' and identity
          and identity.state == 'verified' and data.get('publication_update', {}).get('state') == 'verified'):
        outcome = 'verified_success'  # scope is explicitly status/channels, not renewed metadata
    elif package_state == 'rejected':
        outcome = 'failed'
    elif operation.status in {"failed", "interrupted"} and not data.get("completed_steps") and (not identity or identity.state == "failed_before_create" or summary.get("write_attempted") is False):
        outcome = "failed_before_write"
    else:
        outcome = "partial_completion"
    result = {"title": plan.get("title") or scope.get("title") or (product.title if product else None),
        "sku": identity.sku if identity else scope.get("sku") or (product.sku if product else "Unknown"),
        "operation": facts['action'],
        "outcome": outcome, "stage": facts['stage'],
        "verified_stages": facts['verified_stages'],
        "completed_at": operation.finished_at.isoformat() + "Z",
        "deferred": [str(v)[:300] for v in plan.get("blockers", [])[:5]],
        "reason": operation.error or data.get("error")}
    if package_state == 'accepted':
        result['evidence_note'] = 'Shopify accepted the saved-package input; independent package readback is unavailable. Detailed acknowledgement remains in the receipt.'
    elif package_state in {'rejected', 'outstanding', 'uncertain'}:
        result['deferred'].append('Saved-package assignment ' + package_state +
            ('; no assignment attempt or acknowledgement retained for this operation.' if not facts['package_attempted'] else '; inspect the exact variant and retained receipt.') + ' No automatic replay.')
    if facts['historical_package_accepted']:
        result['historical_evidence_note'] = 'Historical package acknowledgement retained; not an assignment attempted by this operation. Independent package readback unavailable.'
    from app.shopify_publication import complete as publication_complete
    publication=plan.get('publication') or {}
    if not publication_complete(data):
        result['deferred'] += (publication.get('blockers') or [publication.get('reason') or 'Reviewed availability remains unresolved.'])[:5]
    if plan.get("scope") == "inventory" or scope.get("scope") == "inventory":
        result["deferred"].append("Inventory-only scope: other managed fields remain unverified.")
    if scope.get('mode')=='publication':
        result['operation']='Publication updated'
        result['deferred'].append('Status/channel scope only; metadata verification is retained, not renewed.')
    if scope.get('mode') == 'package_correction':
        result['deferred'] = ['Package-only correction; previous managed-product verification is retained, not renewed.']
        if operation.status == 'succeeded' and package_state == 'accepted':
            result['outcome'] = 'shopify_accepted'
    if scope.get('mode') == 'customisations':
        result['operation'] = 'Customer configuration updated'
        result['deferred'].append('Configuration scope only; theme activation, cart/order acceptance and full product comparison remain separate.')
        if operation.status == 'succeeded' and data.get('customisation_update', {}).get('state') == 'verified' and data.get('storefront_configuration', {}).get('state') == 'verified' and identity.state == 'verified':
            result['outcome'] = 'verified_success'
    if scope.get('mode') in {'sale_activate','sale_end'}:
        result['operation']='Sale Activated' if scope['mode']=='sale_activate' else 'Sale Ended'
        result['sale_status']=('active' if data.get('sale_transition',{}).get('phase')=='activate' else 'completed') if outcome=='verified_success' else summary.get('sale_status') or ('Recovery Required' if outcome=='recovery_required' else 'Needs Attention')
    automatic = scope.get('automatic_publishing') or {}
    if automatic.get('trigger') in {'sale_activate', 'sale_end', 'release'}:
        result['operation'] = {'sale_activate': 'Sale Activated', 'sale_end': 'Sale Ended',
            'release': 'Scheduled Product Release'}[automatic['trigger']]
    elif automatic and scope.get('mode') == 'publication':
        result['operation'] = 'Changed to Draft' if data.get('observed_status') == 'DRAFT' else 'Publication updated'
    elif automatic.get('completion_of_creation'):
        result['operation'] = 'Created — processing readback completed'
    if outcome in {"verified_success", "shopify_accepted"}:
        result["shopify_status"] = data.get("observed_status")  # independently read, never intended status
        result.pop("reason", None)  # original uncertainty stays in history, not current-success warnings
    if 'identity' in facts['verified_stages']:
        result["variants"] = len(data["variant_maps"]) if data.get("kind") == "variable" and data.get("variant_maps") else 1 if data.get("variant_id") else None
    if 'media' in facts['verified_stages']:
        result["images"] = len(data.get("media", []))
        result["image_action"] = "Synchronised/retained" if result["operation"] == "Updated" else "Synchronised"
    domain, gid = (identity.store_domain, identity.shopify_product_id) if identity else (None, None)
    if 'identity' in facts['verified_stages'] and re.fullmatch(r"[a-z0-9][a-z0-9-]*\.myshopify\.com", domain or "") and re.fullmatch(r"gid://shopify/Product/[0-9]+", gid or ""):
        result["url"] = f"https://{domain}/admin/products/{gid.rsplit('/', 1)[-1]}"
    # Only allowlisted operational fields, never payloads/credentials/customer data.
    return {k: redact_diagnostic(v, limit=500) if isinstance(v, str) else v for k, v in result.items() if v is not None}


def aggregate(products):
    """Future multi-product envelope; no bulk execution is introduced."""
    if not 1 <= len(products) <= 25:
        raise ValueError("Notification summaries support 1–25 products.")
    return {"products": products, "attempted": len(products), **{
        name: sum(p["outcome"] == name for p in products) for name in
        ("verified_success", "shopify_accepted", "failed", "failed_before_write", "recovery_required", "partial_completion")}}


def enqueue(operation):
    """Caller commits this event with its authoritative terminal transition."""
    if operation.operation_type == 'shopify_status_refresh':
        return enqueue_refresh(operation)
    if operation.operation_type != "shopify_draft_publish" or read_only(operation):
        return None
    if scope_of(operation).get('mode') in {'sale_activate','sale_end'} and operation.status=='succeeded' and scope_of(operation).get('operation_summary',{}).get('write_attempted') is False:
        return None  # catch-up already matches: no invented "newly activated" event
    product = product_result(operation)
    if not product:
        return None
    scope = scope_of(operation)
    from app.automatic_publishing import policy
    authority = policy()
    notify_verified = bool(scope.get('automatic_publishing') or authority and authority.actor_id
        or scope.get('mode') == 'package_correction')
    if notify_verified:
        from app.publishing_events import record
        identity = ShopifyProductIdentity.query.filter_by(operation_id=operation.id).first()
        from app.shopify_drafts import evidence
        product_row = db.session.get(Product, scope.get('product_id') or identity.product_id) if scope.get('product_id') or identity else None
        product['changes'] = record(operation, product_row, identity, evidence(identity) if identity else {})
        product['trigger'] = scope.get('automatic_publishing', {}).get('trigger', 'manual_review')
        product['operation_reference'] = operation.id
    events = scope.setdefault(KEY, {})
    event = product["outcome"]
    if event in events:
        return None
    identity = ShopifyProductIdentity.query.filter_by(operation_id=operation.id).first()
    quiet = event in {'verified_success', 'shopify_accepted'} and not notify_verified or (
        event == 'partial_completion' and identity and identity.state in {'processing','uploading'})
    envelope = aggregate([product])
    envelope['notify_verified'] = notify_verified
    events[event] = {"version": 1, "event": event, "state": "suppressed" if quiet else "pending", "attempts": 0,
        "summary": envelope}
    operation.scope = json.dumps(scope, sort_keys=True)
    return None if quiet else event


def enqueue_refresh(operation):
    """Observe actionable conditions in the existing terminal receipt.

    Empty observations require conclusive comparison evidence. Failed/skipped
    inspections never resolve a product condition. The catalogue lease fences
    this transition; delivery uses the existing cross-worker CAS claim below.
    """
    from app.models import ShopifyProductComparison
    from app.shopify_drafts import digest
    scope = scope_of(operation)
    if 'action_observations' in scope:
        return None
    summary = scope.get('operation_summary') or {}
    namespace = summary.get('notification_namespace')
    if not namespace:
        return None  # old receipts are never backfilled or guessed
    observations, candidates = {}, {}
    for product_id in summary.get('checked_ids', []):
        product = db.session.get(Product, product_id)
        if not product:
            continue
        rows = ShopifyProductComparison.query.filter_by(source_identity=product.source_relpath).all()
        data = next((scope_data for r in rows if (scope_data := json.loads(r.summary_json)).get('config') == namespace), {})
        key = f'{namespace}:product:{product_id}'
        findings = [f for f in summary.get('findings', []) if f.get('product_id') == product_id and
            f.get('code') in {'publication_configuration', 'publication_intent', 'required_metadata', 'missing_images', 'gallery_bound'}]
        actionable = []
        for finding in findings:
            # Artwork/metadata prerequisites alert only for an authored publish
            # intent. A normal unpublished draft needs no merchant intervention.
            if finding['code'] in {'required_metadata', 'missing_images', 'gallery_bound'}:
                from app.taxonomy_assignments import product_document
                authored = product_document(product)
                if authored.get('shopify_status') != 'ACTIVE' and authored.get('live') is not True:
                    continue
            actionable.append({'code': finding['code'], 'cause': redact_diagnostic(finding['message'], limit=500),
                'entity': product.sku, 'severity': 'Action Required',
                'action': finding.get('action') or 'Open Product Editor and correct the publishing prerequisite; then refresh.',
                'path': f'/products/{product_id}'})
        if actionable:
            observations[key] = digest(actionable)
            candidates[key] = actionable
        elif data.get('read_complete') is True and not data.get('refresh_failure'):
            observations[key] = None
    errors = summary.get('errors') or []
    from app.operation_reporting import _scope_key
    execution_key = 'shopify:execution:' + _scope_key(operation)[0]
    if errors or operation.status in {'failed', 'interrupted'}:
        details = [{'code': 'inspection_failed', 'entity': str(e.get('product_id') or 'Shopify Status Refresh'),
            'cause': redact_diagnostic(e.get('message') or 'Required inspection did not complete.', limit=500),
            'severity': 'Error', 'action': 'Inspect the failed stage and connection before retrying.',
            'path': f'/operations/{operation.id}'} for e in errors[:25]]
        if not details:
            details = [{'code': 'inspection_failed', 'entity': 'Shopify Status Refresh',
                'cause': redact_diagnostic(operation.error or 'Required inspection did not complete.', limit=500),
                'severity': 'Error', 'action': 'Inspect the original receipt before retrying.', 'path': f'/operations/{operation.id}'}]
        # Receipt links are not part of a condition identity.
        observations[execution_key] = digest([{k:v for k,v in d.items() if k != 'path'} for d in details])
        candidates[execution_key] = details
    elif summary.get('execution_complete') is True:
        observations[execution_key] = None
    previous = {}
    for row in CatalogueOperation.query.filter_by(operation_type='shopify_status_refresh').filter(
            CatalogueOperation.id != operation.id).order_by(CatalogueOperation.finished_at.desc(), CatalogueOperation.id.desc()):
        for key, value in (scope_of(row).get('action_observations') or {}).items():
            if key in observations and key not in previous:
                previous[key] = value
        if len(previous) == len(observations):
            break
    changed = [detail for key, details in candidates.items() if observations[key] != previous.get(key) for detail in details]
    scope['action_observations'] = observations
    event = 'action_required'
    if changed:
        scope.setdefault(KEY, {})[event] = {'version': 1, 'event': event, 'state': 'pending',
            'attempts': 0, 'summary': {'issues': changed[:25], 'total': len(changed)}}
    operation.scope = json.dumps(scope, sort_keys=True)
    return event if changed else None


def deliver(operation_id, event, *, retry=False, acknowledge_uncertain=False):
    """One attempt, outside the publishing transaction. No ambiguous retries."""
    operation = db.session.get(CatalogueOperation, operation_id)
    if not operation:
        raise ValueError("Operation not found.")
    db.session.refresh(operation)
    before = operation.scope
    scope = scope_of(operation)
    notice = scope.get(KEY, {}).get(event)
    if not notice or operation.status in {"running", "pending"}:
        return False
    if notice["state"] == "sending":
        if now() - datetime.fromisoformat(notice["attempted_at"]) < timedelta(minutes=2):
            return False
        # The worker may have died after Discord accepted the request.
        notice.update(state="uncertain", result="Delivery worker stopped; acceptance is unknown.")
    if notice["state"] not in RETRYABLE or notice["state"] != "pending" and not retry:
        return False
    if notice["state"] == "uncertain" and not acknowledge_uncertain:
        raise ValueError("Acknowledge possible duplicate delivery before retrying an uncertain send.")
    claim = uuid.uuid4().hex
    notice.update(state="sending", claim=claim, attempted_at=now().isoformat(), attempts=notice["attempts"] + 1)
    encoded = json.dumps(scope, sort_keys=True)
    changed = db.session.execute(update(CatalogueOperation).where(CatalogueOperation.id == operation_id,
        CatalogueOperation.scope == before).values(scope=encoded), execution_options={"synchronize_session": False}).rowcount
    db.session.commit()  # durable claim BEFORE the external webhook; no DB lock held during delivery
    if changed != 1:
        return False
    from app.utils.discord import publishing_message, actionable_message
    try:
        ok, message = (actionable_message if event == 'action_required' else publishing_message)(notice["summary"])
    except Exception:
        ok, message = False, "uncertain delivery"
    db.session.refresh(operation)
    final_before = operation.scope
    final = scope_of(operation)
    saved = final[KEY][event]
    if saved.get("claim") != claim:
        return False
    saved.update(state="sent" if ok else "suppressed" if message == "suppressed" else "disabled" if message in {"disabled", "not configured", "invalid webhook configuration"} else "uncertain" if "uncertain" in message else "failed",
        result=redact_diagnostic(message, limit=240))
    saved.pop("claim", None)
    db.session.execute(update(CatalogueOperation).where(CatalogueOperation.id == operation_id,
        CatalogueOperation.scope == final_before).values(scope=json.dumps(final, sort_keys=True)), execution_options={"synchronize_session": False})
    db.session.commit()
    return ok


def settle(identity):
    """A later complete readback can resolve an original asynchronous write.

    Reconciliation itself creates no event. The original publishing transition
    is retained and superseded only after every required domain is verified.
    """
    from app.shopify_drafts import evidence
    operation = db.session.get(CatalogueOperation, identity.operation_id)
    if not operation or operation.status in {"running", "pending", "succeeded"} or read_only(operation) or not complete(identity, evidence(identity)):
        return
    scope = scope_of(operation)
    # Pre-milestone history is not backfilled into unsolicited notifications.
    if KEY not in scope:
        return
    scope["resolved_previous_outcome"] = {"status": operation.status, "recovery_state": operation.recovery_state,
        "finished_at": operation.finished_at.isoformat()}
    operation.scope = json.dumps(scope)
    operation.status, operation.recovery_state = "succeeded", "none"
    operation.products_attempted = max(1, operation.products_attempted or 0)
    operation.products_succeeded, operation.products_failed = 1, 0
    operation.finished_at = now()
    event = enqueue(operation)
    db.session.commit()
    if event:
        try:
            deliver(operation.id, event)
        except Exception:
            from flask import current_app
            db.session.rollback()
            current_app.logger.warning("Discord resolved publishing delivery remains pending; verification retained")


def events_view(operation):
    events = scope_of(operation).get(KEY, {})
    result = []
    for event, notice in events.items():
        state = notice["state"]
        if state == "sending" and now() - datetime.fromisoformat(notice["attempted_at"]) >= timedelta(minutes=2):
            state = "uncertain"
        result.append({"event": event, "state": state, "result": notice.get("result", ""),
            "retryable": state in RETRYABLE, "attempts": notice["attempts"]})
    return result


def retry_pending(*, limit=8):
    """Bounded safe delivery recovery; never resend an ambiguous webhook.

    Delivery CAS is still the only claim. Shopify verification/queue completion
    is independent of Discord availability. Known failures use durable backoff.
    """
    candidates = CatalogueOperation.query.filter(CatalogueOperation.finished_at.isnot(None),
        CatalogueOperation.scope.contains('"' + KEY + '"'),
        db.or_(CatalogueOperation.scope.contains('"state": "pending"'),
               CatalogueOperation.scope.contains('"state": "failed"'),
               CatalogueOperation.scope.contains('"state": "disabled"'))).order_by(
                   CatalogueOperation.finished_at.desc()).limit(50).all()
    attempted = 0
    for operation in candidates:
        for event, notice in scope_of(operation).get(KEY, {}).items():
            if attempted >= limit:
                return attempted
            if notice.get('state') not in {'pending', 'failed', 'disabled'} or notice.get('attempts', 0) >= 6:
                continue
            previous = notice.get('attempted_at')
            if previous and now() < datetime.fromisoformat(previous) + timedelta(
                    seconds=min(3600, 30 * 2 ** notice.get('attempts', 0))):
                continue
            deliver(operation.id, event, retry=True)
            attempted += 1
    return attempted
