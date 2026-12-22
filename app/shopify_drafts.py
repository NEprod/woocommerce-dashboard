"""Single Simple draft proof of concept, independent of Woo publishing."""
import hashlib
import base64
import copy
import io
import json
import os
import stat
import uuid
import zlib
from datetime import datetime, UTC
from decimal import Decimal, InvalidOperation
from pathlib import Path

from flask import current_app
from itsdangerous import URLSafeTimedSerializer, BadSignature
from PIL import Image, UnidentifiedImageError
from sqlalchemy import or_

from app import db
from app.commerce import catalogue_snapshot
from app.commerce_config import shopify_settings
from app.customisations import CustomisationDefinitionError
from app.catalogue_images import product_image_diagnostics, _source_context
from app.models import Product, ShopifyProductIdentity, CatalogueOperation
from app.shopify_connection import ShopifyAdapter, ShopifyConfiguration, ShopifyError, ShopifyReadinessFinding, _gid
from app.utils.operation_control import acquire_catalogue_operation, finish_catalogue_operation
from app import shopify_simple_fields as fields

MAX_IMAGE = 19_000_000  # Decimal bytes; below Shopify's 20 MB product-media ceiling.
MAX_UPLOAD_BYTES = 30 * 1024 * 1024  # A bounded upload slice, not the whole gallery.
MAX_IMAGE_PIXELS = 20_000_000
MAX_IMAGES = 250  # Complete Shopify image gallery; transport/evidence byte bounds still apply.
UPLOAD_BATCH = 20
MAX_EVIDENCE_BYTES = 1024 * 1024
SIMPLE_RESUME = "simple_resume"


def now():
    return datetime.now(UTC).replace(tzinfo=None)


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()


def configuration():
    settings = shopify_settings()
    return ShopifyConfiguration.from_settings(settings).validated()


def encode(evidence):
    # Keep the existing SQLite bound. Large, repeated reviewed plans are stored
    # losslessly, not truncated; hashes still bind the fully expanded evidence.
    value = json.dumps(evidence, sort_keys=True, ensure_ascii=False)
    raw = value.encode()
    if len(raw) > MAX_EVIDENCE_BYTES or evidence.get("version") != 1:
        raise ShopifyError("Review evidence exceeds the 1 MiB decoded safety bound; no write attempted. Administrator evidence review is required.")
    if len(raw) <= 65536:
        return value
    packed = json.dumps({"version":1,"encoding":"zlib-json-v1","sha256":hashlib.sha256(raw).hexdigest(),
        "bytes":len(raw),"content":base64.b64encode(zlib.compress(raw)).decode()}, sort_keys=True)
    if len(packed.encode()) > 65536:
        raise ShopifyError("Lossless review evidence exceeds the database storage bound; no write attempted. Administrator evidence review is required.")
    return packed


def evidence(row):
    try:
        result = json.loads(row.media_evidence_json)
        if not isinstance(result,dict):
            raise ValueError()
        if result.get("encoding") == "zlib-json-v1":
            size = result.get("bytes")
            if type(size) is not int or not 0 < size <= MAX_EVIDENCE_BYTES:
                raise ValueError()
            stream = zlib.decompressobj()
            raw = stream.decompress(base64.b64decode(result["content"], validate=True), size + 1)
            if (len(raw) != size or not stream.eof or stream.unused_data or stream.unconsumed_tail
                    or hashlib.sha256(raw).hexdigest() != result["sha256"]):
                raise ValueError()
            result = json.loads(raw)
            if not isinstance(result,dict):
                raise ValueError()
        if result["version"] != 1:
            raise ValueError()
        return result
    except (ValueError, KeyError, TypeError, zlib.error):
        raise ShopifyError("Draft identity evidence is invalid. Administrator recovery review is required.") from None


def source_bytes(product, reference):
    context = _source_context(product)
    if not context:
        raise ShopifyError("Catalogue source is unavailable; no upload is authorized.")
    root, folder, _ = context
    name = Path(str(reference)).name
    try:
        path = (root / reference).resolve(strict=True)
        path.relative_to(root)
        path.relative_to(folder)
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode):
                raise ValueError()
            if info.st_size > MAX_IMAGE:
                raise ShopifyReadinessFinding(f'Image "{name}" is {info.st_size:,} bytes; the TLC individual-file upload limit is {MAX_IMAGE:,} bytes (19 MB decimal). Batching cannot fix an oversized individual file; no image was changed.', code='image_size')
            content = stream.read(MAX_IMAGE + 1)
        if len(content) > MAX_IMAGE:
            raise ShopifyReadinessFinding(f'Image "{name}" supplied at least {len(content):,} bytes; the TLC individual-file upload limit is {MAX_IMAGE:,} bytes (19 MB decimal). No image was changed.', code='image_size')
        with Image.open(io.BytesIO(content)) as image:
            mime, suffixes = {"PNG": ("image/png", {".png"}), "JPEG": ("image/jpeg", {".jpg", ".jpeg"}),
                              "WEBP": ("image/webp", {".webp"})}[image.format]
            width, height = image.size
            if width * height > MAX_IMAGE_PIXELS or max(width, height) > 100 * min(width, height):
                raise ShopifyReadinessFinding(f'Image "{name}" is {width} × {height} pixels; the supported Shopify MediaImage API requires at most 20 megapixels and an aspect ratio within 100:1. No image was resized or compressed.', code='image_dimensions')
            image.verify()
        if path.suffix.lower() not in suffixes:
            raise ValueError()
        return content, path.name, mime
    except ShopifyError:
        raise
    except (OSError, ValueError, RuntimeError, KeyError, UnidentifiedImageError, Image.DecompressionBombError):
        raise ShopifyError(f'Image "{name}" is unavailable, unsafe, corrupt or has an unsupported/mismatched extension. Supported original formats: PNG, JPEG and WebP; no image was changed.') from None


def local_plan(product):
    if product.product_type == "variable":
        from app.shopify_variables import local_plan as variable_plan
        return variable_plan(product)
    return common_plan(product)


def common_plan(product, *, variable=False):
    try:
        snapshot = catalogue_snapshot(product)
    except ValueError as exc:
        raise ShopifyError(str(exc)) from None
    if (not variable and (snapshot.product_type != "simple" or snapshot.data["variations"])) or product.catalogue_status != "active":
        raise ShopifyError("M3A supports one active Simple product with no child variations only.")
    if not product.source_relpath or not snapshot.sku:
        raise ShopifyError("Stable scanned source identity and SKU are required.")
    authored = snapshot.data["authored"]
    from app.shopify_publication import intent
    from app.shopify_connection import ShopifyReadinessFinding
    try:
        publication_intent = intent(authored)
    except ShopifyError as exc:
        raise ShopifyReadinessFinding(str(exc), code='publication_intent') from None
    title = authored.get("title") or snapshot.data["title"]
    body = authored.get("description", snapshot.data["description"]) or ""
    if not isinstance(title, str) or not title.strip() or len(title) > 255 or not isinstance(body, str) or len(body.encode()) > 262144:
        raise ShopifyReadinessFinding("Review the title/description; titles must fit 255 characters and description HTML the 256 KiB transport safety budget.", code='required_metadata')
    try:
        price = Decimal(str(authored.get("price", snapshot.data["price"])))
        if not price.is_finite() or price < 0 or price != price.quantize(Decimal("0.01")):
            raise ValueError()
    except (InvalidOperation, ValueError):
        raise ShopifyReadinessFinding("A finite, nonnegative price with at most two decimal places is required.", code='required_metadata') from None
    diagnostics = product_image_diagnostics(product)
    if variable:
        from app.shopify_variables import gallery_diagnostics
        diagnostics = gallery_diagnostics(product, diagnostics)
    limit = MAX_IMAGES
    from app.shopify_connection import ShopifyReadinessFinding
    # Existing verified products may intentionally remove their final image.
    # The create path below still blocks creation without original artwork.
    if len(diagnostics) > limit:
        raise ShopifyReadinessFinding(f'Gallery exceeds the supported publication bound: {len(diagnostics)} images; limit {limit}. No images are truncated or removed.', code='gallery_bound')
    images = []
    for row in diagnostics:
        if not row["source_exists"] or not row["source_reference"]:
            raise ShopifyError("Every projected gallery image must resolve to an authorized catalogue source.")
        content, filename, mime = source_bytes(product, row["source_reference"])
        images.append({"source": row["source_reference"], "filename": filename, "extension": Path(filename).suffix,
                       "mime": mime, "size": len(content), "sha256": hashlib.sha256(content).hexdigest(),
                       "alt": row["alt_text"] or title, "position": row["position"]})
    plan = {"product_id": product.id, "source_identity": snapshot.stable_identity, "sku": snapshot.sku,
            "title": title, "description": body, "price": format(price, ".2f"), "status": "DRAFT", "images": images}
    plan["managed"], plan["warnings"] = fields.contract(snapshot, plan)
    plan["intent"] = publication_intent['status'].title()
    plan["blockers"] = []
    if publication_intent['status'] != 'DRAFT' or publication_intent['channels']:
        plan['warnings'].append('New products start as unpublished Drafts. Existing products include eligible reviewed status/channel changes; incomplete or blocked availability is explicitly deferred.')
    from app.shopify_taxonomy import fingerprint as taxonomy_fingerprint
    plan["taxonomy_fingerprint"] = taxonomy_fingerprint(product)
    plan["price"] = plan["managed"]["variant"]["price"]
    plan["unsupported"] = ["Storefront navigation publishing is deferred", "Customer-facing customisation",
        "Inventory quantities/locations",
        "Shopify saved-package assignment readback/clearing is unavailable; reviewed writes record acceptance only"]
    from app.shopify_products import source_fingerprint
    from app.inventory import product_bom
    production_layers = product_bom.authored(product)
    costs = product_bom.contract(product, production_layers)
    if costs:
        plan['production_costs'] = costs
    plan["workspace_source_fingerprint"] = source_fingerprint(product, images, production_costs=costs, production_layers=production_layers)
    from app.shopify_native_dimensions import desired
    plan["native_policy"] = desired(product)
    if plan["native_policy"]["enabled"]:
        plan["unsupported"] = [v for v in plan["unsupported"] if not v.startswith("Native Shopify Shipping/package")]
        plan["unsupported"].append("Shopify saved package presets / carrier labels")
    # Include resolved source/projection, not just the emitted subset, in freshness.
    plan["digest"] = digest({"plan": plan, "snapshot": dict(snapshot.data)})
    return plan


def serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="shopify-draft-preview-v1")


def matching_identity(store_id, product):
    # Read legacy domain-keyed rows without rewriting them. The verified Shop
    # GID, not a changeable endpoint, owns the duplicate-prevention boundary.
    rows = ShopifyProductIdentity.query.filter_by(store_id=store_id).filter(or_(
        ShopifyProductIdentity.product_id == product.id,
        ShopifyProductIdentity.source_identity == product.source_relpath)).limit(2).all()
    if len(rows) > 1:
        raise ShopifyError("Multiple retained Shopify identities require administrator review; another create is blocked.")
    if not rows and ShopifyProductIdentity.query.filter(or_(
            ShopifyProductIdentity.product_id == product.id,
            ShopifyProductIdentity.source_identity == product.source_relpath)).first():
        raise ShopifyError("Recovery required: this local product has a retained identity in another Shopify store. Restore that store; automatic copying/migration is not supported.")
    return rows[0] if rows else None


def require_absent_sku(adapter, config, sku):
    matches = adapter.find_sku(config, sku)
    if not isinstance(matches.get('nodes'), list) or matches.get('pageInfo', {}).get('hasNextPage') is not False:
        raise ShopifyError('Exact SKU discovery is incomplete. Another create is blocked; retry read-only discovery.')
    if matches['nodes']:
        from app.shopify_connection import ShopifyReadinessFinding
        raise ShopifyReadinessFinding('Existing Shopify SKU candidate found. Reconciliation review is required; never create a duplicate or adopt by title. First-time mapping without a retained identity needs a separately supported linking workflow.', code='reconciliation')


def preview(product, adapter=None, *, context=None, scope="full", settle_queue=True):
    started = now().isoformat()
    try:
        return _preview(product, adapter, context=context, scope=scope, started=started, settle_queue=settle_queue)
    except CustomisationDefinitionError as exc:
        from app.shopify_connection import ShopifyReadinessFinding
        from app.shopify_comparison import failed
        failed(product, str(exc), started=started)
        raise ShopifyReadinessFinding(str(exc), code='customisation_configuration') from None
    except ShopifyError as exc:
        from app.shopify_comparison import failed
        failed(product, str(exc), started=started)
        raise


