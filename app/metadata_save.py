"""Source ownership and signed local edit checks; mutation uses existing routes."""
import json
from pathlib import Path, PurePosixPath

from flask import current_app
from itsdangerous import URLSafeTimedSerializer, BadSignature

from app.metadata_edit import MetadataEditConflict, prepare_edit, source_digest
from app.metadata_workspace import metadata_source, resolved_metadata, _catalogue_root
from app.models import Product, Variation
from app.product_info import validate_product_info

REVIEW_AGE = 4 * 60 * 60
MAX_SHARED_PRODUCTS = 1000


def collection_type_blocker(product, data):
    """Only unlock same-folder modes before any variation setup exists."""
    if data.get("collection_type") not in {"Simple", "Variable Collection"}:
        return "Single Variable uses a different folder owner; changing it requires a reviewed folder conversion."
    children = (Product.query.filter_by(collection_id=product.collection_id)
                .limit(MAX_SHARED_PRODUCTS + 1).all() if product.collection_id else [product])
    if len(children) > MAX_SHARED_PRODUCTS:
        return "Collection exceeds the supported 1000-product review bound."
    if Variation.query.filter(Variation.product_id.in_([child.id for child in children])).first():
        return "Collection type is locked because a product has existing variations (including retained historical variations)."
    root = _catalogue_root()
    owner = metadata_source(product, "shared")
    if root is None or owner["error"] or not owner["path"]:
        return "Restore the collection source before changing its type."
    collection = Path(owner["path"]).parent.resolve()
    try:
        mapped_folders = {str(child.source_relpath) for child in children}
        for folder in collection.iterdir():
            if folder.name.startswith("."):
                continue
            if folder.is_symlink():
                return "Resolve linked collection folders before changing collection type."
            if folder.is_dir() and folder.relative_to(root).as_posix() not in mapped_folders:
                return "Scan all product folders before changing collection type; unindexed folders cannot be checked for variations."
        for child in children:
            override = metadata_source(child, "override")
            if override["error"] and override["exists"]:
                return "Repair invalid product overrides before changing collection type."
            if "collection_type" in override["data"]:
                return "A product override retains a collection type; review that legacy layout before changing the collection."
            effective = resolved_metadata(child, data, override["data"] if override["exists"] else {})
            from app.taxonomy_assignments import variation_drivers
            if (variation_drivers(effective) or effective.get("image_attributes")
                    or effective.get("variation_modifiers")):
                return "Collection type is locked because variation attributes, image folders or modifiers are configured."
            relative = PurePosixPath(child.source_relpath or "")
            if relative.is_absolute() or ".." in relative.parts:
                return "Restore the product folder mapping before changing collection type."
            raw_folder = root / relative
            folder = raw_folder.resolve(strict=True)
            if raw_folder.is_symlink() or folder.parent != collection or not folder.is_dir():
                return "Product folders do not match the current collection layout; a reviewed folder conversion is required."
            if any(path.is_symlink() or path.is_dir() for path in folder.iterdir() if not path.name.startswith(".")):
                return "Collection type is locked because product subfolders may contain variation artwork."
            for name in (".scanned", ".scanned.pending"):
                marker = folder / name
                if not marker.exists():
                    continue
                if marker.is_symlink() or marker.stat().st_size > 1024 * 1024:
                    return "Restore the product scan marker before changing collection type."
                value = json.loads(raw_text(marker))
                if name == ".scanned.pending":
                    return "Finish the pending product scan before changing collection type."
                if value.get("variations") or value.get("variation_count"):
                    return "Collection type is locked because the scan marker retains existing variations."
    except (OSError, ValueError, RuntimeError, AttributeError):
        return "Source or variation setup could not be verified; restore it before changing collection type."
    return None


def raw_text(path):
    with path.open("r", encoding="utf-8", newline="") as handle:
        return handle.read()


