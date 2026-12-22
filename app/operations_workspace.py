"""Read-only Scanner readiness and bounded Operations presentation."""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime

from flask import current_app, url_for
from sqlalchemy import func, or_, text
from sqlalchemy.orm import joinedload, lazyload

from app import db
from app.collection_identity import collection_display_name
from app.database import migration_head
from app.intake_warnings import blocking_count, warning_presentation
from app.models import CatalogueOperation, CatalogueOperationItem, Collection, Product, Settings
from app.utils.discord import configuration_summary
from app.utils.operation_control import get_active_operation
from app.utils.operation_live import persisted_live_state
from app.utils.redaction import redact_diagnostic, runtime_redaction_paths

TERMINAL_STATUSES = {"succeeded", "partial", "failed", "interrupted"}
STATUS_LABELS = {
    "running": "Running", "succeeded": "Completed", "partial": "Partially completed",
    "failed": "Failed", "interrupted": "Interrupted", "pending": "Queued",
}
TYPE_LABELS = {
    'shopify_status_refresh': 'Shopify Status Refresh',
    "shopify_draft_publish": "Shopify Draft Publish",
    "append": "Append", "product_update": "Update", "shared_collection_update": "Shared collection update",
    "full": "Full", "reconstruction": "Reconstruction", "intake_group": "Catalogue Intake — Group Images",
    "intake_folder_edit": "Catalogue Intake — Edit Folder Structure",
    "intake_image_rename": "Catalogue Intake — Rename Images",
    "intake_metadata_save": "Catalogue Intake — Save Metadata",
    "intake_catalogue_handoff": "Catalogue Intake — Catalogue Handoff",
    "intake_structured_import": "Catalogue Intake — Import Structured Folder",
    "woo_connection_test": "WooCommerce Connection Test",
    "product_relationship_update": "Product Relationships Update",
    "taxonomy_registry_update": "Local Taxonomy Registry Update",
    "woo_publish_preview": "WooCommerce Publish Preview",
    "woo_controlled_publish": "WooCommerce Controlled Publish",
    "shopify_promotion_publish": "Shopify Promotion Publish",
}
SCAN_MODES = (
    {
        "key": "append", "label": "Append", "impact": "Focused", "confirmation": "Confirm append scan",
        "description": "Discovers catalogue items that have not already been marked as scanned. It creates new parent and variation projections while preserving existing projected products and SKU identities.",
        "details": "Writes scanner markers for completed items, refreshes SQLite for affected parents, and may copy required images to the output mount. Existing scanned products are left unchanged.",
    },
    {
        "key": "update", "label": "Update", "impact": "Targeted", "confirmation": "Confirm update scan",
        "description": "Processes products selected by the established update-marker workflow and refreshes their complete parent projection. Unrelated products and collections are not selected.",
        "details": "Consumes successful update intent only after database and marker finalisation. Existing product, variation, SKU, and Woo placeholder identities are preserved. Images may be copied to the output mount.",
    },
    {
        "key": "full", "label": "Full", "impact": "Catalogue-wide", "confirmation": "I understand; run full scan",
        "description": "Runs the intentional exhaustive catalogue workflow across every resolvable collection. It can take substantially longer and may affect many products and collections.",
        "details": "Uses the established intentional full-scan SKU-index and marker behaviour, refreshes SQLite projections, reconciles missing catalogue state, and may copy images to the output mount. It does not implement rollback.",
    },
)


def _path_state(path, *, writable=False):
    available = bool(path and os.path.isdir(path))
    if available:
        available = os.access(path, os.R_OK | (os.W_OK if writable else 0))
    return available


def scanner_readiness():
    settings = Settings.query.first()
    catalogue_ok = _path_state(settings.product_folder if settings else None)
    database_ok = False
    integrity = "unavailable"
    try:
        db.session.execute(text("SELECT 1"))
        database_ok = True
        if db.engine.dialect.name == "sqlite":
            integrity = db.session.execute(text("PRAGMA quick_check")).scalar() or "unavailable"
        else:
            integrity = "available"
    except Exception:
        db.session.rollback()
    app_data_ok = database_ok and os.path.isdir(current_app.instance_path)
    active = get_active_operation()
    return {
        "checks": [
            {"key": "catalogue", "label": "Catalogue available", "ok": catalogue_ok, "detail": "Readable source mount" if catalogue_ok else "Catalogue mount is unavailable or unreadable"},
            {"key": "app_data", "label": "App data available", "ok": app_data_ok, "detail": f"Database ready · migration {migration_head()}" if app_data_ok else "Persistent app data or database is unavailable"},
            {"key": "integrity", "label": "Database integrity", "ok": integrity == "ok", "detail": "SQLite quick check passed" if integrity == "ok" else "SQLite quick check did not pass"},
        ],
        "ready": catalogue_ok and app_data_ok and integrity == "ok" and active is None,
        "mounts_ready": catalogue_ok and app_data_ok and integrity == "ok",
        "active": active,
        "discord": configuration_summary(),
    }