def _preview(product, adapter=None, *, context=None, scope="full", started=None, settle_queue=True):
    if scope == 'customisations':
        from app.shopify_customisations import preview as customisation_preview
        return customisation_preview(product, adapter)
    if scope not in {"full","inventory"}:
        raise ShopifyError("Choose a supported review scope.")
    if product.product_type == "variable":
        from app.shopify_variables import preview as variable_preview
        return variable_preview(product, adapter, context=context, scope=scope, started=started)
    plan = local_plan(product)
    plan['comparison_started_at'] = started or now().isoformat()
    config = configuration()
    adapter = adapter or ShopifyAdapter()
    shop = context["shop"] if context and context["config"] == config.fingerprint() else adapter.test_connection(config)
    can_write = "write_products" in shop["scopes"]
    store_key = digest({"id": shop["shop_id"]})
    row = matching_identity(shop["shop_id"], product)
    from app.shopify_comparison import identity_revision
    plan['read_identity_digest'] = identity_revision(row)
    if scope == "inventory" and (not row or row.state not in {"verified","scoped_verified"}):
        raise ShopifyError("Inventory-only Review requires a trusted retained product; reconcile unresolved operations first.")
    plan["scope"] = scope
    if row and (row.source_identity!=product.source_relpath or row.sku!=product.sku):
        raise ShopifyError("Stable local source/SKU does not match its retained Shopify identity.")
    if row and row.state == "processing":
        # A known successful write with asynchronous media is not an uncertain
        # write. Finalize through the same complete retained-plan readback only.
        finalize_processing(row, adapter)
        if row.state == "processing":
            raise ShopifyError("Shopify media/order is still processing. Refresh status shortly; no retry or new upload is needed.")
    if row and evidence(row).get("native_dimensions", {}).get("state") in {"pending", "uncertain"}:
        raise ShopifyError("Recovery required for native packed dimensions. Open the native dimension review and reconcile using reads only; normal product/media verification is retained.")
    if row:
        from app.shopify_package_assignments import guard as package_guard
        retained = evidence(row)
        package_guard(retained)
        if scope == "full" and row.state == "creation_review_required" and retained.get("legacy_availability_readback"):
            return legacy_availability_preview(product, row, retained, plan, config, shop, adapter)
    from app.models import ShopifyProductComparison
    previous_comparison = ShopifyProductComparison.query.filter_by(store_id=shop["shop_id"], source_identity=product.source_relpath).first()
    if previous_comparison and json.loads(previous_comparison.summary_json).get("conflicting_changes"):
        plan["warnings"].append("Both local and Shopify data changed since the checkpoint. Inspect before/after values before replacing remote data.")
        plan["conflicting_changes"] = True
    from app.shopify_taxonomy import membership_plan
    plan["collections"], blockers, standard = ([],[],None) if scope == "inventory" else membership_plan(product, shop["shop_id"], row.shopify_product_id if row else None, config, adapter)
    plan["blockers"] += blockers
    if standard:
        plan["standard_category"] = adapter.standard_category(config, standard)
        plan["managed"]["product"]["category"] = standard
    else:
        plan["warnings"].append("Standard Shopify category is optional/unresolved; no category is inferred from TLC names.")
    plan["taxonomy_review_digest"] = digest({"collections": plan["collections"], "standard": standard})
    origin = plan["managed"]["variant"]["inventoryItem"].get("countryCodeOfOrigin")
    if origin and origin not in adapter.country_codes(config):
        raise ShopifyError("Country of origin is not supported by Shopify's current CountryCode contract.")
    if row and row.state not in {"failed_before_create", "remote_deleted"} and not upload_pending(row):
        if row.state not in {"verified","attribute_review_required","creation_review_required","scoped_verified"} or row.verification_state not in {"verified","base_verified","inventory_verified"}:
            raise ShopifyError(f"Recovery required for Shopify identity {row.id} ({row.state}). Reconcile its retained operation before any write; another create is blocked.")
        result, token = update_preview(product, row, plan, config, shop, adapter)
        from app.shopify_native_dimensions import attach_review
        if scope == "inventory":
            from app.shopify_inventory_review import restrict
            restrict(result)
            result["native"] = {"enabled":False,"classification":"deferred","reason":"Native measurements are outside inventory-only policy correction."}
        else:
            attach_review(product, result, row, config, shop, adapter)
            from app.shopify_dimension_metadata import attach as attach_dimensions
            attach_dimensions(result, config, shop, adapter)
            from app.shopify_eu_identifier import attach as attach_eu_identifier
            attach_eu_identifier(product, result, config, shop, adapter)
            from app.shopify_item_cost import attach as attach_item_cost
            attach_item_cost(result, config, shop, adapter)
            if any(f['changed'] for f in result['fields']):
                result['classification'] = 'update'
            from app.shopify_optional_packages import attach as attach_packages
            attach_packages(product, result, row, config, shop)
            from app.shopify_publication import annotate
            if row.state == "creation_review_required":
                result["warnings"].append("Finish the remaining reviewed work on the retained Shopify Draft. Availability is deferred until a separate review after verification. No new product or image upload.")
            else:
                annotate(product,result,row,config,shop,adapter)
        if result["classification"] == "update":
            mode = SIMPLE_RESUME if row.state == "creation_review_required" else "update"
            token = serializer().dumps({"mode": mode, "scope":scope, **{key: result[key] for key in (
                "product_id", "digest", "identity_id", "remote_id", "store_id", "domain", "config_digest",
                "remote_digest", "identity_digest", "taxonomy_review_digest", "handle")}})
        if result["classification"] == "update" and not can_write:
            result["blockers"].append("Missing write_products; read-only comparison is available, writes are blocked.")
        if row.state=="attribute_review_required" and result["classification"]=="no_change":
            result["blockers"].append("Remaining attributes now match; complete read-only identity reconciliation before claiming final publishing verification.")
        elif row.state == "creation_review_required" and result["classification"] == "no_change":
            result["blockers"].append("No reviewed changes remain; complete read-only identity reconciliation before claiming final publishing verification.")
        from app.shopify_comparison import record
        record(product, result, row, settle_queue=settle_queue)
        from app.shopify_publication import has_reviewed_changes
        return result, token if not result["blockers"] and (scope=='inventory' or has_reviewed_changes(result)) else None
    require_absent_sku(adapter, config, plan["sku"])
    if not plan["images"]:
        plan["blockers"].append("New Shopify products require original catalogue artwork.")
    plan.update(store_key=store_key, store_id=shop["shop_id"], domain=config.domain,
                config_digest=config.fingerprint(),
                nonce=evidence(row)['plan']['nonce'] if upload_pending(row) else uuid.uuid4().hex)
    from app.shopify_handles import prepare as prepare_handle
    prepare_handle(plan,config,adapter,retained=evidence(row)['plan']['handle'] if upload_pending(row) else None)
    plan["classification"] = "create"
    if not can_write:
        plan["blockers"].append("Missing write_products; read-only comparison is available, writes are blocked.")
    plan["fields"] = [{"field": key, "before": None, "after": value, "changed": value is not None}
        for key, value in plan["managed"]["product"].items()]
    plan["fields"] += [{"field": key, "before": None, "after": value, "changed": value is not None}
        for key, value in plan["managed"]["variant"].items()]
    from app.shopify_customisations import attach as attach_customisations
    attach_customisations(product, plan, config, shop, adapter)
    from app.shopify_attributes import attach
    attach(product, plan, config, shop, adapter)
    from app.shopify_dimension_metadata import attach as attach_dimensions
    attach_dimensions(plan, config, shop, adapter)
    from app.shopify_eu_identifier import attach as attach_eu_identifier
    attach_eu_identifier(product, plan, config, shop, adapter)
    from app.shopify_item_cost import attach as attach_item_cost
    attach_item_cost(plan, config, shop, adapter)
    from app.shopify_optional_packages import attach as attach_packages
    attach_packages(product, plan, None, config, shop)
    from app.shopify_native_dimensions import attach_review
    attach_review(product, plan, None, config, shop, adapter)
    from app.shopify_publication import annotate
    annotate(product,plan,None,config,shop,adapter)
    from app.shopify_customisations import reserve as customisation_reserve
    encode({"version": 1, "plan": plan, 'storefront_configuration':customisation_reserve(plan), "reserve": "x" * 12000})
    token = serializer().dumps({k: plan[k] for k in ("product_id", "digest", "store_id", "store_key", "domain", "config_digest", "nonce", "handle", "taxonomy_review_digest")})
    from app.shopify_comparison import record
    record(product, plan, row)
    return plan, token if not plan["blockers"] else None


def save(row, data, state=None):
    from app.shopify_capacity import guard_owner
    guard_owner()
    from flask import has_request_context,g
    if has_request_context() and g.get("shopify_request_summary"):
        data["api_requests"]=g.shopify_request_summary
    encoded = encode(data)
    from app.shopify_capacity import fence_owner
    fence_owner()
    from app.publishing_progress import capture
    capture(row,data)
    row.media_evidence_json = encoded
    if state:
        row.state = state
        if state in {"uncertain", "failed_before_create"}:
            row.verification_state = "unverified"
    row.updated_at = now()
    from app.catalogue_views import invalidate as invalidate_view
    invalidate_view(product_id=row.product_id)
    db.session.commit()


def completed_step(row,data,stage):
    steps=data.setdefault("completed_steps",[])
    if stage not in steps: steps.append(stage)
    save(row,data)


def payload_result(data, name):
    payload = data.get(name)
    if not isinstance(payload, dict):
        raise ShopifyError("Shopify returned incomplete mutation evidence; reconcile before any retry.")
    if payload.get("userErrors"):
        raise ShopifyError(f"Shopify rejected fields at {name}. Inspect permissions/product constraints in Shopify Admin; earlier successful steps remain recorded.")
    return payload


def upload_batch(images, *, count=UPLOAD_BATCH, byte_limit=MAX_UPLOAD_BYTES):
    """Ordered prefix bounded by both file count and original bytes, never resized."""
    batch, size = [], 0
    for image in images:
        amount = image.get('size')
        if type(amount) is not int or not 0 < amount <= MAX_IMAGE:
            raise ShopifyReadinessFinding(f'Image "{image.get("filename", "Unknown image")}" has individual-file size {amount!r} bytes; the permitted maximum is {MAX_IMAGE:,} bytes. Rebuild the review from its original file.', code='image_size')
        if len(batch) >= count or size + amount > byte_limit:
            break
        batch.append(image)
        size += amount
    return batch


def stage_gallery(adapter, config, images):
    """Bounded staging batches, one complete ordered creation input; no truncation."""
    targets = []
    offset = 0
    while offset < len(images):
        batch = upload_batch(images[offset:])
        stage = payload_result(adapter.stage_images(config, batch), 'stagedUploadsCreate')
        part = stage.get('stagedTargets')
        if not isinstance(part, list) or len(part) != len(batch):
            raise ShopifyError('Incomplete staged image batch. Product creation was not attempted.')
        targets.extend(part)
        offset += len(batch)
    return targets


class GalleryPending(ShopifyError):
    """Known acknowledged pre-create uploads, intentionally yielding a slice."""


def upload_pending(row):
    if not row or row.state != 'uploading' or row.shopify_product_id:
        return False
    data = evidence(row)
    plan = data.get('plan') or {}
    uploads = data.get('upload_inputs')
    return (data.get('create_attempted') is False and isinstance(uploads, list)
        and not data.get('dispatch')
        and 0 <= len(uploads) <= len(plan.get('images', [])) and plan.get('digest') == row.reviewed_digest
        and data.get('upload_attempt', {}).get('state') != 'pending'
        and all(isinstance(u, dict) and u.get('source') == image['source'] and u.get('sha256') == image['sha256']
                and isinstance(u.get('input'), dict) for u, image in zip(uploads, plan['images'])))