def source(product, kind):
    if kind not in {"shared", "override"}:
        raise ValueError("Choose shared collection metadata or product overrides.")
    declared = product.shared_json_relpath if kind == "shared" else product.override_json_relpath
    if declared and (PurePosixPath(declared.replace("\\", "/")).is_absolute() or
                     ".." in PurePosixPath(declared.replace("\\", "/")).parts):
        raise ValueError("Metadata source reference is not a safe catalogue-relative path.")
    root = _catalogue_root()
    item = metadata_source(product, kind, catalogue_root=root)
    if root is None or not item["reference"]:
        raise ValueError("Metadata source unavailable. Restore the catalogue mount.")
    raw_path = root / item["reference"]
    path = raw_path.resolve()
    try:
        path.relative_to(root)
    except ValueError:
        raise ValueError("Metadata destination is outside the authorised catalogue.") from None
    if path.name != "product_info.json" or not path.parent.is_dir() or raw_path.is_symlink():
        raise ValueError("Metadata destination is not an authorised product definition.")
    if kind == "override":
        shared = metadata_source(product, "shared", catalogue_root=root)
        if shared["reference"] and path == (root / shared["reference"]).resolve():
            raise ValueError("This layout has one JSON owner. Use Edit Shared Collection Data.")
        if product.source_relpath and path != (root / product.source_relpath / "product_info.json").resolve():
            raise ValueError("The selected override does not belong to this product folder.")
    if path.exists() and (not item["exists"] or item["error"]):
        raise ValueError("Existing metadata must be restored or corrected before saving.")
    text = raw_text(path) if path.exists() else "{}"
    source_digest(text)
    return path, text, item


def override_collection_relpath(product, target):
    """Reuse the shared JSON owner, confined to the actual containing collection."""
    root = _catalogue_root()
    if root is None:
        raise ValueError('Collection scan unavailable. Restore the configured catalogue mount before saving.')
    shared, _, _ = source(product, 'shared')
    collection = shared.parent
    if (not shared.is_file() or collection == root or collection.parent != root
            or target.parent.parent != collection):
        raise ValueError('Collection scan context is invalid. Restore the shared product_info.json in this product\'s containing collection and rescan its source mapping before saving.')
    try:
        return collection.relative_to(root).as_posix()
    except ValueError:
        raise ValueError('Collection scan destination is outside the configured catalogue root.') from None


def revision(product, kind):
    from app.taxonomy_assignments import options
    path, text, item = source(product, kind)
    result = {"product": product.id, "sku": product.sku, "kind": kind, "source": item["reference"],
              "exists": path.exists(), "digest": source_digest(text),
              "registry": options()["digest"]}
    if kind == "override":
        _, shared, info = source(product, "shared")
        result["shared"] = [info["reference"], source_digest(shared)]
    else:
        children = Product.query.filter_by(collection_id=product.collection_id).order_by(Product.id).limit(MAX_SHARED_PRODUCTS+1).all() if product.collection_id else [product]
        if len(children) > MAX_SHARED_PRODUCTS:
            raise ValueError("Shared scope exceeds the supported review bound.")
        dependencies = []
        for child in children:
            override = metadata_source(child, "override")
            if override["reference"] == item["reference"]:
                continue
            dependencies.append([child.id, child.source_relpath, override["reference"], override["error"],
                source_digest(raw_text(override["path"])) if override["path"] else None])
        result["children"] = source_digest(json.dumps(dependencies, sort_keys=True))
        result["collection_type_blocker"] = collection_type_blocker(product, json.loads(text))
    return result


def serializer():
    return URLSafeTimedSerializer(current_app.secret_key, salt="tlc-metadata-local-edit-v1")


def review_token(product, kind):
    return serializer().dumps(revision(product, kind))


def verify_revision(product, kind, token):
    if not isinstance(token, str) or not token or len(token) > 16384:
        raise MetadataEditConflict("A valid source review is required. Reload the editor before saving.")
    try:
        saved = serializer().loads(token, max_age=REVIEW_AGE)
    except (BadSignature, TypeError):
        raise MetadataEditConflict("Edit review is missing, invalid or expired. Reload the editor; your draft is not saved.") from None
    if saved != revision(product, kind):
        raise MetadataEditConflict("Source, inheritance or registry changed since opening. Reload and review your draft before saving.")
    return saved


