# TLCDashboard roadmap

## Phase 1 · Repository recovery and stabilisation · Complete · release approved

Started 21 December 2026 from manufacturing-bom-v2 at 0f51c70. This register records local results only. No deployment or operational changes are implied. Preserve the running store and all historical identity, order, stock and recovery data.

| Milestone | Status | Evidence and next action |
|---|---|---|
| 01 Recovery baseline | Complete | Verified local Git bundle plus 2,416 source files against SHA-256 values in backups/phase1-20261221. Includes pending edits and untracked files. Excludes ignored runtime storage and credentials. |
| 02 Duplicate investigation and prevention | Complete | All 808 copies byte-match revision 48a0548 (22 November). No evidence identifies the copying process. Added a local and Docker source check which rejected all 808 in the local tree. |
| 03 Identical copies | Complete | 704 byte-identical copies removed after checks against live counterparts, the recovery archive and Git history. No originals removed. |
| 04 Differing copies | Complete | 104 older versions removed after verifying every blob at the corresponding path in 48a0548. No unique changes to merge. Preserved all four unpaired files. |
| 05 Migration integrity | Complete | One head, 0033_manufacturing. All nine database migration checks and three new source-integrity tests passed, including duplicate and multiple-head rejection. No database was upgraded in place. |
| 06 Regression repair | Complete locally | Repaired Shopify recovery, readback limits, availability review, Operations queries and phone Save clearance. 4,180 Python checks passed and 12 skipped. All 401 JavaScript checks passed. See the verification report for browser coverage and exceptions. |
| 07 Dead files | Complete | Excluded six unreferenced helpers and desktop tools from server images. Retained source for historical use and kept recovery, print and snapshot dependencies. |
| 08 WooCommerce retirement | Complete | Shopify setup by default. Local Woo recovery requires explicit opt-in. Seven access tests passed. |
| 09 Documentation | Complete | Private independent review, [verification](audit-2026-12-21/phase-1-verification.md), README and recovery instructions updated. |
| 10 Install, upgrade and restore | Complete locally | Network-disabled Docker setup, restore and restart passed. Upgrade from 0032, restore and re-upgrade preserved a fictional BOM. No live migration during testing. |

**Release approval · 22 December.** Approved for GitHub main and develop and Docker Hub develop and latest. Verify both platforms and branch tips after publication. Deployment to Unraid remains separate. See [verification limits](audit-2026-12-21/phase-1-verification.md).

## Next phases