def upload_gallery(product, row, data, plan, config, adapter):
    """Resume acknowledged staged resources; never resend a completed upload.

    Only resource URLs (not signed upload parameters) persist. A timeout is not
    an acknowledgement and never becomes this safe continuation state.
    """
    from app.shopify_capacity import RequestNotSent, background
    from time import monotonic
    uploads = data.setdefault('upload_inputs', [])
    if data.get('upload_no_progress', 0) >= 3:
        raise ShopifyError('Gallery upload could not make progress within three bounded slices. Inspect its receipt and API capacity before retrying; no product Create was attempted.')
    data['upload_start_count'] = len(uploads)
    for saved, image in zip(uploads, plan['images']):
        if saved.get('source') != image['source'] or saved.get('sha256') != image['sha256']:
            raise ShopifyError('Retained upload belongs to different original artwork. No staged resource was reused.')
    if len(uploads) > len(plan['images']):
        raise ShopifyError('Retained upload count conflicts with the reviewed complete gallery.')
    completed, completed_bytes = 0, 0
    batches=[];offset=0
    while offset<len(plan['images']):
        part=upload_batch(plan['images'][offset:]);offset+=len(part);batches.append(offset)
    data['upload_batch_total']=len(batches)
    while len(uploads) < len(plan['images']):
        budget = background()
        if completed >= UPLOAD_BATCH or budget and (budget['remaining'] < 4 or budget['deadline']-monotonic() < 35):
            raise GalleryPending('Acknowledged image uploads retained; next bounded slice continues without re-uploading.')
        batch = upload_batch(plan['images'][len(uploads):], count=UPLOAD_BATCH-completed,
                             byte_limit=MAX_UPLOAD_BYTES-completed_bytes)
        if not batch:
            raise GalleryPending('The 30 MiB upload-slice budget is reached; acknowledged originals are retained for the next bounded slice.')
        number=next(i+1 for i,end in enumerate(batches) if end>len(uploads))
        batch=batch[:batches[number-1]-len(uploads)]
        data.update(upload_batch_number=number,stage='upload_batch_prepared')
        save(row,data)
        if data.get('continuation'):
            data['dispatch']='upload_targets';save(row,data)
        try:
            targets = stage_gallery(adapter, config, batch)
        except RequestNotSent:
            if data.get('continuation'):
                data.pop('dispatch');save(row,data)
            raise
        data.pop('dispatch',None)
        data['stage']='upload_batch_started';save(row,data)
        used = {u['input']['originalSource'] for u in uploads}
        resources = [t.get('resourceUrl') for t in targets if isinstance(t,dict)]
        if len(resources) != len(batch) or len(set(resources)) != len(resources) or used.intersection(resources):
            raise ShopifyError('Staged image resource identities are duplicated/incomplete; no product Create attempted.')
        for image, target in zip(batch, targets):
            budget = background()
            if budget and (budget['remaining'] < 3 or budget['deadline']-monotonic() < 35):
                raise GalleryPending('Acknowledged image uploads retained for the next bounded slice.')
            content, filename, _ = source_bytes(product, image['source'])
            if len(content) != image['size'] or hashlib.sha256(content).hexdigest() != image['sha256']:
                raise ShopifyError('Original image changed since review; no product Create attempted.')
            # Durable before the binary request. If interrupted here, this is
            # NOT a known completed upload and requires explicit review.
            data['upload_attempt'] = {'source': image['source'], 'state': 'pending'}
            save(row, data)
            try:
                adapter.upload_image(config, target, image, content)
            except RequestNotSent:
                if data.get('continuation'):
                    data.pop('upload_attempt');save(row,data)
                raise
            value = {'originalSource': target['resourceUrl'], 'mediaContentType': 'IMAGE', 'alt': image['alt']}
            uploads.append({'source': image['source'], 'sha256': image['sha256'], 'input': value})
            data['media'].append({'source': image['source'], 'filename': filename, 'sha256': image['sha256'], 'upload': 'completed'})
            data['upload_attempt'] = {'source': image['source'], 'state': 'completed'}
            data['last_upload_ack_at']=now().isoformat()+'Z'
            if len(uploads)==batches[number-1]:data['stage']='batch_acknowledged'
            completed += 1
            completed_bytes += len(content)
            save(row, data)
    return [u['input'] for u in uploads]


def confirm(token, acknowledged, adapter=None, *, expected_product_id=None):
    if not acknowledged:
        raise ShopifyError("Explicit draft creation acknowledgement is required.")
    try:
        reviewed = serializer().loads(token, max_age=900)
    except BadSignature:
        raise ShopifyError("Draft Preview expired or is invalid. Generate a fresh Preview.") from None
    return execute_reviewed(reviewed, adapter, expected_product_id=expected_product_id)


def execute_reviewed(reviewed, adapter=None, *, expected_product_id=None):
    """Shared executor, not an HTTP approval endpoint.

    Manual callers arrive only after confirm's signature/acknowledgement gate.
    Automatic callers require a separately persisted, fenced publishing grant.
    Neither path skips source/digest, identity, reservation or readback checks.
    """
    if expected_product_id is not None and reviewed.get("product_id") != expected_product_id:
        raise ShopifyError("Reviewed product does not match this Products workspace. Open its own review; no write occurred.")
    if reviewed.get('mode') == 'package_correction':
        from app.shopify_package_assignments import correction_confirm
        return correction_confirm(reviewed, adapter)
    if reviewed.get('mode') == 'customisations':
        from app.shopify_customisations import confirm as customisation_confirm
        return customisation_confirm(reviewed, adapter)
    if reviewed.get("scope") == "inventory":
        from app.shopify_inventory_review import confirm as inventory_confirm
        return inventory_confirm(reviewed,adapter)
    if reviewed.get('mode') == 'publication':
        from app.shopify_publication import confirm as publication_confirm
        return publication_confirm(reviewed,adapter)
    if reviewed.get("mode") in {"variable","variable_resume"}:
        from app.shopify_variables import confirm as variable_confirm
        return variable_confirm(reviewed, adapter)
    if reviewed.get("mode") in {"update", SIMPLE_RESUME}:
        return confirm_update(reviewed, adapter)
    product = db.session.get(Product, reviewed["product_id"])
    if not product:
        raise ShopifyError("Local product is unavailable. Generate a fresh Preview.")
    plan = local_plan(product)
    if plan["blockers"]:
        raise ShopifyError("Local product validation blockers remain. Resolve them and build a fresh reviewed plan.")
    config = configuration()
    adapter = adapter or ShopifyAdapter()
    shop = adapter.test_connection(config)
    origin = plan["managed"]["variant"]["inventoryItem"].get("countryCodeOfOrigin")
    if origin and origin not in adapter.country_codes(config):
        raise ShopifyError("Country of origin is unsupported; generate a fresh Preview.")
    if (plan["digest"] != reviewed["digest"] or shop["shop_id"] != reviewed["store_id"]
            or config.domain != reviewed["domain"] or "write_products" not in shop["scopes"]
            or config.fingerprint() != reviewed["config_digest"]):
        raise ShopifyError("Source, image bytes, credentials or store changed. Generate a fresh Preview.")
    plan.update({k: reviewed[k] for k in ("store_key", "store_id", "domain", "nonce")})
    plan.update(config_digest=reviewed["config_digest"], classification="create")
    from app.shopify_taxonomy import membership_plan
    plan["collections"], blockers, standard = membership_plan(product, shop["shop_id"], None, config, adapter)
    if blockers:
        raise ShopifyError("Collection mappings are unresolved. Review again after resolving mappings.")
    if standard:
        plan["managed"]["product"]["category"] = adapter.standard_category(config, standard)["id"]
    plan["taxonomy_review_digest"] = digest({"collections": plan["collections"], "standard": standard})
    plan["fields"] = []
    from app.shopify_customisations import attach as attach_customisations
    attach_customisations(product, plan, config, shop, adapter)
    from app.shopify_attributes import attach
    attach(product, plan, config, shop, adapter)
    if plan["blockers"]:
        raise ShopifyError("Required attribute/intent prerequisites are unresolved; rebuild Review.")
    from app.shopify_dimension_metadata import attach as attach_dimensions
    attach_dimensions(plan, config, shop, adapter)
    from app.shopify_eu_identifier import attach as attach_eu_identifier
    attach_eu_identifier(product, plan, config, shop, adapter)
    from app.shopify_item_cost import attach as attach_item_cost
    attach_item_cost(plan, config, shop, adapter)
    if (plan.get('eu_identifier') or plan.get('production_costs')) and plan['blockers']:
        raise ShopifyError('; '.join(plan['blockers']))
    from app.shopify_optional_packages import attach as attach_packages
    attach_packages(product, plan, None, config, shop)
    from app.shopify_native_dimensions import attach_review
    attach_review(product, plan, None, config, shop, adapter)
    from app.shopify_publication import annotate
    annotate(product,plan,None,config,shop,adapter)
    if plan["taxonomy_review_digest"] != reviewed.get("taxonomy_review_digest"):
        raise ShopifyError("Collection mapping/membership changed after review. Review again.")
    from app.shopify_handles import prepare as prepare_handle
    retained=matching_identity(shop['shop_id'],product)
    if retained and retained.state not in {'failed_before_create','remote_deleted'} and not upload_pending(retained):
        raise ShopifyError('A prior Shopify attempt exists. Reconcile its identity; no duplicate creation is allowed.')
    prepare_handle(plan,config,adapter,retained=evidence(retained)['plan']['handle'] if upload_pending(retained) else None)
    if plan['handle'] != reviewed.get('handle'):
        raise ShopifyError('URL handle availability changed after Review. Generate a fresh Preview; no create occurred.')
    lease = acquire_catalogue_operation("shopify_draft_publish", {"product_id": product.id, "sku": product.sku, "store_id": shop["shop_id"]})
    row = None
    try:
        row = matching_identity(plan["store_id"], product)
        if row and row.state not in {"failed_before_create", "remote_deleted"} and not upload_pending(row):
            raise ShopifyError("A prior Shopify attempt exists. Reconcile its identity; no duplicate creation is allowed.")
        require_absent_sku(adapter, config, plan["sku"])
        if upload_pending(row):
            data = evidence(row)
            if data['plan']['digest'] != plan['digest'] or data['plan'].get('config_digest') != config.fingerprint():
                raise ShopifyError('Incomplete upload source/configuration changed. Inspect its retained receipt; no product Create attempted.')
            data['plan'] = plan
        else:
            data = {"version": 1, "plan": plan, "stage": "pending", "create_attempted": False, "media": []}
        if row and row.state == "remote_deleted":
            data["history_operation"] = evidence(row).get("history_operation")
        if row is None:
            row = ShopifyProductIdentity(product_id=product.id, source_identity=plan["source_identity"], sku=plan["sku"],
                store_key=plan["store_key"], store_id=plan["store_id"], store_domain=config.domain,
                reviewed_digest=plan["digest"], operation_id=lease.id, state="pending", verification_state="unverified",
                media_evidence_json=encode(data))
            db.session.add(row)
        else:
            if row.product_id is None:
                row.product_id=product.id  # reviewed stable source/SKU, not a remote-ID adoption
            row.operation_id, row.reviewed_digest, row.verification_state = lease.id, plan["digest"], "unverified"
        from app.shopify_continuation import begin
        begin(row,data,'simple_create',commit=False)
        save(row, data, "pending")  # Uniqueness and the checkpoint share this commit.
        from app.shopify_comparison import invalidate
        invalidate(row.store_id, row.source_identity)
    except Exception as exc:
        db.session.rollback()
        from app.shopify_capacity import BackgroundYield
        if isinstance(exc,BackgroundYield):
            raise  # No remote mutation takes place in the identity reservation block.
        message = str(exc) if isinstance(exc, ShopifyError) else "Shopify identity is reserved. Review its retained attempt before creating another draft."
        finish_catalogue_operation(lease.id, status="failed", error=message)
        raise ShopifyError(message) from None
    try:
        return run_simple_checkpoint(row,data,config,adapter,updating=False)
    except GalleryPending as exc:
        if data.get('continuation'):
            defer_upload(row,data,exc)
        data['upload_no_progress'] = data.get('upload_no_progress',0)+1 if len(data.get('upload_inputs',[]))==data.get('upload_start_count') else 0
        data.update(stage='gallery_uploading', error=None)
        save(row, data, 'uploading')
        finish_catalogue_operation(lease.id,status='partial',recovery_state='none',products_attempted=1,
            operation_summary={'identity_id':row.id,'stage':'gallery_uploading','create_attempted':False,
                'uploads_acknowledged':len(data.get('upload_inputs',[])),'images':len(plan['images'])})
        return row
    except Exception as exc:
        # Raw transport exceptions/payloads must never leak tokens or signed targets.
        db.session.rollback()
        row = db.session.get(ShopifyProductIdentity, row.id)
        from app.shopify_capacity import BackgroundYield
        from app.shopify_continuation import defer_read_failure, pending
        from app.shopify_registration_checkpoint import pending as registration_pending
        if isinstance(exc, BackgroundYield) and (pending(row) or registration_pending(row)):
            raise
        defer_read_failure(row,exc)
        data = evidence(row)
        message = str(exc) if isinstance(exc, ShopifyError) else "Draft execution failed unexpectedly. Retained identity requires explicit reconciliation."
        data["error"] = message
        diagnostic = failure_diagnostic(exc, getattr(exc,'finalisation_stage',None) or data.get('stage'), lease.id)
        unacknowledged = bool(data.get('dispatch') or data.get('upload_attempt',{}).get('state')=='pending')
        if unacknowledged:
            diagnostic['mutation_outcome']='unacknowledged'
        data['failure_diagnostic'] = diagnostic
        # Preserve the legacy request's staged-only failure policy. The worker
        # has a durable continuation and must not make this upload replayable.
        needs_recovery = data['create_attempted'] or (data.get('continuation') and unacknowledged)
        data['stage'] = 'recovery_required' if needs_recovery else 'failed_before_create'
        save(row, data, 'uncertain' if needs_recovery else 'failed_before_create')
        finish_catalogue_operation(lease.id, status='partial' if needs_recovery else 'failed', products_attempted=1,
            products_failed=1, error=message, recovery_state='review_required' if needs_recovery else 'none',
            operation_summary={"identity_id": row.id, "stage": diagnostic['stage'], "state": row.state,
                "create_attempted": data["create_attempted"], "diagnostic": diagnostic})
        return row