def prepare_request(product, kind, payload):
    saved = verify_revision(product, kind, payload.get("revision"))
    path, text, _ = source(product, kind)
    if payload.get("replace"):
        raise ValueError("Whole-document replacement is not supported. Reload the editor to use reviewed patches.")
    changes, removals = payload.get("data", {}), payload.get("remove_paths", [])
    if not isinstance(removals, list) or len(removals) > 1000:
        raise ValueError("Use a bounded list of explicit removal paths.")
    edit = prepare_edit(text, changes, expected_digest=saved["digest"],
                        kind="collection" if kind == "shared" else "override", remove_paths=removals)
    if edit.validation.valid:
        before = json.loads(text)
        if ('shopify_product_type' in edit.data and
                edit.data['shopify_product_type'] != before.get('shopify_product_type')):
            raise ValueError('Use the parent-category Product Type selector; historic free-text labels may be retained or removed, not newly authored here.')
        if ('shopify_product_type_key' in edit.data and
                edit.data['shopify_product_type_key'] != before.get('shopify_product_type_key')):
            from app.organisation import product_type
            product_type({'shopify_product_type_key': edit.data['shopify_product_type_key']})
    if edit.validation.valid:
        from app.customisation_templates import check_assignments
        check_assignments(json.loads(text), edit.data)
    if kind == "override" and any(key in edit.data for key in ("sku_prefix", "collection_type")):
        # Existing historic keys are preserved but cannot be introduced/changed.
        before = json.loads(text)
        if any(edit.data.get(k) != before.get(k) for k in ("sku_prefix", "collection_type")):
            raise ValueError("Layout and SKU prefix belong to shared metadata, not a child override.")
    if kind == "shared":
        before = json.loads(text)
        if "sku_prefix" in before and edit.data.get("sku_prefix") != before["sku_prefix"]:
            raise ValueError("Changing an existing SKU allocation prefix requires a separate reviewed operation.")
        if "collection_type" in before and edit.data.get("collection_type") != before["collection_type"]:
            blocker = collection_type_blocker(product, before)
            if blocker:
                raise ValueError(blocker)
            if edit.data.get("collection_type") not in {"Simple", "Variable Collection"}:
                raise ValueError("Single Variable changes the product folder owner; a reviewed folder conversion is required.")
    if edit.validation.valid:
        from app.inventory.product_bom import check_changed_references
        if 'production' in edit.data and kind == 'shared':
            check_changed_references(json.loads(text).get('production', {}), edit.data['production'],
                                     product=product, document=edit.data)
        effective = edit.data
        if kind == "override":
            _, shared, _ = source(product, "shared")
            shared = json.loads(shared)
            effective = resolved_metadata(product, shared, edit.data)
            if 'production' in edit.data:
                check_changed_references(json.loads(text).get('production', {}), edit.data['production'],
                                         inherited=shared.get('production', {}), product=product, document=effective)
        else:
            children = Product.query.filter_by(collection_id=product.collection_id).limit(MAX_SHARED_PRODUCTS+1).all() if product.collection_id else [product]
            if len(children) > MAX_SHARED_PRODUCTS:
                raise ValueError("Shared edit exceeds the 1000-product review bound; narrow the catalogue scope first.")
            for child in children:
                override = metadata_source(child, "override")
                # Single Variable shares one owner; don't merge its source twice.
                if override["reference"] == saved["source"]:
                    continue
                if override["exists"] and override["error"]:
                    raise ValueError(f"Child {child.sku} has invalid override metadata; repair it before a shared save.")
                child_effective = resolved_metadata(child, edit.data, override["data"] if override["exists"] else {})
                result = validate_product_info(child_effective, "collection")
                if not result.valid:
                    raise ValueError(f"Shared change is invalid for {child.sku}: {result.errors[0].message}")
        result = validate_product_info(effective, "collection")
        if not result.valid:
            raise ValueError("Effective inherited metadata is invalid: " + result.errors[0].message)
    return path, edit