def _safe_scope(row):
    try:
        value = json.loads(row.scope or "{}")
    except (TypeError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def _duration(row):
    if not row.started_at:
        return None
    end = row.finished_at or datetime.now(UTC).replace(tzinfo=None)
    return max(0, int((end - row.started_at).total_seconds()))


def _live_run(operation_id, row=None):
    if row is not None:
        persisted = persisted_live_state(row)
        if persisted:
            return persisted
    from app.utils.scan_runner import operation_run_snapshot
    return operation_run_snapshot(operation_id)


def _discord_view(operation_id, row=None):
    if row:
        from app.shopify_notifications import events_view
        events = events_view(row)
        if events:
            state = events[-1]["state"]
            return {"state": state, "label": "Publishing delivery: " + state.replace("_", " "), "events": events}
    run = _live_run(operation_id, row)
    if run and run.get("discord"):
        return run["discord"]
    config = configuration_summary()
    if config["state"] == "disabled":
        return {"state": "disabled", "label": "Discord disabled", "events": []}
    if config["state"] == "not_configured":
        return {"state": "not_configured", "label": "Discord not configured", "events": []}
    return {"state": "not_recorded", "label": "Delivery not retained after restart", "events": []}


def _presentation_paths():
    settings = Settings.query.first()
    return runtime_redaction_paths(
        catalogue=settings.product_folder if settings else None,
        output=settings.output_folder if settings else None,
        instance=current_app.instance_path,
    )


def _woo_publish_presentation(summary, row):
    """Return a complete, bounded view model for every publish lifecycle state."""

    source = summary if isinstance(summary, dict) else {}
    counts = source.get("counts") if isinstance(source.get("counts"), dict) else {}
    taxonomy = source.get("taxonomy") if isinstance(source.get("taxonomy"), dict) else {}
    status = row.status or "pending"
    if status == "pending":
        heading = "Controlled publishing queued"
        message = "Controlled publishing is queued. Counts will appear when processing begins."
    elif status == "running":
        heading = "Controlled publishing in progress"
        message = "Controlled publishing is in progress. Verified counts will appear as each stage completes."
    elif row.recovery_state not in (None, "none") or source.get("recovery_required"):
        heading = "Recovery review required"
        message = "Remote state requires reconciliation before a safe resume can be reviewed."
    elif status == "succeeded":
        heading = "Verified publication summary"
        message = "Controlled two-pass publishing completed and the displayed remote state was verified."
    elif status == "interrupted":
        heading = "Controlled publishing interrupted"
        message = "Publishing was interrupted. Review verified remote state and recovery guidance before continuing."
    elif status == "failed" and not int(source.get("write_request_count", 0) or 0):
        heading = "Publishing stopped before any Woo write"
        message = "Publishing failed before a Woo write was sent. Review the diagnostic before retrying."
    elif status == "partial":
        heading = "Publishing completed with attention"
        message = "Verified remote writes were retained. Review failed or pending items before a safe resume."
    else:
        heading = "Controlled publishing failed"
        message = "Publishing failed safely. Review the remote diagnostic and verified state before retrying."
    defaults = {
        "store_host": "Configured store", "selected_products": 0, "created": 0,
        "updated": 0, "no_change": 0, "verified_products": 0,
        "failed_products": 0, "pending_relationship_count": 0, "request_count": 0,
        "write_request_count": 0, "duration_ms": 0, "recovery_required": False,
        "failure": None, "product_results": [], "pending_relationships": [],
        "woo_errors": [], "diagnostics_truncated": 0,
    }
    view = {**defaults, **source}
    view["counts"] = {
        "variations_verified": 0, "images_verified": 0,
        "relationships_applied": 0, "failures": 0, **counts,
    }
    view["taxonomy"] = {"created": 0, "reused": 0, "failed": 0, "failures": [], **taxonomy}
    view["product_results"] = [
        {
            "product_id": None, "sku": "", "title": "Product", "action": "unknown",
            "status": "unknown", "woo_id": None, "variations": [], "relationships": {},
            "error": None, **item,
        }
        for item in view["product_results"][:10] if isinstance(item, dict)
    ]
    view["pending_relationships"] = [item for item in view["pending_relationships"][:100] if isinstance(item, dict)]
    view["woo_errors"] = [
        {
            "method": "Unknown", "stage": "controlled_publish", "sku": None,
            "title": None, "object_type": "remote_object", "object_label": "Remote object",
            "http_status": None, "category": "remote_error", "remote_code": None,
            "message": "A bounded WooCommerce error was recorded.", "fields": {},
            "retry_state": "review_required", "remote_verified": False,
            "uncertain": False, "recovery_required": False,
            "guidance": "Review this operation before retrying.", "timestamp": None,
            **item,
            "fields": item.get("fields") if isinstance(item.get("fields"), dict) else {},
        }
        for item in view["woo_errors"][:10] if isinstance(item, dict)
    ]
    view.update({"heading": heading, "state_message": message, "is_terminal": status in TERMINAL_STATUSES})
    return view


def operation_view(row, *, redaction_paths=None):
    scope = _safe_scope(row)
    persisted_summary = scope.get("operation_summary") if isinstance(scope.get("operation_summary"), dict) else {}
    live = _live_run(row.id, row)
    if row.operation_type=='shopify_draft_publish':
        from app.publishing_progress import view as publishing_view
        live=publishing_view(row)
    active_summary = (live or {}).get("summary") or persisted_summary
    source = scope.get("collection_relpath") or scope.get("source_relpath")
    live_warnings = int((live or {}).get("counts", {}).get("warnings", 0) or 0)
    warning_view = warning_presentation(active_summary, status=row.status)
    warning_count = warning_view['count'] if 'severity_warnings' in active_summary else max(live_warnings, warning_view["count"])
    if row.operation_type == "woo_connection_test":
        warning_count = max(warning_count, int(active_summary.get("optional_limitations", 0) or 0))
    status_label = STATUS_LABELS.get(row.status, row.status.title())
    if row.operation_type == "woo_connection_test" and row.status == "partial":
        status_label = "Completed with limitations"
    if row.status == "succeeded" and live_warnings:
        status_label = "Completed with findings"
    from app.operation_reporting import interpretation
    reporting = interpretation(row)
    summary_errors = active_summary.get('errors') or 0
    summary_error_count = len(summary_errors) if isinstance(summary_errors, list) else blocking_count({'errors': summary_errors})
    if row.operation_type != 'woo_connection_test':
        status_label = reporting['label']
    if row.operation_type=='shopify_draft_publish' and live:
        health=live.get('status')
        if health in {'running','queued','waiting','stalled','recovery_required','attention'}:
            status_label={'running':'Running — server worker','queued':'Queued — server worker','waiting':'Waiting — durable continuation','stalled':'Stalled — worker lease unavailable','recovery_required':'Recovery Required','attention':'Needs Attention — no continuing worker'}.get(health,health)
            reporting={**reporting,'execution':health}
    if scope.get('scheduled_run'):
        status_label = 'Internal stage — ' + status_label
    return {
        "id": row.id, "short_id": row.id[:8], "type": row.operation_type,
        "type_label": TYPE_LABELS.get(row.operation_type, row.operation_type.replace("_", " ").title()),
        "status": reporting['execution'], "status_label": status_label,
        "original_status": row.status, "interpretation_corrected": reporting['corrected'],
        "started_at": row.started_at, "finished_at": row.finished_at, "duration": _duration(row),
        "attempted": row.products_attempted, "succeeded": row.products_succeeded,
        "failed": row.products_failed, "missing": row.products_missing, "restored": row.products_restored,
        "warning_count": warning_count,
        "warning_groups": warning_view["groups"],
        "blocking_count": blocking_count(active_summary, row=row),
        "error_count": max(summary_error_count, int((live or {}).get("counts", {}).get("failures", 0) or 0), row.products_failed + int(bool(row.error))),
        "scope": scope, "scope_label": ("Promotion " + str(scope.get("promotion_id", ""))[:8]
            if row.operation_type == "shopify_promotion_publish" else
            source or scope.get("sku") or scope.get("store_hostname") or "Catalogue"),
        "recovery_state": row.recovery_state or "none", "recoverable": row.recovery_state not in (None, "none"),
        "marker_state": row.marker_state, "error": redact_diagnostic(row.error, paths=redaction_paths, limit=1000) if row.error else None,
        "discord": _discord_view(row.id, row), "live": live,
        "summary": active_summary,
        "warning_summary": active_summary.get("warning_summary", []),
        "warning_entries": active_summary.get("warning_entries", []),
        "detail_url": url_for("main.operation_detail", operation_id=row.id),
    }


def parse_operation_filters(args):
    try:
        page = max(1, int(args.get("page", "1")))
        per_page = int(args.get("per_page", "25"))
    except ValueError as error:
        raise ValueError("Invalid operation pagination") from error
    if per_page not in {25, 50, 100}:
        per_page = 25
    status = args.get("status", "")
    operation_type = args.get("type", "")
    attention = args.get("attention", "")
    recoverable = args.get("recoverable", "")
    sort = args.get("sort", "started")
    order = args.get("order", "desc")
    if status and status not in {"running", *TERMINAL_STATUSES}:
        raise ValueError("Invalid operation status")
    if operation_type and operation_type not in TYPE_LABELS:
        raise ValueError("Invalid operation type")
    if attention not in {"", "warnings", "errors"} or recoverable not in {"", "yes", "no"}:
        raise ValueError("Invalid operation filter")
    if sort not in {"started", "finished", "status", "type"} or order not in {"asc", "desc"}:
        raise ValueError("Invalid operation sorting")
    return {"page": page, "per_page": per_page, "status": status, "type": operation_type,
            'stages': args.get('stages') == 'yes',
            "attention": attention, "recoverable": recoverable, "q": args.get("q", "")[:100],
            "sort": sort, "order": order}


def operations_browser(filters):
    query = CatalogueOperation.query
    if not filters.get('stages') and not filters.get('q'):
        query = query.filter(~CatalogueOperation.scope.like('%"scheduled_run"%'))
    if filters["status"]:
        query = query.filter(CatalogueOperation.status == filters["status"])
    if filters["type"]:
        query = query.filter(CatalogueOperation.operation_type == filters["type"])
    if filters["attention"] == "warnings":
        query = query.filter(or_(CatalogueOperation.status == "partial", CatalogueOperation.recovery_state != "none"))
    elif filters["attention"] == "errors":
        query = query.filter(or_(CatalogueOperation.products_failed > 0, CatalogueOperation.error.isnot(None)))
    if filters["recoverable"] == "yes":
        query = query.filter(CatalogueOperation.recovery_state != "none")
    elif filters["recoverable"] == "no":
        query = query.filter(CatalogueOperation.recovery_state == "none")
    if filters["q"]:
        needle = f"%{filters['q']}%"
        query = query.filter(or_(CatalogueOperation.id.ilike(needle), CatalogueOperation.scope.ilike(needle)))
    columns = {"started": CatalogueOperation.started_at, "finished": CatalogueOperation.finished_at,
               "status": CatalogueOperation.status, "type": CatalogueOperation.operation_type}
    column = columns[filters["sort"]]
    query = query.order_by(column.asc() if filters["order"] == "asc" else column.desc(), CatalogueOperation.id.desc())
    page, size = filters["page"], filters["per_page"]
    # A scalar count keeps the sorted page bounded and shares its read snapshot.
    count = query.order_by(None).with_entities(func.count(CatalogueOperation.id)).scalar_subquery()
    rows = query.add_columns(count).offset((page - 1) * size).limit(size).all()
    total = rows[0][1] if rows else (query.order_by(None).count() if page > 1 else 0)
    pages = max(1, (total + size - 1) // size)
    redaction_paths = _presentation_paths()
    items = [operation_view(row, redaction_paths=redaction_paths) for row, _ in rows]

    # Resolve portable collection and product labels in two bounded queries.
    skus = {item["scope"].get("sku") for item in items if item["scope"].get("sku")}
    products = (Product.query.options(lazyload(Product.categories), lazyload(Product.tags),
                                      joinedload(Product.collection))
                .filter(Product.sku.in_(skus)).all()) if skus else []
    product_map = {product.sku: product for product in products}
    relpaths = {item["scope"].get("collection_relpath") for item in items if item["scope"].get("collection_relpath")}
    collection_map = {p.collection.source_relpath: p.collection for p in products
                      if p.collection and p.collection.source_relpath in relpaths}
    missing = relpaths.difference(collection_map)
    if missing:
        for collection in Collection.query.filter(Collection.source_relpath.in_(missing)):
            collection_map[collection.source_relpath] = collection
    for item in items:
        product = product_map.get(item["scope"].get("sku"))
        collection = collection_map.get(item["scope"].get("collection_relpath")) or (product.collection if product else None)
        if product:
            item["scope_label"] = product.title
        elif collection:
            item["scope_label"] = collection_display_name(collection)
        item["collection_label"] = collection_display_name(collection) if collection else None
    return {"items": items, "filters": filters, "pagination": {
        "page": page, "pages": pages, "total": total,
        "from": (page - 1) * size + 1 if total else 0,
        "to": min(page * size, total),
        "previous_url": url_for("main.operations", **{**filters, "page": page - 1}) if page > 1 else None,
        "next_url": url_for("main.operations", **{**filters, "page": page + 1}) if page < pages else None,
    }}


def operation_detail_workspace(row, *, item_page=1, item_status=""):
    redaction_paths = _presentation_paths()
    item_query = CatalogueOperationItem.query.filter_by(operation_id=row.id)
    if item_status:
        item_query = item_query.filter_by(status=item_status)
    item_pagination = item_query.order_by(CatalogueOperationItem.started_at.asc(), CatalogueOperationItem.id.asc()).paginate(
        page=max(1, item_page), per_page=50, error_out=False
    )
    skus = {item.sku for item in item_pagination.items if item.sku}
    products = (Product.query.options(lazyload(Product.categories), lazyload(Product.tags),
                                      joinedload(Product.collection))
                .filter(Product.sku.in_(skus)).all()) if skus else []
    product_map = {product.sku: product for product in products}
    item_views = []
    related_products = {}
    related_collections = {}
    for item in item_pagination.items:
        product = product_map.get(item.sku)
        collection = product.collection if product else None
        safe_source = redact_diagnostic(item.source_path, paths=redaction_paths, limit=1000) if item.source_path else None
        item_views.append({
            "id": item.id, "sku": item.sku, "status": item.status,
            "database_state": item.database_state, "marker_state": item.marker_state,
            "source": safe_source, "error": redact_diagnostic(item.error, paths=redaction_paths, limit=1000) if item.error else None,
            "state_label": (
                {
                    "pending": "Awaiting remote publication",
                    "parent_verified": "Parent remotely verified",
                    "verified": "Remote state verified",
                    "identity_not_persisted": "No verified remote identity persisted",
                    "taxonomy_failed": "Required taxonomy unresolved",
                    "remote_publish_failed": "WooCommerce request failed",
                    "remote_reconciliation_required": "Remote reconciliation required",
                }.get(item.database_state, str(item.database_state or "unknown").replace("_", " ").title())
                if row.operation_type == "woo_controlled_publish" else None
            ),
            "started_at": item.started_at, "finished_at": item.finished_at,
            "product": {"id": product.id, "title": product.title, "url": url_for("main.product_detail", product_id=product.id)} if product else None,
            "collection": {"id": collection.id, "name": collection_display_name(collection), "url": url_for("main.collection_detail", collection_id=collection.id)} if collection else None,
        })
        if product:
            related_products[product.id] = item_views[-1]["product"]
        if collection:
            related_collections[collection.id] = item_views[-1]["collection"]
    view = operation_view(row, redaction_paths=redaction_paths)
    from app.operation_reporting import verified_recovery_links
    repaired_by = verified_recovery_links(CatalogueOperation.query.filter_by(
        operation_type='shopify_draft_publish').all()).get(row.id) if row.operation_type == 'shopify_draft_publish' else None
    if repaired_by:
        view['resolved_by'] = repaired_by
        view['status_label'] = 'Resolved — original execution retained'
        view['recoverable'] = False
        view['resolved_error'], view['error'] = view['error'], None
    live = view["live"] or {}
    timeline = [
        {"label": "Operation started", "state": "complete", "at": row.started_at},
        {"label": (live.get("stage") or "Scanner processing").replace("_", " ").title(), "state": "active" if row.status == "running" else "complete", "at": None},
    ]
    if row.finished_at:
        timeline.append({"label": view["status_label"], "state": "error" if row.status == "failed" else "complete", "at": row.finished_at})
    if row.operation_type=='shopify_draft_publish' and live.get('logs'):
        timeline=[{'label':entry['line'],'state':'error' if entry.get('severity')=='error' else 'complete','at':None}
            for entry in live['logs'][-40:] if isinstance(entry,dict) and entry.get('line')]
    retry_mode = {"append": "append", "product_update": "update", "full": "full"}.get(row.operation_type)
    intake = None
    if row.operation_type in {"intake_group", "intake_folder_edit", "intake_image_rename", "intake_metadata_save", "intake_catalogue_handoff", "intake_structured_import"}:
        summary = view.get("summary") or {}
        prepared_relpath = summary.get("prepared_relpath")
        groups = []
        prepared_url = None
        navigation = None
        if isinstance(prepared_relpath, str) and prepared_relpath.startswith("Prepared/"):
            try:
                from app.image_preparation import browse_intake, configured_intake_root

                prepared = browse_intake(configured_intake_root(), prepared_relpath)
                remaining_files = 5000
                pending = list(prepared["directories"][:200])
                while pending and len(groups) < 200:
                    directory = pending.pop(0)
                    if remaining_files <= 0:
                        break
                    child = browse_intake(configured_intake_root(), directory["path"])
                    filenames = [image["name"] for image in child["images"][:remaining_files]]
                    remaining_files -= len(filenames)
                    groups.append({
                        "name": directory["name"],
                        "path": directory["path"],
                        "files": filenames,
                    })
                    pending.extend(child["directories"][: max(0, 200 - len(groups) - len(pending))])
                prepared_url = url_for("main.image_preparation", path=prepared_relpath)
            except (OSError, ValueError):
                groups = []
        if (
            prepared_url
            and row.status in {"succeeded", "partial"}
            and not view["recoverable"]
        ):
            try:
                from app.intake_navigation import prepared_result_navigation

                navigation = prepared_result_navigation(
                    configured_intake_root(), prepared_relpath
                )
            except (OSError, ValueError):
                navigation = None
        if navigation is None:
            if view["recoverable"]:
                heading = "Catalogue Intake recovery required"
                state_label = "Recovery required"
                explanation = "Recovery must be resolved before another Catalogue Intake stage can be opened."
            elif row.status in {"running", "pending"}:
                heading = "Catalogue Intake operation in progress"
                state_label = "Running"
                explanation = (
                    "This operation is still running. The next action will appear automatically "
                    "after successful completion."
                )
            elif row.status == "interrupted":
                heading = "Operation interrupted"
                state_label = "Interrupted"
                explanation = "This operation was interrupted. Review its recovery state before continuing."
            elif row.status == "failed":
                heading = "Catalogue Intake operation failed"
                state_label = "Failed"
                explanation = "This operation failed. No next action is available. Review the failure details before continuing."
            elif row.status in {"succeeded", "partial"} and not prepared_url:
                heading = "Prepared result unavailable"
                state_label = "Action unavailable"
                explanation = "Prepared result is no longer available. Return to Catalogue Intake to review current results."
            else:
                heading = "Catalogue Intake action unavailable"
                state_label = "Action unavailable"
                explanation = "No safe next action is currently available for this Catalogue Intake operation."
            navigation = {
                "primary_action": None,
                "explanation": explanation,
                "heading": heading,
                "state_label": state_label,
            }
        intake = {
            "direct_result_url": url_for('main.image_preparation_direct_result', operation_id=row.id)
                if 'intake_file_transaction' in view['scope'] else None,
            "is_grouping": row.operation_type == "intake_group",
            "is_folder_edit": row.operation_type == "intake_folder_edit",
            "is_image_rename": row.operation_type == "intake_image_rename",
            "is_metadata_save": row.operation_type == "intake_metadata_save",
            "is_handoff": row.operation_type == "intake_catalogue_handoff",
            "is_structured_import": row.operation_type == "intake_structured_import",
            "source_relpath": view["scope"].get("source_relpath"),
            "prepared_relpath": prepared_relpath,
            "prepared_url": prepared_url,
            "navigation": navigation,
            "next_action": navigation.get("primary_action"),
            "groups": groups,
            "workflow_status": summary.get("workflow_status") or view["scope"].get("workflow_status"),
            "failed_stage": summary.get("failed_stage"),
            "staging_cleanup": summary.get("staging_cleanup"),
            "prefix": summary.get("prefix"),
            "renamed_images": summary.get("renamed_images"),
            "parent_images": summary.get("parent_images"),
            "variation_images": summary.get("variation_images"),
            "other_images": summary.get("other_images"),
            "proposal_digest": summary.get("proposal_digest") or view["scope"].get("proposal_digest"),
            "metadata_action": summary.get("metadata_action"),
            "collection_type": summary.get("collection_type"),
            "sku_prefix": summary.get("sku_prefix"),
            "publishing_intent": summary.get("publishing_intent"),
            "category_count": summary.get("category_count"),
            "tag_count": summary.get("tag_count"),
            "attribute_count": summary.get("attribute_count"),
            "image_attribute_count": summary.get("image_attribute_count"),
            "modifier_count": summary.get("modifier_count"),
            "rollback_state": summary.get("rollback_state"),
            "recovery_state": summary.get("recovery_state"),
            "predecessor_relpath": summary.get("predecessor_relpath"),
            "predecessor_cleanup": summary.get("predecessor_cleanup"),
            "retry_url": (
                url_for("main.image_preparation_handoff", path=view["scope"].get("source_relpath"))
                if row.operation_type == "intake_catalogue_handoff" and view["scope"].get("source_relpath")
                else url_for(
                    "main.image_preparation_import_structured",
                    path=view["scope"].get("source_relpath"),
                    mode=summary.get("import_mode") or view["scope"].get("import_mode") or "review",
                )
                if row.operation_type == "intake_structured_import" and view["scope"].get("source_relpath")
                else url_for("main.image_preparation_folders_edit", path=view["scope"].get("source_relpath"))
                if row.operation_type == "intake_folder_edit" and view["scope"].get("source_relpath")
                else url_for("main.image_preparation_rename", path=view["scope"].get("source_relpath"))
                if row.operation_type == "intake_image_rename" and view["scope"].get("source_relpath")
                else url_for("main.image_preparation_metadata_edit", path=view["scope"].get("source_relpath"))
                if row.operation_type == "intake_metadata_save" and view["scope"].get("source_relpath")
                else url_for("main.image_preparation_group", path=view["scope"].get("source_relpath"))
                if view["scope"].get("source_relpath")
                else None
            ),
            "folder_editor_url": url_for("main.image_preparation_folders_edit", path=prepared_relpath) if row.operation_type == "intake_group" and prepared_relpath else None,
            "rename_preview_url": url_for("main.image_preparation_rename", path=prepared_relpath) if row.operation_type == "intake_folder_edit" and prepared_relpath else None,
            "metadata_next": row.operation_type == "intake_image_rename" and summary.get("workflow_status") == "metadata_required",
            "metadata_editor_url": url_for("main.image_preparation_metadata_edit", path=prepared_relpath) if row.operation_type in {"intake_image_rename", "intake_metadata_save"} and prepared_relpath else None,
            "handoff_review_url": url_for("main.image_preparation_handoff_review", path=prepared_relpath) if row.operation_type == "intake_catalogue_handoff" and prepared_relpath else None,
            "catalogue_destination": summary.get("catalogue_destination"),
            "handoff_action": summary.get("handoff_action"),
            "completion_time": summary.get("completion_time"),
            "staged_verification": summary.get("staged_verification"),
            "promoted_verification": summary.get("promoted_verification"),
            "next_step": summary.get("next_step"),
            "import_mode": summary.get("import_mode") or view["scope"].get("import_mode"),
            "source_preserved": bool(summary.get("source_preserved") or view["scope"].get("source_preserved")),
        }
    woo_publish = (
        _woo_publish_presentation({**view["scope"], **view["summary"]}, row)
        if row.operation_type == "woo_controlled_publish" else None
    )
    return {
        "operation": view, "items": item_views,
        "item_pagination": {"page": item_pagination.page, "pages": item_pagination.pages or 1, "total": item_pagination.total},
        "timeline": timeline, "related_products": list(related_products.values()),
        "related_collections": list(related_collections.values()), "retry_mode": retry_mode,
        "cancellation_supported": False, "intake": intake,
        "woo_connection": view["summary"] if row.operation_type == "woo_connection_test" else None,
        "product_relationships": view["summary"] if row.operation_type == "product_relationship_update" else None,
        "woo_publish_preview": view["summary"] if row.operation_type == "woo_publish_preview" else None,
        "woo_controlled_publish": woo_publish,
    }