def run_simple_checkpoint(row,data,config,adapter,*,updating):
    from app.shopify_continuation import effect
    from app.shopify_taxonomy import join_reviewed
    plan = data['plan']
    completed = data.setdefault('completed_steps', [])
    product = db.session.get(Product,row.product_id)
    if data.get('legacy_availability_completion') == row.operation_id:
        from app.shopify_publication import apply_reviewed, complete, discovered, read
        def availability():
            reviewed = plan['publication']
            if not data.get('publication_update', {}).get('completed'):
                shop = adapter.test_connection(config)
                if (shop['shop_id'] != row.store_id or discovered(adapter, config, shop) != reviewed['channels']
                        or read(row, data, adapter, config) != reviewed['observed']):
                    raise ShopifyError('Channel evidence changed after the availability review. No write is authorised.')
            apply_reviewed(row, data, config, adapter)
        run_phase(row,data,'availability',availability)
        run_phase(row,data,'availability_content_readback',lambda:apply_simple_readback(
            row,data,adapter.read_simple(config,row.shopify_product_id,plan['managed']['namespace']),adapter))
        if not complete(data) or row.state!='verified':
            raise ShopifyError('Retained Draft availability was not completely verified.')
        # The retained (old) content established safe recovery, not equality
        # with today's source. Refresh the actual pending changes separately.
        try:
            preview(product, adapter, settle_queue=False)
        except ShopifyError:
            pass  # Missing unrelated comparison evidence cannot undo verified availability.
        _release_legacy_availability_hold(row, data)
        finish_catalogue_operation(row.operation_id,status='succeeded',recovery_state='none',products_attempted=1,products_succeeded=1,
            operation_summary={'identity_id':row.id,'mode':'update','stage':'verified','scope':'availability_only'})
        return row
    if not updating and 'product_create' not in completed:
        if data.get('continuation') and row.state != 'pending':
            save(row,data,'pending')  # staged-upload transport expects a reserved, uncreated identity
        data['stage'] = 'staged_uploads'
        media_inputs = upload_gallery(product,row,data,plan,config,adapter)
        completed_step(row,data,'staged_uploads')
        completed_step(row,data,'original_image_uploads')
        require_absent_sku(adapter,config,plan['sku'])
        if local_plan(product)['digest'] != plan['digest']:
            raise ShopifyError('Local product changed during uploads; no product Create attempted.')
        if data.get('create_attempted') and row.shopify_product_id:
            raise ShopifyError('Retained Create identity is not fully acknowledged; no Create replay.')
        product_input = dict(plan['managed']['product'],status='DRAFT',handle=plan['handle'])
        product_input['metafields'] = [
            {'namespace':'tlc_dashboard','key':'publish_attempt','type':'single_line_text_field','value':plan['nonce']},
            *product_input.get('metafields', [])]

        def accept(result):
            created = payload_result(result,'productCreate').get('product') or {}
            variants = (created.get('variants') or {}).get('nodes', [])
            if len(variants) != 1:
                raise ShopifyError('Created draft did not return exactly one Simple variant; no Create replay.')
            row.shopify_product_id = _gid(created.get('id'),'Product')
            data['created_media'] = (created.get('media') or {}).get('nodes', [])
            data['variant_id'] = _gid(variants[0].get('id'),'ProductVariant')
            row.state = 'created'

        data.update(stage='product_create', create_attempted=True)
        effect(row,data,'product_create',lambda:adapter.create_draft(config,product_input,media_inputs),accept,state='creating')
    if not updating and 'variant_update' not in completed:
        data['stage'] = 'variant_update'
        effect(row,data,'variant_update',lambda:adapter.update_simple_variant(config,row.shopify_product_id,
            {'id':data['variant_id'], **plan['managed']['variant']}),
            lambda result:payload_result(result,'productVariantsBulkUpdate'))
    if updating:
        product_input, variant_input = update_inputs(plan)
        actions = plan['media_actions']
        steps = [
            ('product_update', len(product_input)>1, lambda:adapter.update_simple_product(config,product_input), 'productUpdate'),
            ('variant_update', len(variant_input)>1, lambda:adapter.update_simple_variant(config,row.shopify_product_id,variant_input), 'productVariantsBulkUpdate'),
            ('media_alt', actions['alt'], lambda:adapter.update_media_alt(config,actions['alt']), 'fileUpdate')]
        for stage, needed, call, payload in steps:
            if not needed or stage in completed:
                continue
            if local_plan(product)['digest'] != plan['digest'] or configuration().fingerprint() != plan['config_digest']:
                raise ShopifyError('Local source/configuration changed during execution. Review retained evidence before any further write.')
            data.update(stage=stage,update_attempted=True)

            def accept(result):
                if payload == 'productReorderMedia' and (result.get(payload) or {}).get('mediaUserErrors'):
                    raise ShopifyError('Shopify rejected gallery order; inspect the retained review.')
                result = payload_result(result,payload)
                if payload == 'productReorderMedia':
                    data['reorder_job'] = _gid((result.get('job') or {}).get('id'),'Job')

            effect(row,data,stage,call,accept,state='updating')
        if actions['add'] or actions['retire']:
            from app.shopify_media_update import prepare, retire, update_simple_association
            if local_plan(product)['digest'] != plan['digest'] or configuration().fingerprint() != plan['config_digest']:
                raise ShopifyError('Local source/configuration changed before media execution.')
            resolved = prepare(row,data,product,config,adapter)
            update_simple_association(row,data,config,adapter,resolved)
            retire(row,data,config,adapter,resolved)
        if actions['reorder'] and actions['ids'] and 'media_order' not in completed:
            if local_plan(product)['digest'] != plan['digest'] or configuration().fingerprint() != plan['config_digest']:
                raise ShopifyError('Local source/configuration changed before media order.')
            data.update(stage='media_order',update_attempted=True)
            def accept_order(result):
                payload = result.get('productReorderMedia') or {}
                if payload.get('mediaUserErrors'):
                    raise ShopifyError('Shopify rejected gallery order; inspect the retained review.')
                data['reorder_job'] = _gid((payload.get('job') or {}).get('id'),'Job')
            effect(row,data,'media_order',lambda:adapter.reorder_media(config,row.shopify_product_id,actions['ids']),accept_order,state='updating')
    join_reviewed(row,data,config,adapter)
    return finish_registration_tail(row,data,config,adapter,updating=updating)


def defer_upload(row,data,exc):
    from app.shopify_capacity import BackgroundYield
    data['upload_no_progress'] = data.get('upload_no_progress',0)+1 if len(data.get('upload_inputs',[]))==data.get('upload_start_count') else 0
    data.update(stage='gallery_uploading',error=None)
    save(row,data,'uploading')
    raise BackgroundYield(str(exc),code='upload_slice') from None


def failure_diagnostic(error, stage, operation_id):
    """Retain structural context, never arbitrary exception payloads/SQL/URLs."""
    from app.shopify_capacity import BackgroundYield
    from app.utils.redaction import redact_diagnostic
    reasons = {KeyError: 'Required internal state key is missing.',
        ValueError: 'Internal value validation failed.', TypeError: 'Internal state has an unexpected type.',
        TimeoutError: 'An execution step timed out.', OSError: 'An operating-system or transport step failed.'}
    reason = next((message for kind, message in reasons.items() if isinstance(error, kind)),
        'Unexpected internal exception; inspect the retained operation stage. No retry authorised.')
    if isinstance(error, (ShopifyError, BackgroundYield)):
        reason = 'Shopify request or verification rejected the execution step.' if isinstance(error, ShopifyError) else 'Worker ownership, capacity or bounded execution deferred this step.'
    if isinstance(error, KeyError) and error.args and isinstance(error.args[0], str) and error.args[0] in {
            'config_digest', 'digest', 'inventory_id', 'variant_id', 'shipping_package_id', 'native', 'plan'}:
        reason += ' Key: ' + error.args[0]
    category = 'BackgroundYield' if isinstance(error, BackgroundYield) else type(error).__name__
    diagnostic = {'operation_id': operation_id, 'category': redact_diagnostic(category, limit=80),
        'stage': redact_diagnostic(stage or 'unknown', limit=100), 'reason': reason}
    from app.shopify_capacity import diagnostic as yield_diagnostic
    if isinstance(error, BackgroundYield):
        diagnostic.update(yield_diagnostic(error))
    elif isinstance(error,ShopifyError) and error.category in {'network','rate_limited','authentication','access_denied','schema','invalid_response'}:
        diagnostic['api_failure'] = error.category
    return diagnostic


def finish_registration_tail(row,data,config,adapter,*,updating):
    """Finish Simple publication without replaying its product/media/variant prefix."""
    plan=data['plan']
    from app.shopify_registration_checkpoint import apply
    apply(row,data,config,adapter,'simple_update' if updating else 'simple_create')
    from app.shopify_customisations import apply as apply_customisations
    from app.shopify_dimension_metadata import apply as apply_dimensions
    from app.shopify_eu_identifier import apply as apply_eu_identifier
    from app.shopify_item_cost import apply as apply_item_cost
    for name, step in zip(('customisations','dimension_definitions','y081','item_cost'),
                          (apply_customisations,apply_dimensions,apply_eu_identifier,apply_item_cost)):
        run_phase(row,data,'tail:'+name,lambda:step(row,data,config,adapter))
    from app.shopify_publication import apply_reviewed, complete as publication_complete
    def read():
        return adapter.read_simple(config,row.shopify_product_id,plan["managed"]["namespace"])
    def verify():
        # Resumed Simple checkpoints bypass the standalone readback loop.
        # Count completed polls only, independent of the preceding upload slices.
        polling = (row.state == 'processing' and
                   (data.get('continuation') or {}).get('lane') == 'publisher')
        remote = read()
        if polling:
            attempts = (data.get('automatic_readback_attempts', 0)
                        if data.get('automatic_readback_operation') == row.operation_id else 0)
            data.update(automatic_readback_operation=row.operation_id,
                        automatic_readback_attempts=attempts + 1)
        apply_readback(row,data,remote,adapter)
        if data.get('continuation') and row.state == 'processing':
            if polling and data['automatic_readback_attempts'] >= 12:
                raise ShopifyError('Shopify media remains processing after bounded readback retries. Inspect the original receipt and reconcile without repeating creation.')
            from app.shopify_capacity import BackgroundYield
            raise BackgroundYield('Acknowledged media is still processing.',code='readback_pending')
    if updating:
        run_phase(row,data,'availability',lambda:apply_reviewed(row,data,config,adapter))
        verify()
    else:
        run_phase(row,data,'simple_base',verify)
        if plan.get('publication',{}).get('pending'):
            run_phase(row,data,'availability',lambda:apply_reviewed(row,data,config,adapter))
            if publication_complete(data):
                verify()
    state=row.state
    from app.shopify_native_dimensions import after_publish
    from app.shopify_package_assignments import apply as apply_packages
    stage='native_dimensions'
    try:
        native_state=after_publish(row,plan,adapter,row.operation_id)
        stage='package_preflight'
        package_state=apply_packages(row,adapter,row.operation_id)
        stage='operation_finalisation'
        retained=evidence(row)
        if (retained.get('continuation') and row.state=='verified'
                and native_state in {'disabled','verified','unconfigured'} and package_state in {'none','accepted'}
                and (native_state=='verified' or package_state=='accepted')):
            apply_readback(row,retained,read(),adapter)  # bind comparison to the final receipt, never replay these writes
            retained=evidence(row)
            state=row.state
        summary={'identity_id':row.id,'stage':retained['stage'],'native_dimensions':native_state,'package_assignment':package_state}
        if updating:
            summary.update(mode='update',completed_steps=retained.get('completed_steps',[]))
            state=row.state
        else:
            summary.update(shopify_product_id=row.shopify_product_id,state=state)
        finish_catalogue_operation(row.operation_id,status='succeeded' if state=='verified' and
            native_state in {'disabled','verified','unconfigured'} and package_state in {'none','accepted'}
            and publication_complete(retained) else 'partial',
            products_attempted=1,products_succeeded=int(state=='verified'),
            recovery_state='none' if state=='verified' and native_state!='uncertain' and
                (updating or package_state!='uncertain') else 'review_required',operation_summary=summary)
    except Exception as exc:
        exc.finalisation_stage=stage
        raise
    return row


