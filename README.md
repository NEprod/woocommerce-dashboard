# TLCDashboard

TLCDashboard is a local Flask dashboard for a Shopify workshop. It connects catalogue preparation and reviewed publishing with stock, manufacturing, order fulfilment and Hero campaigns. The repository and some file names retain the former WooCommerce name.

## Operating boundaries

- Keep both the authored catalogue and the protected instance. The catalogue owns shared and override `product_info.json`, SKU markers and source images. The instance holds SQLite, settings, stock movements, orders and verification receipts. A rescan cannot reconstruct the entire instance.
- Shopify is the default for new setup. Existing installations retain their platform. A missing commerce file on an older unmanaged instance still selects the historical fallback. Check the protected settings before assuming a store has switched.
- Legacy WooCommerce connections and writes are disabled by default. See [recovery access](docs/CURRENT_STATE.md#legacy-recovery-access) before using older instructions.
- Start with the [roadmap](docs/ROADMAP.md) for the current stabilisation work. Numbered release notes from earlier versions refer to separate development cycles. The [UI plan](docs/UI_CONSISTENCY_PLAN.md) and [design system](docs/DESIGN_SYSTEM.md) govern interface changes.

## Catalogue

Product Detail now presents the resolved parent/variation workspace, metadata
provenance, ordered catalogue image diagnostics, and read-only stored website
URLs. Guided editors preserve the real ownership model: one collection document
supplies shared defaults and an optional partial product override stores only
intentional differences. Advanced JSON remains available as an explicit expert
mode, and every save continues through the protected backup, atomic-write, and
scanner update workflow.
Catalogue lifecycle labels remain local scanner state. Separately, resolved
`live` is shown as Published or Draft intent. A publishing review compares that intent with remote state. Retain the existing product identity after a partial creation and reconcile uncertain writes before retrying.
The Collections workspace provides server-backed browsing and a resolved
Collection Detail view for metadata health, catalogue lifecycle, publishing
intent, overrides, source-image coverage, affected products, and recent scoped
operations. Collection JSON remains authoritative and editing continues through
the existing Collection Metadata Editor.

Catalogue Intake uses the optional dedicated `/intake` mount. Independently
accessible grouping, folder naming, image naming and canonical JSON stages offer
reactive read-only previews and one explicit Accept action. Accepted preparation
changes originals in place, without permanent Prepared/Staging copies. A separate
explicit final action safely moves the finished folder once into the catalogue
and registers only that collection through the existing append scanner. Failed
registration is retryable without reimporting. No Intake action publishes to
Shopify; existing unfinished legacy folders are preserved. See the
[workflow, safety and acceptance guide](docs/INTAKE_FILE_TOOLS.md).

## Current capabilities

- First-user setup with deployment readiness and either an explicitly confirmed initial scan or an explicit empty-catalogue start.
- Simple, Variable Collection, and Single Variable scanning.
- Shared collection metadata with optional per-product overrides.
- Stable local SKU markers and variation generation.
- Image preparation and SQLite ingestion.
- Single-process catalogue operation locking and persistent operation history.
- A schema-backed product JSON editor, in-app metadata reference/templates, and Discord scan/ingest notifications.
- Shopify review, publication and recovery with stored identities and receipts.
- Inventory, manufacturing runs, Adaptive Stock and order fulfilment.

The catalogue projection retains every emitted scanner row, exact collection relationships, queryable taxonomy/publication metadata, and portable source provenance. Ordinary append/update ingestion commits each complete parent graph as one SQLite transaction, with atomic marker/index replacement and recoverable pending identities across filesystem/database failures. Emitted variation sets reconcile in place, and only explicitly exhaustive successful scopes can mark catalogue products missing. Shared metadata edits use an exhaustive collection-limited refresh. Setup distinguishes new catalogues from existing marker identities and offers identity-preserving reconstruction without turning an empty database into a full SKU reset. The complete `product_info.json` contract has runtime schemas, fictional examples, editor-safe validation, templates, and an in-app reference. Ordered cross-sell/upsell relationships remain a local authored source of truth. See [Current State](docs/CURRENT_STATE.md) for operating guidance.

## Local development

Requires Python 3.13 or another compatible supported Python 3 version.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp .env.example .env
pytest
python run.py
```

Replace the `SECRET_KEY` and path placeholders in `.env` before startup and keep
Discord disabled during development unless notifications are intentionally being
tested. Missing or recognizable placeholder secret keys are rejected. Application
startup applies versioned SQLite migrations, so use an isolated instance directory
for safety. Existing unversioned Phase 0 databases are backed up and adopted only
when their schema matches the frozen baseline. See [Database Migrations](docs/MIGRATIONS.md).

## Docker

```bash
cp .env.example .env
# Set the three *_HOST mount paths in .env.
docker compose build
docker compose up -d
```

The container listens on port `7485`, runs Gunicorn with one worker and four threads, and expects persistent instance, catalogue, and output mounts. Generic Docker defaults preserve UID/GID `100:100`; Unraid should set `PUID=99`, `PGID=100`, and `UMASK=002`. The entrypoint prepares permissions and then runs Gunicorn non-root through `gosu`. Never bake a live `.env`, database, catalogue, or generated output into the image. Full guidance is in [Docker](docs/DOCKER.md).

Protect `/app/instance` and `/catalogue` together. Use independent `/intake` and `/taxonomy` mounts for those workspaces. Check `PRODUCT_FOLDER`, `INTAKE_ROOT` and `TAXONOMY_ROOT` against the deployed mounts. See the [Unraid installation guide](docs/UNRAID.md) and its separate [Development](unraid/my-tlcdashboard-develop.xml) and [Production](unraid/my-tlcdashboard-production.xml) templates. Reference examples are never installed automatically.

## Project links

- Source: <https://github.com/NEprod/woocommerce-dashboard>
- Container: <https://hub.docker.com/r/neprod/woocommerce-dashboard>

## Documentation

- [Current State](docs/CURRENT_STATE.md)
- [Collections Workspace](docs/COLLECTIONS.md)
- [Catalogue Intake](docs/CATALOGUE_INTAKE.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Scanner Contract](docs/SCANNER_CONTRACT.md)
- [Scanner, Operations, and Discord](docs/SCANNER_OPERATIONS.md)
- [product_info.json Contract](docs/PRODUCT_INFO.md)
- [Data Model](docs/DATA_MODEL.md)
- [Database Migrations](docs/MIGRATIONS.md)
- [Catalogue Operation Control](docs/CATALOGUE_OPERATIONS.md)
- [Storage and Retention](docs/STORAGE_RETENTION.md)
- [Phase 1 Acceptance](docs/PHASE_1_ACCEPTANCE.md)
- [Roadmap](docs/ROADMAP.md)
- [Decisions](docs/DECISIONS.md)
- [Development](docs/DEVELOPMENT.md)
- [Docker](docs/DOCKER.md)
- [Unraid](docs/UNRAID.md)
- [WooCommerce Connection](docs/WOOCOMMERCE_CONNECTION.md)
- [Woo Publish Preview](docs/WOO_PUBLISH_PREVIEW.md)
- [Controlled Woo Publishing](docs/WOO_CONTROLLED_PUBLISHING.md)
- [Security](docs/SECURITY.md)