**23 December 2026 · Local milestone.** [Machine profiles, sliced run costs and project links](OPTION_B.md#machine-profiles-and-production-file-review--23-december-2026) are implemented and tested locally for phases 4 and 5. The [planned purchase receiving workflow](OPTION_B.md#receiving-planned-purchases--23-december-2026) also passed local checks. GitHub main and develop and Docker Hub latest and develop were verified at 653437c. Unraid deployment is separate. Keep LightBurn, Illustrator and Photoshop links independent of metadata extraction and stock requirements.

[Option B milestone register](OPTION_B.md) · First workshop release published 22 December 2026. GitHub main and develop verified at d98c9a1. Docker Hub latest and develop verified on AMD64 and ARM64. Unraid deployment and live acceptance remain separate. Certification excluded.

| Phase | Status | Scope |
|---|---|---|
| 2 | In progress | Performance, reliability, scanner and publishing limits. Audit UTC timestamps and legacy SQLAlchemy lookups with regression tests before replacing them. |
| 3 | In progress | UI consistency, navigation and mobile. [Hero planning and rehearsal](HERO_HANDOFF.md) implemented locally. Joint Shopify review, isolated theme pilot, live rollback and publication remain open. |
| 4 | In progress | Workshop library, materials, component entry, profiles and costing. [Material presets and sliced 3MF matching](OPTION_B.md#material-presets-and-sliced-3mf-matching) were published on 22 December 2026 at 46491ce to both branches and both Docker tags. |
| 5 | In progress | Production files, fulfilment, technical files and actual profitability |

The private audit and delivery backlog are a dated snapshot. Use this register for current status. The older notes below include past deployment targets and superseded assumptions.

## Etsy publishing · planned

Separate sales channel after Hero. Keep Shopify as the operating store. Existing Etsy costing does not publish listings.

1. Audit existing mappings, prices, images, personalisation and variation support. Verify current Etsy requirements and test access before implementation.
2. Add a channel-specific listing editor and preview with taxonomy, tags, materials, shipping, processing, prices and variation checks. Preserve shared catalogue content and per-channel overrides.
3. Review a single draft, link the returned listing identity, verify media and variants, and reconcile uncertain writes before retrying. Show potential fees and require separate approval for activation.
4. Pilot updates, readback, pause and recovery. Decide stock sharing, order ingestion and automation separately after manual acceptance.

## Earlier work and acceptance notes

## Accept Operations Health reporting repair

Confirm current issue counters match their filtered lists, local availability is
separate from Shopify/operations, and successful checks with readiness findings do
not become Partial. Preserve recovery cases and historical receipts. Collect the
merchant-only read-only operation breakdown before assigning meaning to the reported
360 historical rows/eight cases. First-time adoption of an existing remote product
without a retained identity remains a separately reviewed linking/onboarding task;
do not expand this repair into a new reconciliation engine. See OPERATIONS_HEALTH.md.

Variant metafield / package sync reporting follow-up: correct acceptance-only
completion, retain failed/uncertain stage safety, and add bounded read-only variant/
navigation evidence matrices. No new formatted dimensions/navigation system, theme
release, scope, migration, rates or checkout changes. Draft selected-variant display
remains a separately approved theme task. See VARIANT_METAFIELDS_AND_SYNC.md.

## Accept compact Product Shipping Editor repair

Validate child package and independent packed overrides on one single-size and one
multi-size product, without editing Shared Collection Data. Check saved UUIDs, targeted
scanner and signed Review & Sync; provisional placeholders must not become native
updates. No schema migration beyond0018, new shipping system or live activation.
See [acceptance procedure](PRODUCT_SHIPPING_EDITOR_REPAIR.md).

## Priority regression repair — Shopify Product evidence after8f83e6e

Restore readable managed-field freshness independently of write-only optional package
acknowledgements and unconfigured native targets. Keep real native/definition/media
failures and recovery visible, with specific bounded diagnostics. No new feature,
scope/app/theme release, scanner rewrite or migration. Live Unraid acceptance remains
separate from mocked regression/Docker evidence. See RECONCILIATION_REPAIR.md.

## Accept manual package IDs and reviewed product assignments

Merchant reduced scope: retain local packages/recommendations; no automatic package
catalogue discovery/import/sync. Collect the six real IDs separately from the merchant's
Shopify Admin, enter centrally, then accept one reviewed card InventoryItem assignment.
Distinguish mutation acceptance from unavailable readback; preserve uncertain receipts.
Perform the controlled one-card checkout comparison with Shopify's parcel default
unchanged. No postage engine, new scope/app release or migration. Current acceptance:
[SHIPPING_PACKAGES.md](SHIPPING_PACKAGES.md). This supersedes the intermediate mini
manager plan below.

## Shipping Packages mini manager — acceptance after M3A.9.5.7

Accept the reused six-package settings page, incomplete/unit-aware local saves and
signed merchant-assisted comparison/import/link workflow without changing product
choices or checkout. Probe the actual Unraid store schema before proposing further
API integration. Automatic catalogue sync remains blocked until a supported identity,
default-state and independent readback contract is established; a documented update
mutation alone is insufficient. No permission/app release is needed for this local
fallback. No new migration. See [SHIPPING_PACKAGES.md](SHIPPING_PACKAGES.md).

## M3A.9.5.6 — accept independent packed dimensions correction

Original finished millimetres/modifiers remain authoritative. Accept independent
packed mm/cm/in, one-time copy Preview, optional six-package recommendations and
reviewed native corrections without recreating variants. No migration beyond0018,
price/weight calculation changes, basket/rate/checkout integration or app/theme
release. Merchant readback/storefront acceptance remains separate from offline
fixtures. See PACKED_DIMENSIONS.md. Preserve pending Orders permission approval.

## M3A.9.5.5 — Orders repair and event-driven delivery acceptance

Accept the0018 upgrade, explicit startup/manual API triggers, retained IDs/checkpoints,
safe diagnostic categories, encrypted durable inbox and no-API webhook processing.
No recurring Orders API polling. Separately approve an always-on HTTPS gateway (or
review a managed queue alternative), actual destination and subscription candidate;
stage/inspect with existing app/extension and release only after merchant approval.
Verify a real signed delivery, durable receipt and local apply before describing live
Orders as webhook-driven. Resolve the original live failure using safe probe evidence
and accept actual#TLC-1001 independently from synthetic tests. No order writes, public
dashboard exposure, paid infrastructure or automatic Shopify release is authorised.

## M3A.9.5.4 — final reduced solo-packaging milestone

This number was unused at HEAD7679198. Accept0016→0017 with six unverified UUID seeds,
measured package management (including tubes), independent finished/prepared dimensions,
optional solo recommendations, C5+3mm rule and draft-preserving inline creation.
Ordinary signed product Review & Sync owns supported shipping/metafield changes.
Package association/readback and current remote-package reconciliation remain manual/
unverified; theme display requires separate unpublished-theme acceptance. No scopes,
default/profile/carrier/Orders changes. Mixed-basket simulator, rate tables and custom
checkout integration were explicitly cancelled and removed, not retained as dormant
features. Shopify handles native checkout/postage. See PACKAGING_AND_SHIPPING.md.

## M3A.9.5.2 — accept read-only Orders before production work

Release/authorise the separately staged read_orders permission only after explicit
approval; deploy the tested Dashboard image with migration 0016 and existing mounts.
Accept actual #TLC-1001 once: one order, two independent same-SKU line identities,
Ellie/6 and Freddie/5, original typed snapshots/revisions, matching totals/test status,
idempotent re-import and restart/offline readability. No live import is claimed by
offline tests. The [Orders guide](SHOPIFY_ORDERS.md) defines the permanent authority,
security, checkpoint, privacy and recovery boundaries.

Future proofs/production/shared materials/picking/packing/Royal Mail/fulfilment must
attach separate local workflow records to these historical identities. Secure webhook
hints may reuse targeted read_order later, but no public Unraid endpoint, order write,
bulk publishing, upload or new workflow is included in this milestone.

## M3A.9.5 — accept the staged storefront bridge

Accept the Single Variable pipe separator and reviewed per-product public configuration
on Unraid first. Then link Shopify CLI to the existing installed TLC app, build/release
the included extension separately, add one block to a draft Tinker personalised-product
template and run cart/checkout/test-order acceptance. The exact current theme/version
is unverified. Do not label the bridge live until that purchase path passes.

Keep accelerated/quick-add/bypass limitations explicit. Required input enforcement is
browser-side in the supported main product form, not a server-side checkout policy;
custom-app Shopify Functions may require Plus. Do not assume a paid plan or third-party
options app. Secure upload association/scanning/retention and customer proof delivery
are separately gated future work, not enabled by this release. No Orders dashboard,
paid-option pricing or broad catalogue redesign is included.

## M3A.9.4.2 — accept title scope/fallback correction

Verify all four user-confirmed Product | Collection combinations, preserved Single
Variable root naming, separate authored/computed editor values, customisation-only
title absence and shared targeted projection with unchanged SKUs/GIDs. Retained
Shopify title drift is a reviewed Update, never startup publication or recreation.
Legacy indexed search/order catches up through normal affected scans, not a boot
mass rewrite. No migration (head 0015), XML/API/mount change, title truncation policy
or new publishing feature. Continue the existing customisation roadmap only after
this focused title correction is accepted on Unraid.

## M3A.9.4.1 — accept corrected local field authoring before storefront work

Accept populated existing fields, visible independent Required/Enabled controls,
typed defaults, safe option editing, Cancel/Apply/no-op semantics and sparse inherited
changes on Unraid. Verify pinned templates and local-only Shopify status isolation.
The checkbox styling defect is reproduced in Safari; the original blank ID/label
observation remains unproven, with missing-lookup fallback now guarded and population
covered by real-DOM plus native Safari/Chrome checks. No new migration (head 0015),
XML/environment/API/scope change or storefront capability. Do not start theme rendering,
uploads, paid charges or order capture until this local editor milestone is accepted.

## M3A.9.4 — local customisation designer and pinned template library

Accept the existing Product/Shared Editor's typed customisation definitions, local
preview, stable IDs/order, sparse child extensions/exclusions and pinned reusable
template revisions. SQLite migration 0015 is local-only; template archive retains
dependencies, library edits require explicit reassignment to affect products.
Confirm no Shopify drift from local-only changes and normal targeted scan/startup/
sales/Discord behaviour. Back up DB with catalogue; no storefront controls, uploads,
paid prices, customer answers/orders or proof emails are implemented.

Next bounded work after local acceptance: design and verify a whitelisted versioned
public-definition/theme rendering contract and free text/choice line-item capture.
Secure customer photo storage, order/production proof flows and checkout-compatible
paid extras each require separate acceptance. Do not combine these with catalogue
scalability, scanner rewrite, navigation, bulk publishing or repository renaming.

## M3A.9.3.4 — startup regression correction and editor cleanup

Startup now queues the existing read-only Shopify Products task, not a new local
scanner. Automatic local traversal/forced reprojection is removed; its history and
legitimate pending scan recovery remain. Product/shared editors keep Publishing
fields but lose the redundant review link; the accepted main unified review remains.
Accept unchanged Unraid restart (no scanner/notification burst, fresh evidence skipped,
stale evidence checked), then targeted override/shared saves and normal signed review.
No migration, API/scopes/configuration/mount change or new scheduler/publisher.
M3A.9.4 and catalogue capacity expansion remain separate, not started here.

## M3A.9.3.3 — historical checkpoint (local startup behaviour corrected above)

Accept the unified signed metadata/status/discovered-channel review, committed
scan-to-comparison handoff and managed startup reconciliation on Unraid. Historical
comparison evidence is retained without borrowing freshness; task attention is
attributed instead of inferred from every partial outcome. Verify one controlled
product, explicit visibility/unpublish, processing/partial read-only recovery,
unchanged restart, affected save and private/no-op changes. No migration or API/mount
policy change. M3A.9.4, creator/gallery/customisation, larger-catalogue scheduling,
collection-wide sale authority, bulk publishing and navigation remain separate.

## M3A.9.3.2 — corrective sale lifecycle checkpoint

Corrected local configured-versus-effective prices and stale native-evidence badge
projection without changing scanner/source contracts or sale authority/execution.
Bounded known-boundary local UI revalidation and comparison/identity commit fences
protect open pages and newer evidence. Accept 16bit-0001 before/during/after a
deliberately approved window, then an unchanged affected scan and independent
Shopify reconciliation. Historical 17:08 task identity remains unverified without
Unraid history. No new migration, polling cadence, worker or Shopify mutation type.
M3A.9.4/editor extensions and larger-catalogue scheduling remain separate milestones.

## M3A.9.3 — publication, product defaults and scheduled sales

Implemented for controlled acceptance: status/discovered-channel review, explicit
default/source precedence, current Simple/Variable effective sales and separate
future-write approval in the existing scheduler. Migration 0014 retains authorities
and deterministic receipts, with read-only uncertain-write recovery and existing
durable Discord outcomes. Saving JSON remains local and never approves publishing.
No new creator, customisation, bulk, image or navigation functionality.

Accept one retained Draft's effective defaults, local future sale → explicit approval
→ due activation → expiry/restoration, restart/history and scoped channel publish/
unpublish only when visibility is intended. See SHOPIFY_INTEGRATION for limitations.
Then return to the separately scoped customisation-definition/editor stage after
acceptance; previous M3A.9.2 numbering proposals below are historical, not an
instruction to implement that work in this milestone.

## M3A.9.2 — core editor implemented; Unraid acceptance next

Accept supported forms, all three owners, sparse/shared scope, conflict/backup/write
handling and scoped rescans before extension. No new migration or automatic Shopify
write. Single Variable resolution follows the scanner's one-owner contract. Next:
M3A.9.3 customisation definition authoring/preset copies with v1 inheritance compatibility,
not storefront uploads/charges or sale execution. Creator/media associations stay later.

## M3A.9 — staged Product Creator & Editor

M3A.9.1 establishes the [compatibility/implementation contract](PRODUCT_EDITOR_CONTRACT.md),
pure source-token/patch foundation and scoped scheduler cursor isolation. Next M3A.9.2
integrates safe shared/override saves (admin/CSRF, conflict checks, unknown/empty
preservation, backup/atomic-write/scoped rescan) and currently supported Shopify field
forms. Then separately accept customisation authoring/preset copies, local creation
and media associations. Sales and theme/order/upload/paid inputs require explicit
implementation/acceptance; reuse existing inheritance/tasks, no second authority.
No complete editor or storefront functionality is claimed. Historical records remain.

## M3A.8.6 — persistent Scheduled Tasks

Implemented for focused verification and Unraid acceptance: browser-independent,
read-only Shopify reconciliation with persisted ownership/history, default 20-minute
cadence, exact ten-minute successful-evidence skip and manual Run Now. This supersedes
the M3A.8.5.3 visit-triggered routine refresh, while preserving manual checks and immediate
reviewed-publish verification. Accept migration/restart recovery, silent browsing/tasks,
both Variable layouts and interactive priority before adding other jobs. Sale transitions,
orders, Kanban, catalogue maintenance and new automatic alerts remain unimplemented.
The shared-schema JSON editor and storefront-navigation milestones remain separate.

## M3A.8.5.3 — status/cache and publishing Discord checkpoint

Implemented and focused regression verified; accept the ten-minute visit-triggered
read-only refresh, Checking Changes → actual comparison, both Variable layouts and
one durable reviewed publishing notification on Unraid. Confirm repeated page loads,
Preview, status checks and polling remain silent; test controlled delivery retry without
replaying Shopify writes. Existing recovery, identity/media/taxonomy/inventory policies
remain. No new migration, API/auth/storage-path change or bulk/navigation/editor work.
After live acceptance, the next bounded milestone remains the shared-schema JSON
Create/Edit forms, not an expanded scheduler or a second notification system.

## M3A.8.5.2 — incident corrections implemented; controlled acceptance pending

Validate corrected single confirmation/receipt polling and Products Variable status checks,
complete nine-variant readback in both folder layouts, exact informational assignments and
public/internal storefront access. Preserve genuine recovery and avoid retrying uncertainty.
Capture redacted Shopify Admin custom-data loading evidence if still reproducible; no store
corruption or causal relationship has been established. Read-only diagnostics precede any
explicitly reviewed repair. No bulk/menu/editor redesign is added by this incident milestone.

## M3A.8.5 — first-use organisation/lifecycle implemented; acceptance pending

Accept the nine-variant policy correction through reviewed Update, one first-use
category/ancestor/storefront mapping, informational term references without extra
variants, a local navigation proposal with verified Online Store eligibility, and a
specifically selected disposable Draft's reviewed Delete/absence/recreation. Check new
remote child/media IDs with unchanged local SKUs. Test manual Admin deletion separately
without conflating API errors/ARCHIVED with absence. Back up before migration 0012.

Next remains M3A.9 complete shared-schema JSON Create/Edit after acceptance. No menu,
theme, Search & Discovery activation, new inventory quantities/location policy, bulk,
relationships or naming migration is bundled here. Existing registered informational
schema/access changes require separate reviewed mapping work rather than silently
replacing identities. Historical recommendations below retain their original context.

## M3A.8.4 — Variable workflow implemented, Unraid acceptance pending

Accept one Variable Collection child-parent and one Single Variable root-parent as
reviewed drafts. Check effective prices/modifiers, stable child SKUs, actual variant/
InventoryItem/option/media IDs, taxonomy, per-variant shipping and optional native
packed readback. Then accept a retained-price update, a non-destructive option-value/
variant addition and read-only Processing/recovery without duplicate creates/uploads.
Review the compact desktop/mobile Products workflow and preserve Simple acceptance.
Normal API stays 2026-10; only opt-in packed operations use 2027-01 RC.

Next bounded milestone after acceptance: comprehensive shared-schema Create/Edit JSON
forms covering inherited/sparse metadata, customisation/proofs, shipping, taxonomy and
authored publishing intent. Do not bundle bulk, Live/channel/menu publication, scanner
modernisation or infrastructure renaming into that editor work. Broader option/media
replacement and automatic continuation of interrupted multi-stage writes need separate
reviewed recovery contracts. Historical deferrals below describe their original stages.

## M3A.8.3 — workflow and native packed-dimension acceptance pending

Processing-only finalisation, direct unsaved override editing and no-op save detection
now precede the next JSON-editor milestone. Native packed dimensions use a default-off,
explicitly reviewed 2027-01 RC capability while normal products stay on 2026-10.
Verify existing LCBC-0001/16bit-0001 without recreation, one new draft including media,
override cancel/save/targeted scans, required inventory scopes, native readback and
uncertain native reconciliation on Unraid. Product-vs-packed measurement policy must
be consciously approved; RC opt-in is for acceptance testing, not a silent production
upgrade. Comprehensive JSON editors, bulk/Variable publishing and channel/menu writes
remain deferred. No migration, scanner rewrite or Unraid XML change.

## M3A.8.2 — acceptance corrections implemented, Unraid verification pending

Canonical dimension metafield unit support and retained-plan read-only recovery,
independent verification checkpoints, legacy batch-evidence/invalid-input handling,
and one responsive Taxonomy workspace now precede M3A.9. Verify LCBC-0001 and
16bit-0001 without duplicate creation/media upload, retain the accepted Cards/child/
16-Bit mappings, and test valid/invalid checkbox proposals on desktop/mobile.
The live historical checkbox 500 lacks a traceback; a concrete legacy-evidence 500
was reproduced and corrected, not assumed to be its proven cause.
No migrations, scanner/JSON rewrite, Live/menu/Variable/bulk products or M3A.9 work.

## M3A.8.1 — implemented, awaiting Unraid acceptance

Automatic Products revision/absence checking and independently fresh membership
evidence now extend the existing ten-minute comparison model. Read-only bounded
refresh precedes every normal review; it never authorizes writes. Local changes and
confirmed remote differences have distinct badges.

Taxonomy discovery now excludes filesystem catalogue groups, derives active ancestors,
and reviews bounded manual collection/membership/tag stages with durable partial
completion and explicit read-only recovery. Existing category keys/inheritance remain
authoritative. Validate LCBC-0001 revisions/update status, NBNOC-0004 absence, Cards
parent memberships and authored storefront collections across catalogue folders.
No collection creation was confirmed in the preceding live inspection.

Next after acceptance: M3A.9 complete shared-schema Create/Edit JSON forms. Do not
bundle Variables, bulk products, storefront menus/channel publication or infrastructure
renaming into that editor milestone. Historical recommendations below remain records.

## M3A.8 — implementation complete, awaiting Unraid acceptance

Ten-minute durable comparison summaries, compact normal Products evidence, grouped
mobile reviews, reviewed manual collection create/link/reconcile and additive Simple
memberships now use the existing TLC registry/catalogue identities. Explicit standard
category mappings and safe absent/explicit tag handling are included. No navigation,
bulk, Variable or Online Store publication. Live intent can be compared but cannot yet
be written safely. Accept LCBC-0001 comparison/update where intended Draft, NBNOC-0004
Create review, and mapped category/collection memberships before extending publishing.

Next bounded milestone is the complete Create JSON/Edit JSON forms: supported fields,
inheritance/overrides, customisation/proofs, shipping, taxonomy and publishing intent.
Then reviewed channel publication, reference-safe taxonomy editing/menu eligibility,
bounded bulk and Variable publishing in separate accepted stages. Older next-step
recommendations below are historical and superseded by this order; no infrastructure
rename or Woo cleanup is bundled into M3A.8.

## Shopify-first Products — implementation complete, awaiting Unraid acceptance

Normal Products/Detail now expose single-product Create/Update/No Change and retained
Shopify evidence directly. Woo navigation/normal product controls are retired without
mass deletion. Explicit Draft intent only; actual Live/channel transitions deferred.
Selection queues single reviews, not batch writes. Next bounded milestone after
LCBC-0001 acceptance: durable bounded bulk review/execution with per-product evidence,
successful-item preservation and uncertain-item reconciliation (not blind resume).
Then reference-safe taxonomy category impact review, Shopify collections/membership
and separately reviewed menus using verified storefront eligibility. Empty-category
filtering must not use local live intent alone. Variable products/modifiers/media,
personalisation, orders/proofs/production/labels follow; final Woo cleanup and naming
migration remain controlled later milestones, not permanent platform switching.

## M3A.5 Simple completeness — implemented, awaiting live update acceptance

Reviewed create/update/No Change and complete managed Simple readback are implemented
using existing identities/evidence, with shipping/origin, sale, SEO/vendor/tags,
explicit handles, dimensions and retained-media alt/order. No Variable, category,
collection, customer-input, inventory-policy or Woo expansion. Next gate: manually
update retained LCBC-0001 through the unique test image; verify no duplicate/upload
and fresh No Change. Then explicit Shopify standard-category/collection mapping,
reference-safe local taxonomy preparation and separately reviewed membership/menu
publication. Do not combine this with repository/image renaming.

## M3A.4 catalogue readiness — implemented, local acceptance pending

Optional origin/shipping/customisation and immutable snapshot field propagation
are implemented without source rewrites, new DB columns or SKU changes. Scanner
cache optimisation is not bundled into this contract change. Category rename/move
reference-impact confirmation and publication-evidence-based navigation remain
separate bounded work; existing reviewed registry editing is retained.

Next: complete one Simple Shopify draft through a reviewed update by retained
identity, approved shipping/merchandising fields and managed readback, without
duplicate creation. Then reference-safe local categories, explicit Shopify standard
category mapping and reviewed collection/menu publication. Variable publishing
and customer-facing customisation remain later milestones.

## TLCDashboard direction — 2026-10-12

Shopify is the intended permanent platform for Tender Loving Creations.
WooCommerce is a temporary fallback, not a permanent dual-platform roadmap.
No further Woo features or platform-switching framework; retain all working Woo
services and data until separately approved retirement. Prior milestones below
are historical, not rewritten by this change in direction.

User live acceptance now covers one Simple unpublished draft (`LCBC-0001`),
original PNG upload, Client Credentials and read-only verified reconciliation.
Full product fields, existing-product updates and Variables remain unaccepted.

The **single next implementation recommendation** is Simple draft shipping
completeness plus reviewed update of the existing verified draft: reuse authored
weight/dimensions, add optional shipping/origin contract, verify the same remote
identity without create/reupload, retain signed review and uncertain-write safety.
Only implement after approval. Subsequent gates: merchandising/SEO/sale fields;
Variable options/modifiers/media; taxonomy collections/navigation; personalisation;
orders, proofs, production; Shipping labels, fulfillment/tracking. Rename after
the next shipping-ready Simple acceptance, before broader deployment changes.

Folder structures, JSON authority, marker/SKU semantics, detailed logs and Discord
are protected. Scanner optimisation requires evidence and baseline parity tests.
Palette consolidation must preserve appearance. Names/repositories/appdata paths
remain unchanged pending a controlled migration. See
[detailed transition assessment](SHOPIFY_INTEGRATION.md#tlcdashboard-transition-assessment-2026-10-12).

### Phase 4 M3A.1 — Client Credentials authentication, live acceptance pending

Focused extension of the existing adapter: optional Docker client pair, automatic
memory-only acquisition/renewal and retained manual-token compatibility. Same-org
Dev Dashboard installation is required; live Test connection must confirm it.
Signed review/recovery/identity contracts are preserved; no migration or M3B work.

### Phase 4 M3A — reviewed single Simple draft, implementation awaiting live acceptance

M2 checkpoint `9b01d63ca4bdbc3aa175e2112983c9031486da5a`, local only. Approved
identity migration 0010, pending-before-write reservation, signed Preview/CSRF
confirmation, original staged image uploads, DRAFT/SKU/price and independent
readback are implemented. Uncertain/processing outcomes use explicit read-only
reconciliation and durable duplicate prevention, not automatic retries/deletion.
Optional Docker/Unraid Shopify credentials override protected settings without
platform switching. Existing Woo/scanner/source contracts remain untouched.
M3A is source checkpointed locally; next gate is one real Simple draft/image
acceptance using a temporary commit-tagged image, not a release/promotion.
Variable publishing, collections/navigation and broader sync remain deferred.

### Phase 4 M2 — Shopify read-only discovery, implementation awaiting acceptance

M1 source checkpoint: `e2b454bb2a3eef85475fb635a3d85e03576a36dc`, local only.
M2 extends its existing adapter with bounded administrator-initiated product,
variant, media, collection and membership pages. No imports, remote writes, image
conversion/download, catalogue changes or platform activation. Actual CDN URLs
and separate media IDs are inspection evidence, not authored metadata.
Next proposed M3: reviewed product publishing/identity boundary, then safe staged
image upload/processing and variant associations. Requires separate approval;
M2 live Shopify/browser acceptance remains pending.

### Phase 4 M1 — Shopify foundation, implementation awaiting acceptance

Source checkpoint `3856cf32dc1eeb3be10850ed092b434bbc959285` preserves Phase 3;
`feature/shopify-foundation` contains M1 checkpoint `e2b454b`. Phase 3 final
page-by-page polish is paused; earlier live acceptance gaps are not erased.
Implemented: persistent first-install platform selection, protected Shopify
connection settings, fixed read-only GraphQL identity/scope test, a small adapter
selector and immutable local catalogue snapshot. Existing installations remain
WooCommerce; preparing Shopify settings cannot switch them. No scanner/publisher
rewrite, migration, Shopify writes or application rename.

Next milestone: bounded read-only Shopify product/variant, collection and taxonomy
discovery. Product writes, reviewed platform migration/activation, navigation sync,
personalisation, inventory/orders and token lifecycle automation remain deferred.

### Phase 3 final verification / checkpoint review — 2026-10-11

Preserve the complete uncommitted live-state/recovery/UI/branding slice. The user
reports the historical 3DCO-0001 state contradiction is not reproduced on the fresh
build; it is not a confirmed current blocker or a claimed permanent fix. No
speculative fingerprint changes are planned. CURRENT_STATE separates automated
verification from outstanding deployed recovery/terminal-state, relationship,
Discord and responsive/branding acceptance. An approved source checkpoint may
preserve this work without claiming final release acceptance; no release or next
development phase begins as part of this verification task.

### Woo live-state refinement — implementation pending user acceptance

After interim polish checkpoint `ad63060`, shared read-only state is separated
from reviewed Publish Preview. Approved migration 0009 stores bounded/versioned
complete-product evidence on existing identities, with no old-row backfill.
Ten-minute shared reads, local invalidation, progressive Product Sync/Dashboard/
Products/Detail status, manual refresh and last-known failure display are added.
No automatic linking, Woo mutation or recovery clearance. Next: temporary browser
acceptance and page-by-page final UX audit, including current unresolved attention
versus historical failures. This is not a final Phase 3 release.

## M5.6 — complete and live accepted, 2026-09-11

Verified taxonomy identity consumption is integrated at the existing M4 payload
boundary, including Storefront Collections → Brands and per-attribute variation
flags. The blanket explicit-contract guard is replaced with strict prerequisites,
current-store/digest/readback checks and child-projection completeness validation.
Tags are deliberately permissive through the proven tag publishing path. Legacy
absent-field products retain M4 behavior; no scanner or relationship changes.

User acceptance: Simple 16bit-0003 and LCBC-0002 published controlled categories,
informational attributes, isolated 16-Bit Brand and reciprocal cross-sells; both
fresh Previews returned No Change. Variable 3DCO-0001 published its existing
14-child Build Type × Design Style projection after reviewed vocabulary addition
and separate Taxonomy Sync. Global driver selectors and informational fields work
on the storefront. CURRENT_STATE records exact evidence (no unreported Variable
No Change claim). The former M5.3 blanket guard is superseded by M5.6 prerequisites.

Next development is **Phase 3 Final Polish / Operations UX**. Representative
catalogue, remaining relationship scenarios, Discord/final regression and separately
approved stable promotion remain closure gates. Simple reciprocal cross-sell Pass 2
is now accepted evidence, not acceptance of every relationship scenario. Earlier
dated entries below preserve then-current pending/guard history; this status
supersedes those predictions.

## Phase 3 Final Polish / Operations UX — implemented, acceptance pending

Implementation now includes shared card/filter/navigation styling, one desktop/mobile
navigation definition, operational Woo Product Sync with scoped reviewed-Preview
handoffs, truthful local-vs-fresh Woo state, actionable metrics/relationship links,
automatic initial read-only Taxonomy Sync Preview, respectful log following and
bounded actionable Discord summaries. Automated/responsive verification is complete;
CURRENT_STATE records exact results, corrected obsolete assertions and remaining
temporary Docker/browser/Discord live gates. No release is performed.
The original checklist below is retained as the acceptance baseline, not a new
feature backlog. M5.6 publisher/scanner contracts remain unchanged.

Preserve the approved warm-light SaaS identity: white cards, restrained borders and
shadows, selective dark slate panels, lime healthy/primary accents, compact pills,
strong typography and spacing. The supplied Dashboard/Products references supplement
DESIGN_SYSTEM's existing references. Two images were attached to this closeout;
no third new reference is inferred. Mockup sample data/trends are not requirements.

### Shared system and navigation first

- Standardise shell, breadcrumbs, page headers, metric/content cards, deliberate
  full-width versus inset header variants, dark panels, tables, filter bars,
  inputs/selects, buttons, pills, alerts, modals and spacing/responsiveness. Consistent
  heights/alignment and adequate secondary-action contrast; do not independently
  restyle each page. Fix taxonomy Review selected buttons blending into dark panels.
- Group/collapse appropriate desktop navigation, with clear active states and
  consistent icons. Mobile exposes the same information architecture, not a separate
  arbitrary menu. Preserve existing palette/identity.
- Later logo review: light mark, lime folder and stylised WD monogram, legible at
  small sidebar/mobile sizes. No asset generation in this closeout.

### Dashboard and Woo Product Sync

- Dashboard retains genuine catalogue/scanner counts and gains trustworthy Woo
  linked/Create/Update/No Change/Link Candidate/Blocked/Recovery state, connection
  health and last-check freshness. Reuse persisted/recent state, never full live
  discovery per render or invented trend/history metrics.
- Recent Products gains reliable Woo state. Needs Attention and meaningful metric
  subsets become links to matching filtered workspaces/issues consistently.
- Replace the Woo Product Sync placeholder with an active-parent catalogue view:
  thumbnail/title, SKU, internal Collection, type/local state, trusted Woo identity,
  classification and reliable checked timestamps; search/filters and stale/unknown
  where evidence is insufficient. Summary cards link to real filters.
- Reuse existing workflows: Create/Update → Preview; Link → Review & Link;
  taxonomy blockers → Product Detail/editors/Taxonomy Sync; recovery → operation.
  Clickable product blocker names/SKUs and actionable fixing links. No second
  publisher or direct Woo mutation from the overview.
- Keep Integration Health separate: connection/capability health versus catalogue
  operational state versus reviewed Publish Preview versus taxonomy definitions.
  Restyle consistently and remove stale promises, not factual probe limitations.

### Catalogue, taxonomy and relationships

- Product Detail: clickable linked products, consistent internal padding (notably
  local taxonomy), compact readable status without hiding diagnostics. Preserve
  central resolved/read-only role, metadata editor routes, inheritance and overrides.
- Products: evolve current layout with grouping, thumbnails, SKU/type, variation
  count, metadata source, local/Woo state, genuine update time and View/Edit actions;
  expandable children where useful. Metrics/Needs Attention need real destinations.
- Relationships: repair broken/misaligned filters; audit search, responsive layout,
  buttons, summary filters, empty states, product links and mutual cross-sells.
  Preserve authored SKU persistence and two-pass Woo semantics unless a bug is proven.
- Taxonomy: prominent top Woo Taxonomy Sync entry, consistent spacing/components.
  Investigate safely loading bounded read-only Preview on entry plus manual Refresh
  Woo data; no automatic sync. Preserve budgets, parent-first checks, selection caps,
  explicit review/confirmation, independent readback, no blind POST/PUT retries and
  uncertain-write safety. Functionally accepted work is polished, not redesigned.

### Scanner/operations and required Discord hardening

- Equal-height modal metrics despite wrapping labels. Live logs follow only while
  already near the bottom; preserve deliberate history scrolling and provide a
  jump/follow action. No scanner catalogue-semantic change.
- Extend the existing notifier, never a duplicate. Enabled FAILED/BLOCKED/PARTIAL/
  UNCERTAIN/RECOVERY-REQUIRED notifications must include applicable safe context:
  operation type/ID, product/title/SKU/internal Collection, stage (Preview/taxonomy/
  Pass 1/variation/Pass 2), clear problem/exact blocker, known or uncertain Woo writes,
  local effects, skipped stages, recovery need, next action and dashboard link.
  Never encourage blind retry of uncertain mutations or expose secrets/unsafe paths.
- Example taxonomy failure: name missing definition, no Woo writes, Pass 2 skipped,
  direct to Taxonomy Sync. Missing product_info.json scanner blocker: identify
  collection/file, no scan/catalogue change, restore metadata then retry.
- Successful summaries include counts, created/updated/no-change, taxonomy and
  relationship outcomes, warnings and operation ID. Consistent Info/Success,
  Warning, Error and Recovery severity. Discord-disabled tests must work; delivery
  availability never controls core operation success. End-to-end Discord regression
  is a required final closure gate.

### Acceptance order and limits

Shared components → Dashboard/Woo Product Sync → Products/Detail → Taxonomy and
Relationships → Scanner/Operations/Discord → deliberate responsive tests of
navigation, metrics, filters, tables, editor rails, taxonomy/Woo Sync, details,
relationships, modals and logs → representative catalogue/relationship/final
regression → separately authorised stable checkpoint. Do not rely only on desktop
screenshots. Full Adopt Controlled Publishing remains a reviewed future polish
decision, not a scanner mass rewrite. Preserve all accepted M1–M5 behavior.
No broad polish implementation, new dependencies or migrations in this closeout.

## M5 taxonomy definition sync checkpoint — live accepted, 2026-09-08

The bounded M5.5 definition-sync slice and associated local range assignments are
live accepted: grouped Categories / Attributes & Terms / Woo Brands, reviewed
term ordering, safe dependency/conflict diagnostics and per-definition results.
One 45-definition batch completed successfully; review cap remains 50 and all
reviewed eligible selections are attempted. No delete reconciliation or blind
POST/PUT retries. Store-scoped taxonomy IDs remain SQLite state, not authored IDs.
Global attribute-definition numeric ordering is not supported by the documented
Woo v3 contract and is intentionally not synchronised.
This supersedes earlier temporary-live-test gates below. Next: M5.6 product
publisher integration, retaining the M5.3 guard until payload/verification work is
proven. Existing Phase 3 closure gates and M1–M4 history remain unchanged.

## Bounded M5.5 definition sync + deferred range assignments — 2026-09-07

Implemented for focused review, not released: the missing local Storefront
Collection assignment portion of proposed M5.4 and reviewed M5.5 definition sync
for categories/global attributes/scoped terms/Storefront Collections → Woo Brands.
No historical slice is renumbered. Tags and broader M5.4 category-role work remain
deferred. Brands is now the approved destination, not a custom taxonomy.

Use explicit Preview → select → review → acknowledge. Batches are limited to 50;
verify/import parents first, regenerate, then process child categories/terms.
No silent imports, deletes or bidirectional overwrites. One minimal store-scoped
identity migration supports verified mappings and uncertain-create recovery.
Local registry/metadata/scan availability never depends on Woo.

Focused UX follow-up adds separate Category, Attribute/Term and Storefront
Collection views, hierarchical selection and Link/Create/import state filters.
Views reuse a single Preview; reconciliation and dependency rounds are unchanged.
Grouped UI is reported working live; no publisher integration.
Live correction: reviewed term menu_order / attribute order_by corrections,
concrete field/ownership conflict diagnostics, attempt-all confirmation within the
50-selection review cap, short-lived within-operation parent-read reuse, per-item
result counts and one bounded transient GET retry. The five-item stop was removed
after live feedback. These
corrections require temporary live retest; no automatic POST/PUT retry or queue.

Gate before temporary live acceptance: validate the connected store's Brands
GET/POST capability and real definition create/link/import readback; no live Woo
configuration was available during implementation. Confirm safe DB migration on
a backed-up instance. See CURRENT_STATE and TAXONOMY_REGISTRY for limits/tests.
M5.6 product publishing integration (including range assignment and per-attribute
flags) remains separate; the M5.3 publishing guard must stay until then. Existing
Phase 3 closure gates, including Relationships Pass 2, remain unchanged.

## M5.3 accepted checkpoint — 2026-09-06

M5.3 local controlled assignments and consolidated editors are browser accepted
for `phase-3-m5-taxonomy-assignments`, together with the live-accepted M5.2
initial-scan ingestion fix. A clean untouched Variable product retained all
existing variation SKUs and combinations when informational attributes were
added with **Use for variations OFF** (`variations_created = 0`,
`variations_missing = 0`). No further scanner/SKU correction is warranted by
the earlier contaminated test product.

This acceptance supersedes the review/pending status in the dated notes below.
The explicit-contract Woo publishing guard remains intentional. Next is the
separately approved, bounded M5.5 registry taxonomy-sync work; publisher mapping,
verification and guard removal remain M5.6. Deferred M5.4 work and the existing
Phase 3 closure gates remain open; this checkpoint does not close all of M5.

## M5.3 bounded local assignments and safety boundary — 2026-09-06

Implemented for focused review, not committed/released: registry-backed category
and scoped attribute/term choices in existing metadata editors, explicit reviewed
legacy/new-definition adoption, local matching/projection, explicit variation
drivers and a small grouped Taxonomy display. The approved bounded scope brings
the relevant editor work from proposed M5.4 forward into M5.3; it does **not**
implement all of the earlier versioned-assignment proposal or renumber history.

Readable category names/paths and attribute-name/term arrays remain authored
assignments. Categories remain additive across sparse overrides. Missing
`variation_attributes` retains legacy behaviour; present arrays replace inherited
drivers, including `[]`. New-contract products are blocked before Woo Preview
reads and rechecked before publication writes. Legacy M4 payloads are untouched.
No registry writes occur during scanning; no migration/dependency is introduced.

M5.2 checkpoint `30c3e6124680ec79d37f144769ca197de53ae69a` is committed. Its
subsequent initial-scan fix remains uncommitted and is preserved here; Dale has
confirmed successful live retesting with the temporary initial-scan image.

Next approval: the existing **M5.5 reviewed Woo taxonomy sync** scope, bounded
to registry definitions and store identities; settle identity persistence and
supported destinations first. M5.6 per-attribute publisher/verification integration
must be separately tested before removing the opt-in guard. Unimplemented M5.4
items (primary roles, ranges and broader adoption UX) remain deferred. Existing
Phase 3 closure gates below, including Relationships Pass 2 acceptance, remain open.
See CURRENT_STATE for actual focused verification and TAXONOMY_REGISTRY for the
implemented local contract.

## M5.2 configuration/onboarding checkpoint — 2026-09-06

Implemented but uncommitted: deployment-owned catalogue/output/image prefix,
preserved Intake mount, local Taxonomy readiness before explicit initial scanning,
wide authenticated setup shell, normal Scanner/Operation Detail reuse, and
success-only first-run completion bookkeeping. No scanner/product/Woo semantics
changed. Legacy installations without onboarding state remain supported.

Curated TLC references replace loose development fixtures. The user supplied
current-format replacements for the initial legacy files; all six collections
now pass temporary-copy scanning (15 parents, 39 variations), with original source
hashes preserved. See the [inventory](../deployment/examples/tlc/products/README.md)
and [Current State](CURRENT_STATE.md) for exact focused tests/results. Configuration
and onboarding are ready for final checkpoint review and deployment acceptance;
no commit/image publication has occurred. M5.3 has not started; historical M1–M4
records and outstanding Phase 3 closure gates below remain unchanged.

## M5.2 bring-your-own-registry clarification — 2026-09-06

Local workspace/readiness/editing is generic; no automatic registry creation or
TLC installation. TLC deployment data is separately provided at
[`deployment/examples/tlc/registry.json`](../deployment/examples/tlc/registry.json),
outside the image. Ready validation confirms 56 categories, 7 attributes and
110 terms, no ranges/tags. See [Current State](CURRENT_STATE.md) for focused
verification and [artifact instructions](../deployment/examples/tlc/README.md)
for digest/manual persistent-mount installation. M5.2 awaits commit/deployment
acceptance; M5.3 remains versioned product assignment/resolution semantics, with
Woo taxonomy sync later. Existing Phase 3 closure gates and M1–M4 history below
remain unchanged.

## Current checkpoint and next scope — 2026-09-05

This dated section supersedes older status shorthand below without renumbering
or rewriting completed milestone history. Phase 2/2.5 is released as `v0.3.1`;
Phase 3 Milestones 1–4 are implemented. The current released development
checkpoint is `76635107047f095f011f93e2a88440a0ed4c5bf2`, tagged
`phase-3-m4-variable-publishing`. M4 Variable child creation, resume/recovery,
reviewed Link/Unlink and primary/secondary variation images are complete. Core
Variable publishing and galleries are live accepted on WooCommerce 11.0.1 with
the native Variation gallery feature enabled. Checkpoint verification: 832
Python tests and 28 JavaScript tests passed. This is not a Phase 3 stable release.

**Phase 3 M5 — Taxonomy Registry & Controlled Catalogue Metadata: M5.1 read-only
foundation and M5.2 registry workspace implemented; M5.3+ deferred.** The previously recorded roadmap
did not assign a numbered M5. This scope adds authored local taxonomy definitions
for categories, Storefront Collections/named ranges, navigation attributes,
attribute terms and tags; controlled product JSON assignments; informational
attributes and explicit per-product variation designation; offline scanner
validation/resolution and projection; controlled metadata editors; reviewed Woo
taxonomy synchronization; and Preview/publisher/reconciliation integration.
Storefront Collections remain distinct from filesystem/dashboard Collections.
Incremental synchronization, media upload and broad remote management are not
silently included in this milestone.

See [M5 architecture audit and proposal](PHASE_3_M5_TAXONOMY_AUDIT.md) for observed
contracts, decisions requiring approval, evidence, file impact and focused tests.
Proposed implementation slices (future work, not historical milestones):

1. **M5.1 — implemented:** optional `TAXONOMY_ROOT` (default `/taxonomy`),
   schema-v1 `registry.json`, bounded read-only loading, immutable snapshots,
   content digests and safe readiness/validation diagnostics. See the
   [implemented registry contract](TAXONOMY_REGISTRY.md). No startup load/gate,
   scanner, product JSON or Woo integration; no migration or dependency.
2. **M5.2 — implemented:** authenticated guided/Advanced registry editing,
   signed review/confirm, stale-source guards, verified backups/atomic save,
   reviewed TLC JSON+CSV bootstrap and optional persistent mount declarations.
3. **M5.3:** approved versioned resolution/projection and necessary reviewed schema
   extension, protecting legacy rows, variations and source identity.
4. **M5.4:** controlled shared/override editors and explicit adoption review.
5. **M5.5:** reviewed Woo taxonomy sync after resolving range destination.
6. **M5.6:** Preview/publisher/reconciliation integration and M4 regressions.
7. **M5.7:** representative adoption, live acceptance and approved checkpoint.

The resolver/projection slice precedes writable new product-editor semantics;
registry definition editing alone may precede it. Every slice must update this
roadmap, CURRENT_STATE and its affected contract docs with delivered scope,
verification, decisions and the next gate. Detailed proposal choices are not
approved merely by appearing here. The audit itself was documentation-only;
M5.1 implements only its separately approved foundation.

M5.1 focused verification: registry/config plus existing setup tests passed
(42 tests); after the final schema correction the affected definition group
passed 16 tests, including two new boundary cases (44 distinct cases overall).
Python compilation and documentation/schema checks accompany
the slice. No full regression, Docker build or publication is part of M5.1.
Real TLC seed import remains a later reviewed step, not an empty production
taxonomy endpoint. M5.2's explicit importer now converts the supplied references;
production import still requires review/confirmation. The next gate is M5.3
versioned local resolution/projection; product editors must wait for that contract.

### M5.2 local registry checkpoint — 2026-09-06

Implemented [registry workspace/write contract](TAXONOMY_REGISTRY.md), no product
or Woo integration. Supplied TLC read-only conversion verified 56 categories,
7 navigation attributes and 110 terms; no ranges/tags invented. Optional Compose
overlay and Unraid `/taxonomy` mapping leave existing startup/deployment optional.
Focused verification covered M5.1, workspace auth/CSRF/CRUD/review/backup/failures,
seed conversion, templates, responsive structure and deployment XML; see exact
run results in CURRENT_STATE. No full suite, Docker build or publication.

### Outstanding Phase 3 closure gates

- Product Relationships Pass 2 live acceptance; do not infer this from parent
  or child publishing acceptance.
- Representative real-catalogue regression, including accepted recovery/Unlink,
  taxonomy, variable combinations, prices and ordered media.
- Final Discord webhook/notification regression.
- Final Phase 3 stable checkpoint, separately approved verification/promotion.

M4 recovery/Unlink remains recorded as completed; it needs regression coverage,
not reimplementation. Historical stable and immutable tags remain protected.

## Previously recorded phase and milestone history

- **Phase 0 — Secure baseline, documentation, tests and containerisation:** complete baseline scope for version `0.1.0`.
- **Phase 1 — Database ingestion parity and catalogue integrity:** complete in `0.2.0`. Scanner characterization, migration/recovery foundations, operation control/history, catalogue projection/provenance, complete-parent transactions, recoverable marker coordination, lifecycle reconciliation, identity-preserving reconstruction, the metadata contract, and final release verification are complete.
- **Phase 2 — Catalogue management UI:** complete as a release candidate on `develop`. Milestone 1
  establishes the semantic design system, neutral branding, responsive
  navigation shell, local UI assets, authenticated folder browser, and safe
  placeholder/compatibility routes without changing the scanner or schema.
  Milestone 1.1 established the interim contrast baseline. The approved design
  reconciliation replaces its dark-first styling with the canonical light-first
  system, permanent sidebar/mobile shell, accessible tables, and dedicated dark
  hierarchy/code states without changing application behaviour.
  Milestone 2 completes setup-result and shared operation-progress presentation.
  Milestone 3 adds the genuine read-only catalogue-health Dashboard over the
  existing projection and operation records. Milestone 4 replaces the legacy
  flat catalogue table with the genuine collection-grouped Products browser,
  URL-backed supported filters, server-side parent pagination, and lazy
  variation previews.
- **Phase 2.5 — Pre-catalogue image preparation:** in progress on `develop`.
  Milestone 1 audited the two legacy Tk utilities. Milestone 2 adds an optional
  `/intake` mount plus authenticated, deterministic, strictly read-only folder,
  grouping, rename, and scanner-compatibility previews. Milestone 3 adds explicit
  digest-revalidated, copy-first grouping through private verified staging into
  duplicate-safe provisional `Prepared/` results while preserving every source.
  Milestone 4 adds the copy-first Folder Naming and Structure Editor. Milestone 5
  corrects normal progression to one visible rollback-protected Prepared working
  result and adds deterministic, two-stage, byte-preserving image renaming with
  conservative lineage-proven predecessor cleanup. Milestone 6 adds guided and
  Advanced JSON authoring, exact preview, folder-aware validation, and
  rollback-protected same-name `product_info.json` saving. Milestone 7 adds
  complete scanner-aware validation and a digest-protected, copy-only catalogue
  handoff using hidden staging, safe replacement rollback, preserved Prepared
  source, and an explicitly separate manual Append Scan.
- **Phase 3 — WooCommerce integration:** Milestone 1 implements environment-only
  credentials, secure read-only API discovery, capability auditing, and bounded
  health history. Milestone 2 adds the entirely local Product Relationships
  source of truth for ordered cross-sells and directional upsells, plus a
  catalogue-wide health workspace and signed mutual-family builder. Milestone 3
  provides a read-only, digest-bound Woo payload preview with store-scoped
  identity resolution and a two-pass publish plan. Milestone 4 implements its
  first bounded execution path: persist verified Woo product/variation IDs in
  Pass 1, then translate local relationship edges into `cross_sell_ids` and
  `upsell_ids` in Pass 2. Incremental synchronization, media upload and broad
  remote management remain later milestones.
- **Phase 4 — Shopify foundation:** M1 implementation awaiting acceptance; see
  the current entry above. The earlier extended-Woo-only plan is superseded,
  without removing working Woo integration.
- **Later — Website/header automation, scheduling, notifications, and business dashboard modules:** planned.

Phase 1 is the current catalogue-integrity release. Future work must continue to treat its scanner contract and database/recovery behaviour as protected baselines.

## Phase 2 execution plan

Phase 2 uses sequential approval gates on the long-lived `develop` branch:

1. Design system, neutral branding, navigation shell, local assets, safe routes.
   Milestone 1.1 is a visual correction within this completed scope and is not
   the start of Milestone 2.
2. Setup completion and unified operation-progress presentation foundation.
   **Complete on `develop`.** Setup retains its completion summary and next
   actions; existing scan/update surfaces share a normalized, accessible live
   presentation over the protected process-local runner state.
3. Catalogue health dashboard. **Complete on `develop`.** Genuine projection,
   metadata-completeness, operation, attention, and recent-product data replace
   the placeholder without adding analytics or persistence.
4. Products browser with collection grouping and lazy variation previews.
   **Complete on `develop`.** The browser derives counts, lifecycle, pricing,
   images, provenance, and timestamps from the existing projection. Variable
   detail is fetched only on expansion; no scanner or persistence contract is
   changed.
5. Product detail and metadata provenance experience. **Complete on `develop`.**
   Resolved read-only Product Detail, collection-scoped guided metadata editing,
   intentional partial product overrides, explicit Advanced JSON, ordered image
   diagnostics, and bounded affected-product/variation loading all reuse the
   existing save and scanner update authority.
6. Collections browser and collection workflows. **Complete on `develop`.**
   Genuine collection aggregates, metadata health, lifecycle/publishing-intent
   summaries, image coverage, affected-product pagination, contextual operation
   history, and cross-navigation reuse the existing projection and editor.
7. Scanner workspace and operation history UI. **Complete on `develop`.**
   Authenticated confirmation/readiness, persisted operation browsing, bounded
   live diagnostics, safe retry preparation, and optional hardened Discord
   notifications reuse the existing operation schema and protected scanner.
8. Settings, accessibility, responsive refinement, and future placeholders.
   **Complete on `develop`.** Authenticated read-only configuration health,
   mount readiness, safe Discord state, navigation consistency, and targeted
   accessibility/responsive polish use existing runtime authorities without a
   schema change.
9. Targeted catalogue/UI corrections, final documentation, contract and
   Docker/Unraid verification, and a release-candidate image. Stable `v0.3.0`
   promotion remains explicitly gated on manual Unraid approval.

Milestones 1–8 publish immutable multi-platform development images plus the
moving `develop` image. They do not update stable or historical image tags.

## Phase 1 execution plan

The approved Phase 1 work remains divided into Milestones 0–10:

0. Verify the Phase 0 baseline, branch, tests, image, and source boundaries.
1. Characterize and protect scanner contracts using isolated fictional fixtures.
2. Add migrations, conservative Phase 0 adoption, persistent backups, and restoration.
3. Add single-process catalogue-operation locking and persistent operation history.
4. Activate Collection → Product → Variation projection, field parity, and portable provenance.
5. Make ordinary ingestion atomic per complete parent product. **Complete.**
6. Add recoverable marker/database orchestration without claiming cross-store atomicity. **Complete.**
7. Reconcile variations and missing/restored products, including shared collection updates. **Complete.**
8. Add identity-preserving reconstruction distinct from intentional full regeneration. **Complete.**
9. Formalize the complete metadata contract, schemas, examples, and in-app guidance. **Complete.**
10. Complete all acceptance, migration, reconstruction, source-boundary, Docker, publication, and documentation checks. **Complete.**

Milestones 4–9 must not publish, replace, or modify any Docker Hub tag. Final publication belongs exclusively to Milestone 10 after all preceding acceptance criteria pass.

Phase 1 production publication must use one multi-platform build result for `neprod/woocommerce-dashboard:phase-1`, `neprod/woocommerce-dashboard:0.2.0`, and `neprod/woocommerce-dashboard:latest`. The shared manifest must include `linux/amd64` and `linux/arm64`. Existing `phase-0` and `0.1.0` tags are immutable and must not be republished. See [Phase 1 Acceptance](PHASE_1_ACCEPTANCE.md).

## M3A.9.5.7 — dimensional Review & Sync correction

Implemented: stable finished-size definition/readback policy and public access repair;
bounded discovery for previously synced products; accurate native2027-01 capability
gating; separate local package change display. No editor rebuild or schema migration.
No rates, basket packing, checkout, theme/app release or package-default changes.
Remaining merchant acceptance: actual Unraid destination values, authorised native
correction/readback, and future unpublished-theme size rendering. See DIMENSION_SYNC.md.