def run_phase(row,data,name,call):
    """The phase may contain multiple separately acknowledged effects."""
    if name in data.get('completed_steps', []):
        return
    result = call()
    if data.get('continuation'):
        completed_step(row,data,name)
    return result


def apply_readback(row, data, remote, adapter=None, *, allow_attribute_review=False):
    from app.shopify_package_assignments import guard as package_guard
    package_guard(data)
    if data["plan"].get("managed"):
        return apply_simple_readback(row, data, remote, adapter, allow_attribute_review=allow_attribute_review)
    plan = data["plan"]
    if (not isinstance(remote, dict) or remote.get("id") != row.shopify_product_id
            or remote.get("handle") != plan["handle"] or not isinstance(remote.get("metafield"), dict)
            or remote["metafield"].get("value") != plan["nonce"]):
        raise ShopifyError("Remote draft identity/correlation could not be independently verified. Another create remains blocked.")
    _gid(remote["id"], "Product")
    variants = remote.get("variants") or {}
    media = remote.get("media") or {}
    if (not isinstance(variants, dict) or not isinstance(media, dict)
            or not isinstance(variants.get("nodes"), list) or not isinstance(media.get("nodes"), list)
            or not all(isinstance(n, dict) for n in variants["nodes"] + media["nodes"])
            or not isinstance(variants.get("pageInfo"), dict) or not isinstance(media.get("pageInfo"), dict)):
        raise ShopifyError("Remote draft evidence is incomplete. Reconcile later; another create remains blocked.")
    for node in media["nodes"]:
        _gid(node.get("id"), "MediaImage")
        if node.get("image") is not None and not isinstance(node.get("image"), dict):
            raise ShopifyError("Remote media evidence is incomplete. Reconcile later; another create remains blocked.")
    data["recovery_remote_digest"] = digest(remote)
    data["observed_status"] = remote.get("status")
    data["checked_at"] = now().isoformat()
    data["observed_media"] = [{"id": m.get("id"), "url": (m.get("image") or {}).get("url"),
        "status": m.get("status"), "alt": m.get("alt")} for m in media.get("nodes", [])]
    # Persist successful observations even when a later verification fails.
    save(row, data, "created")
    nodes = variants.get("nodes", [])
    expected_media = data.get("created_media", [])
    if not expected_media and len(media.get("nodes", [])) == len(plan["images"]):
        # Creation timeout: preserve observations, but cannot prove original attachment ordering.
        raise ShopifyError("Draft was found after an uncertain create, but creation media receipts are missing. Inspect media/order in Shopify Admin; automatic verification is refused.")
    try:
        price_equal = len(nodes) == 1 and Decimal(str(nodes[0].get("price"))) == Decimal(plan["price"])
    except InvalidOperation:
        price_equal = False
    if (remote.get("status") != "DRAFT" or remote.get("title") != plan["title"]
            or remote.get("descriptionHtml") != plan["description"]
            or variants.get("pageInfo", {}).get("hasNextPage") is not False or len(nodes) != 1
            or nodes[0].get("sku") != plan["sku"] or not price_equal
            or media.get("pageInfo", {}).get("hasNextPage") is not False
            or len(expected_media) != len(plan["images"])
            or [m.get("id") for m in media.get("nodes", [])] != [m.get("id") for m in expected_media]
            or [m.get("alt") for m in media.get("nodes", [])] != [i["alt"] for i in plan["images"]]):
        raise ShopifyError("Draft fields, SKU/price or media/order differ from the reviewed plan. Inspect/fix the existing draft in Shopify Admin, then reconcile; no new product will be created.")
    for i, observed in zip(data["media"], data["observed_media"]):
        i.update(observed)
    if any(m["status"] == "FAILED" for m in data["observed_media"]):
        raise ShopifyError("Shopify image processing failed. Retained draft/media remain visible; inspect Shopify Admin before reconciliation.")
    ready = all(m["status"] == "READY" and isinstance(m["url"], str) and m["url"].startswith("https://") for m in data["observed_media"])
    row.verification_state = "verified" if ready else "processing"
    if ready:
        row.verified_at = now()
    data["stage"] = "verified" if ready else "media_processing"
    data.pop("error", None)
    save(row, data, "verified" if ready else "processing")


def recovery_token(row):
    data = evidence(row)
    if data.get("recovery_remote_digest") and not data.get("created_media"):
        local = db.session.get(Product, row.product_id) if row.product_id else None
        try:
            current = local_plan(local) if local else None
        except ShopifyError:
            return None  # fix source validation before explicitly adopting media
        if current and current["images"] == data["plan"]["images"]:
            return serializer().dumps({"identity": row.id, "remote": data["recovery_remote_digest"],
                "id": row.shopify_product_id, "local": current["digest"]})
    return None


def simple_identity(row, data, remote):
    if (not isinstance(remote, dict) or remote.get("id") != row.shopify_product_id
            or remote.get("status") not in {"DRAFT","ACTIVE","ARCHIVED"} or not isinstance(remote.get("metafield"), dict)
            or remote["metafield"].get("value") != data["plan"]["nonce"]):
        raise ShopifyError("Recovery required: retained product ID, draft status or attempt correlation is not trusted. No create/update is allowed.")
    _gid(remote["id"], "Product")
    connection = remote.get("simpleVariants")
    if (not isinstance(connection, dict) or connection.get("pageInfo", {}).get("hasNextPage") is not False
            or len(connection.get("nodes", [])) != 1 or not isinstance(connection["nodes"][0], dict)):
        raise ShopifyError("Recovery required: retained product no longer has one complete Simple variant.")
    variant = connection["nodes"][0]
    _gid(variant.get("id"), "ProductVariant")
    if data.get("variant_id") and variant["id"] != data["variant_id"]:
        raise ShopifyError("Recovery required: retained Simple variant identity changed.")
    inventory = variant.get("inventoryItem")
    if not isinstance(inventory, dict):
        raise ShopifyError("Recovery required: inventory-item identity evidence is incomplete.")
    _gid(inventory.get("id"), "InventoryItem")
    if data.get("inventory_item_id") and inventory["id"] != data["inventory_item_id"]:
        raise ShopifyError("Recovery required: inventory-item identity changed.")
    media = remote.get("media")
    if (not isinstance(media, dict) or media.get("pageInfo", {}).get("hasNextPage") is not False
            or not isinstance(media.get("nodes"), list) or len(media["nodes"]) > MAX_IMAGES):
        raise ShopifyError("Recovery required: remote media evidence is incomplete.")
    ids = []
    for node in media["nodes"]:
        if not isinstance(node, dict) or node.get("mediaContentType") != "IMAGE":
            raise ShopifyError("Unsupported remote gallery content; review Shopify Admin.")
        if node.get("image") is not None and not isinstance(node.get("image"), dict):
            raise ShopifyError("Remote image evidence is incomplete.")
        ids.append(_gid(node.get("id"), "MediaImage"))
    if len(ids) != len(set(ids)):
        raise ShopifyError("Remote media identity is ambiguous.")
    return variant


def media_review(plan, data, remote):
    retained = data.get("media", [])
    if not isinstance(retained, list) or any(not isinstance(m, dict) for m in retained):
        raise ShopifyError("Retained media mapping is invalid; administrator recovery review is required.")
    by_source = {m.get("source"): m for m in retained}
    if len(by_source) != len(retained):
        raise ShopifyError("Retained media source mapping is ambiguous; no gallery write is allowed.")
    desired, alt, rows, additions, retired = [], [], [], [], []
    remote_nodes = {m["id"]: m for m in remote["media"]["nodes"]}
    retained_ids = [m.get("id") for m in retained]
    if len(retained_ids) != len(set(retained_ids)) or set(retained_ids) != set(remote_nodes):
        raise ShopifyError("Shopify gallery differs from retained managed media; reconcile before changing images.")
    for image in plan["images"]:
        mapped = by_source.get(image["source"])
        if mapped is None or mapped.get("sha256") != image["sha256"]:
            additions.append(image)
            desired.append(None)
            rows.append({"field": "media.image." + image["source"],
                         "before": mapped.get("sha256") if mapped else None,
                         "after": image["sha256"], "changed": True,
                         "action": "Replace" if mapped else "Add"})
            continue
        if mapped.get("id") not in remote_nodes:
            raise ShopifyError("Retained media identity is missing from the complete Shopify gallery.")
        node = remote_nodes[mapped["id"]]
        if node.get("status") != "READY" or not (node.get("image") or {}).get("url", "").startswith("https://"):
            raise ShopifyError("Media processing is not ready; reconcile before reviewing updates.")
        desired.append(node["id"])
        changed = node.get("alt") != image["alt"]
        rows.append({"field": f"media.alt.{node['id']}", "before": node.get("alt"), "after": image["alt"], "changed": changed})
        if changed:
            alt.append({"id": node["id"], "alt": image["alt"]})
    wanted = {image["source"]: image for image in plan["images"]}
    if len(wanted) != len(plan["images"]):
        raise ShopifyError("Duplicate catalogue image source; no gallery write is allowed.")
    for old in retained:
        replacement = wanted.get(old["source"])
        if replacement is None or replacement["sha256"] != old["sha256"]:
            retired.append(old)
            if replacement is None:
                rows.append({"field": "media.image." + old["source"],
                             "before": old["sha256"], "after": None,
                             "changed": True, "action": "Remove"})
    before = [m["id"] for m in remote["media"]["nodes"]]
    if len(before) + len(additions) > MAX_IMAGES:
        raise ShopifyError("Safe replacement requires temporary Shopify gallery capacity; no old media is removed.")
    rows.append({"field": "media.order", "before": before, "after": desired, "changed": before != desired})
    return {"ids": desired, "alt": alt, "reorder": before != desired,
            "add": additions, "retire": retired}, rows


def update_preview(product, row, plan, config, shop, adapter):
    data = evidence(row)
    if row.source_identity != plan["source_identity"] or row.sku != plan["sku"]:
        raise ShopifyError("Stable local source/SKU does not match its retained Shopify identity.")
    remote = adapter.read_simple(config, row.shopify_product_id, plan["managed"]["namespace"])
    if remote is None:
        from app.shopify_connection import ShopifyProductAbsent
        raise ShopifyProductAbsent("Exact Shopify product read returned absent. Refresh its retained identity before reviewing recreation.")
    if row.state == "creation_review_required" and remote.get("status") != "DRAFT":
        raise ShopifyError("The retained draft is no longer Draft. Reconcile its state before any write.")
    variant = simple_identity(row, data, remote)
    from app.shopify_handles import prepare as prepare_handle
    prepare_handle(plan,config,adapter,remote=remote)
    if not data.get("variant_id") and variant.get("sku") != row.sku:
        raise ShopifyError("Legacy Simple variant cannot be adopted with a different SKU; recovery review is required.")
    actions, media_rows = media_review(plan, data, remote)
    if actions['retire']:
        from app.shopify_media_update import simple_association_review
        plan['media_actions'] = actions
        media_rows += simple_association_review(plan, data, config, adapter, variant['id'])
    if actions["alt"] and "write_files" not in shop["scopes"]:
        plan["blockers"].append("Missing write_files for reviewed alt changes; no files will be written.")
    rows = fields.field_rows(plan["managed"], remote) + media_rows
    # Shopify replaces the nested SEO object; retain an unmanaged sibling too.
    plan['remote_seo'] = dict(remote.get('seo') or {})
    plan["fields"] = rows
    from app.shopify_attributes import attach
    if plan.get("scope") == "inventory":
        plan["attributes"] = []
        from app.taxonomy_assignments import product_document, resolve
        plan["attribute_diagnostics"] = [{"name":a["name"],"action":"Explicitly deferred; not compared or synchronised"} for a in resolve(product_document(product))["attributes"] if not a["variation"]]
    else:
        attach(product, plan, config, shop, adapter, row.shopify_product_id)
        from app.shopify_customisations import attach as attach_customisations
        attach_customisations(product, plan, config, shop, adapter, row.shopify_product_id)
    if "tags" in plan["managed"]["product"]:
        removed = sorted(set(remote.get("tags", [])) - set(plan["managed"]["product"]["tags"]))
        if removed:
            plan["warnings"].append("Explicit tag replacement removes: " + ", ".join(removed))
    classification = "update" if any(r["changed"] for r in rows) or any(r["action"] in {"Join","Create & Join"} for r in plan["collections"]) else "no_change"
    if "handle" in plan["managed"]["product"] and plan["managed"]["product"]["handle"] != remote["handle"]:
        collision = adapter.find_draft(config, plan["managed"]["product"]["handle"])
        if collision["pageInfo"].get("hasNextPage") or any(n.get("id") != row.shopify_product_id for n in collision["nodes"]):
            raise ShopifyError("The reviewed handle belongs to another Shopify product; no update is allowed.")
        plan["warnings"].append("Reviewed URL-handle change; the old product URL will redirect to the new URL.")
    plan.update(classification=classification, fields=rows, media_actions=actions,
        identity_id=row.id, remote_id=row.shopify_product_id, variant_id=variant["id"],
        inventory_item_id=variant["inventoryItem"]["id"], store_id=shop["shop_id"],
        store_key=row.store_key, domain=config.domain, config_digest=config.fingerprint(),
        handle=plan["managed"]["product"].get("handle", remote["handle"]), nonce=data["plan"]["nonce"],
        remote_digest=digest({'product':remote,'simple_variant_media':plan.get('simple_variant_media')}) if actions['retire'] else digest(remote),
        identity_digest=digest(data))
    plan["actual_status"] = remote.get("status", "Unknown")
    plan["remote_updated_at"] = remote.get("updatedAt")
    if actions["alt"]:
        plan["warnings"].append("Alt text is a Shopify file property; other uses of that same file may also reflect the change.")
    from app.shopify_customisations import reserve as customisation_reserve
    encode({**data,"version":1,"plan":plan,'storefront_configuration':customisation_reserve(plan),"previous_verified":{"plan":data["plan"]},"reserve":"x"*12000})
    token = None
    if classification == "update":
        token = serializer().dumps({"mode": "update", **{key: plan[key] for key in (
            "product_id", "digest", "identity_id", "remote_id", "store_id", "domain", "config_digest",
            "remote_digest", "identity_digest", "taxonomy_review_digest")}})
    return plan, token


def update_inputs(plan):
    changed = {r["field"] for r in plan["fields"] if r["changed"]}
    product = {"id": plan["remote_id"]}
    for key, value in plan["managed"]["product"].items():
        if key in changed:
            product[key] = value
        elif key == "seo":
            if any(f"seo.{k}" in changed for k in value):
                product[key] = {**plan.get('remote_seo', {}), **value}
        elif key == "metafields":
            items = [i for i in value if "dimensions." + i["key"].removeprefix("product_") in changed]
            if items:
                product[key] = items
    variant = {"id": plan["variant_id"]}
    for key in ("price", "compareAtPrice", "inventoryPolicy"):
        if key in changed:
            variant[key] = plan["managed"]["variant"][key]
    inventory = {k: v for k, v in plan["managed"]["variant"]["inventoryItem"].items()
        if k in changed or (k == "measurement" and "weight" in changed)
        or (k == "sku" and "variant.sku" in changed)}
    if inventory:
        variant["inventoryItem"] = inventory
    if "handle" in product:
        product["redirectNewHandle"] = True
    return product, variant


def confirm_update(reviewed, adapter=None):
    adapter = adapter or ShopifyAdapter()
    product = db.session.get(Product, reviewed["product_id"])
    row = db.session.get(ShopifyProductIdentity, reviewed["identity_id"])
    if not product or not row or row.state not in {"verified","attribute_review_required","creation_review_required","scoped_verified"} or row.verification_state not in {"verified","base_verified","inventory_verified"}:
        raise ShopifyError("Identity is not verified or another attempt requires recovery. Generate a fresh Preview.")
    recovering_creation = row.state == "creation_review_required"
    if recovering_creation != (reviewed.get("mode") == SIMPLE_RESUME):
        raise ShopifyError("The retained draft's recovery state changed. Generate a fresh Review; no write was attempted.")
    if recovering_creation:
        from app.shopify_capacity import background
        from app.manual_publishing import executing_lease
        if background() and not executing_lease():
            raise ShopifyError("Finishing the retained draft requires a fresh manual Review; no automatic write is allowed.")
        require_simple_creation_review(row, product.id, reviewed)
    recovery_evidence = evidence(row) if recovering_creation else None
    # Acquire before revalidation; reviewed update cannot overlap another write.
    lease = acquire_catalogue_operation("shopify_draft_publish", {"product_id": product.id, "sku": product.sku, "mode": "update"})
    attempted = False
    try:
        plan, _ = preview(product, adapter)
        if plan["blockers"]:
            raise ShopifyError("Publication or collection mapping blockers remain. Review again; no write attempted.")
        for key in ("digest", "identity_id", "remote_id", "store_id", "domain", "config_digest", "remote_digest", "identity_digest", "taxonomy_review_digest", "handle"):
            if plan.get(key) != reviewed.get(key):
                raise ShopifyError("Source/configuration/remote state changed since review. Generate a fresh Preview; no update was attempted.")
        if plan["classification"] != "update" or plan["scope"] != reviewed.get("scope", "full"):
            raise ShopifyError("The reviewed update is no longer current. Generate a fresh Preview.")
        data = evidence(row)
        data.pop("reorder_job", None)
        data.pop('continuation',None)
        data.pop('dispatch',None)
        data.pop('media_sync',None)
        data.pop('upload_attempt',None)
        data["completed_steps"] = []
        data["previous_verified"] = {"operation_id": row.operation_id, "reviewed_digest": row.reviewed_digest,
            "verified_at": row.verified_at.isoformat() if row.verified_at else None, "plan": data["plan"],
            "publication_review_operation_id":data.get('publication_review_operation_id')}
        data.update(plan=plan, stage="update_pending", update_attempted=False, publication_review_operation_id=lease.id,
            variant_id=plan["variant_id"], inventory_item_id=plan["inventory_item_id"])
        if plan["scope"] == "availability_only":
            if not recovering_creation or not _legacy_availability_evidence(row, recovery_evidence) or not _availability_only(plan):
                raise ShopifyError('Retained Draft recovery permits only reviewed availability.')
            data['legacy_availability_completion'] = lease.id
        row.operation_id, row.reviewed_digest, row.verification_state = lease.id, plan["digest"], "unverified"
        from app.shopify_continuation import begin
        begin(row,data,'simple_update',commit=False)
        save(row, data, "pending")
        from app.shopify_comparison import invalidate
        invalidate(row.store_id, row.source_identity)
        config = configuration()
        return run_simple_checkpoint(row,data,config,adapter,updating=True)
    except Exception as exc:
        db.session.rollback()
        from app.shopify_capacity import BackgroundYield
        from app.shopify_continuation import defer_read_failure, pending
        from app.shopify_registration_checkpoint import pending as registration_pending
        if isinstance(exc, BackgroundYield) and row.operation_id == lease.id and (pending(row) or registration_pending(row)):
            raise
        if row.operation_id==lease.id:
            defer_read_failure(row,exc)
        if isinstance(exc, BackgroundYield) and not attempted and row.operation_id != lease.id:
            # Preflight has not reserved this identity or attempted a mutation.
            # Let the existing task owner defer the same signed operation.
            raise
        message = str(exc) if isinstance(exc, ShopifyError) else "Update failed with uncertain evidence. Reconcile before another write."
        from app.models import ShopifyAttributeIdentity, ShopifyCollectionIdentity
        from app.shopify_package_assignments import attempted as package_attempted
        retained = evidence(row)
        attempted = attempted or package_attempted(retained,lease.id) or (
            row.operation_id == lease.id and (retained.get('update_attempted') is True
                or retained.get('dispatch')
                or any(retained.get(k) for k in ('attribute_assignment_attempt','registration_checkpoint'))
                or any(model.query.filter_by(store_id=row.store_id, operation_id=lease.id).first() is not None
                       for model in (ShopifyAttributeIdentity, ShopifyCollectionIdentity))
                or (retained.get('storefront_configuration') or {}).get('operation_id') == lease.id
                or any(p.get('operation_id') == lease.id for p in retained.get('dimension_definitions', {}).values())
                or retained.get('eu_identifier_attempt', {}).get('operation_id') == lease.id
                or retained.get('item_cost_attempt', {}).get('operation_id') == lease.id))
        if (evidence(row).get('publication_update') or {}).get('operation_id') == lease.id:
            attempted=True
        diagnostic = failure_diagnostic(exc, getattr(exc,'finalisation_stage',None) or evidence(row).get('stage'), lease.id)
        if retained.get('dispatch'):
            diagnostic['mutation_outcome']='unacknowledged'
        if attempted:
            row = db.session.get(ShopifyProductIdentity, row.id)
            data = evidence(row)
            data["error"] = message
            data['failure_diagnostic'] = diagnostic
            data['stage'] = 'recovery_required'
            save(row, data, "uncertain")
        finish_catalogue_operation(lease.id, status="partial" if attempted else "failed", error=message,
            recovery_state="review_required" if attempted else "none", products_attempted=1, products_failed=1,
            operation_summary={"identity_id": row.id, "mode": "update", "write_attempted": attempted,
                "stage": diagnostic['stage'], "diagnostic": diagnostic})
        if not attempted:
            # A local failure after reservation but before any write is safe to
            # restore; the failed operation remains visible in history.
            data = evidence(row)
            if data.get("stage") == "update_pending" and not data.get("update_attempted"):
                previous = data.pop("previous_verified")
                state = "creation_review_required" if recovering_creation else "verified"
                if recovery_evidence is not None:
                    data = recovery_evidence
                data.update(plan=previous["plan"], stage=state, last_failed_review_operation_id=lease.id)
                data['publication_review_operation_id']=previous.get('publication_review_operation_id')
                row.operation_id = previous["operation_id"]
                row.reviewed_digest = previous["reviewed_digest"]
                row.verification_state = "base_verified" if recovering_creation else "verified"
                save(row, data, state)
            raise ShopifyError(message) from None
        return row


def _stopped_simple_create_at_attributes(row, data, remote):
    """Only the original, acknowledged Draft create can defer its unsent tail."""
    failure = data.get("failure_diagnostic") or {}
    plan, steps = data["plan"], set(data.get("completed_steps") or [])
    # An initial create also sets update_attempted before each collection join.
    # Accept that flag only when the signed joins were all acknowledged and
    # no step outside the create prefix was recorded. Membership is read back
    # separately before using this predicate; no join is retried here.
    joins = {"join:" + item["key"] for item in plan.get("collections", []) if item["action"] == "Join"}
    create_steps = ({"staged_uploads", "original_image_uploads", "product_create", "variant_update"} | joins
                    | {"register:" + item["key"] for item in plan.get("collections", []) if item.get("registration")}
                    | {"attribute:" + item["key"] for item in plan.get("attributes", [])})
    joins_only = data.get("update_attempted") is True and bool(joins) and joins <= steps <= create_steps
    return (row.state in {"uncertain", "creation_review_required"} and not row.verified_at
            and row.operation_id and failure.get("operation_id") == row.operation_id
            and failure.get("stage") == "attribute_registration"
            and data.get("create_attempted") is True and plan["classification"] == "create" and not plan.get("remote_id")
            and {"product_create", "variant_update"} <= steps
            and (not data.get("update_attempted") or joins_only)
            and not any(data.get(key) for key in ("previous_verified",
                "customisation_update", "eu_identifier_attempt", "item_cost_attempt", "publication_update"))
            and (data.get("storefront_configuration") or {}).get("state") not in {"pending", "uncertain"}
            and not any("before_id" in receipt for receipt in (data.get("dimension_definitions") or {}).values())
            and remote.get("status") == "DRAFT")


def require_simple_creation_review(row, product_id, reviewed):
    """Let only a fresh signed review of this proved Draft supersede its own history."""
    if (not row or row.product_id != product_id or row.id != reviewed.get("identity_id")
            or row.state != "creation_review_required" or row.verification_state != "base_verified"
            or not row.shopify_product_id or row.shopify_product_id != reviewed.get("remote_id")
            or row.store_id != reviewed.get("store_id")):
        raise ShopifyError("The signed draft recovery no longer matches the retained identity. No write was attempted.")
    data = evidence(row)
    proved_availability = (reviewed.get('scope') == 'availability_only'
                           and _legacy_availability_evidence(row, data))
    if (reviewed.get("identity_digest") != digest(data) or not data.get("creation_remaining_review")
            or not (proved_availability or reviewed.get('scope') == 'full'
                    and _stopped_simple_create_at_attributes(row,data,{'status':data.get('observed_status')}))):
        raise ShopifyError("Retained draft recovery evidence changed. Reconcile and generate a fresh Review; no write was attempted.")
    from app.shopify_package_assignments import guard as package_guard
    package_guard(data)
    if (data.get("native_dimensions", {}).get("state") in {"pending", "uncertain"}
            or any(p.get("state") in {"pending", "uncertain"} for p in data.get("variant_native", {}).values())):
        raise ShopifyError("An unresolved packed-dimension write still requires its own recovery; no write was attempted.")


def _availability_only(plan):
    availability = plan.get('publication',{})
    return (plan.get('scope') == 'availability_only' and plan.get('actual_status') == 'DRAFT'
            and availability.get('observed', {}).get('status') == 'DRAFT'
            and availability.get('intent', {}).get('status') == 'ACTIVE'
            and availability.get('pending') and availability.get('read_complete')
            and not availability.get('blockers') and all(f.get('publication_only') for f in plan['fields']))


def _legacy_availability_evidence(row, data):
    proof = data.get('legacy_availability_readback') or {}
    return (row.verification_state == 'base_verified'
            and proof == {'operation':row.operation_id, 'digest':row.reviewed_digest, 'remote':row.shopify_product_id}
            and data.get('observed_status') == 'DRAFT'
            and _legacy_verified_draft_stop(row, data, {'status':'DRAFT'}))


def legacy_availability_preview(product, row, data, local, config, shop, adapter):
    """Compare current availability against retained, already verified content."""
    if not _legacy_availability_evidence(row, data):
        raise ShopifyError('The retained Draft no longer has conclusive recovery evidence. Reconcile before reviewing availability.')
    from app.shopify_publication import annotate, online_store_target
    from app.shopify_taxonomy import verify_memberships
    from app.shopify_attributes import verify as verify_attributes
    plan = copy.deepcopy(data['plan'])
    remote = adapter.read_simple(config, row.shopify_product_id, plan['managed']['namespace'])
    variant = simple_identity(row, data, remote)
    reviewed_body = plan['managed']['product']['descriptionHtml']
    _, media_rows = media_review(plan, data, remote)
    retained_fields = fields.field_rows(
        {**plan['managed'], 'product':{**plan['managed']['product'], 'handle':plan['handle']}}, remote)
    if (remote['status'] != 'DRAFT' or any(f['changed'] for f in retained_fields + media_rows)
            or any(m.get('status') != 'READY' for m in remote['media']['nodes'])):
        raise ShopifyError('The existing Shopify Draft differs from its verified receipt. Reconcile before reviewing availability.')
    verify_memberships(plan, config, adapter, row.shopify_product_id)
    verify_attributes(plan, config, adapter, row.shopify_product_id)
    plan.pop('publication', None)  # Fresh reads, never carry availability over from the old create.
    plan.update(scope='availability_only', classification='no_change', fields=[], blockers=[], warnings=[],
        intent=local['intent'], digest=local['digest'], identity_id=row.id, identity_digest=digest(data),
        remote_id=row.shopify_product_id, remote_digest=digest(remote), actual_status=remote['status'],
        domain=config.domain, config_digest=config.fingerprint(), variant_id=variant['id'],
        inventory_item_id=variant['inventoryItem']['id'], taxonomy_review_digest=digest({'legacy':row.operation_id}),
        deferred_description=reviewed_body != local['managed']['product']['descriptionHtml'])
    annotate(product, plan, row, config, shop, adapter)
    publication = plan.get('publication') or {}
    if not _availability_only(plan):
        plan['blockers'].append(publication.get('reason') or 'Complete, eligible Draft activation and destination evidence is required.')
    elif (online_store_target(publication['intent'], publication['channels'], publication['observed'])[1]
          and not publication.get('markets')):
        plan['blockers'].append('Fresh Shopify Markets evidence is required for Online Store activation.')
    if plan['blockers']:
        return plan, None
    signed = {key: plan[key] for key in ('scope','product_id','digest','identity_id','remote_id','store_id',
        'domain','config_digest','remote_digest','identity_digest','taxonomy_review_digest','handle')}
    return plan, serializer().dumps({'mode':SIMPLE_RESUME, **signed})


def _release_legacy_availability_hold(row, data):
    """Only clear an idle queue hold belonging to this exact historical receipt."""
    from sqlalchemy import update
    from app.models import ShopifyPublishJob
    from app.shopify_capacity import fence_owner, guard_owner
    guard_owner()
    fence_owner()
    db.session.execute(update(ShopifyPublishJob).where(
        ShopifyPublishJob.product_id == row.product_id, ShopifyPublishJob.source_identity == row.source_identity,
        ShopifyPublishJob.operation_id == data['legacy_availability_readback']['operation'],
        ShopifyPublishJob.state == 'recovery_required', ShopifyPublishJob.owner.is_(None)
    ).values(state='paused', priority=0, manual_actor_id=None, manual_revision=None, manual_config=None, view_pending=True,
             error='Draft availability verified. Review any remaining content separately.'))
    db.session.commit()


def _legacy_verified_draft_stop(row,data,remote):
    op = db.session.get(CatalogueOperation,row.operation_id)
    plan = data['plan']; failure = data.get('failure_diagnostic') or {}
    checked = data.get('verification') or {}
    return (row.state in {'uncertain','creation_review_required'} and row.shopify_product_id and op
        and op.operation_type=='shopify_draft_publish' and op.status=='partial' and op.recovery_state=='review_required'
        and not data.get('continuation') and not data.get('dispatch') and plan.get('classification')=='create'
        and data.get('create_attempted') is True and remote.get('status')=='DRAFT'
        and {'product_create','variant_update'} <= set(data.get('completed_steps',()))
        and failure.get('category')=='BackgroundYield' and failure.get('stage')=='verified'
        and failure.get('operation_id')==checked.get('operation_id')==row.operation_id
        and all(checked.get(k)=='verified' for k in ('identity','fields','media','memberships','attributes'))
        and bool(plan.get('publication',{}).get('pending'))
        and not any(data.get(k) for k in ('publication_update','native_dimensions','package_assignments','attribute_assignment_attempt')))


def apply_simple_readback(row, data, remote, adapter=None, *, allow_attribute_review=False):
    from app.shopify_package_assignments import guard as package_guard
    package_guard(data)
    plan = data["plan"]
    availability_only = allow_attribute_review and _legacy_verified_draft_stop(row,data,remote)
    from app.shopify_publication import expected_status
    if remote.get('status') != expected_status(data):
        raise ShopifyError('Product status changed during metadata operation; reconcile the reviewed state before another write.')
    variant = simple_identity(row, data, remote)
    managed = {"product": {**plan["managed"]["product"], "handle": plan["handle"]},
        "variant": plan["managed"]["variant"]}
    data["checked_at"] = now().isoformat()
    data["recovery_remote_digest"] = digest(remote)
    data["observed_status"] = remote.get("status")
    data["observed_media"] = [{"id": m["id"], "url": (m.get("image") or {}).get("url"),
        "status": m.get("status"), "alt": m.get("alt")} for m in remote["media"]["nodes"]]
    # Retain trusted identity/media observations before optional-field parsing.
    # A later verifier error must not obscure successful creation or its gallery.
    data["verification"] = {"identity": "verified", "fields": "unverified",
        "memberships": "unverified", "media": "unverified", "checked_at": data["checked_at"],
        "operation_id": row.operation_id}
    data["stage"] = "managed_field_verification"
    save(row, data)
    rows = fields.field_rows(managed, remote)
    data['verification']['differing_fields'] = [r['field'] for r in rows if r['changed']]
    data["verification"]["fields"] = "verified" if not any(r["changed"] for r in rows) else "differences"
    save(row, data)
    if any(r["changed"] for r in rows):
        raise ShopifyError("Managed Simple fields differ from the reviewed plan (" + ', '.join(data['verification']['differing_fields']) + "). Reconcile; do not repeat the update blindly.")
    from app.shopify_taxonomy import verify_memberships
    data["stage"] = "collection_verification"
    save(row, data)
    verify_memberships(plan, configuration(), adapter or ShopifyAdapter(), row.shopify_product_id)
    from app.shopify_attributes import verify
    remaining=False
    try:
        verify(plan, configuration(), adapter or ShopifyAdapter(), row.shopify_product_id)
    except ShopifyError:
        if not allow_attribute_review:
            raise
        from app.shopify_attributes import remaining_review
        remaining=remaining_review(plan,configuration(),adapter or ShopifyAdapter(),row.shopify_product_id)
    data["verification"]["attributes"]="remaining_review" if remaining else "verified"
    unsent_tail = allow_attribute_review and _stopped_simple_create_at_attributes(row, data, remote)
    deferred = []
    if availability_only:
        deferred.append('reviewed availability')
        data['legacy_availability_readback'] = {'operation':row.operation_id,'digest':row.reviewed_digest,'remote':row.shopify_product_id}
    from app.shopify_customisations import snapshot as read_customisations, verify as verify_customisations
    customisations = plan.get("customisations") or {}
    if unsent_tail and customisations.get("changed") and read_customisations(
            adapter or ShopifyAdapter(), configuration(), row.shopify_product_id) == customisations["before"]:
        deferred.append("customer configuration")
        data["verification"]["customisations"] = "not_attempted"
    else:
        verify_customisations(row, data, configuration(), adapter or ShopifyAdapter())
    from app.shopify_dimension_metadata import verify as verify_dimensions
    if unsent_tail and any(s["changed"] for s in (plan.get("dimension_metadata") or {}).get("definitions", [])):
        deferred.append("finished-size definitions")
    else:
        verify_dimensions(row, data, configuration(), adapter or ShopifyAdapter())
    from app.shopify_eu_identifier import verify as verify_eu_identifier
    if plan.get('eu_identifier'):
        if unsent_tail:
            deferred.append("EU identifier declaration")
        else:
            rows.extend(verify_eu_identifier(row, data, configuration(), adapter or ShopifyAdapter()))
    if plan.get('item_cost'):
        data["variant_id"], data["inventory_item_id"] = variant["id"], variant["inventoryItem"]["id"]
        from app.shopify_item_cost import verify as verify_item_cost
        if unsent_tail:
            deferred.append("Cost per item")
        else:
            rows.extend(verify_item_cost(row, data, configuration(), adapter or ShopifyAdapter()))
    data["verification"]["memberships"] = "verified"
    data["stage"] = "media_verification"
    save(row, data)
    reviewed_ids = plan.get("media_actions", {}).get("ids")
    expected = reviewed_ids if reviewed_ids is not None else [m.get("id") for m in data.get("created_media", [])]
    if not expected and not (plan.get('classification') == 'update' and reviewed_ids == []):
        raise ShopifyError("Creation media receipts are missing. Inspect the retained draft and explicitly approve its mapping; no duplicate create is allowed.")
    observed = [m["id"] for m in remote["media"]["nodes"]]
    if set(expected) != set(observed) or len(expected) != len(plan["images"]):
        raise ShopifyError("Media identities differ from the reviewed gallery; no media will be deleted or re-uploaded.")
    by_id = {m["id"]: m for m in remote["media"]["nodes"]}
    if any(by_id[mid].get("alt") != image["alt"] for mid, image in zip(expected, plan["images"])):
        raise ShopifyError("Media alt text differs from the reviewed plan.")
    if any(m.get("status") == "FAILED" for m in remote["media"]["nodes"]):
        raise ShopifyError("Media processing failed; inspect the retained draft.")
    ready = all(m.get("status") == "READY" and (m.get("image") or {}).get("url", "").startswith("https://") for m in remote["media"]["nodes"])
    if observed != expected and not data.get("reorder_job"):
        raise ShopifyError("Gallery order differs from the reviewed plan.")
    ready = ready and observed == expected
    data["verification"]["media"] = "verified" if ready else "processing"
    data["variant_id"], data["inventory_item_id"] = variant["id"], variant["inventoryItem"]["id"]
    mapping = {m["id"]: m for m in data["observed_media"]}
    for image, media_id in zip(plan["images"], expected):
        receipt = next((m for m in data["media"] if m.get("source") == image["source"]), None)
        if receipt is None:
            raise ShopifyError("Local media receipt is missing; automatic adoption is refused.")
        receipt.update(mapping[media_id])
    if deferred and not ready:
        raise ShopifyError("The retained Draft gallery is still processing. Repeat read-only reconciliation once its images are ready.")
    partial = remaining or bool(deferred)
    if deferred:
        data["creation_remaining_review"] = deferred
    else:
        data.pop("creation_remaining_review", None)
    row.verification_state = "base_verified" if ready and partial else "verified" if ready else "processing"
    if ready and not partial:
        row.verified_at = now()
    review_state = "creation_review_required" if deferred else "attribute_review_required"
    data["stage"] = review_state if ready and partial else "verified" if ready else "media_reordering" if observed != expected else "media_processing"
    data.pop("error", None)
    save(row, data, review_state if ready and partial else "verified" if ready else "processing")
    if ready and not partial and plan.get('scope') != 'availability_only':
        from app.shopify_comparison import record
        product = db.session.get(Product, row.product_id)
        if product:
            result = {**plan, "classification": "no_change", "fields": rows,
                "collections": [{**i, "action": "Already assigned"} for i in plan.get("collections", [])],
                "remote_id": row.shopify_product_id, "remote_digest": digest(remote), "actual_status": remote["status"],
                "remote_updated_at": remote.get("updatedAt")}
            from app.shopify_publication import comparison_after_write
            record(product, comparison_after_write(product, result, row, adapter or ShopifyAdapter()), row, post_write=True)


def repair_reviewed_seo(row, adapter=None):
    """Explicit operator repair of an acknowledged SEO-only update failure.

    Never called by the scheduler. No product/media/price/cost/channel replay.
    A lost repair response must be reconciled, not sent again.
    """
    from app.shopify_continuation import effect
    adapter = adapter or ShopifyAdapter()
    data = evidence(row)
    if row.state == 'verified':
        return row
    plan = data['plan']
    product = db.session.get(Product, row.product_id)
    if (row.state != 'uncertain' or data.get('kind') == 'variable'
            or not data.get('update_attempted') or not data.get('previous_verified')
            or not data.get('error', '').startswith('Managed Simple fields differ from the reviewed plan')
            or 'product_update' not in data.get('completed_steps', [])
            or plan.get('scope', 'full') != 'full' or not product
            or local_plan(product)['digest'] != plan['digest']
            or data.get('seo_recovery_attempt') or data.get('dispatch')):
        raise ShopifyError('This identity is not eligible for SEO-only repair. Use read-only reconciliation; no update was repeated.')
    lease = acquire_catalogue_operation('shopify_draft_publish',
        {'mode':'reviewed_seo_repair','identity_id':row.id,'original_operation':row.operation_id})
    attempted = False
    try:
        config = configuration()
        if config.fingerprint() != plan['config_digest']:
            raise ShopifyError('Configuration changed; SEO-only repair is refused.')
        if adapter.test_connection(config)['shop_id'] != row.store_id:
            raise ShopifyError('SEO repair store does not match the retained identity.')
        remote = adapter.read_simple(config, row.shopify_product_id, plan['managed']['namespace'])
        simple_identity(row, data, remote)
        from app.shopify_publication import expected_status
        if remote.get('status') != expected_status(data):
            raise ShopifyError('Product status changed; SEO-only repair is refused.')
        differences = [r for r in fields.field_rows(
            {**plan['managed'], 'product':{**plan['managed']['product'],'handle':plan['handle']}}, remote) if r['changed']]
        if any(r['field'] not in {'seo.title','seo.description'} for r in differences):
            raise ShopifyError('Other managed fields differ; SEO-only repair is refused.')
        if differences:
            payload = {'id':row.shopify_product_id,
                'seo':{**remote['seo'], **plan['managed']['product']['seo']}}
            original = row.operation_id
            row.operation_id = lease.id
            data['seo_recovery_attempt'] = {'operation_id':lease.id,'original_operation':original,
                'fields':[r['field'] for r in differences], 'at':now().isoformat()}
            data['stage'] = 'reviewed_seo_repair'
            save(row, data, 'updating')
            attempted = True
            effect(row,data,'reviewed_seo_repair',lambda:adapter.update_simple_product(config,payload),
                lambda result:payload_result(result,'productUpdate'),state='updating')
            remote = adapter.read_simple(config,row.shopify_product_id,plan['managed']['namespace'])
        apply_simple_readback(row,data,remote,adapter,allow_attribute_review=True)
        if row.state == 'verified':
            from app.models import ShopifyPublishJob
            from app.automatic_publishing import local_revision
            from sqlalchemy import update
            job = db.session.get(ShopifyPublishJob, product.id, populate_existing=True)
            if (job and job.state == 'recovery_required' and not job.owner
                    and job.source_identity == product.source_relpath
                    and job.requested_revision == local_revision(product)):
                db.session.execute(update(ShopifyPublishJob).where(
                    ShopifyPublishJob.product_id == product.id,
                    ShopifyPublishJob.state == 'recovery_required', ShopifyPublishJob.owner.is_(None),
                    ShopifyPublishJob.generation == job.generation,
                    ShopifyPublishJob.requested_revision == job.requested_revision).values(
                        state='verified', verified_revision=job.requested_revision, error=None,
                        operation_id=lease.id, view_pending=True, updated_at=now()))
                db.session.commit()
        finish_catalogue_operation(lease.id,status='succeeded' if row.state=='verified' else 'partial',
            recovery_state='none' if row.state=='verified' else 'review_required',
            operation_summary={'identity_id':row.id,'mode':'reviewed_seo_repair','remote_writes':int(attempted),'state':row.state})
        return row
    except Exception as exc:
        if attempted:
            data['error'] = 'SEO repair needs read-only reconciliation; no automatic repeat.'
            save(row,data,'uncertain')
        finish_catalogue_operation(lease.id,status='partial' if attempted else 'failed',
            error='SEO-only recovery stopped; retained evidence requires review.',
            recovery_state='review_required' if attempted else 'none')
        raise


def reconcile(row, candidate_id=None, adapter=None, approval=None):
    operation = db.session.get(CatalogueOperation, row.operation_id) if row.operation_id else None
    if operation and operation.status == "running":
        raise ShopifyError("This publishing operation is still active. Wait for completion; reconciliation cannot overlap writes.")
    lease = acquire_catalogue_operation("shopify_draft_publish", {"mode": "read_only_reconciliation", "identity_id": row.id})
    try:
        result = _reconcile(row, candidate_id, adapter, approval, allow_attribute_review=True)
        finish_catalogue_operation(lease.id, status="succeeded" if result.state == "verified" else "partial",
            recovery_state="none" if result.state == "verified" else "review_required",
            operation_summary={"identity_id": row.id, "mode": "read_only_reconciliation", "state": result.state, "remote_writes": 0})
        from app.shopify_notifications import settle
        settle(result)
        return result
    except Exception:
        finish_catalogue_operation(lease.id, status="failed", error="Shopify read-only reconciliation requires review; original publishing history is retained.")
        raise


def finalize_processing(row, adapter=None, *, force=True):
    from app.shopify_continuation import pending as shared_checkpoint
    if shared_checkpoint(row):
        return row  # Only the originating publisher owns advancing this receipt.
    from app.shopify_variable_readback import pending,complete
    if pending(row):
        return complete(row,adapter or ShopifyAdapter(),allow_writes=False)
    if row.state != "processing":
        return row  # Never supersede genuinely uncertain attempts automatically.
    operation = db.session.get(CatalogueOperation, row.operation_id) if row.operation_id else None
    if operation and operation.status == "running":
        raise ShopifyError("Publishing is still active; wait for its retained operation to finish.")
    data = evidence(row)
    if not force:
        from app.shopify_comparison import recent
        from datetime import timedelta
        if recent(data.get("processing_checked_at"), timedelta(seconds=30)):
            return row
    data["processing_checked_at"] = now().isoformat()
    save(row, data)
    result = _reconcile(row, adapter=adapter)
    from app.shopify_notifications import settle
    settle(result)
    return result


def _reconcile(row, candidate_id=None, adapter=None, approval=None, *, allow_attribute_review=False):
    from app.shopify_package_assignments import guard as package_guard
    package_guard(evidence(row))
    operation = db.session.get(CatalogueOperation, row.operation_id) if row.operation_id else None
    if operation and operation.status == "running":
        raise ShopifyError("This publishing operation is still active. Wait for completion; reconciliation cannot overlap writes.")
    config = configuration()
    adapter = adapter or ShopifyAdapter()
    shop = adapter.test_connection(config)
    if shop["shop_id"] != row.store_id:
        raise ShopifyError("Configured Shopify store does not match this identity. Restore its store configuration.")
    data = evidence(row)
    if data.get('customisation_update', {}).get('state') in {'pending', 'uncertain'}:
        from app.shopify_customisations import reconcile as reconcile_customisations
        return reconcile_customisations(row, data, config, adapter)
    if data.get('publication_update',{}).get('state') in {'pending','uncertain'}:
        from app.shopify_publication import verify
        verify(row,data,adapter)
        if not data['publication_update'].get('unified'):
            return row
    if data.get('sale_transition',{}).get('state') in {'pending','uncertain'}:
        from app.shopify_sales import reconcile_identity
        return reconcile_identity(row,adapter)
    if data.get("inventory_update",{}).get("state") in {"pending","uncertain"}:
        from app.shopify_inventory_review import verify
        return verify(row,data,adapter)
    if data.get("kind") == "variable":
        from app.shopify_variables import reconcile as variable_reconcile
        return variable_reconcile(row, adapter, candidate_id=candidate_id, approval=approval, allow_attribute_review=allow_attribute_review)
    if not data["create_attempted"]:
        save(row, data, "failed_before_create")
        raise ShopifyError("No product creation was attempted. Generate a new Preview; staged-upload leftovers are not products and are never automatically deleted.")
    product_id = row.shopify_product_id or candidate_id
    if not product_id:
        found = adapter.find_draft(config, data["plan"]["handle"])
        if (not isinstance(found, dict) or not isinstance(found.get("nodes"), list)
                or not isinstance(found.get("pageInfo"), dict)
                or found["pageInfo"].get("hasNextPage") not in {True, False}
                or not all(isinstance(n, dict) for n in found["nodes"])):
            raise ShopifyError("Recovery search evidence is incomplete. Another create remains blocked.")
        if found["pageInfo"]["hasNextPage"] or len(found["nodes"]) != 1:
            raise ShopifyError("Uncertain create is not conclusively resolved. Search Shopify Admin for " + data["plan"]["handle"] + "; supply its GraphQL product ID here. An empty read does not authorize another create.")
        product_id = found["nodes"][0]["id"]
    remote = (adapter.read_simple(config, _gid(product_id, "Product"), data["plan"]["managed"]["namespace"])
        if data["plan"].get("managed") else adapter.read_draft(config, _gid(product_id, "Product")))
    if (not isinstance(remote, dict) or not isinstance(remote.get("metafield"), dict)
            or remote["metafield"].get("value") != data["plan"]["nonce"]
            or (not data.get("update_attempted") and remote.get("handle") != data["plan"]["handle"])):
        raise ShopifyError("Candidate draft does not match this operation's correlation. Identity remains protected.")
    row.shopify_product_id = _gid(product_id, "Product")
    save(row, data)
    if data.get("taxonomy_attempt"):
        from app.shopify_taxonomy_batch import verify_product_attempt
        try:
            verify_product_attempt(row, data, remote, config, adapter)
        except ShopifyError as exc:
            data["error"] = str(exc)
            save(row, data, "uncertain")
            raise
        return row
    if approval:
        try:
            reviewed = serializer().loads(approval, max_age=900)
        except BadSignature:
            raise ShopifyError("Recovery review expired. Reconcile again before approving observed media.") from None
        local = db.session.get(Product, row.product_id) if row.product_id else None
        current = local_plan(local) if local else None
        if (not current or reviewed != {"identity": row.id, "remote": digest(remote), "id": row.shopify_product_id, "local": current["digest"]}
                or current["images"] != data["plan"]["images"]):
            raise ShopifyError("Remote/local state changed since recovery review. Review again; no mapping was adopted.")
        media = remote.get("media") or {}
        nodes = media.get("nodes", [])
        if len(nodes) != len(data["plan"]["images"]) or media.get("pageInfo", {}).get("hasNextPage") is not False:
            raise ShopifyError("Observed media is incomplete; approval cannot replace missing uploads.")
        for node in nodes:
            _gid(node.get("id"), "MediaImage")
        data["created_media"] = [{"id": m["id"], "alt": m.get("alt")} for m in nodes]
        data["media_mapping_approved_at"] = now().isoformat()
        save(row, data)
    try:
        apply_readback(row, data, remote, adapter, allow_attribute_review=allow_attribute_review)
    except ShopifyError as exc:
        data["error"] = str(exc)
        save(row, data, "uncertain")
        return row
    return row
