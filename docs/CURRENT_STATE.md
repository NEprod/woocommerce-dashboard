# Current State

## Legacy recovery access

Shopify is the operating store. Older WooCommerce instructions below and in the connection and publishing guides describe historical capabilities. Credentials alone cannot enable them.

For deliberate recovery on an unmanaged Woo installation, verify the installation identity, back up the instance and catalogue, and isolate the copy from live services. Only then set `TLC_WOO_RECOVERY_ENABLED=true` for that process and restart. This restores access to **writes as well as reads** when credentials and network access exist. Use fictional or mocked credentials for rehearsal. Remove the flag and restart after recovery. Never set it globally. Standalone tools have no application context to check the platform. Managed applications and configured Shopify applications reject Woo recovery even with this flag.

Preserve old IDs, operation history and receipts. Restore missing or damaged commerce settings from the correct backup. Do not switch an existing installation through first-run setup. See the [Phase 1 register](ROADMAP.md) for local verification and release status.

## Operations reporting and actionable current health

Execution outcomes no longer borrow product-readiness or warning severity. Completed
scans/Intake transformations and status inspections retain their findings without
automatically becoming Partial; real unfinished targets, failed reads/persistence
and uncertain writes remain incomplete/failed/recovery. Full product freshness still
requires the same managed evidence. Local catalogue availability is independent from
Shopify readiness and operational health. Dashboard counters and paginated issue
lists share one read-only projection with direct product/receipt actions. Current
conditions resolve from validated projections or exact-scope read evidence; legacy
write uncertainty is never inferred away. New local validation observations reuse
existing operation receipts; no new issue database or migration (head0018).

Scheduled slices are labelled internal stages, with the durable run shown once in
Recent Changes. Existing lease/fence and notification-deduplication machinery remains.
First-time discovery is read-only; candidates are not execution failures, but first
adoption without a retained identity still requires a separate linking workflow.
Production historical totals/recovery detail require the read-only merchant probe;
synthetic evidence is not claimed as Unraid observation. See
[reporting inventory, counters and acceptance](OPERATIONS_HEALTH.md).

## Variant metafield / package completion follow-up

Accepted saved-package writes now complete the existing operation rather than
becoming Partial solely for unsupported independent readback. Discord/progress
say Completed — Shopify Accepted; required-target acknowledgement checks preserve
rejections, missing stages and uncertain recovery. Retained identity pages show
per-variant acknowledgements without inventing API or merchant verification.
No migration beyond0018. The working dimension publisher and navigation mappings
are unchanged. Read-only live Admin inspection confirmed wall-print A4 variant
finished297×210×1mm, packed21×4×4cm and A4 tube; parent finished fields are empty.
Copy of Tinker's product-context dynamic-source display needs a separately approved
selected-variant binding, not an incorrect generic parent size. New read-only
variant/navigation matrices collect exact remote/access/receipt evidence on Unraid.
See [findings, limitations and acceptance](VARIANT_METAFIELDS_AND_SYNC.md).

## Compact Product Shipping Editor and sparse override repair

Saved package UUIDs survive asynchronous options; shipping-only size exceptions no
longer depend on the commercial modifier switch or fail the closed schema. Child
patches preserve inherited price/weight rules. Packed axes and package choice remain
independent; one selector supports inherit/selected/explicit none. Blank axes show
provisional finished placeholders only, never saved/native targets. Fallback-based
local recommendations are estimated. No measured checkbox, duplicate weight or
protection controls; historical JSON remains. Complete explicit packed sizes still
require signed capability-gated review. No migration beyond0018 or live Shopify,
checkout/rate/app/theme change. [Repair and acceptance](PRODUCT_SHIPPING_EDITOR_REPAIR.md).

## Final package-type UI and explicit historical thickness review

Envelope editors show external length/width, boxes length/width/height, and local
tubes axial length/diameter. Advanced holds only the matching optional internal
measurements. Hidden axes stay stored across type changes and are not resubmitted
as empty values. Local Tube remains the existing type; no Shopify type mapping or
assignment transport changes are made.

Envelope internal usable height is the sole active contents-thickness authority.
No name/type/seed/historical rule automatically populates or imposes3mm/5mm.
Missing height means unknown capacity. Existing historical `max_contents_thickness_mm`
is preserved and shown, not enforced as a hidden second rule. Conflicting historic
and authored heights suspend automatic recommendations until explicit local review.
The merchant may transfer the historical value (3mm→0.3cm), or confirm the entered
height, then Save Locally. Prior values are archived in existing PackagingEvidence
before retiring the legacy key. No startup rewrite or new migration (head0018).
Six UUIDs, saved Shopify IDs, product choices, dimensions and Orders stay intact.
See [Shipping Packages](SHIPPING_PACKAGES.md) for acceptance instructions.

## Shipping Packages simplification and Shopify Package V2 ID saving

The package-GID validator rejected Shopify's genuine `ShippingPackageV2` object
name; the main Save Locally action also omitted the separate ID input. Both are
corrected: V2 IDs are preserved verbatim and the main save commits measurements
and ID atomically, retaining duplicate/stale-link checks and confirmed unlink.
ID-only saves still preserve unsaved measurement edits. IDs remain manually
entered, not remotely verified. Assignment transport and Product reconciliation
are unchanged.

The active package model/form and solo size checker no longer require protection,
fragility/flat/rolled approvals, clearance/end-cap/material-weight/capacity fields
or physical-verification checkboxes. Historical JSON is preserved without a
migration (head0018), but those values no longer gate or rank recommendations.
Collapsed Advanced contains only optional usable measurements. The final type-specific
cleanup above supersedes the earlier separate contents-thickness input. Internal
axes win; missing axes use exterior bounds as estimated/unverified, except that
exterior envelope height never establishes contents capacity. Unknown is not zero, and incomplete packages
remain manually selectable. Internal size checks are not physical fit certification.
Optional GBP purchase price and supplier URL are local-only. Package image upload
is deferred: no suitable existing generic package asset store was found.
See [the current guide](SHIPPING_PACKAGES.md). No shipping rates/checkout/default,
product measurement/modifier, Orders, scope, theme or live Shopify changes.

## Urgent Product reconciliation repair — after8f83e6e

Write-only package acknowledgement no longer blocks complete readable Product evidence
or its ten-minute checkpoint; separate warnings and uncertain-write recovery remain.
The2027-01 opt-in no longer makes unconfigured packed sizes mandatory; authored targets
still require real native evidence. Incomplete historical cache entries require fresh
bounded reads, not timestamp resets. Specific component failures, grouped Task History
and a local read-only `--verification` diagnostic replace vague failure reporting.
Gallery bounds/safety and finished-size definition/access checks remain. No scanner,
Orders, JSON, scope/theme/shipping changes or migration (head0018). Proven code causes
are distinct from unavailable production diagnostics: [repair and acceptance](RECONCILIATION_REPAIR.md).

## Superseding Shipping Packages scope — manual IDs and reviewed assignments

The intermediate package catalogue reconciliation/sync screens were removed before
release at the merchant's request. The reused settings page keeps six local UUIDs,
measurements and recommendations, adding manually entered store-bound Package IDs,
duplicate/stale-link checks and confirmed local unlink. Normal Product Review & Sync
submits documented2026-10 InventoryItem measurement.shippingPackageId using existing
write_inventory. Durable per-operation acknowledgement is **accepted, not readback
verified**; unchanged accepted targets are not replayed. Missing IDs/permissions defer
only that stage. Uncertain responses retain Recovery Required and cannot be resolved
by a read that lacks the field. No clearing/default/catalogue/checkout mutation,
new scope, app release or migration beyond0018. Finished and packed dimensions stay
independent and unchanged. [Current guide](SHIPPING_PACKAGES.md) supersedes the
intermediate mini-manager description below.

## Shipping Packages mini manager — follow-up to M3A.9.5.7

Settings links to the reused compact package manager, not another database/editor.
Six UUID records and merchant values remain intact. Unit-aware local edits, manual
Shopify observations, field-level signed import/link reviews, explicit conflict and
duplicate protection and durable receipts are implemented. Sync/Sync All is a bounded
capability/manual-action preview: no verified public saved-package readback contract
or development merchant token was available, so remote writes remain blocked rather
than reported successful. No new migration (0018), app scopes/version, product JSON,
default package, checkout/rates or Orders changes. See [SHIPPING_PACKAGES.md](SHIPPING_PACKAGES.md)
for precise API evidence, limitations and Unraid acceptance.

## M3A.9.5.7 — Review & Sync dimensional destination evidence

Finished Product/Variant dimension values now include independently reviewed stable
definition/type/identity/public-storefront access requirements. Existing namespace/keys
are reused; missing destination fields are detected without local edits. A policy
version expires old cached value-only evidence through bounded reconciliation. Varying
sizes never propose a generic parent size. Optional packages have a separate saved-local
change group and never trigger a fake remote association. Authored packed values remain
visible when the isolated2027-01 capability is disabled/unavailable; full verification
is not claimed. Normal APIs remain2026-10. No migration beyond0018, scope/app/theme,
shipping rates, price/weight/modifier or live checkout changes. See [DIMENSION_SYNC.md](DIMENSION_SYNC.md)
for confirmed code paths, limitations and safe Unraid acceptance.

## M3A.9.5.6 — finished dimensions and independent packed shipping correction

Confirmed Simple/Variable native publishers still fell back to original finished
millimetres under the old reuse flag. That fallback is removed regardless of flag.
Existing dimensions/modifiers remain finished size; no price/weight/SKU/variant
engine changes. Existing packaging gains unit-explicit mm/cm/in size, stable size-
group copy Preview, explicit overwrite/measurement confirmation and optional solo
checkbox. Shipping patches inherit independently from price-only modifiers.
Normal signed Review & Sync/readback owns all supported fields. Historical remote
values require evidence-aware reviewed correction, never automatic clearing.
No migration (0018), app/theme release, shipping pricing or checkout changes.
See [contract, limitations and acceptance](PACKED_DIMENSIONS.md).

## M3A.9.5.5 — Orders startup/manual catch-up and encrypted webhook foundation

Migration0018_orders_webhooks retains0016 order/line identities and0017 packaging.
Recurring Orders API polling is retired in both migration and enqueue policy; Products
reconciliation and authorised sales remain scheduled. The single runtime supervisor
queues Orders startup catch-up, with existing leases, resumable pages and a separate
per-store checkpoint. Manual Sync Now remains incremental; an explicit recent-history
repair action reuses the same importer. Authentication calls and failed GraphQL calls
are accounted separately; fixed safe categories/phase/action replace generic errors.

Confirmed defect: the previous exception path rolled back/reloaded counters before
recording API work, so historical API Requests=0 was not proof of no request. The
merchant's subsequent live field probe confirms read_orders works, but order.customer
returns ACCESS_DENIED explicitly requiring read_customers. Order email/phone, shipping
address and line properties read successfully. The merchant approved adding only
read_customers and staging an unreleased candidate; release/installation authorisation
remain separate approval steps. Complete-order validation is unchanged.

An optional isolated HTTPS gateway accepts HMAC-authenticated2026-10 order events into
an encrypted durable queue. Private Unraid consumes outbound over HTTPS; it does not
expose dashboard routes. The existing worker processes a leased SQLite inbox using
the same complete order normaliser/persistence. No webhook processing invokes Orders
GraphQL. Ambiguous financial/refund/edit/partial payloads remain reconciliation-needed;
previous complete orders and line personalisations remain intact. No live destination,
subscription or public service has been activated. Read [ORDERS_WEBHOOKS.md](ORDERS_WEBHOOKS.md)
before deployment/activation. A working offline pipeline is not live webhook acceptance.

## M3A.9.5.4 — final scope: finished size and optional solo packaging

Migration0017_packaging follows deployed0016: six deterministic UUID package seeds,
retained links and capability evidence only. Proposed dimensions/tare/interiors are
not marked measured. C5+ alone has a3mm contents-thickness cap; Large Letter Box does
not. Tubes use measured length/diameter/end-cap geometry and explicit rolled permission.
Existing Intake/shared/product/variant forms add separate finished and prepared packed
measurements plus an optional solo choice and draft-preserving inline package modal.
No-package/null/inherited/accepted/manual choices are distinct; recommendations never
auto-assign. No package alone blocks neither local save nor normal product sync.

Explicit finished sizes convert exact units into the existing reviewed Product/Variant
dimension metafields. Historical millimetres remain compatible and are never silently
relabelled. Explicit measured packed cm uses the existing signed2027-01 native stage;
normal API remains2026-10. Package assignment/readback is manual/unsupported until a
safe authenticated contract exists; no fake GIDs or remote-success claim. Current
six-package remote reconciliation and storefront display remain unverified.

**Superseding decision:** Shopify owns checkout/native basket packing/postage. Newly
developed mixed packing, simulator, rate tables, callbacks and Orders packing tools
were removed before release. No shipping profiles/default/scopes/theme or Orders
Foundation change. See [setup, limitations and acceptance](PACKAGING_AND_SHIPPING.md).

## M3A.9.5.2 — local read-only Shopify Orders foundation

Migration 0016_shopify_orders adds protected order/line commerce snapshots and per-store
durable import checkpoints, plus one five-minute Orders task in the existing scheduler.
Order and line GIDs—not SKU—associate historical answers, retaining the actual schema-v1
_tlc_personalisation JSON and plain _tlc_configuration revision. Missing/malformed data
keeps public answers and warnings; source properties remain in protected details.

Admin-only Orders list/detail/search/filter pages and Dashboard summaries render from
SQLite, never from live page-load queries. Test orders are labelled and excluded from
ordinary Dashboard operational totals by default. The importer performs fixed read-only
2026-10 queries, complete line pagination and revision-consistent atomic upserts, rejects
older responses, resumes interrupted ID queues, and preserves inaccessible records.
No scanner, order mutation, webhook endpoint or Discord notification is introduced.
Existing Products, authored JSON, identities, sales, theme and native 2027-01 policy stay
unchanged. Persistent appdata remains /app/instance; no replacement /data mount or XML
change is required. Unrelated Unraid/template work remains outside this milestone.

The only Shopify app configuration change is adding read_orders to the existing 11
scopes. It must be staged unreleased; release/install authorisation is a separate
approval boundary. The working extension UID/asset is unchanged. The actual merchant
test order #TLC-1001 has not been imported during development: permission approval and
controlled Unraid acceptance remain necessary. See [Orders guide](SHOPIFY_ORDERS.md)
for persistence, boundaries, backups, recovery, limits and exact acceptance steps.

Offline verification: 57 focused Orders cases; bounded existing regression coverage
across scheduler/startup, Simple/Variable publishing, sales/lifecycle, storefront,
migrations and Dashboard (296 cases after aligning three stale Woo-era Dashboard
tests with the current Shopify/request-context contract). Affected Orders/scheduler
progress checks pass together (106 cases); these overlap the totals, not extra cases.
37 focused JavaScript checks pass. Native Chrome desktop/mobile fixture confirms
independent answers, administrator gating, collapsed diagnostics and no horizontal
overflow at 390px; this is synthetic browser evidence, not the merchant's live order.

## M3A.9.5.1 — Tinker cart validation correction (unreleased candidate)

The merchant confirmed M3A.9.5 renders on unpublished Copy of Tinker, but blank
required names still added a cart line. Real-browser offline reproduction established
two defects: Horizon runs its cart handler at document capture before our form-capture
listener, and input[name=id] shadows form.id, breaking external control association.
The correction guards submit at window capture for the exact owned form only and
uses getAttribute('id') when binding/resetting controls. Native Enter/requestSubmit,
AJAX, replacement and reconnect keep the existing theme cart implementation.

Visible properties now use readable labels, not stable IDs. IDs, typed answers and
revision remain in _tlc_personalisation; additive property_key records the public key.
Existing cart lines are not rewritten. No product-configuration republish is needed.
Asset: 9296 bytes, below Shopify's 10000-byte limit. Focused checks: 25 JavaScript,
20 Python, 16 real-browser scenarios across Chromium/mobile-emulated WebKit (18 test
records, including the existing 15-assertion fixture in both engines). Bounded
Dashboard regression: 178 Python and 66 existing editor/designer JavaScript checks.
Build/Theme Check and configuration validation pass. All requests use fictional local
cart endpoints; no live cart, Shopify checkout/order or physical iPhone acceptance is
claimed. The merchant authorised proceeding without a shareable draft preview URL;
the exact installed theme asset/version was not independently inspected.

Only extension source/assets, tests and docs change: no Dashboard runtime, Docker
image, migration, app scopes, product data or theme change. Release baseline is
tlc-customisations-m3a-9-5-20261016; stage the correction with --no-release and the
same UID, leaving that version active. Release requires separate approval.

Accelerated checkout is outside product-page enforcement. TLC's existing installation
is Basic; Shopify custom-app Functions require Plus. Use the merchant-controlled
personalised-template accelerated-checkout setting, not global payment changes.
Server-side options, remaining bypasses and acceptance are in SHOPIFY_CUSTOMISATIONS.md.

## M3A.9.5 Shopify CLI staging checkpoint — 16 October 2026

CLI 4.9.4 is authenticated and the local shopify/ workspace is linked to the existing
TLCDashboard app (Client ID f9498b5a7e0393d9cddbb49defb4cacd, App 434537660417,
Tender Loving Creations organisation 240230265). No replacement app was created.
Fresh remote import and Dev Dashboard readback preserved all 11 scopes, URLs, auth
and webhook settings; only scope ordering can be normalised. This is a store-owned
BusinessPlatform organisation app, installed on TLC's jrg9sr-yy store. The Partner
distribution selector does not apply; no distribution change is proposed. The active
tlcdashboard-5 version (1168958980097) contains configuration only, with no theme
extensions to remove or replace. No installed app credentials/settings were changed.

Local config validation and Theme Check/build pass. Packaging fixes add a default
locale and minify the byte-identical original readable source into an 8778-byte asset,
below Shopify's 10000-byte threshold. esbuild's install warning was not a failure.
Readable source lives in shopify/src/, outside the extension's deployable directories;
Shopify staging validation rejects src/ inside a theme extension even when build passes.
Focused checks: 20 Python, 23 JavaScript, 14 offline browser assertions passed.
This setup checkpoint is intended for unreleased staging only, under version tag
`tlc-customisations-m3a-9-5-20261016`, with the source commit attached by the CLI.
The sole intended addition is TLC customer customisations, uid
`32a543f0-9ad7-6dfe-9a1e-d4437bf366175766d7e5`. Staging must use --no-release;
release remains a separate approval. Docker remains at 550c0e7. No app dev, theme
upload, Unraid change or live product write is part of this checkpoint.
See SHOPIFY_CUSTOMISATIONS.md for exact release and rollback procedures.

## M3A.9.5 — staged storefront customisation bridge

Single Variable now uses `Root folder | Authored root title` (same two components,
identical-name deduplication and missing-title fallback). This supersedes only the
separator in the historical M3A.9.4.2 entry below. No JSON/folder/SKU/GID rewrite.

The existing customisation model gains optional inherited `storefront_enabled`.
Default is false. Resolved supported fields are projected through an explicit public
allowlist into an app-owned product JSON metafield. Full Products Create/Update and
a customer-configuration-only review reuse signed confirmation, CSRF, product/store
identity, operation leases, durable pre-mutation evidence, CAS and independent
readback. Save Locally still never authorises Shopify writes. Private notes, template
storage, paths and proof workflow data are not public configuration.

A Shopify-hosted theme app extension is included, targeting Tinker/Horizon's native
product form. It renders nine non-upload input types and native line-item properties
with stable IDs, typed answers, readable labels and a revision snapshot. It does not
replace variant/cart handling. File/photo fields fail closed at publication when
enabled; no customer upload endpoint exists. Browser validation is not server-side
checkout enforcement. See SHOPIFY_CUSTOMISATIONS.md for bypasses and purchase gates.

The original Docker release was **staged/integration-ready**, not live storefront
acceptance; CLI was not linked at that checkpoint. The local setup section above now
records successful linking/build. The installed Tinker theme/version has not been
verified. Extension deployment, draft-theme activation and a real
test cart/order remain merchant-controlled separate steps. Docker publication does
not deploy extension assets. No live theme, Shopify product or customer order was
modified during development. API 2026-10 and opt-in native 2027-01 remain unchanged.
No migration: head remains 0015_customisation_templates. Existing product identity
evidence stores bounded configuration receipts; no new credentials/answer database.

Operational setup, rollback, limitations and controlled acceptance are documented in
[SHOPIFY_CUSTOMISATIONS.md](SHOPIFY_CUSTOMISATIONS.md).

Verification: 20 focused storefront Python cases; 262-case bounded Python regression;
124 JavaScript checks (including 22 storefront checks); isolated Chrome fixture with
14 real-DOM/form assertions at mobile viewport. Earlier 137-case catalogue/publishing
checks also passed (overlapping, not an additional unique-case count). No live order
or theme test is claimed. All changes preserve the unrelated Unraid/template files.

## M3A.9.4.2 — canonical authored/folder title resolution

The user-confirmed child-product contract is now Product component + ` | ` +
Collection component. Each contribution uses its own nonblank authored title or
its own folder name. This applies to Simple and Variable Collection children;
general metadata inheritance must not turn a shared title into a child title.
The four exact acceptance cases and scope exceptions are in PRODUCT_INFO.md.

Confirmed defects: merge_product_json used ` - ` and omitted the collection
component when its authored title was missing; workspace resolution discarded
the collection folder by passing only the child basename. The guided editor's
generic inheritance populated a missing child title with its shared title, and
intake preview maintained a separate formula. All now reuse the canonical scoped
resolver. Existing child IDs, images, modifiers, customisations and pins are unchanged.

Available Git history (d757db7 baseline onward) confirms hyphen composition, not
an earlier pipe implementation, and no scanner/CSV title truncation. Single Variable
retains its historical root-folder - authored-root-title convention, with identical
components shown once; missing root title uses its root folder. Root-only intake
Simple previews have no invented parent. UI CSS ellipsis and Discord bounds are
presentation only; Shopify's existing 255-character safety validation remains.

Mounted valid sources provide a read-only corrected title to Products/detail/editor
and the immutable snapshot, including legacy indexed rows. Normal targeted/shared
rescans persist the same canonical Name/title/marker without JSON rewrites or SKU
allocation changes. Unavailable/invalid mounted sources keep the indexed display
title. Database search/sort still use the indexed title until that normal rescan;
there is no mass repair, new migration or automatic startup scan.

The title input contains authored data only. A separate debounced local draft
preview uses the existing validation endpoint and server resolver; stale responses
cannot replace newer preview results. Shared preview identifies a representative
child; shared acknowledgement and signed save/backup/scan controls remain intact.
Shopify managed fingerprints detect genuine title drift, but correction never
publishes: use Main Products → Review & Sync → explicit signed confirmation.
Scanner notifications still require a genuinely new committed parent. Publishing
notifications prefer the reviewed operation title, not a later/stale DB label.
No live Shopify/Discord test or production source edit is performed.

## M3A.9.4.1 — customisation field controls and editing corrections

Confirmed with a fictional catalogue in native Safari/WebKit: Required/Enabled
were checked in the DOM but incorrectly had form-control, making appearance:none,
full-width text rectangles. Dedicated native boolean styling now restores visible
independent checkboxes, including keyboard focus. Preview booleans use the same rule.
Disabled+required remains authored unchanged, but hidden fields have no active
preview input; Required applies when enabled. No schema or migration change.

The reported blank existing ID/label could not be reproduced with the supplied
field names in baseline Safari or Chrome: both held name_on_card/Name. Do not claim
their live cause was established. A confirmed unsafe fallback did initialise a
missing existing-field lookup as an empty new form; that path is now blocked.
Existing IDs are read-only, fields load effective values explicitly, add/edit/
duplicate/inherited override are labelled distinctly and a type switch preserves
a new field's chosen ID. Cancel and preview inputs cannot mark the outer draft dirty.

The field modal now has typed defaults instead of JSON strings, structured stable-ID
option add/label/order/removal controls, relevant constraints, friendly Apply errors,
and compact responsive groups. Removed selected options retain an invalid-default
warning until explicitly resolved. Legacy string-option identities and null/empty/
false defaults are retained; strings need explicit add/remove replacement to change
their identity. Type changes cannot bypass incompatible inherited constraints.
Unchanged inherited Apply adds no empty override. Shared/template merge, signed local
saves/backups/targeted scans, pinned revisions, Shopify fingerprints, sales and
publishing remain unchanged. No real product, Shopify or Discord test data is used.

Real-DOM CUA regression fixture/scenario lives under tests/browser, separate from
the production image; focused native Safari and Chrome checks supplement it.
Mobile one-column/scrolling Apply/Cancel are checked without bottom-nav overlap.
Storefront controls, real uploads, orders and charges remain unimplemented.

## M3A.9.4 — local Customer Customisation Designer

The Product/Shared Metadata editors extend the existing customisation stable-field
schema, not variation or registry attribute semantics. Ten input types (and legacy
aliases), type-aware constraints/default validation, ordering, inherited sparse
patches, additions, disabling/exclusion/reset, proof policy and local-only form
preview are implemented. Unknown/legacy keys are preserved; no production JSON is
rewritten or template examples injected. Files are requirements only, never uploaded.

An admin/CSRF template library at /customisations/templates stores immutable pinned
revisions in existing SQLite persistence. Edits and renames create new revisions,
duplicates receive a new template ID, archive prevents new assignments, existing
revisions resolve unchanged. No hard deletion or catalogue-wide dependency scan;
source JSON remains the assignment authority. Migration head is now
0015_customisation_templates (one table, composite identity/revision PK and size/revision
constraints). Back up DB and catalogue together; nonempty-library downgrade is refused.

Existing source-review concurrency, shared acknowledgement, mandatory backups,
atomic writes, targeted .update/scanner flow, markers, SKU/variation/image identities
and Shopify managed-only fingerprints are reused. Template saves do not run scans.
No publisher, sale, scheduler, Discord delivery or API-version semantics are changed.
Local future customisations cannot create a false Shopify Update Available. Startup
continues existing read-only Shopify reconciliation, not automatic local scanning.

Storefront/theme deployment, uploads/private storage, paid charges, conditional and
variation-specific fields, customer answer/order capture and proof emails are future
milestones. Controlled local Unraid acceptance remains necessary; mocked/offline tests
are not evidence of live storefront capability.

## M3A.9.3.4 — correct boot task and remove redundant editor review

M3A.9.3.3 queued the wrong task from the managed runtime: catalogue_startup,
not Shopify Products reconciliation. Its first checkpoint was absent, selecting
all collections; startup mode forced scanner processing despite .scanned, with
SKU reuse/index reset disabled. This reprojected existing rows and invoked normal
scan-start/completion/error notifications per collection. Product discovery notices
still require a genuinely new committed DB record. Live Unraid histories/message
types were unavailable, so no claim is made that every observed notice was discovery.

Automatic filesystem traversal, manifests, startup scan mode and its execution path
are removed. Known queued/abandoned legacy task runs are explicitly cancelled, not
reported successful; history/unfinished queue evidence and catalogue operations are
retained. A live legacy task owner retains its lease until expiry, but new workers
never claim/execute that task type. No marker or source is touched by retirement.
Existing explicit scanner/recovery and Save Locally targeted .update paths remain.

After migration/recovery, only the existing runtime supervisor queues one existing
shopify_products run with trigger Startup. Web/Gunicorn workers do not enqueue it.
The existing enabled setting is respected. Active manual/scheduled work coalesces
without replacing its queue, cursor or owner. A newly queued boot run advances its
next due time by the unchanged configured interval to avoid an immediate duplicate
scheduled run. Complete valid proof younger than ten minutes is skipped; stale or
managed-changed evidence uses normal bounded read-only comparison. Sale/interactive
priority, backlog, existing processing bounds, timestamps and write protection remain.

The Publishing section no longer has its own Review & Sync button in either shared
or override editors. Status, discovered channels, false/unmanaged selections,
inheritance, validation and saves remain. Guidance now sends users to Products or
Product Details after saving/scanning. Main unified signed publishing is unchanged;
no backend review/recovery route or shared service was removed.

No migration (head 0014_shopify_sales), auth/scope/environment/mount/API change.
Normal API remains 2026-10; opt-in packed measurements remain 2027-01. No production
catalogue or live Shopify/Discord test is used. Controlled Unraid acceptance remains.

## M3A.9.3.3 — historical checkpoint (local startup scan superseded above)

The old split was explicit: publication.annotate made display-only rows and the main
publisher withheld confirmation for publication-only changes. Eligible discovered
status/channel changes now join the same signed main review, including availability-
only updates. The existing operation/lease records pending proof before each mutation;
readback verifies availability and all other managed fields independently. Unknown
channels, conflicting shared-publication selections, missing permissions and incomplete
discovery grant no availability authority. Valid metadata can finish with publication
explicitly deferred: partial, not full success or unqualified Up to Date.

New products start as Drafts and only reach reviewed availability after complete
product/variant/media readback. Processing defers availability to a fresh main review;
recovery never automatically publishes. Automatically assigned channels require explicit
intent before a newly created product becomes Active. Normal Products/editor links use
Review & Sync; legacy publication routes remain for historical compatibility. Scheduled
sale authorisation remains separate. Existing Simple/Variable IDs are never recreated.

Completed local scans queue bounded read-only comparison for committed affected rows
without usable current managed evidence. Private/no-op data does not invent differences.
An occupied run leaves its next fair sweep due; fresh unaffected rows are skipped.
Invalidation retains the historical checkpoint rather than deleting it; historical
equality cannot become current equality. Rendering does not renew freshness. Existing
ten-minute proof, cursor fairness, capacity priority and read/identity/CAS fences remain.

The generic banner mapped every partial/paused product run to attention, including
ordinary deferral. It now attributes genuine execution errors, reported critical
failures, approved-sale attention or retained recovery to the task/run and history.
Optional deferrals, intentionally Draft products, aged matches and successful no-work
runs do not create a global alarm. Historical Unraid records were unavailable: the
code path is proven, not the particular live warning's task/reason. No acknowledgement
silently suppresses real failure evidence.

Managed Docker startup now queues a durable local task in existing scheduled_task/run
tables. The existing worker scans behind the web server. Derived content/stat manifests
select changed/new collections, .update/pending markers or absent DB projections.
The existing scanner, catalogue lease, SKU/variant overlays, pending marker journal,
ingestion, detailed logs and Discord rules are reused. No full-mode index reset or
automatic missing-product deletion. First startup can ingest previously marked sources
into a fresh database; unchanged later restarts skip checkpointed collections. Missing
mounts/sources and invalid/interrupted work remain visible in startup history. Scope
is bounded at 256 top-level collections, with a visible error beyond that limit. JSON
is content-hashed; images use name/size/mtime evidence. No authored source is rewritten.

No migration: head remains 0014_shopify_sales. No authentication, environment/mount,
pricing/modifier/sale-authority/Discord-policy change. Normal API remains 2026-10;
only opted-in packed dimensions use 2027-01. Live acceptance is still required.

## M3A.9.3.2 — current sale prices and honest verification freshness

Two defects reproduced independently: Products used sale-or-regular unconditionally
and Product Detail used the same SQL coalesce, ignoring date boundaries. Scanner
ingestion correctly retains configured sale amounts/dates; those columns are not a
permanent current selling price. Both workspaces, variant APIs and editor summaries
now reuse sale_pricing.project and the existing modifier selector at read time.
JSON/markers/SKUs, scan modes and authorised Shopify transitions remain unchanged.

Separately, native packed-dimension proof ageing past ten minutes was projected as
Needs Attention despite an unchanged matching target. A stale match is now explicitly
Last check matched, never current equality or a confirmed mismatch. Real missing,
blocked, changed and uncertain evidence retains its existing warning/recovery policy.
Product Detail now honours the status service's freshness-qualified label too.

The supplied 15 October BST timeline (17:03:11 comparison; 17:04 matched; reported
17:08 scan; 17:14 attention) is reproduced with fictional data and an actual unchanged
scan. The scan does not change the managed fingerprint. This explains a concrete
ten-minute status path, NOT proof of the historical run: Unraid history/receipts were
not available here (the local development DB predates Shopify and has no such SKU).
The built-in worker defines Shopify Products reconciliation and Sale Transitions,
not a scheduled catalogue scanner; identifying the reported run requires its history.

Open pages revalidate only bounded visible local prices at known sale boundaries (or
when returning to an overdue tab), without Shopify polling, whole-catalogue refresh,
or browser write authority. Compare-and-swap evidence commits plus read-start/identity
fences prevent older reads/failures replacing newer completed comparison/operation
evidence. Existing worker leases/capacity, Discord deduplication and recovery remain.
No migration/API/scope/configuration/mount change. Live acceptance remains required.

Verification: 336 distinct isolated/mocked Python cases across the bounded regression
and focused corrective reruns, plus 59 JavaScript cases, passed. The initial regression
identified an obsolete stale-status assertion, fixture clock rollback/reused-read
assumptions and hidden variant seed data bypassing UI pagination; corrected cases
passed the final affected reruns. Coverage includes the exact BST timeline, actual
unchanged scans, all layouts, retained source/images/identities, genuine drift,
cross-connection comparison races, native failure/freshness, UK DST and open-page
local revalidation. No live Shopify/Discord verification or production-data edit.

## M3A.9.3.1 — UK schedule controls and saved-editor modal review

Combined UK date/time controls, London GMT/BST validation, live device clock and
safe Now/Clear actions replace ambiguous ISO text entry. Untouched stored schedules
retain their exact semantics. Sale Review is modal and unavailable until the saved
current source is valid and its projection completes; admin/CSRF backend revision,
draft equality, markers and scan evidence enforce this independently of the button.
Existing signed sale authority is wrapped with the saved editor revision, not replaced.
Closing leaves editor context and persisted work intact; no automatic confirmation retry.

No new migration (head remains 0014_shopify_sales), Shopify scope/API change, scheduler,
pricing/modifier/receipt/recovery/Discord change, source rewrite or mount/template edit.
The dedicated schedule page retains status/pause but cannot bypass editor review guards.
Controlled Unraid acceptance remains; no live Shopify write/Discord message is used
in automated verification. See PRODUCT_EDITOR_CONTRACT and SHOPIFY_INTEGRATION.

Verification: 134 focused/bounded-regression Python cases and 33 JavaScript cases
passed, including the existing 63-case publication/scheduled-sale lifecycle module.
Coverage includes all three layouts, real local save/rescan, stale/invalid/draft and
pending projection rejection, source edits during remote comparison, saved-bound
signed authorisation, UK GMT/BST/DST, original date precision/inclusive end retention,
live clock, modal close/scroll preservation and no automatic confirmation retries.
Python/template/JavaScript syntax and whitespace checks pass. No schema migration.

## M3A.9.3 — publication/defaults and separately authorised scheduled sales

Implemented on develop for controlled Unraid acceptance: discovered real channel
handles and exact publication IDs, Draft/Active/Archived intent, independent signed
status/channel confirmation and readback, explicit shipping/inventory defaults with
source display and false/unspecified preservation. Existing metadata publishing
creates unpublished Drafts or preserves actual availability. Saving JSON never
publishes, changes channel availability or authorises a future sale.

Shared exact-decimal/Europe-London sale projection covers Simple and both Variable
layouts, existing modifiers and retained variant/InventoryItem IDs. Future metadata
does not change current managed fingerprints. Separate source-bound per-product sale
approval uses the existing task worker and deterministic operation receipts for due
activation/expiry. Pending evidence commits before mutations; uncertainty is held
for read-only reconciliation, never replayed. Verified mutation outcomes reuse durable
Discord notices; no due sale/Preview/Save/approval produces a publishing notification.

Migration head is `0014_shopify_sales`: one bounded current-authority table and the
existing scheduler's five-minute sale task. No product/identity/JSON backfill or
persistent path change. Normal 2026-10 and opt-in packed 2027-01 stay unchanged.
No live Shopify/Discord action is part of verification. See SHOPIFY_INTEGRATION for
permissions, backup/rollback limits, bounded timing and user-initiated acceptance.

Verification covered 369 distinct isolated/mocked Python cases across one bounded
366-case regression and focused corrective follow-ups (final affected pass: 206/206),
plus 21 selected JavaScript cases. Regression exposed and corrected incomplete
publication evidence on new Variable creation; obsolete blanket-Live-block assertions
now verify safe unpublished creation and separately reviewed channel availability.
Migration fresh/upgrade/uniqueness/downgrade refusal, cross-connection pending receipts,
restart recovery, UK DST, all-layout local saves and due activation/expiry are covered.
Python/template/JavaScript syntax and whitespace checks pass. Live acceptance remains.

Pause does not restore an active price; early restoration requires revised end and
new reviewed approval. Shared-child/bulk authority, customisation designer, creator,
media tools, menus and quantity scheduling remain deferred. Historical records below
remain checkpoint-specific; their former sale/channel deferrals are superseded here.

## M3A.9.2 — core editor and safe local saving

Implemented guided Shopify metadata sections, shared/sparse ownership, reused
variation/modifier/image-axis controls, read-only local/remote media, indexed effective
variants and inherited-source indicators. Signed four-hour reviews, admin/CSRF,
source/dependency conflicts, mandatory backups and guarded atomic patches replace
full-form replacement/pruning. Shared confirmation/own-collection refresh preserves
child overrides; products retain .update/update scanning. Saved/pending/failed outcomes
and scan-only recovery are distinct. No-op is silent. Single Variable double-root
merging was reproduced and corrected to match scanner title resolution.

No new migration, API/auth configuration, directory organisation or remote writes.
Head remains `0013_scheduled_tasks`. Existing managed fingerprints recognise effective
changes only; scanner/SKU/Shopify evidence remains. Full creator, gallery association
editing/uploads, customisation designer/storefront, paid options and sales stay deferred.
See PRODUCT_EDITOR_CONTRACT for fields, limits and remaining stages.

Verification: 357 distinct isolated/mocked Python cases passed across one bounded
299-case regression and focused follow-ups; the final affected-save/editor pass was
86/86. All 42 selected JavaScript cases passed. Older tests were adapted to signed
patches, unsaved override handoffs and already-established taxonomy/operation receipt
presentation, not new publishing semantics. Changed-Python syntax, affected templates,
JavaScript syntax and whitespace checks passed. Fictional local desktop/mobile browser
checks confirmed working controls, no narrow-screen horizontal overflow and clearance
above fixed navigation. No live Shopify/Discord action or production catalogue edit;
Unraid acceptance remains. Unrelated Unraid/template files remain excluded and intact.

## M3A.9.1 — Product Creator & Editor foundations

The dedicated [editor contract](PRODUCT_EDITOR_CONTRACT.md) records the field/layout/UI
audit and sequenced implementation. Code is limited to a pure bounded conflict-aware
metadata patch helper (not yet integrated into saves) and a reproduced scheduler fix:
scoped manual checks no longer reset whole-catalogue sweep progress. Existing JSON,
inheritance, SKU, scanner, image and publishing behaviour remains unchanged. Migration
head is still `0013_scheduled_tasks`; no source-data edit or API change. Complete forms,
customisation extensions/templates, scheduled sales, storefront/charges/uploads/orders
remain design-only. Next: M3A.9.2 safe shared/override saves and supported field forms.

Verification: 266 distinct mocked/isolated Python cases passed across one bounded
compatibility regression and focused corrective follow-ups; 18 JavaScript cases
passed. Two new tests reproduced the scoped cursor defect before correction. An
obsolete intake field-list assertion was updated to the existing six extra fields;
its test wait now joins the finishing worker before fixture lease cleanup. No
application intake refactor. Compilation, existing editor/detail template parsing
and diff checks passed. No live Shopify/Discord action or production catalogue access.
The three unrelated Unraid/template files remain excluded and byte-for-byte intact.

## M3A.8.6 — persistent Scheduled Tasks

Implemented and focused regression verified; live Unraid acceptance remains. Settings →
Scheduled Tasks manages the enabled-by-default Shopify Product Reconciliation task
at 20 minutes (10/20/30/60 selectable). It runs independently of browser sessions.
The Docker runtime now supervises the existing Gunicorn server and one dedicated
worker. SQLite task/run ownership prevents duplicate execution across processes.
Migration `0013_scheduled_tasks` adds task configuration/history and shared API-cost
observations only; existing catalogue and Shopify/Woo mappings are not backfilled.

At each run, complete valid successful evidence with age **less than** ten minutes
is skipped; exactly ten minutes is eligible. Failed, incomplete, invalidated or scoped
evidence cannot earn that skip. Reviewed publishing still verifies immediately.
Products renders saved evidence and no longer starts automatic status requests;
manual product refresh/Review and the publishing modal remain. Run Now queues one
durable manual run, bypassing the freshness skip for its scope, never recovery.
Between runs, a complete unchanged-fingerprint historical result is labelled Last check
matched / Update Available (last check), with its last successful comparison time;
stale evidence is not advertised as fresh equality. Local changes invalidate it immediately.

The canonical status service handles all three layouts. Bounded slices use 25 parents,
up to eight full comparisons, 120 GraphQL attempts/120 seconds; pending work resumes
from the same persisted run. Known unavailable/recovery results remain accurate.
History distinguishes completed/partial/failed, records actual counts and retains
100 completed runs up to 90 days. Cost/throttle information and interactive priority
signals are shared through SQLite. Routine reads stay silent on Discord; original
publishing outcomes and scanner discovery notifications retain their contracts.
No unattended Shopify write, new credentials, source-file edit or mount/API change.
See SHOPIFY_INTEGRATION, ARCHITECTURE and DOCKER for ownership, limits and acceptance.

Verification: 319 distinct Python cases passed across one bounded 305-case compatibility
regression and focused follow-ups, including 50 scheduler cases; 31 JavaScript cases
passed. The regression was followed by
targeted scheduler/status checks for final refinements. New tests include separate-process
ownership, expired lease recovery, concurrency, exact ten-minute examples, both Variable
layouts, API budgets/throttling, read-only transport, silent tasks and immediate publishing
verification. JavaScript workspace/progress tests and task controls passed. Compilation,
template parsing and whitespace checks passed. Docker offline smoke and remote publication
are recorded in the delivery report; no live store acceptance is claimed here.

## Attribute capability follow-up to M3A.8.5.3

The existing app-owned informational attribute path now compares/repairs eligible Admin
filtering and automated collection-condition flags, alongside both existing storefront
access levels. New definitions use reviewed base creation, then actual eligibility reads
before enabling supported flags. Existing identities and matching references stay intact;
uncertain repairs use read-only reconciliation, not recreation or automatic replay.
Registry customer-facing roles, including Production Method, drive policy without name
lists; internal/mixed-visibility safeguards remain. Historical access-only comparisons
are downgraded for affected informational products until current settings are read.
Unsupported capabilities and pending/failed Admin index status are disclosed. No Search
& Discovery filters, menu, collection or membership writes are added by this change.
No migration/auth/API/mount changes. Live Unraid acceptance remains required; see
SHOPIFY_INTEGRATION for exact policy, permissions and controlled acceptance.

Verification: 287 distinct focused Python cases passed across one bounded regression
and targeted corrective runs; the final 55-case selection passed. Checks cover both
Variable layouts, independently reviewed flags/access, existing identity/reference
retention, internal/mixed-visibility guards, unsupported eligibility, signed-plan
drift, incomplete reads and read-only uncertainty recovery. The regression also
corrected base-definition timeout recovery without claiming unfinished capabilities,
and retained Needs Attention for deliberately scoped inventory-only verification
rather than mislabelling it as a failed full read. Python compilation, affected-template
parsing and diff whitespace checks passed. No live Shopify or Discord test requests.

## M3A.8.5.3 — Products status and publishing Discord outcomes

Implemented; mocked acceptance is recorded below. Live Unraid acceptance remains
required. Products HTML/JSON remains local-only; the existing administrator browser
refresh performs bounded read-only comparisons on visits when successful evidence is
older than ten minutes, absent, or invalidated. Two canonical comparisons per request,
25 parents, shared operation serialization, finite pending steps and failure backoff
remain intact. No scheduler or Shopify mutation is added. Both Variable layouts retain
complete paginated variant, inventory, media, taxonomy and attribute verification.

Unverified changed fingerprints now mean **Checking Changes**, not a confirmed update.
Variable workspace fingerprints exclude unrelated authored production/customisation
notes; signed Preview/Confirm still binds the full source. Failed/incomplete required
reads retain previous successful full/equality times and cannot claim Up to Date.
Full no-change Preview refreshes the same comparison checkpoint without writing.
Publication intent and Online Store availability remain separate/deferred.

Read-only operations no longer emit generic Discord failure notifications. Per-product
ingest discovery messages are limited to newly created local catalogue records; normal
scanner start/completion/warnings/logging and genuine discovery remain unchanged.

Shopify reviewed publishing enqueues bounded versioned outcome events in the existing
CatalogueOperation scope, atomically with terminal state. No migration/new credentials
store. Delivery uses SQLite compare-and-swap claims, existing Discord channels and
bounded transport after commit. Disabled/failed/uncertain delivery is visible in
Operations and has an administrator/CSRF-protected retry. Uncertain retry explicitly
acknowledges possible external duplication. No browser GET/poll initiates delivery.
Later complete asynchronous readback can resolve the original publishing result and
emit one newly verified outcome; its prior partial/recovery event remains retained.
Historical operations are not backfilled into unsolicited notices. No bulk engine,
navigation/editor work, mount/auth/API changes or live requests are included.

Verification: 373 distinct focused Python cases passed across one bounded regression
pass and targeted corrective reruns (including 31 new status/Discord cases); 25
JavaScript cases passed. Python compilation, affected-template parsing, JS syntax
and diff whitespace checks passed. The regression initially found obsolete stale-label
and resolved-receipt assertions plus a test credential-configuration error; all were
corrected and rerun. No unresolved failures or full historical-suite run. Existing
dependency deprecation warnings remain. These are mocked/local results, not live
Shopify or Discord acceptance. Three unrelated Unraid/template worktree files remain
excluded and byte-for-byte unchanged.

## Customer-facing taxonomy policy correction — 2026-10-14

The TLC example registry declares all seven attributes as navigation vocabulary but
omits the later browse_role field. Previously omission meant internal even when
navigation=true. The shared read-only resolver now honours existing navigation or
visible_default declarations as filter intent when role is absent. Explicit internal
still wins; undeclared non-customer vocabulary stays internal. No registry/product JSON
rewrite or name-specific exception (including Production Method) is introduced.

Categories/subcategories and storefront_collections retain existing reviewed collection
mapping/membership. Informational attributes/terms use public app-owned references;
filter-only terms do not become collections. Destination/both remains explicit. Variation
drivers remain options. Guided new attributes start as filters; missing term roles inherit
instead of freezing a parent's old role. Definition-wide public/internal policy must be
consistent: mixed private/public terms block publishing rather than flipping shared access
per product or exposing private vocabulary. Align roles under local review if required.

Retained resources are freshly read and any access/reference differences record persisted
Update Available without recreation. Access changes have separate readable before/after
rows and counts; matching assignments stay matching and are not rewritten. Related attribute
proof is fully rechecked at the existing ten-minute deadline even if product updatedAt did
not change. Fresh comparisons are reused across page loads; Products GET stays local.
Missing permissions preserve comparison differences but block Confirm. Incompatible term
definition IDs or public entries with inactive publishable status block equality/Confirm;
unsupported entry activation is not silently performed. Genuine uncertainty,
retained GIDs, signed review and independent readback remain authoritative.

Admin read-only definitions are not a storefront restriction. Search & Discovery filter
activation, actual public product availability, theme rendering and menu publication remain
separate live-acceptance/deferred steps. No live Shopify reads/writes or Unraid deployment
were performed. No migration, scanner/SKU change or unrelated Unraid edit is included.

Verification: twenty-two new focused policy/status/readback cases passed; the targeted registry,
editor, Simple/Variable, attribute/recovery and status regression passed 229 cases with one
optional external-reference check skipped (references not configured). Thirty related
JavaScript cases passed. Python compilation, affected-template parsing and diff/credential
checks passed. Tests prove persisted access-only Update Available, stable existing GIDs,
no duplicate creation/reference rewrite, stale shared-access rechecks, scope blocking,
signed-policy invalidation and both Variable layouts. Live filter/theme acceptance remains.

## M3A.8.5.2 — publishing receipts, Variable readback and attribute proof

Two reproduced routing defects corrected: the hidden `action` input shadows the
browser form's `action` property, so progress confirmation now uses the form content
attribute; the status endpoint's Simple-only filter now includes active Variable parents.
These are independent defects. They do not prove a Shopify write failed or that nine
variants were truncated in the user's store. No live credentials/store reads were available.

Accepted signed/admin/CSRF confirmation commits CatalogueOperation before source/API
revalidation. The existing writer reuses that lease, commits pending identities/stages
before mutations and releases SQLite writer transactions before network requests.
Independent-connection tests prove receipt visibility during both nine-variant layouts.
Exact ticket lookup no longer loses receipts behind the latest hundred operations.
Validation failures, receipt database unavailability, interrupted execution, partial
success and uncertainty have distinct outcomes; no write is automatically replayed.

The progress dialog shows server stage, elapsed time, last response and durable completed
steps. Closing/hidden-page navigation pauses/aborts reads, not publishing. Reopen/reload
reads the same ticket only. Missing acceptance after thirty seconds is explicitly unknown;
read timeout/backoff and ten-minute checking limits do not claim Shopify failure/success.
Known media Processing and genuine Recovery Required remain different from completion.

Canonical Variable reads now assemble cursor pages (sixteen requested/page, four pages,
sixty seconds, existing thirty-two-variant limit). Parent revision/options/media changes,
duplicate IDs, missing cursors, incomplete pages and overflow cannot prove equality.
Last-page SKU/InventoryItem/options, modifier price/weight/dimensions, tracking/policy,
featured media and opt-in native measurements are independently compared. Missing retained
variants need attention; contradictory identities require recovery; neither triggers recreation.
Normal operations remain 2026-10; only explicitly enabled packed queries use 2027-01.

Attribute proof now additionally requires term→retained definition identity, exact app-owned
PRODUCT namespace/owner, complete product references and reviewed storefront access/status.
No merchant-definition duplicate or blanket public access change. Production Method follows
its explicitly configured public/internal registry role like other informational attributes.
Admin read-only definitions/pinning remain distinct from assigned values and storefront use.

Safe request diagnostics retain fixed query/version/status/cost/throttle counts, never
credentials, headers or request variables. Explicitly throttled reads have bounded retries;
authentication tests, failures of other kinds and all mutations remain single-attempt.
The existing SQLite-read-only diagnostic adds `--catalogue` for actual parent/variants/media,
InventoryItems, retained evidence and operation stages without startup/reconciliation writes.
The reported Shopify Admin custom-data loading issue is unproven and needs a redacted trace,
not speculative cleanup. See SHOPIFY_INTEGRATION for controlled acceptance instructions.

No migration, authored/scanner/SKU/source-image change, inventory quantity/location write,
menu publication, bulk feature or unrelated Unraid edit is included. Automated verification
and live acceptance are separate; the corrected image still requires controlled Unraid testing.

Verification: 53 distinct incident Python cases covered (48 passed, then twelve targeted
malformed-page/deadline/explicit-absence cases passed including five new cases); one compatibility pass
returned 319 passed / two failed. The obsolete transport mock was corrected and passed
its targeted rerun. The other failure is the intentionally preserved local Unraid XML
removing Client ID/Secret fields: the unchanged committed/shipped template passed that
exact check when read from Git, without overwriting the local edit. Thus 374 distinct
Python cases are verified against shipped source, with the local XML caveat explicit.
JavaScript: 32 passed across progress/Products/override checks, including executed named-
control, close/reload, timeout, receipt-unavailable and no-resubmission regressions.
Only existing datetime/SQLAlchemy deprecation warnings and the local Electron launcher
warning appeared; no full historical suite or live API acceptance was run.

## M3A.8.5.1 — live corrections and publishing feedback

Implemented: lossless hash-checked large review evidence within existing 64 KiB SQLite
storage (bounded 1 MiB decode; legacy JSON supported), compact comparison indexes,
256 KiB description budget and complete twenty-image Simple gallery reads. No truncation,
source rewrite, schema migration or unchanged media upload.

Actual token/action-specific attribute permissions remain required. Explicit signed
inventory-only correction supports trusted retained Simple/Variable parents without
unrelated attribute reads; full synchronisation is deferred, displayed as Needs Attention
and never reuses a partial result as Up to Date. Scoped uncertainty reconciles read-only.
Full Update preserves existing parent/variant/inventory/media/options/SKU identities.

Existing app-owned definition access can be repaired under signed review and independent
readback, without duplicate merchant definitions/terms. Registry public/internal roles
control access, not names. The user's latest direction is that Production Method should
also be publicly readable: explicitly configure its public role and review access.
Shopify read-only definition listing/pinning is separate from assignments. A read-only
Unraid CLI inspects actual product references/metaobjects/access/status without app startup,
database mutations or Shopify writes. No live credentials exist in development; actual
store values, storefront access and filter eligibility remain manual acceptance gates.

Delete is discoverable in normal Product Detail Shopify Actions for verified administrators;
existing destructive safety unchanged. Confirm feedback polls durable stages only; duplicate
receipt POSTs/reconnection do not repeat writes. Verified/Processing results return to Products;
partial, recovery and failures remain explicit. No percentage simulation/background writer.
Legacy product dimension metafields remain required and separate from native packed values.
No M3A.9, menu/theme/bulk work, Unraid deployment or unrelated Unraid edits included.

Focused verification: existing Simple/Variable/lifecycle regression 111 passed; affected
draft/Products compatibility 78 passed; status/UX/live-correction set 45 passed (overlapping
sets). JavaScript progress/Products/override checks 26 passed. New mocked regressions cover
lossless large values/manifests, stale signatures, scoped inventory and recovery, exact
term/access repair, read-only SQLite diagnostics, Admin-only Delete and durable progress/
reconnect/Products return. Compilation/template/syntax/diff/secret checks passed. No live
Shopify reads/writes were possible or performed from development.

## M3A.8.5 — inventory policy, first-use taxonomy and remote lifecycle

Implemented; controlled Unraid acceptance remains required. The proven inventory
defect is omission of tracked/inventoryPolicy from both default-variant updates and
additional-variant creation/comparison. Shopify's bulk input defaults inventoryPolicy
to DENY; creation paths could therefore diverge. The reported nine-variant store was
not queried from development. Fresh Review now exposes actual per-SKU policy rather
than inventing live values. No authored finished-stock policy means reviewed tracked
false / CONTINUE for every variant. Explicit manage_stock and backorders are preserved;
quantities/locations remain unchanged. Existing mismatches repair through signed Update.

Required active category/ancestor/storefront mappings can now Create & Join during
one confirmed product operation. Remote title/handle candidates block for explicit
Link; pending identities reserve before Create. Only used definitions register, never
filesystem catalogue groups. Successful earlier stages remain durable during failures.

Informational attributes use their effective role, not a name heuristic. App-owned
metaobject definitions and stable-keyed term entries feed list.metaobject_reference
product metafields. Eight attributes/forty assigned terms maximum, with evidence-size
preflight. Only explicit [] clears that owned reference list; absent fields and unrelated
merchant metafields stay unmanaged. Independent resource/assignment verification is
required. Migration 0012_shopify_attributes adds one store-scoped unique bounded
operational mapping table with no backfill; authored registry/JSON remains authoritative.

Known/incomplete informational stages need explicit read-only recovery and a fresh
signed review, not automatic replay. Uncertain resource creation blocks until exact
owned reads establish its identity or noncreation. Two successful null reads of an
unknown app-owned unique resource can establish noncreation; only a NEW reviewed
confirmation permits creation afterward. Base-only verification never advances full
publish verification or permits deletion. Remaining stages use retained parent IDs.

Registry browse_role explicitly selects internal/filter/destination/both, with optional
browse_group and acyclic within-attribute browse_parent. Existing registries default
internal; term existence/legacy visibility flags do not authorise public exposure.
Dedicated destinations register only on reviewed product use. Optional primary_category
references a directly assigned active TLC category key without replacing other assignments.
Taxonomy Navigation Preview stays read-only, includes local usage/mapped IDs and hides
empty/unknown destinations. Up to 25 exact publication reads per explicit check use
configured Online Store Publication GID/read_publications; ACTIVE/local live alone is
never eligible. Menu writes, Search & Discovery filter activation and theme rendering
remain deferred. Local preview is capped at 500 products and declares truncation.

Separate Delete from Shopify review requires admin/CSRF, signed expiry, typed exact SKU,
fresh store/product/correlation/variant identity and unchanged review evidence. One
irreversible productDelete is followed by two independent exact null reads. Timeout/
survival/read errors remain protected and require read-only reconciliation, never replay.
Confirmed absence archives complete old parent/variant/inventory/media receipts in
protected CatalogueOperation history before clearing active bindings. Needs Creating
then permits a fresh signed Create with SKU/candidate checks and new remote identities;
local catalogue/files/images/SKUs/markers remain intact. Bounded normal refresh also
recognises independently confirmed manual Shopify deletion. Archived/unpublished
products retain identities; a failed request or missing revision is never deletion proof.

Ordinary API remains 2026-10; only existing opt-in packed capability uses 2027-01 RC.
No live Shopify writes/deletes, deployment, folder/SKU/scanner rewrite, image conversion,
bulk publishing, JSON-editor milestone or unrelated Unraid changes are included.

Verification: one focused compatibility regression passed 304 cases initially with
four obsolete/incomplete-mock assertions; all four passed targeted corrections.
Recovery/schema follow-up passed 115 with one optional external-reference skip;
47 Simple/Variable/query-budget checks passed. Final milestone suite passed 24,
including both variable layouts, controlled remaining-stage review, deletion/recreation
and resource noncreation. JavaScript selection passed 29. No full historical suite or
live Shopify request/write/deletion was run. Browser live acceptance remains required.
The complete fictional JSON example/template was brought into line with the three new
optional fields (unresolved primary_category stays null, not a fabricated category).
All 19 product-contract cases passed; seven final lifecycle/attribute/UI cases passed.
Final checks compiled 25 Python files, parsed eight templates/six JSON resources and
passed JavaScript syntax/diff/credential-pattern checks. No unrelated Unraid file changed.

## M3A.8.4 — reviewed Variable publishing and compact Products

Implemented for one existing active catalogue parent per signed, expiring administrator
confirmation. A Variable Collection publishes each independently identified child
product parent separately; a Single Variable publishes its existing root parent.
Scanned child SKUs, combinations, modifier-derived prices/weight/dimensions, source
images and inheritance remain authoritative. No scanner, SKU, marker, JSON or Discord
contract is changed. Simple publishing stays on its existing path.

Create preserves Shopify's initial variant, assigns its reviewed SKU/fields, then adds
the remaining reviewed combinations. Update uses retained parent/variant/InventoryItem
and option/value GIDs; No Change makes no writes. Non-destructive variant additions
are supported, while remote-only variants remain untouched. Original PNG/JPEG/WebP
gallery uploads, actual media/CDN receipts, explicit variant associations, retained
gallery order/alt updates, inherited taxonomy memberships/tags and shipping metadata
receive independent readback. Uncertain outcomes block replay; known media processing
can finish through read-only refresh. No automatic rollback/deletion or hidden retry.

Bounds: 1–3 option drivers, up to 32 total reviewed/remote variants and 20 unique
original images, additionally constrained by existing 64 KiB identity evidence.
Over-complex plans are rejected before remote writes. Durable v1 evidence reuses
ShopifyProductIdentity and CatalogueOperation; migration head remains 0011.

Normal operations remain on 2026-10. Existing default-off packed-dimension flags opt
into narrow 2027-01 inventory capability/read/write queries per actual InventoryItem.
Per-variant native evidence has its own ten-minute freshness; Product.updatedAt alone
never renews it. Missing native scope/policy does not discard successful base metadata,
but outstanding or uncertain native work prevents unqualified Up to Date.

Products now shows one semantic sync badge, compact actual/intended publication,
collapsed evidence/secondary tools and seven desktop columns; mobile retains cards,
full-width review actions and bottom-navigation clearance. Reviews show per-SKU price
ranges, options, effective shipping/dimensions/media and separate packed stages.

User-reported M3A.8.3 acceptance includes Simple Create/Update, retained media, category/
ancestor/storefront memberships, weight/origin and native packed measurements. The
16bit-0001 diagnostic's fresh correlated API evidence matched stored proof; the user
confirmed they had inspected a different product in Shopify Admin. No speculative
identity/dimension correction was made. Variable publishing still requires controlled
Unraid live acceptance; mocked verification is not live acceptance.

Verification: 287 focused Python regression cases passed, including 42 variable cases,
Simple/native/taxonomy compatibility, scanner ingestion, bounded queries and operational
Discord coverage. A three-case focused template follow-up passed after final copy/layout
changes. Final affected JavaScript selection passed 29 cases; nine Python files compiled,
three templates parsed, changed-JS syntax and diff checks passed. Desktop/mobile Products
fixture checks showed no horizontal overflow and 110 px mobile main-content bottom
clearance. A follow-up isolated review browser navigation timed out; review rendering is
automatically covered but this is not a claim of complete visual/live acceptance.

Deferred: option restructuring/deletion, existing gallery replacement/addition/removal,
existing variant media replacement/removal, scheduled sales, inventory policy, channel/
menu publishing, customer personalisation, bulk products and comprehensive JSON editors.
The existing scanner's unsupported modifier sale_price remains unchanged and disclosed.
An interrupted early create may need manual Shopify completion of the original reviewed
stages before read-only reconciliation; it never authorises another Create.

## M3A.8.3 — workflow stabilisation and opt-in native packed dimensions

The user reports M3A.8.2 live acceptance of product creation/update/reconciliation,
override propagation, taxonomy batch/ancestor/storefront memberships and media retention.
These observations do not establish native packed dimensions, which metafields cannot
prove. Newly created asynchronous media could remain Processing because automatic
status checks deliberately skipped every non-verified identity; Review also called it
Recovery Required before examining readiness. Processing-only readback now reuses
the complete retained-plan verifier, records durable verified state/comparison when
ready, and does not clear genuinely uncertain writes. Repeated automatic media checks
coalesce for 30 seconds; explicit Review/Refresh can recheck. Original partial operation
history remains unchanged; new read-only status operations record current completion.

Product Detail and Products Create Override now open the existing scoped editor as an
unsaved draft, without creating a JSON/marker/operation or scanning. Actual successful
save writes the override atomically, registers its source and uses the established
affected-folder .update scan. Identical authored saves return unchanged with no scan
or notification. Product/shared-file collision and missing source folders are rejected.
The old explicitly mutating override-create API remains compatibility-only, no longer
used for opening normal Products editors. Scanner, inheritance, SKUs and layout are intact.

Native packed dimensions are an independent, default-OFF 2027-01 release-candidate
capability. Ordinary Shopify configuration/operations remain pinned to 2026-10. Existing
authentication, redaction, timeouts, response bounds and no-retry transport are reused.
Capability/LengthUnit schema/scopes and retained product→variant→InventoryItem identity
are checked read-only. Native writes require write_inventory; reads use read_products
or read_inventory. Source product dimensions are NOT presumed packed dimensions:
explicit deployment policy and reviewed confirmation are required before reuse.
Authored mm/g and compatible product metafields remain unchanged. Native boundary
writes cm, with independent Decimal-normalised readback and ten-minute freshness.

Signed normal Create/Update can include the optional native stage. Known native scope/
capability/metadata restrictions retain verified product/media and show outstanding
native work, not ambiguous recovery. Existing identities can use the isolated native-only
Review/Confirm (including Live-intended Drafts without changing publication); no price,
weight, media, membership or SKU mutation is emitted. Native pending/uncertain outcomes
are durable and block another write until explicit read-only reconciliation proves the
original intended dimensions. Native proof does not advance metadata verification time.
No migration; bounded v1 evidence remains in ShopifyProductIdentity/CatalogueOperation.

No live store writes during development, no bulk/Variable/channel/menu/JSON-editor
milestone, no deployment/path/repository rename. User-owned Unraid XML stays excluded.
See SHOPIFY_INTEGRATION for explicit opt-in settings, RC limitations and acceptance.

Verification: the proportionate final regression passed 222 Python cases. Native-stage
follow-ups passed 25 cases plus one malformed-capability case (226 distinct Python
cases across the selections). Only the old Processing-as-recovery assertion required
updating; unrelated remote identity evidence still fails closed. No full historical
suite or live store write was performed. Matching standalone native reads record their
own evidence without advancing metadata proof; uncertain native stages remain visible
in the encompassing product operation's recovery state.
Focused JavaScript: 23 passed. Fourteen changed Python modules compiled, five
affected templates parsed, both changed browser scripts passed syntax checks and
git diff --check passed. Native RC live acceptance remains outstanding.

## M3A.8.2 — live acceptance corrections and unified Taxonomy

Implemented; corrected-build Unraid acceptance remains required. The user reports
verified M3A.8.1 mappings for `categories:cat-cards`, `categories:cat-birthday-cards`,
`categories:cat-anniversary-cards` and `storefront_collections:col-16-bit`. No mapping
is discarded/recreated. Registry counts are derived, never hardcoded from live reports.

The reproduced dimension defect is a unit-contract mismatch: the comparator accepted
only short codes, while Shopify documents full names such as `millimeters`. New typed
product metafields use canonical names; readback accepts current names and legacy
receipts, normalises Decimal millimetres with 0.000001 mm tolerance and rejects invalid
evidence. Authored mm/g, retained reviewed plans and the API version remain unchanged.
Native parcel/package dimensions are not written. No migration is required.

Readback durably records trusted identity/media observations before field parsing,
then separately verifies managed fields, memberships and media. Read-only reconciliation
clears recovery only after sufficient retained-plan evidence. Missing creation media
receipts require explicit signed current-local/remote gallery review; no upload, Create,
blind membership retry or historical-operation rewrite runs during reconciliation.

One responsive Taxonomy workspace now exposes Categories, Storefront Collections,
Attributes & Tags, and Shopify Sync. Existing registry, hierarchy/order/stable keys and
reviewed editors are retained. Selection starts empty, supports filters and explicit
parent-and-descendants selection, and counts required ancestors. Twenty-group/25-product
batch limits remain. Registry definitions appear together within the existing bounded
registry; local search no longer paginates hierarchy/vocabulary across separate pages.

Controlled batch POST reproductions found a legacy-evidence `KeyError` (`managed`
missing on an older verified product) which caused HTTP 500. Such products are now
excluded with individual Review guidance. Invalid keys/cursors/execution bodies receive
validation before writes. Normal populated checkbox POST passes. Without the original
live traceback, this does not conclusively identify that incident's exact exception.

No scanner/SKU/marker/JSON/Discord changes, source image changes, channel/menu operations,
Variable/bulk product publishing or M3A.9 editor work. Missing description, origin,
shipping intent/type remain warnings, not invented values. See SHOPIFY_INTEGRATION
for permissions and LCBC-0001 / 16bit-0001 acceptance. Unraid XML stays excluded.

Verification: one final focused regression passed 233 Python cases, with one optional
external-TLC-reference case skipped; 18 JavaScript cases passed. Changed Python
compilation, affected template parsing, JS syntax and diff checks passed. A disposable
read-only fixture confirmed desktop/mobile presentation and child/ancestor selection
counts without horizontal overflow. This is not live Shopify acceptance or a full suite.

## M3A.8.1 — automatic status and reviewed taxonomy stages

Implemented, with live Unraid acceptance still required. Products renders saved
local evidence first, then administrator-only incremental read checks update cards.
Retained identities use batched `nodes` revisions (up to 25); at most two canonical
full comparisons run per request. Unchanged revisions reuse supported field evidence
for up to 30 minutes, with independent ten-minute membership checks. Remote revision
freshness is ten minutes; full media/inventory revalidation is capped at 30 minutes.
Verified absence lasts 30 minutes; every Create still repeats strict SKU/identity
preflight. Local changes initially show Local Changes Detected, not remotely confirmed
Update Available. Read failures preserve historical evidence and use 30–900 second
backoff. Refresh Product/Visible/All remain read-only and bounded; no page-render API
requests, duplicate background fan-out or unbounded refresh loop.

M3A.8's filesystem-collection inference is corrected: catalogue groups are inheritance/
scanner organisation, **not** storefront collections. Existing legacy mappings remain
historical; no deletion/removal. Only registry categories (including active ancestors)
and explicitly authored storefront collections produce intended memberships. Stable
keys, order, aliases, shared metadata and sparse overrides remain authoritative.

Taxonomy now discovers all local definitions, shows cached membership/tag evidence,
and builds a read-only proposal for up to 20 selected groups and 25 Simple products
per explicit product page. One signed/CSRF approval executes durable sequential stages:
safe collection Create, additive memberships and disclosed tag replacements. Ambiguous
candidates require individual Link; blocked/unverified products/groups are excluded
and produce Partial, not false whole-sync success. Creation reservations/attempt markers,
per-stage history and readback are retained. Interrupted steps require read-only
inspection/reconciliation, never automatic replay. Closing the page pauses subsequent
steps; GET history does not resume writes. Taxonomy subset verification does not advance
the complete-product post-write verification timestamp.

No new migration: existing 0011 comparison JSON and CatalogueOperation scope are
extended with bounded version-1 evidence. The user reported LCBC-0001's refresh found
real pending dimensions/weight; Cards inspection proposed Create with no candidates,
but **no collection Create was confirmed and no retained mappings existed** in that
live test. Do not treat mocked taxonomy writes as live acceptance.

No scanner/SKU/marker/variation/Discord changes, source rewrites, bulk product publishing,
Variable publishing, menus or channel publication. Intended Live remains separate and
unresolved without verified Online Store availability. M3A.9 JSON forms remain next,
not implemented here. User-owned Unraid XML remains outside the commit.

Verification: 164 distinct focused Python cases and 12 JavaScript cases passed,
including prior publisher compatibility, revision reuse/backoff, independent
memberships, durable partial stages, signed integrity, cross-folder storefront
assignments, migration preservation and scanner/SKU/marker parity. Compilation,
affected-template parsing, changed-JS syntax and diff/credential checks passed.
No full historical suite or automated live writes.

## M3A.8 — Shopify comparison, review UX and local taxonomy synchronisation

Implemented; mocked verification and Unraid acceptance are separate gates. Fresh
read-only Preview stores a bounded, versioned comparison independently of completed
publish evidence. Products/Detail render locally, reuse comparisons for ten minutes,
and show Update Available for detected managed changes. Effective JSON/inheritance,
image stats, relevant registry definitions, mappings, credentials/configuration and
identity evidence invalidate cached equality. Expired comparisons downgrade rather
than claiming current No Change. Recovery/Processing retain precedence.

Migration `0011_shopify_taxonomy` adds store-scoped collection identities and product
comparison summaries; existing product/Woo mappings are unchanged, with no equality
backfill. Taxonomy → Shopify collection mappings reviews one existing local stable
source at a time: create an unpublished manual collection, explicitly link a verified
GID, or read-only reconcile an uncertain Create using its retained attempt marker.
SQLite uniqueness and pending-before-create prevent blind duplicate retries. Simple
product Review then shows additive Join/Already assigned memberships and verifies
them independently after writes. No automatic rename, removal, deletion or menu write.

Resolved authored tags are managed only when supplied, with exact remote-only
removals disclosed before full replacement. Missing tags do not clear remote tags;
registry tags are vocabulary, not automatic product assignments. Optional explicit
standard Shopify category GIDs on operational mappings are validated/read back;
conflicting mappings block writes. Local hierarchy remains authoritative and separate.

Compact cards separate actual/intent/sync/time; secondary product tools are grouped.
Changes expand by default; Matching, Images, notices and API diagnostics collapse.
Live-intended LCBC-0001 can compare metadata and retain Update Available, but no Live
publication or metadata-only Live write contract is implemented. Draft intent must
not be falsified to bypass this gate. Original creation acceptance remains valid;
new collection/membership and complete update behaviour still require user acceptance.
No bulk, Variable, storefront menu or channel publishing. Next bounded milestone:
complete Create/Edit JSON forms after M3A.8 acceptance. User-owned Unraid XML stays
outside the milestone commit.

Verification: 138 distinct focused Python cases and 11 JavaScript cases passed;
changed-Python compilation, affected-template parsing, JavaScript syntax and diff
checks passed. Coverage includes signed/CSRF boundaries, legacy readback, failed
refresh, mapping uniqueness/uncertainty, additive memberships, standard categories,
tag semantics and three-layout scanner/SKU/marker parity. No full suite or live writes.

## Shopify product UX and metadata completion — implemented, live acceptance pending

Compact Product Detail evidence/actions and responsive readable review rows replace
the oversized identity/API panel. Raw managed plans are collapsed under Advanced
Details; nullable Create compare-at values no longer falsely show Change. Main-copy
and absent-tag warnings are explicit. Focused schema-path fixtures cover inherited
descriptions, sparse overrides, independent SEO, shipping/dimensions and original
WebP order without source changes. NBNOC-0004's actual live JSON was not available;
its Create-before null values alone do not prove a resolution defect. Confirm the
reviewed values on Unraid rather than inventing missing metadata.

Live-intended LCBC-0001 remains safely blocked pending reviewed channel publication
or a separate metadata-only contract. Cached equality cannot claim full Live sync.
Shared visible wordmark/setup titles now say TLCDashboard; legacy assets/paths remain.
No scanner/SKU/taxonomy/Discord semantics, migrations, bulk or Variable publishing
changes. Docker `develop` and an immutable rollback tag publish the same tested image;
latest/stable are untouched. User-owned Unraid XML remains outside the commit.

## Shopify-first Products workspace — implemented, live acceptance pending

Accepted Shopify checkpoints were fast-forward integrated onto `develop`; no main
merge or data migration. Normal Products, Product Detail, Dashboard and shared
desktop/mobile navigation now surface Shopify rather than Woo operational controls.
Products retains grouping, thumbnails, metadata/override editors and targeted scan
handoffs. `/products/<id>/shopify/review` reuses the existing signed Simple
Create/Update/No Change flow; verified identities enter Update, uncertain attempts
remain blocked until explicit read-only reconciliation. No second publisher.

Initial pages make no commerce requests: retained state is timestamped last-known
evidence. New verified plans include a bounded local metadata/image-stat fingerprint;
local changes yield Update Available. Legacy evidence without this baseline remains
Verification Unavailable, never backfilled as No Change. Preview still hashes original
bytes and verifies current remote identity/fields; list evidence is not authorization.
No retained identity means remote existence is unknown. Create now also performs
bounded SKU-candidate discovery at review and confirmation, blocking candidates or
incomplete results rather than auto-linking.

Authored/resolved `live` must be an explicit boolean. Draft (`false`) is supported;
Live (`true`) transitions are blocked pending exact Online Store publication review,
scopes and independent verification. Actual channel publication is not inferred from
Active, Draft or local intent. Selection queues individual reviews only; durable bulk
execution, Variable publishing, taxonomy/menu writes and destructive media changes
remain deferred. Mobile cards wrap actions and reserve fixed-navigation clearance.

Scanner/SKU/JSON/marker/customisation/Discord contracts and original images remain
unchanged. Woo-only code/history/settings are retained for controlled later cleanup,
not permanent platform switching. The user-owned Unraid XML edit stays uncommitted.
Manual LCBC-0001 update acceptance remains required; no live writes were automated.

## M3A.5 — managed Simple drafts/updates, live acceptance pending

The existing Shopify Preview/Confirm now supports reviewed updates by retained
Shop/product/variant/inventory identity, complete managed readback and No Change
without duplicate creation. Shipping/origin, safe unscheduled sale/compare-at,
vendor/tags/SEO/explicit handle and typed product dimension metafields join existing
title/description/SKU/media support. Missing optional fields remain unmanaged;
tracking/quantities/locations/services are not written. Original media are retained
on update, with reviewed alt/order only; replacement/add/remove remain blocked.
Alt changes require `write_files`; gallery jobs remain Processing until readback.

Pending evidence and existing operation locking/history protect uncertain outcomes;
reconciliation remains read-only and never blindly resumes a write. No migration,
source/scanner/Woo publisher changes or infrastructure rename. The pre-existing
Unraid XML edit remains separate. Mocked compatibility is not live acceptance:
the next user test must update the retained LCBC-0001 draft and reach fresh No Change.
See [exact procedure and limitations](SHOPIFY_INTEGRATION.md#m3a5--complete-managed-simple-drafts-and-reviewed-updates).

## M3A.4 — catalogue information readiness, Unraid acceptance pending

The cohesive catalogue slice adds optional origin/shipping intent and stable-ID
customisation definitions to existing JSON/editor/resolver contracts. The immutable
Shopify snapshot exposes shipping, SEO, storefront collections, taxonomy,
customisation and projected variation weight/dimensions. Existing descriptions,
prices/modifiers/images remain authoritative. No migration, new DB columns,
scanner optimisation, SKU/marker change, Woo publisher change or Shopify payload
expansion. GB is an opt-in reviewed fallback. See [field contract](PRODUCT_INFO.md).

Focused tests establish three-layout scan/SKU/image parity, targeted updates,
customisation inheritance and immutability, with existing taxonomy, Discord and
Simple/Variable Woo compatibility. This is automated verification, not live
acceptance of the new fields or complete Shopify publishing.

Taxonomy already has reviewed name/parent/order editing. Authored-path impact
review for moves/renames remains a separate bounded task; no mass reference rewrite.
Customer-navigation projection is deferred until Shopify publication evidence
can exclude drafts/unknown products. Local `live` intent or Woo state is not enough.
No collections/menus are written. Next: reviewed complete Simple draft updates by
retained identity, then reference-safe taxonomy/navigation work. The pre-existing
Unraid XML change remains excluded from this milestone.

## TLCDashboard — Shopify-first transition and M3A live acceptance (2026-10-12)

TLCDashboard is for Tender Loving Creations, with Shopify the intended permanent
commerce platform. WooCommerce remains a working temporary fallback; no new Woo
features, permanent switching workflow, generic plugin framework or multi-business
scope is planned. Existing implementation and historical checkpoints below remain
preserved. No runtime platform setting or infrastructure name was changed.

User-confirmed live acceptance: Client Credentials succeeded for Shop
`gid://shopify/Shop/103940129151`, API `2026-10`, scopes `read_products` and
`write_products`. Simple SKU `LCBC-0001`, price £3.50, became unpublished draft
`gid://shopify/Product/16009365160319`. Its original PNG and product were visible
in Shopify Admin; read-only reconciliation completed with retained stage `verified`.
This accepts core Simple creation/media/reconciliation, not complete shipping
fields, updates, Variables/modifiers, taxonomy/navigation, personalisation, orders
or bulk publishing. Automatic renewal over a full token lifetime was not reported.

Live domain observation: `tenderlcreations.myshopify.com` failed the comparison;
`jrg9sr-yy.myshopify.com` verified the intended Shop. M3A.2 source at `f4c121b`
recognises authoritative shop domains and uses stable Shop identity, but that
specific alias correction is not claimed live accepted. Keep the verified working
domain until another explicit connection test; do not weaken identity protection.

Assessment baseline: `feature/shopify-foundation`, HEAD
`f4c121bdcf484235b804b0d69d257ef04401d856`. The existing uncommitted Unraid XML
edit removing client fields is retained and excluded from documentation commits.
The prior source push failed DNS resolution; a subsequent push must be verified.

Next recommendation, awaiting approval: one Simple draft shipping-completeness
milestone with reviewed updates to the retained draft, existing grams/mm values,
explicit requires-shipping and reviewed origin default, bounded managed readback
and recovery. No Variable publishing, taxonomy publishing, rename or scanner
optimisation in that slice. See [assessment and sequence](SHOPIFY_INTEGRATION.md#tlcdashboard-transition-assessment-2026-10-12).
Earlier pending-acceptance entries below are historical stage records, superseded
only to the extent established by the live evidence above.

## Phase 4 M3A.1 — Shopify Client Credentials, live authentication acceptance pending

The existing adapter now acquires expiring tokens server-side for an installed
Dev Dashboard app/store in the same Shopify organization. Docker/Unraid client
pair configuration is optional; manual Admin tokens and protected Dashboard
fallback remain supported. Conflicting/partial deployment credentials are refused.
Memory-only bounded token caching, pre-expiry renewal, acquisition coalescing,
30-second failure cooldown and redacted errors are implemented. The same transport
serves connection/discovery/draft/readback/reconciliation; staged binary uploads
remain free of Admin credentials. Signed Preview uses stable credential hashes,
not rotating tokens. No migration, platform switch, publisher semantics, Woo or
scanner changes. Source/unique test-image publication is separate from deployment
or live grant acceptance. See [Shopify integration](SHOPIFY_INTEGRATION.md).

Mocked verification: **132 passed**, including 27 Client Credentials cases,
existing foundation/discovery/M3A and Woo Simple/Variable compatibility. Six
changed Python files compile; one template parses; XML and diff checks pass.
No full suite or live Shopify operation was run. Same-organization eligibility
and real token exchange remain the user's read-only connection acceptance gate.

## Phase 4 M3A — single Simple Shopify draft, live acceptance pending

M2 is checkpointed locally at `9b01d63ca4bdbc3aa175e2112983c9031486da5a`
(`feat(shopify): add read-only catalogue and media discovery`). M3A is source
checkpointed locally on `feature/shopify-foundation`; no push/tag/release or
live store writes. A commit-tagged temporary AMD64 image is the acceptance artifact,
not a production promotion; the user must initiate the real draft operation.

Administrator Preview/Confirm at `/shopify/drafts` reuses the immutable local
snapshot and existing CatalogueOperation lock/history. Approved migration
`0010_shopify_product_identity` adds one independent, store-unique durable identity
table with bounded version-1 media evidence; no Woo mappings/backfill/credentials.
Pending reservation and create-attempt evidence precede remote mutations.
Original PNG/JPEG/WebP staged uploads, one unpublished DRAFT, SKU/price and full
independent product/media readback are supported. Processing/partial/uncertain
outcomes remain visible and block duplicate creates after restart. Explicit
reconciliation is read-only; missing media receipts require a fresh operator
mapping approval. No automatic write retry/deletion or source/SKU rewrite.

Compose/Unraid expose optional Shopify environment settings, taking precedence
as a complete credential configuration; blank values retain protected Dashboard
settings. Deployment values are not redisplayed/overwritten by connection UI.
Active platform, Woo publisher, scanner and authored JSON/images are unchanged.
See [Shopify integration](SHOPIFY_INTEGRATION.md) for bounds, permissions/recovery
and the required one-product manual acceptance. Variable products, updates,
collections/navigation and full synchronization remain deferred.

Focused mocked verification: **109 distinct cases passed** (107-case compatibility
checkpoint, then 30 targeted cases including two new safety cases). Fresh/upgrade
migration, unchanged Woo records, SQLite uniqueness, pending-before-write,
staged originals, processing/uncertain recovery, restart/duplicate protection,
credential precedence/redaction and existing Woo Simple/Variable publication are
covered. Ten changed Python files compile; three affected templates parse;
Unraid XML validation and `git diff --check` pass. No JavaScript changed or full
suite run. These results do not substitute for live Shopify draft/media acceptance.

## Phase 4 M2 — Shopify discovery, implementation awaiting live acceptance

M1 is checkpointed locally at `e2b454bb2a3eef85475fb635a3d85e03576a36dc`
(`feat(shopify): establish platform foundation and connection settings`), without
push/tag/release. M2 is now locally checkpointed (see M3A above).
The same Shopify adapter now exposes explicit administrator-only read queries
through `/shopify/discovery`: paged products, product variants/options, product
and variant media, collections and membership. Each action is bounded; no remote
read occurs merely on page load. Errors/throttling remain redacted and retryable
manually, with no automatic request loop or import.

Actual Shopify image/media IDs and URLs are displayed unchanged. Local filenames
are unmapped; URL basenames are hints only, original-source URLs may expire, and
processing media may have no image URL. Collection membership is not treated as
category hierarchy. Legacy rule presence is exposed; modern source classification
and menu discovery remain deferred. See [Shopify integration](SHOPIFY_INTEGRATION.md).
No migration, scanner/SKU/publisher change, image operation or platform switch.

Focused M2 checkpoint verification: **75 cases passed**, zero failures/skips
(30 discovery, 42 foundation, two Simple/Variable publishing smoke cases and one
shared-navigation compatibility case). Changed-file compilation passed for three
Python files; three templates parsed; `git diff --check` passed. No JavaScript
changed. All store transport was mocked; no live Shopify/Woo call or full-suite
run, build, push or M2 commit occurred.

## Phase 4 M1 — Shopify foundation, implementation awaiting acceptance

Phase 3 source was preserved at `3856cf32dc1eeb3be10850ed092b434bbc959285`
(`feat(woo): checkpoint verified live-state and operations UX`). Development is
on `feature/shopify-foundation`; M1 was subsequently checkpointed at `e2b454b`. Further
Phase 3 page-by-page polish is paused, not implicitly accepted or released.
Historical acceptance notes below remain evidence, including fresh-build
non-reproduction of 3DCO-0001; no fingerprint change is included.

First-admin setup now selects WooCommerce or Shopify. Existing installations
without platform settings default to WooCommerce. The choice persists in private
versioned instance storage and cannot be changed through connection settings.
Administrators can prepare/test/save Shopify credentials without activating it
on an existing Woo installation. Shopify-selected installations require no token
to boot; Woo workflows are guarded rather than redirected into a new publisher.

The fixed GraphQL connection query reads shop identity and granted scopes only.
Connection saving requires successful read evidence, authentication/CSRF and a
fresh settings revision. Tokens are never redisplayed; private instance storage
is not encrypted, and expiring tokens require manual replacement. No migration,
remote product mappings, Shopify publishing or automatic token exchange exists.
The local catalogue snapshot is recursively immutable and reuses the existing
authored metadata resolver without modifying JSON, markers, SKU indexes or ORM
state. Existing Woo publishing/scanner services retain their contracts.

See [Shopify integration](SHOPIFY_INTEGRATION.md) for configuration, boundaries
and deferred work. Mocked verification does not imply live Shopify acceptance.
Next: read-only Shopify catalogue and taxonomy discovery; no release is made.

Focused verification: the combined foundation/setup/operations UX and M5.6
Simple/Variable/category-path selection passed **65 cases**. Final foundation
rerun after malformed-input coverage passed **42 cases**, zero failures/skips.
Nine changed Python files compiled; five affected templates parsed;
`git diff --check` passed. Existing SQLAlchemy/utcnow deprecations are warnings.
No JavaScript changed. No full-suite run, network API call or Docker build occurred.

## Phase 3 checkpoint preparation — 2026-10-11

The user reports that the historical 3DCO-0001 Update Available versus canonical
No Change contradiction could not be reproduced on the fresh build. This is
fresh-build non-reproduction, not a proven permanent fix or evidence that every
live-state scenario has passed. Preserve the earlier investigation; no source
fingerprint normalization, Preview change or weakening of authored-change detection
is included in this closeout.

The current tree also includes the subsequent live-state corrections: transient
read failures cannot become sticky observation-derived recovery; strictly later,
complete matching publish evidence can supersede old recovery for current product
health without modifying operation history. Retained historical taxonomy candidates
alone do not poison current health; uncertain/truncated evidence remains protected.
Checking Woo represents active requests only, with finite busy retries, a 45-second
client request deadline and terminal cleanup. Unknown is not fabricated No Change.

Already live accepted: the M5.6 Simple category/Brand/informational-attribute and
reciprocal cross-sell scenarios, and the existing 14-child Variable publication
described below. Automated fictional-store verification is separate from live
acceptance. Still requiring explicit final sign-off: latest recovery/terminal-state
behaviour on the deployed build, representative remaining relationship scenarios,
actual Discord delivery, and the final responsive/branding page audit. No new
current functional contradiction has been established by this closeout.

Checkpoint preparation does not authorize staging, committing, tagging, pushing,
Docker publication, stable promotion, application renaming or platform integration.
All existing work, including untracked assets and migration 0009, is retained.

Focused closeout verification: **120 Python cases passed, zero failed/skipped**
(39.89s); **11 live-state JavaScript cases passed, zero failed/skipped**. Python
3.13 reported existing utcnow/Query.get deprecation warnings (1,272), not failures.
The former temporary environment was absent; pinned requirements-dev.txt dependencies
were installed into an isolated temporary venv after network access approval. No
dependency file changed. Compilation passed for all 11 changed/untracked Python
files, parsing for all 13 affected templates, and syntax for both changed client
scripts. No full suite, curated scanner sweep, browser rerun or live Woo call ran.

Exact Python selection (`python -m pytest -q` in the isolated environment):

```text
tests/test_woo_live_state.py
tests/test_phase3_operations_ux.py
tests/test_m56_product_taxonomy.py
tests/test_m56_category_path_boundary.py
tests/test_branding.py
tests/test_setup_flow.py
tests/test_phase2_milestone5.py::test_collection_preview_query_count_is_bounded_for_large_collection
tests/test_phase3_woo_publish_preview.py::test_stored_id_404_is_recovery_required
tests/test_phase3_woo_publish_preview.py::test_scope_estimate_is_local_and_large_scope_requires_confirmation
tests/test_phase3_woo_publish_preview.py::test_digest_is_deterministic_timing_free_and_stale_after_local_change
tests/test_phase3_woo_publish_preview.py::test_simple_draft_two_pass_publish_verifies_identity_relationships_and_no_json_write
tests/test_phase3_woo_publish_preview.py::test_same_batch_relationship_resolves_new_ids_in_authored_order
tests/test_phase3_woo_publish_preview.py::test_pending_relationship_does_not_erase_verified_pass_one
tests/test_phase3_woo_publish_preview.py::test_safe_resume_reuses_verified_variable_parent_and_creates_missing_child
tests/test_phase3_woo_publish_preview.py::test_local_change_prevents_resume_and_concurrent_operation_blocks_start
```

JavaScript command: `node --test tests/javascript/woo-live-state.test.mjs`.
Syntax: `node --check` on `app/static/assets/js/woo-live-state.js` and
`app/static/assets/js/products-browser.js`. Final `git diff --check` passed.
No source, test, asset or migration correction was needed in this verification
task; only the five authoritative closeout documents were updated. An approved
source-preservation commit is ready for review, but final Phase 3 live sign-off
must not be inferred from the automated results or historical non-reproduction.

## Woo live state — implementation, user acceptance pending

Interim polish checkpoint `ad630609c524892b4eceacd59947a14824869321` was pushed
to develop without a milestone tag. The following live-state slice is uncommitted.

Product Sync, Dashboard, Products and Product Detail now share read-only Woo
operational evidence, independent of the temporary Publish Preview cache. Local
rows render first; one CSRF-protected incremental request checks one active parent.
Canonical existing comparisons run without recording or authorizing a Preview;
ordered Relationships Pass 2 assignments are checked separately. Writes still
require the existing reviewed Preview and every M5.6 safety gate.

Approved migration 0009 adds nullable `woo_product_identity.live_state_json` only.
Existing rows are not backfilled or inferred verified. Versioned evidence is
bounded to 4 KiB. Existing publisher/identity hashes retain their meanings.
Complete publish evidence is recorded after parent/child readback and Pass 2,
only without pending relationships and with unchanged local source. Authored
JSON, scanner, payload and relationship semantics are unchanged. Local source,
projection and identity-dependency changes invalidate No Change without Woo GETs.
Matching an old projection remotely after a source edit does not erase the edit.
Starting a new write attempt invalidates earlier proof before any Woo mutation,
so failed attempts cannot leave an obsolete verified baseline looking current.

Operational freshness is ten minutes. Verified proof and known remote drift
survive restart; unlinked results and failure cooldown use bounded process cache.
Refresh failure explicitly preserves last-known proof. Manual Refresh Woo bypasses
the read cache. A nonblocking shared refresh lock matches the current one-worker,
four-thread deployment. Checks allow at most 60 GET calls and stop starting calls
after 20 seconds, with existing per-call timeouts still applicable. Read cache:
128 responses, each at most 256 KiB; product-result cache: 1,000 entries. Reusing a
cached response does not extend its original observation's freshness. Busy UI
requests retry at most twice, never in an infinite loop. No GET refresh links an
identity, clears recovery, creates taxonomy or changes Woo.

Status filters use currently known state; reapply after progressive checks finish.
Complex products exceeding the read budget show last-known/unavailable status,
not fabricated verification. Next is temporary Docker/browser acceptance followed
by the user's page-by-page UX audit. Current-attention versus historical failures
remains a Dashboard audit item; no acknowledgement/history rewrite is included.

Verification closeout: the recovered publisher/Preview compatibility run completed
with 226 passes and one query-budget failure (227 cases). Reusing the existing
eager-loading query fixed that failure without relaxing its budget; the final
targeted rerun passed 19 cases, including all 18 live-state cases and the query
budget. Earlier 94-case focused coverage and explicit Simple/Variable publisher
smokes are retained; no full repository rerun was needed. Relevant JavaScript:
11 passed. Changed Python compilation, five changed-template parses, changed-JS
syntax and diff whitespace checks passed.

Isolated desktop/mobile checks covered shared Dashboard/Product Sync/Product
Detail states, progressive checks, last-known evidence during a simulated Woo
read outage, immediate local-change detection and one-product Review Create/Update
handoffs. No horizontal document overflow was observed at the checked widths.
Initial timestamps now omit fractional seconds for readable mobile wrapping.
These fictional-store checks do not replace the pending user's Docker acceptance.

## Phase 3 Final Polish / Operations UX — implementation, user acceptance pending

Historical interim-checkpoint description below: its Preview-cache-based Woo
overview has been superseded by the shared live-state slice above.

The existing M5.6 checkpoint remains intact. Shared metric cards, wrapping filter
bars, deliberate slate panels, navigation groups and the light/lime WD mark now
serve desktop and mobile from one navigation definition. Dashboard and Products
metrics link to real filtered destinations; Product Detail taxonomy padding and
relationship links are consistent. Metadata editors retain sparse/inherited
authoring and now describe the accepted M5.6 publishing prerequisites accurately.

Woo Product Sync is an active-parent operational overview with direct product,
collection and selected-product handoffs into the existing reviewed Publish Preview.
Current-store persisted identities are distinguished from fresh Preview actions.
Only cached, locally revalidated Preview results younger than 15 minutes qualify;
expired/restarted/unavailable plans are unknown, never fabricated No Change.
Overview requests do not discover Woo taxonomy/products remotely. The latest 20
Preview/publish operations provide bounded evidence; lists paginate at 50 parents.
Link and recovery destinations remain the existing reviewed workflows. Integration
Health remains separate; its read-only capability limitations are not hidden.
Dashboard also displays recorded connection health and its timestamp only when
the recorded hostname matches the configured store; it is labelled as recorded,
not a live test or proof of current credential permissions.

Taxonomy prominently exposes Woo Sync and starts its initial read-only Preview
automatically through the existing CSRF-protected endpoint. Failed initial loads
show useful diagnostics and manual refresh, without an automatic retry loop.
All taxonomy writes still require review and confirmation. Operation logs follow
new output only while near the bottom (48px); scrolling up pauses following and
offers Jump to latest. Modal metrics share aligned sizing.

Optional Discord terminal summaries now cover registry/recovery/Preview gaps and
include available causes, affected products, write/recovery uncertainty and safe
next actions. Uncertain writes explicitly discourage blind retry. Restart recovery
uses one bounded summary, not a notification storm. Notification data is captured
before commit; delivery does not query Settings or refresh ORM objects afterward.
Scanner error summaries use already-captured redaction paths. Delivery failure
never changes operation success. Actual Discord delivery remains a live gate.

Verification: the prior 72-case checkpoint is retained. Post-resume focused tests:
42 passed. The single final full Python run completed with 1,068 passed, two obsolete
copy assertions failed and one optional external-reference test skipped (572.09s).
Those assertions expected future publishing/disabled Woo writes; they were updated
without changing behavior. Final targeted Dashboard/Products/operations-UX/health
checks passed 46 cases; the remaining collection-editor copy assertion then passed
its isolated rerun (one case). No second full suite was run. The preserved 13-case
scan-ingest regression passed within the full run. Full JavaScript: 48 passed.
Changed Python compilation, all 68 HTML templates parsed, changed JS syntax and
git diff checks passed. Test reports remain outside the repository.

Responsive mobile/tablet/desktop checks used isolated fictional catalogue/registry
data with external networking disabled. Editors, Product Detail, Products,
Dashboard, Woo Product Sync/scoped Preview, Integration, grouped Taxonomy Sync,
Relationships, Scanner/confirmation and Operations were checked. No document-wide
horizontal overflow was found; wide tables scroll within their panels. A nested
duration value inheriting label styling was corrected. Temporary servers were
stopped and the viewport restored. No scanner/publisher/relationship contract
changes, migration, dependency, catalogue rewrite, commit, tag, push or Docker
publication occurred.
Temporary Docker/browser acceptance, representative catalogue/remaining relationship
scenarios and final Discord delivery remain before separately approved promotion.

## M5.6 closeout — complete / live accepted, 2026-09-11

User-reported live acceptance supersedes the dated pending notes below.
Simple 16bit-0003 and LCBC-0002 used explicit `variation_attributes: []`, verified
Birthday Cards child assignment (not literal path creation), informational global
attributes and the 16-Bit Brand only where authored. Reciprocal cross-sells appeared
in Woo Linked Products and fresh Preview returned No Change for both. This is
Relationships Pass 2 evidence for these Simple cross-sells, not blanket acceptance
of every relationship scenario.

Variable 3DCO-0001 used reviewed variation vocabulary addition, then separate Woo
Taxonomy Sync, and published successfully with its existing 14 children
3DCO-0001-1 through -14: Build Type (Flat 3 Layer, 3d 3 Layer) × Design Style
(Farm, Fireplace, Horse, Street, Town, Train, Trees). Live inspection confirmed
global Build Type/Design Style enabled as storefront variation selectors; global
Occasion/Recipient informational attributes appear in Additional Information and
are not variation-driving. Expected categories are present and the storefront
product is operational. No scanner/SKU model replacement was required. A fresh
Variable No Change result was not separately reported and is not claimed here.

Explicit M5 publishing consumes verified controlled identities; tags remain
permissive and absent-field legacy behavior remains intact. Prerequisite-first
diagnostics, reviewed driver proposals and initial-scan missing-metadata diagnostics
are included. No automatic registry/source rewrite, taxonomy deletion, dependency
or migration is introduced by this checkpoint.

Next development: **Phase 3 Final Polish / Operations UX**, with the complete
handoff backlog in ROADMAP. No broad polish, Woo Product Sync overview, automatic
Preview loading, notification expansion or logo assets were implemented here.
Representative catalogue/remaining relationship acceptance, final Discord delivery
regression and separately approved stable promotion remain closure gates.

Closeout verification: initial focused M5.6/proposal/category/diagnostic cases
passed; a wording-sensitive Health assertion required a copy-only adjustment.
Health plus pinned migration check then passed 61 tests. The single full Python
run completed with 1,044 passed, seven stale expectations failed and one optional
external-reference test skipped. All seven were corrected and passed on targeted
rerun (no second full run). They expected pre-existing old field inventory,
migration 0007 rather than baseline 0008, obsolete UI text, or the original TLC
seed without the two ranges already committed in 4e7ca5c. No application behavior,
migration, relationship contract or deployment artifact was altered to satisfy
them. The M4 identity-migration unit test now pins its intended 0007 target rather
than upgrading to head and asserting an older revision. JavaScript: 46 passed.
Changed Python compilation, template parsing, JS syntax and diff checks passed.

Checkpoint tag: `phase-3-m5-product-publishing` (annotated Git convention).
Docker publication is a manual handoff for cost control, not claimed completed:
build committed source once for linux/amd64 + linux/arm64 with both immutable
`neprod/woocommerce-dashboard:phase-3-m5-product-publishing` and moving `develop`
tags. Inspect both remote manifests after pushing; no image digests are available
from this closeout. Latest/stable/release/historical tags must remain untouched.

## Reviewed variation-taxonomy proposal — 2026-09-10

Approved follow-up implemented: Product Detail offers **Review & add variation
taxonomy** for explicit Variable products with missing driver vocabulary.
`GET/POST /taxonomy/variation-proposal/<product_id>` derives only declared driver
terms evidenced by a complete, unique existing child projection (at most 1,000
children). Informational attributes and legacy/Simple adoption are excluded.
Existing definitions/aliases are reused; schema/key/slug conflicts block. New
definitions are reviewed as Active, with navigation/default visibility off.

Approval requires authentication, CSRF, acknowledgement and a 30-minute user-bound
signed review. Registry revision, resolved metadata, child selections/SKUs and
the exact proposal are regenerated under the existing operation lock before the
existing backed-up atomic registry writer is called. No-op proposals cannot save.
Success directs to Attributes & Terms Woo Taxonomy Sync; it does not start sync.
No scanner, product JSON, SKU, Woo or publishing write occurs in this workflow.
The full Adopt Controlled Publishing feature remains deferred. Variable live
publication remains pending; the existing Simple acceptance is preserved.
Verification: 12 proposal cases and one combined relevant regression selection
(57 passed) covering M5.6, category/relationship boundaries, Safe Resume and
registry write safety. Three Python modules compiled, two templates parsed and
`git diff --check` passed. No full suite, JavaScript change or release operation.

## M5.6 Variable taxonomy prerequisite diagnostics — 2026-09-10

History review confirms the explicit M5 contract requires registry approval and
verified current-store identities for **all** global attributes/terms, including
variation drivers (audit §§10–11). M4's product-driven create/reuse path remains
legacy-only. No automatic registry adoption or driver-bootstrap exception was
implemented. A future batch proposal derived from existing driver rows could
reuse registry review, then Taxonomy Sync, without manual term-by-term entry;
that workflow requires separate approval and is not implemented here.

Fixed misleading downstream child errors: an incomplete verified attribute map
now blocks on its taxonomy prerequisites before child comparison, rather than
claiming an Update scan is required. A fictional exact Build Type (2) × Design
Style (7) projection publishes its existing 14 SKUs and reaches No Change once
verified; missing/unverified drivers do not trigger false projection diagnostics,
and a genuinely wrong child selection still blocks. Variable live acceptance
remains pending; no scanner/source rewrite is needed based on the reported errors.
Verification: four new 14-child prerequisite cases passed; the final focused M5.6,
category-path and three Safe Resume regression selections passed together
(37 tests). Python compilation and `git diff --check` passed; no full suite ran.

## M5.6 category-path investigation — 2026-09-10

The two supplied live Simple product documents omit `variation_attributes` in
both metadata layers, so the approved compatibility rule selects legacy M4
taxonomy behavior. Registry-backed names/paths or a Storefront Collection alone
do not adopt the explicit contract. Paired tests reproduce one shared literal-path
category POST in legacy mode (and the reported conflict with an entity-encoded
readback), while explicit `[]` consumes the verified child ID without category
writes, preserves per-product Brands, completes reciprocal relationship Pass 2
and reaches No Change. Wrong-parent readback remains blocked. No production
behavior or authored product file was changed for that investigation. Subsequent
local diagnostic evidence confirms Cards = 519, Birthday Cards = 526, and failed
operation 79b8805c27c44721bba09b7ab45dd583 retained candidate 686 for
categories/cards-birthday-cards. The user manually deleted 686; the exact raw
readback mismatch is not retained in that summary.
Deliberate Simple adoption requires explicit `variation_attributes: []`, retaining
the readable category path; then generate a new Preview/review, not an automatic
resume of the legacy contract. The user subsequently live accepted both Simple
products: verified child category, isolated 16-Bit Brand, informational attributes,
reciprocal cross-sells and fresh Preview No Change. Variable acceptance is pending.

## Initial-scan diagnostics — 2026-09-09

Live investigation identified a missing collection-level `product_info.json` in
3D Christmas Ornament Set, not a circular fresh-instance identity gate. Storage/DB
readiness can pass while catalogue-content preflight fails. Initial Scanner now
shows the existing sanitised errors; collection metadata failures include the
catalogue-relative file reference and distinguish a missing file from missing
required fields. No automatic repair/scan or identity-gate bypass was added.
Seven focused diagnostic/onboarding/recovery tests passed, plus Python compilation,
Scanner template parsing and whitespace checks. M5.6 publisher work is unchanged;
the live metadata file still needs restoring by the deployment owner.

## M5.6 product publisher integration — local verification, 2026-09-08

The explicit `variation_attributes` contract now consumes verified current-store
category, Brand, global-attribute and scoped-term identities. A read-only adapter
reuses authored-source resolution and definition-sync digests, checks the existing
child projection, and supplies payload fields to the M4 parent/child publisher.
Informational attributes are global with variation=false; only explicit drivers
select child options. Simple `[]` is supported; Variable with no drivers/children
is blocked rather than inventing purchasable children. Existing absent-field M4
behavior remains separate and unchanged.

The blanket M5.3 guard is replaced by precise prerequisite/freshness checks.
Unknown/unverified controlled assignments block before Woo reads. Trusted IDs
receive bounded GET-by-ID readback before product writes; no controlled definition
is created, linked or repaired. **Tags remain permissive**, using the existing
safe exact-match reuse/create/readback and uncertain-write behavior, without a
registry identity requirement. Registry/source/mapping changes invalidate Preview.

No scanner, relationships, images/gallery, migration, dependency or authored-file
write changes. Focused verification: `PYTHONPATH=. /private/tmp/woo-m56-tests/bin/pytest
tests/test_m56_product_taxonomy.py tests/test_m53_taxonomy_assignments.py -q
--disable-warnings --maxfail=1` passed **52 tests**, plus the subsequently added
read-only-status regression passed individually (**53 distinct focused cases**).
The broader run of `tests/test_phase3_woo_publish_preview.py` together with the two
decorated-readback M5.6 publish cases passed **132 tests**, excluding only
`identity_migration_is_minimal_store_scoped_and_reversible`, whose pre-existing
head assertion still expects 0007 despite the approved baseline's 0008 migration.
The builder-version assertion was updated for the intentional Preview contract
bump. Editor JS: **10 passed**; JS syntax, seven Python modules' compilation,
Product Detail template parsing and whitespace checks passed. No full suite run.
Temporary Docker/live Simple + mixed-Variable product acceptance is still required.
No release/build is part of this implementation slice. Historical checkpoints below
remain unchanged; their pending publisher-integration notes are superseded here.

## M5 taxonomy definition sync — live accepted, 2026-09-08

User live acceptance confirms the grouped Categories / Attributes & Terms /
Storefront Collections → Woo Brands workflow, useful dependency/conflict and
per-item result reporting, and term menu_order reconciliation. A reviewed batch
of **45 definitions completed successfully** in one confirmation; the hard review
cap remains 50. Confirmation attempts all reviewed eligible selections, retains
earlier successes and reports any failed/uncertain/not-attempted work. Transient
GET retry is bounded; POST/PUT are never blindly retried. No delete reconciliation.
Global attribute-definition numeric ordering is not synchronised because the
documented Woo v3 contract does not expose it.

Taxonomy Woo IDs remain store-scoped SQLite state, never authoritative authored
JSON. The approved two-range edit to the deployment-owned TLC example registry
is included in this checkpoint, not installed as an application default.
This acceptance supersedes pending live-test notes below. Next is M5.6 product
publisher integration; the M5.3 explicit-contract guard stays until that integration
is proven. No product publisher/scanner/relationship semantics changed here.

Closeout verification on 2026-09-08: **40 focused Python tests passed** using
`PYTHONPATH=. /private/tmp/woo-taxonomy-release-20260908/bin/pytest` with
`tests/test_taxonomy_sync_acceptance.py tests/test_woo_taxonomy_sync.py
tests/test_taxonomy_sync_views.py
tests/test_m53_taxonomy_assignments.py::test_new_contract_preview_blocks_before_any_woo_read
tests/test_m53_taxonomy_assignments.py::test_execution_guard_rechecks_new_opt_in_after_legacy_confirmation
-q --disable-warnings --maxfail=1`.
JavaScript `node --test tests/javascript/metadata-taxonomy-client.test.mjs
tests/javascript/taxonomy-sync.test.mjs`: **14 passed**; both changed JS files
passed syntax checks. All 12 changed Python files compiled and 6 changed templates
parsed. Diff check passed. No full suite was needed. Existing pytest cleanup
warnings remained non-failing. Docker engine availability was restored before
closeout; no implementation files changed after verification. Checkpoint tag:
`phase-3-m5-taxonomy-sync`. The release uses one AMD64/ARM64 build for that immutable
image tag and `develop`; stable/latest/release are not promoted.

## Taxonomy sync live-acceptance corrections (uncommitted)

The grouped workspace is reported working live. This correction adds reviewed
ordering-only writes: registry term `order`, falling back to its zero-based array
position when absent, maps to Woo `menu_order`; global attributes use
`order_by=menu_order`. Wrong ordering is not Verified. Corrections require a
trusted identity, exact name/slug/scope and independent GET readback. Numeric
global attribute-definition order is not exposed by the documented v3 API.

Unverified category parents previously skipped candidate claiming, incorrectly
letting their possible children enter Woo-only import validation. Those candidates
now remain with their local dependency/conflict rows. Diagnostics identify local
parent keys, expected/observed Woo parent IDs, possible match counts or colliding
local keys. The example Cake Toppers is valid beneath `cat-cake-and-party`; its
live remote parent/mapping was not supplied, so the precise live state is not
assumed or rewritten.

The five-item stop was removed after live UX feedback. Confirmation again attempts
the entire reviewed selection (maximum 50), including the full reviewed import
proposal. A dedicated result page shows selected/attempted/succeeded/failed/
uncertain/not-attempted counts and individual reasons; earlier successes persist.
Access, verification or persistence failure stops further work explicitly.
Parent GETs are reused only within this operation for up to 15 seconds, and
invalidated after local global-attribute writes. Fresh exhaustive scoped discovery
and independent item readback remain: typically 3 requests/create, 2/link, plus a
shared short-lived parent GET for terms. Category parents are checked in the fresh
category list already fetched for each action. Confirmation re-plans with the
original 60-request budget; execution gets 60 + 4 × selected requests (maximum
260), avoiding an artificial 60-call cutoff for valid 50-item batches. Shared
3.05s connect / 8s read timeouts remain unchanged. Transient GET retries once
after 250ms; POST/PUT never retry. Large synchronous operations can still exceed
browser/proxy time limits; no background runner or hidden tiny batches were added.
Shapes-style conflicts now report only actual name/slug/parent mismatches or the
precise owning local key. Stale mappings report stored and current match IDs,
state, scope and definition changes separately. The supplied Shapes message lacks
the remote candidate name/slug and ownership state, so its exact live failing
field cannot be inferred; the next Preview exposes it. Cake Toppers' verified-parent
dependency remains intact. Product/scanner behaviour and the M5.3 guard are unchanged.

Attempt-all follow-up verification: `test_taxonomy_sync_acceptance.py`,
`test_woo_taxonomy_sync.py`, `test_taxonomy_sync_views.py`: 34 passed. Additional
precise-diagnostic, parent-reuse/readback and failed-result rendering tests:
3 passed (12 deselected), giving 37 distinct focused cases. Changed Python and
templates compile/parse and diff check passes. JavaScript was unchanged and not
rerun. No full suite, live Woo calls, Docker build or release actions.

Focused verification (no full suite): acceptance + existing sync + grouped-view
pytest modules: 31 passed; after adding import-work-unit and successful GET retry
coverage, acceptance module alone: 11 passed (33 distinct sync/UI cases across
these overlapping runs). M5.3 `new_contract_preview or execution_guard`: 3 passed,
23 deselected. Existing `taxonomy-sync.test.mjs`: 4 passed. Changed Python and
templates compile/parse; diff check passes. Existing pytest temporary-directory
cleanup warnings were emitted after successful runs; no cleanup code was changed.

## M5 local ranges + reviewed definition sync — 2026-09-07 (uncommitted)

M5.3 checkpoint is `645271f632e773382cb608c181c6aad354b4a9bd`, tagged
`phase-3-m5-taxonomy-assignments`. This bounded follow-up completes the missing
local `storefront_collections` assignment and implements reviewed definition
reconciliation for categories, global attributes, scoped terms and Storefront
Collections → Woo Brands. Dashboard filesystem Collections remain separate.

The existing metadata editors support registry choices, legacy visibility,
separate reviewed registry additions, sparse inheritance and explicit range
removal (`[]`). Product Detail resolves these assignments from authored source.
No scan-time registry import or product payload integration is added.

Taxonomy → Woo Sync (`/taxonomy/sync`) performs no reads on page load. Explicit
POST Preview, review and acknowledged confirmation use existing auth/CSRF,
signed 30-minute reviews, current-store identity, registry revisions, operation
locking/history and safe registry replacement. Batches contain 1–50 selections;
imports are reviewed separately from creates/links. Parent categories and global
attributes must first be verified, then a fresh Preview unlocks children/terms.
This deliberately uses staged rounds, not a new background orchestration system.

Woo Sync UX polish: compact overview plus Category, Attribute/Term and Storefront
Collection views reuse one explicit Preview without additional discovery on view
switches. Hierarchy/group selection and state filters separate Link/Create,
Verified, Issues and reviewed Woo-only imports. Selection count and atomic group
selection enforce 50 in UI and backend. Existing request budgets remain unchanged;
50 selections are not a guarantee that every batch fits the remote request budget.
Temporary browser acceptance of the grouped presentation remains required.
Focused polish verification: `test_taxonomy_sync_views.py` plus the existing
sync route auth/CSRF/freshness case: 5 passed; M5.3 preview/execution guard
selection: 3 passed (23 deselected); `taxonomy-sync.test.mjs`: 4 passed.
Changed Python/template compilation, JavaScript syntax and diff checks passed.
No full suite, live Woo calls or Docker build were run for this polish pass.

Migration `0008_woo_taxonomy_identity` adds one store-scoped mapping table because
product/variation identities require product FKs and cannot hold registry keys.
Created IDs are trusted only after separate readback. A durable uncertain-create
reservation prevents blind retries after interruption. Verified identity drift,
ambiguity and missing resources block rather than overwrite/delete. Completed
steps survive later failure; retained operation summaries explain partial work.

This environment has no Woo URL/credentials configured, so **no connected-store
Brands capability or live sync has been verified**. The current Woo controller
documents `wc/v3/products/brands`; each Preview requires advertised GET/POST plus
valid bounded readback before Brand actions appear. Unavailable Brands does not
prevent category/attribute work or local editing. Hierarchical Brands are not
silently flattened into flat local ranges. Tags remain deferred.

The user's pre-existing edit to `deployment/examples/tlc/registry.json` is
preserved, not part of this implementation. No dependencies, scanner/ingestion,
M4 payload, relationship, image, onboarding or deployment changes are included.
The M5.3 publishing guard remains. Next is separately approved product publisher
integration only after definition-sync live acceptance; no release in this slice.

Focused verification: **27 passed** (18 new sync/range/migration cases plus
9 existing authored-contract/registry safety cases), **7 M5.3 compatibility cases
passed, 19 deselected**, and **10 editor JavaScript tests passed**. Changed-file
compilation passed for **9 Python files** and **5 templates**; JS syntax and
`git diff --check` passed. Pytest emitted existing warnings and temporary-directory
cleanup warnings after success; no full suite or real Woo call was run.

Exact final Python selections (runner: `PYTHONPATH=.
/tmp/woocommerce-m4-variation-venv/bin/pytest`; both with
`-q --disable-warnings --maxfail=1`):

```text
tests/test_woo_taxonomy_sync.py
tests/test_product_info_contract.py::test_complete_example_and_templates_cover_the_contract
tests/test_product_info_contract.py::test_every_inventory_field_has_the_required_contract_classification
tests/test_taxonomy_workspace.py::test_readonly_stale_edit_and_unsafe_symlink
tests/test_taxonomy_workspace.py::test_signed_confirmation_safety
tests/test_taxonomy_workspace.py::test_postwrite_mismatch_keeps_verified_backup_and_reports_failure
```

Separate M5.3 selection: `tests/test_m53_taxonomy_assignments.py -k
'sparse_inheritance or actual_metadata_save or advanced_unknown or new_contract_preview or execution_guard'`.
JS: `node --test tests/javascript/metadata-taxonomy-client.test.mjs` and
`node --check app/static/assets/js/metadata-editor.js`.

## M5.3 checkpoint acceptance — 2026-09-06

The M5.2 initial-scan ingestion fix and M5.3 local taxonomy assignments/polished
editors are accepted for the combined `phase-3-m5-taxonomy-assignments` checkpoint.
The initial Append fix passed live testing: products committed, markers finalized,
and neither the relationship-authority error nor transaction cascade recurred.

Dale's clean browser control test used an untouched existing Variable product.
Adding registry-backed informational attributes with **Use for variations OFF**
retained the genuine drivers, existing combinations and every variation SKU:
`variations_created = 0`, `variations_missing = 0`; existing variations updated
normally. The earlier product edited with pre-polish drivers was contaminated
test state, not evidence requiring a further scanner/SKU change. Polished editor
browser acceptance is now complete, superseding the pending note below.

The explicit `variation_attributes` contract (including `[]`) remains intentionally
blocked from Woo publishing until separate per-attribute payload/verification
integration. Legacy M4 publishing remains unchanged. Reviewed Woo taxonomy sync
is the next separately approved slice; no sync or publisher integration is included.

Final checkpoint verification: **39 Python tests passed** (13 M5.2 + 26 M5.3)
using `PYTHONPATH=. /tmp/woocommerce-m4-variation-venv/bin/pytest
tests/test_m52_scan_ingest_regression.py tests/test_m53_taxonomy_assignments.py
-q --disable-warnings --maxfail=1`; **8 JavaScript tests passed** using
`node --test tests/javascript/metadata-taxonomy-client.test.mjs`.
All **12 changed Python modules** and **6 changed templates** compiled;
`node --check app/static/assets/js/metadata-editor.js` and `git diff --check`
passed. Pytest reported existing warnings and a temporary-directory cleanup
warning after success; no test failed. No full repository suite or live Woo
requests were run. Earlier dated notes below preserve implementation history.

## M5.3 editor consolidation — 2026-09-06 (polish, uncommitted)

Dale confirmed the preceding M5.3 core editor functionality in a temporary Docker
browser test. This local polish consolidates each attribute's name, terms,
registration/legacy badges and “Use for variations” checkbox into one row.
The separate editable driver list is removed. Row interaction explicitly adopts
or updates `variation_attributes`; the final unchecked driver preserves `[]`.
Viewing a legacy source does not opt in. Inherited designation remains sparse
until edited. A compact status/adoption action supports an explicit all-informational
contract; Advanced JSON still exposes the actual source contract.

“Add from taxonomy registry” pickers now sit in their respective Category and
Attribute sections, without a second assignment list. Legacy adoption links live
with the authored rows. Image attributes have a separate image-routing section.
Scoped CSS uses existing slate headers, white rows, compact badges, spacing and
responsive stacking; no dashboard-wide styling or business-logic change.

Verification: **8 editor JS tests passed** with
`node --test tests/javascript/metadata-taxonomy-client.test.mjs`; **7 Python
tests passed, 19 deselected** with the existing focused runner and
`tests/test_m53_taxonomy_assignments.py -q -k 'actual_metadata_save or advanced_unknown or registry_matches or new_contract_preview or execution_guard' --disable-warnings --maxfail=1`.
A local headless Chrome smoke check used the actual rendered fictional editor,
blocked network requests and confirmed legacy no-opt-in, row uncheck/empty-array,
row check, scoped registry assignment, informational new row and 375px attribute
panel containment, with no page errors. This is not live Docker acceptance.

Only `metadata_editor.html`, its taxonomy-choice partial, `metadata-editor.js`,
new editor-scoped `metadata-taxonomy.css`, the two focused test files and this
status note changed in the polish pass. No application Python, scanner/ingestion,
M5.2 fix, registry writer, Woo guard/payload, schema, inheritance, image or
relationship code changed. Therefore the 13-case scan-ingest group and curated
scanner suites were not rerun. No dependency or migration was added.
Another separately approved temporary rebuild/browser acceptance is required;
no commit, push, tag, Docker build or Woo sync occurred in this pass.

## M5.3 local assignments — 2026-09-06 (implemented, uncommitted)

This update supersedes the older “M5.3 not started” status below. M5.2 was
checkpointed at `30c3e6124680ec79d37f144769ca197de53ae69a`. Dale reports the
subsequent uncommitted initial-scan fix is live accepted on the temporary
`m5-2-initial-scan-fix-test` image. That root-precedence/transaction fix remains
intact; this task did not build or publish any image.

The bounded M5.3 slice implements registry-backed category and scoped
attribute/term choices in Collection Metadata and Product Override, a local
assignment resolver, read-only Product Detail recognition/driver display and
grouped categories/visible term lists in Taxonomy. Unknown assignments remain
visible as legacy; Advanced JSON preserves them. Registry creation/adoption is
an explicit separate-tab M5.2 review/ack/save, followed by local choices refresh
and a separate metadata save. Failure never causes a cross-file destructive
rollback. Normal scans never add definitions or rewrite authored vocabulary.

Category/tag inheritance stays additive; attribute objects keep replacement
between shared and sparse source. Present `variation_attributes` replaces
inherited drivers and preserves `[]`. Missing retains legacy behaviour. Explicit
Simple contracts have informational attributes and no drivers. Only selected
axes generate new-contract Variable children; existing image axes must remain
compatible. Existing row capacity limits explicit drivers to five, while all
informational attributes can project to existing ProductAttribute rows.
No migration, dependency, registry schema change or new Woo payload mapping.

The approved temporary guard rejects an opted-in Preview scope before Woo reads
and rechecks execution before its first request. Both non-empty and empty arrays
are guarded. The existing Preview flash now displays the precise reason. Legacy
M4 payloads, media reuse, relationships and publishing semantics are unchanged.
Per-attribute publisher integration must be separately implemented/tested before
removing this guard. The source resolver shares one configured root lookup per
Preview scope; the existing 500-parent query/request budget remains green.

Focused verification (no full suite):

- `PYTHONPATH=. /tmp/woocommerce-m4-variation-venv/bin/pytest tests/test_m53_taxonomy_assignments.py -q --disable-warnings --maxfail=1` — **26 passed**.
- Same pytest runner with `tests/test_m52_scan_ingest_regression.py tests/test_taxonomy_registry.py tests/test_taxonomy_workspace.py -q --disable-warnings --maxfail=1` — **88 passed, 1 skipped** (optional external TLC source pair not configured); includes all **13 M5.2 scan-ingest regressions**.
- Same runner with `tests/test_product_info_contract.py tests/test_phase2_milestone5.py tests/test_json_merge.py tests/test_onboarding_deployment.py::test_current_scanner_on_temporary_curated_products -q --disable-warnings --maxfail=1` — **45 passed**. The six-collection temporary-copy scan was justified by changed explicit-axis selection: unchanged **15 parents / 39 variations / 54 rows**, original source hashes preserved.
- Same runner with `tests/test_phase3_woo_publish_preview.py -q -k 'variable_child_uses_verified_global or safe_resume_reuses_verified_variable or large_fixture_has_bounded or variable_parent_precedes_variation or controlled_confirmation' --disable-warnings --maxfail=1` — **6 passed, 125 deselected**.
- `/Applications/ChatGPT.app/Contents/Resources/cua_node/bin/node --test tests/javascript/metadata-taxonomy-client.test.mjs` — **4 passed** (missing/empty distinction, sparse drivers, exact comma-containing terms, Advanced-to-guided override state).

Total: **165 distinct focused Python cases passed, 1 optional skip; 4 JS cases
passed**. Initial implementation failures (syntax/import shadowing, repeated guard
lookups, complete-reference inventory and invisible Preview flash) were corrected
and their affected tests rerun. Pytest reported pre-existing temporary-directory
cleanup warnings; no Product Relationships or cleanup change was made.

Final checks passed: Python compilation for the 12 changed/new Python modules
and tests, compilation of all 6 changed/new templates, editor JavaScript syntax,
and `git diff --check`. Actual route tests also rendered metadata, Product Detail,
registry and Preview screens. No full browser interaction/live editor acceptance
is claimed by these checks.

M5.3 is ready for a separately approved temporary-image/live editor check. No live Woo calls,
commit, tag, push or Docker build occurred. Next: approve bounded registry-only
Woo taxonomy synchronization (existing proposed M5.5), with store mappings and
destination decisions reviewed first. Full M5.4 roles/ranges and M5.6 publisher
integration remain deferred; historical Phase 3 closure gates remain open.

Changed-file inventory (including preserved M5.2 fix):

- Resolver/projection: `app/taxonomy_assignments.py` (new), `app/metadata_workspace.py`, `app/utils/json_utils.py`, `app/utils/scanner.py`, `app/utils/ingest.py`.
- Metadata contract/save: `app/product_info.py`, `app/routes.py`, `app/resources/product_info/field_inventory.json`, `app/resources/product_info/schemas/{collection,override}.schema.json`, `app/resources/product_info/{examples,templates}/complete.json` (fictional references only).
- Workspace: `app/taxonomy_routes.py`, `app/static/assets/js/metadata-editor.js`, `app/static/assets/css/taxonomy.css`, `app/templates/metadata_editor.html`, `app/templates/includes/_metadata_taxonomy_choices.html` (new), `app/templates/product_detail.html`, `app/templates/taxonomy/{base,index}.html`.
- Temporary guard only: `app/woo_publish_preview.py`, `app/woo_controlled_publish.py`, `app/templates/woocommerce_preview.html`.
- Tests: `tests/test_m53_taxonomy_assignments.py`, `tests/javascript/metadata-taxonomy-client.test.mjs` (new); preserved `tests/test_m52_scan_ingest_regression.py` (uncommitted M5.2).
- Documentation: `docs/ROADMAP.md`, `docs/CURRENT_STATE.md`, `docs/ARCHITECTURE.md`, `docs/TAXONOMY_REGISTRY.md`, `docs/PHASE_3_M5_TAXONOMY_AUDIT.md`.

## M5.2 initial-scan regression fix — 2026-09-06 (uncommitted)

Following checkpoint `30c3e6124680ec79d37f144769ca197de53ae69a`, focused
live-style tests reproduced the reported first-parent relationship-authority
failure and subsequent SQLAlchemy transaction cascade. Discovery was working.
Ingestion selected the raw SQLite `Settings.product_folder` column, bypassing
M5.2's deployment-aware instance property used by discovery and relationship
validation. Empty/stale persisted fallback values therefore lost source context.
Both Append and reconstruction ingestion now honour explicit `PRODUCT_FOLDER`
(including explicit blank), using SQLite only when deployment does not own it,
without opening the scoped parent transaction during root lookup.

The independent cascade existed in the M4 ingestion code: sanitizing the error
again after failure-item commit queried Settings and implicitly began another
transaction. Sanitization now completes within failure bookkeeping and its safe
string is reused for logging. A failed parent rolls back independently; the next
parent can commit. Relationship authority/path checks and marker recovery are
unchanged. No scanner discovery, authored metadata, Woo, M4 or M5.3 contract changed.

Verification: new regressions initially **6 failed / 3 passed**, reproducing the
exact two live errors. After the fix **9 passed**; **4 additional cases passed**
for reconstruction precedence, explicit blank/fallback lookup and failed-first
marker recovery/retry. **22 existing focused regressions passed** across complete
parent rollback, marker ordering/retry, relationship authority/projection and
onboarding. Total **35 distinct passing cases**. Python compilation and
`git diff --check` passed. No full suite, six-collection rescan, live Woo access,
commit, tag, push or image build ran. Temporary AMD64 retest is recommended next
as `neprod/woocommerce-dashboard:m5-2-initial-scan-fix-test`, not yet built.

## M5.2 deployment/onboarding follow-up — 2026-09-06 (uncommitted)

Deployment now supplies `PRODUCT_FOLDER=/catalogue`, `OUTPUT_FOLDER=/output`
and `URL_PREFIX`; `INTAKE_ROOT=/intake` and `TAXONOMY_ROOT=/taxonomy` retain their
independent roots. Existing Unraid Intake mapping is unchanged. Docker image and
Compose declarations consume container paths; optional Intake/Taxonomy overlays
require explicit existing host directories. No build/publication occurred.

Settings resolves explicit application configuration before the original SQLite
fallback columns. Explicit blank values are not fallback requests. Deployment
values are never copied into SQLite or overridden by the setup form. No migration
or dependency was added. URL construction remains literal prefix + generated
filename; deployment must supply any intended trailing slash.

Login is unchanged. Authenticated setup uses a wide responsive readiness shell,
existing registry validation and the normal Scanner/Operation Detail workflow.
Initial scans remain explicitly confirmed Append; existing identities retain
reconstruction and intentional Full regeneration with identity warning. No new
scanner mode or taxonomy interpretation exists. Valid read-only registries permit
onboarding; missing/invalid registries block this first-run UI, not scanner logic.
Intake and Woo readiness are informative, not initial-scan prerequisites.

Audit correction: the old completion panel did not persist or enforce successful
initial scanning. New admin setup now creates instance-owned `onboarding.json`;
pending setup cannot open Dashboard until a successful, matching scoped operation
is server-revalidated by explicit Continue. Failures/recovery stay pending. An
absent record preserves legacy-installation compatibility; corrupt records fail
closed. Retain this file with instance backups. See ARCHITECTURE for details.

The user removed the old loose fixture directory and replaced the initially
incompatible legacy examples with six current-format collections under
`deployment/examples/tlc/products/`. Temporary-copy scanning passes: 9 Simple
parents, 6 Variable parents and 39 variations (54 rows), including a regular
Variable Collection and a sparse override. Seven JSON files and 97 images are
represented. Source hashes remain unchanged by tests. Categories are intentionally
not reconciled to the registry in this slice. No scanner workaround or automatic
conversion was included. The registry remains Ready at the digest below.

Focused verification: the related registry/workspace/scanner/reconstruction run
had 120 passes and 11 failures caused by one new readiness variable-name collision.
That collision was fixed; the affected onboarding/setup group then passed **18/18**.
The real initial runner completion test passed; existing-identity onboarding
reconstruction and the corrected six-collection regression additionally passed
**2/2**. Intake deployment/readiness/no-side-effect checks passed **3/3**. The first
replacement-data run exposed only the obsolete five-folder assertion; it now
asserts the exact six approved collection row counts. All affected failures were
resolved and rerun narrowly. Scanner JavaScript: **3 passed**. Python compilation,
four changed template compilations, XML parsing and combined Compose configuration
validation passed. The final local-fallback validation/redaction check passed
**1/1** after control-character path rejection was tightened; changed Python
modules compiled successfully. Final `git diff --check` passed. Branch remains
`develop`; the M5.2 implementation and curated references remain unstaged and
uncommitted. Repository status/diff inspection completed after a cloud-file
availability delay. No full project suite, commit, tag, push or Docker build was
run. M5.3 remains deferred.

## M5.2 ownership acceptance — 2026-09-06

M5.2 remains uncommitted. Generic bring-your-own-registry loading/startup is
confirmed: no automatic registry creation, TLC installation or fallback. The
missing-registry workspace now makes generic file provision primary and TLC
conversion optional. TLC's deployment-owned artifact is
[`deployment/examples/tlc/registry.json`](../deployment/examples/tlc/registry.json),
excluded from Docker context, with manual installation instructions in its
[README](../deployment/examples/tlc/README.md).

Production loader: Ready, schema 1, 56 categories, 7 attributes, 110 terms,
0 Storefront Collections, 0 tags. Canonical digest:
`01d7415e5c55ff233e342480c3b6c5577e0a56248e2198e289ef6f06a29bef61`.
Reviewed artifact definitions are Active; optional interactive imports still
initialize Draft. Original references and dev-fixtures remain untouched.

Focused verification: **77 passed** (M5.1 registry, M5.2 workspace and Unraid
contract), including production artifact validation/source equivalence, fictional
non-TLC startup/workspace, temporary TLC search/hierarchy/terms/editor roundtrip,
stale rejection and unrelated-definition preservation. Existing SQLAlchemy
Query.get deprecation warnings only. No full suite or Docker build was run.
Scanner/product JSON/M4/Woo/Relationships remain unchanged; no migration or
dependency. M5.3 product assignment/resolution and later Woo sync remain deferred.

This document records the completed Phase 1 (`0.2.3`) catalogue-integrity release, the completed Phase 2/2.5 (`0.3.1`) catalogue-management release, and current Phase 3 development. Phase 1 builds on the Phase 0 baseline without changing protected scanner row semantics.

## Released M4 checkpoint and planned M5 — 2026-09-05

Phase 3 M1–M4 is implemented through commit
`76635107047f095f011f93e2a88440a0ed4c5bf2`, tag
`phase-3-m4-variable-publishing`. The released M4 follow-ups add reviewed
local-only product Link/Unlink, explicit post-link/unlink Preview regeneration,
semantic title/category/tag/rich-text reconciliation, verified global child
attribute bindings, actual child variation publishing, missing-child Preview
work detection, verified-parent resume, and ordered variation galleries using
`image.id` plus `gallery_image_ids`. Parent commercial-field ownership and
parent/child image separation are preserved. Unlink removes only current-store
local trust and dependent child identities; no Woo deletion is performed.

Core Variable child publishing, recovery, primary variation images, and secondary
variation galleries are live accepted on WooCommerce 11.0.1 with the native
Variation gallery feature enabled. Release verification recorded 832 Python
tests and 28 JavaScript tests passed. The preceding relationship-test failure
was isolated to a stale test-instance recovery manifest; no Product Relationships
fix was included. Schema head remains `0007_woo_sync_identity`; the M4 follow-ups
added no dependency or migration. These are checkpoint facts, not fresh tests
or live requests performed during this documentation audit.

This dated checkpoint supersedes older implementation-status wording below.
In particular, current default-category resolution includes the authenticated
Woo Admin `default_product_cat` option lookup; settings-only/Store API-only
descriptions are not the complete current contract. Raw shortcode comparison
also handles supported structural equivalence when raw content is available.

**M5.1 and M5.2 are implemented:** read-only Taxonomy Registry foundation plus
authenticated registry workspace and reviewed bootstrap/editing.
Storefront Collection mapping and per-product variation designation remain
unimplemented. The architecture
audit proposes local filesystem definitions plus controlled product assignments,
offline validation, a versioned compatibility path and later reviewed Woo sync.
See [the audit](PHASE_3_M5_TAXONOMY_AUDIT.md) and [Roadmap](ROADMAP.md). File/schema,
destination and migration recommendations still require the indicated approvals.
The audit changed documentation only and did not change setup, scanner, editors,
Woo behavior or existing catalogue files. Pass 2 live acceptance, representative
catalogue/Discord regression and the final Phase 3 stable checkpoint remain
separate closure gates.

### M5.1 delivered foundation — 2026-09-05

`config.py` now exposes environment-configured `TAXONOMY_ROOT`, default
`/taxonomy`; explicit empty means unconfigured. The application does not invoke
the loader at startup and never creates a fallback directory/registry. The new
`app/taxonomy_registry.py` explicitly reads only `registry.json`, applies the
version-1 schema in `app/resources/taxonomy/registry.schema.json`, validates
stable keys/scoped identities/category references/cycles/normalization collisions,
and returns deeply immutable snapshots with deterministic SHA-256 content digests.
Directory-handle reads reject traversal, symlinks, non-regular files and root
overlap; limits bound bytes, nesting, nodes, definitions and category depth.

Statuses are `not_configured`, `root_missing`, `registry_missing`, `invalid_root`,
`invalid`, `inaccessible`, `read_only` and `ready`. Valid read-only snapshots are
available offline; readiness does not mean production population or Woo readiness.
No raw exception, host path or authored value appears in validation diagnostics.
See [Taxonomy Registry contract](TAXONOMY_REGISTRY.md) for the exact shape, limits,
namespace/alias rules and access APIs.

Focused verification command:
`PYTHONPATH=. /tmp/woocommerce-m4-variation-venv/bin/pytest -q tests/test_taxonomy_registry.py tests/test_setup_flow.py`
passed **42 tests**, including existing setup and an isolated Flask instance
startup test that proves the registry is never loaded during startup. After
tightening final-line control-character rejection in the schema,
`PYTHONPATH=. /tmp/woocommerce-m4-variation-venv/bin/pytest -q tests/test_taxonomy_registry.py::test_invalid_definitions`
passed **16 tests** (the affected group, including two added boundary cases).
Together the runs cover **44 distinct cases**: 41 registry/config cases and
3 existing setup cases. Python compilation passed for `config.py`, the loader
and the new test module. Existing setup emitted one SQLAlchemy legacy-API warning; no unrelated
fix was made. No full suite was run.

No scanner/catalogue/product assignment/editor/M4 Woo/Relationships behavior,
database migration, dependency or deployment mount changed. No production seed
was shipped or imported. Real TLC bootstrap, registry workspace/writes, deployment
mount declarations and all versioned product-resolution/projection/Woo integration
remain later gates at that implementation checkpoint. M5.1 was subsequently
committed as `28ac4b676bcd5a35d0ba7587abd90d093a9d59ba` without tag/push/build.

### M5.2 delivered local registry workspace — 2026-09-06

`app/taxonomy_routes.py` adds a dedicated authenticated blueprint, linked from
desktop Metadata navigation and mobile More. Overview shows readiness/schema/
digest/counts, search/pagination and last bounded local registry operation.
Guided category/range/attribute/term/tag editing and Advanced JSON share a
schema-validated signed review/confirm path. JSON drafts survive validation
failure; Advanced includes format, search, line numbers and escaped syntax preview.
Category cycles/dependencies and scoped vocabulary collisions remain blocked.

`app/taxonomy_workspace.py` converts uploaded TLC seed+matching CSV without
retaining uploads, inventing ranges/tags, or applying product assignment rules.
Reference conversion verified **56 categories / 7 attributes / 110 terms**.
Generated stable keys/slugs and conservative Draft/default-visibility-off values
are explicitly reviewed. Existing registry bootstrap is refused; intentional
replacement uses Advanced JSON review and backup instead. No production registry
was written during implementation and no private seed data is packaged.

Writes require CSRF, acknowledgement, user-bound 30-minute review, unchanged
source/directory revision, existing operation lease and directory flock. Verified
backup precedes atomic source replacement and strict readback. Rollback never
overwrites an externally changed version. Known-valid backup retention keeps 10;
failure evidence is retained. External editors must coordinate rather than race
app saves. Invalid existing source/missing mount requires administrator repair,
not silent fallback. See [exact contract and recovery limits](TAXONOMY_REGISTRY.md).

Deployment: new optional `compose.taxonomy.yaml` requires an explicitly selected
existing host directory (`create_host_path: false`); source-controlled Unraid XML
adds optional independent `/taxonomy` and `TAXONOMY_ROOT`. `.env.example` documents
the settings. Startup/Dockerfile/entrypoint do not create or require the root.
Runtime taxonomy and dev-fixtures are excluded from image context. No build ran.

Focused test evidence (existing pinned temporary Python environment):

- `pytest -q tests/test_taxonomy_registry.py tests/test_taxonomy_workspace.py tests/test_unraid_deployment.py::test_unraid_template_has_safe_supported_contract`:
  first run **66 passed, 1 failed**; the new HTML assertion incorrectly expected
  literal `>` rather than Jinja's safe `&gt;`. Test assertion corrected, no rendering
  safety weakened. M5.1's 41 cases and existing Unraid contract passed.
- `pytest -q tests/test_taxonomy_workspace.py`: **29 passed** after correction
  and additional lock/retention/rollback coverage; external TLC reference check
  enabled via `TLC_REFERENCE_ROOT` pointing at the supplied read-only directory.
- `pytest -q tests/test_taxonomy_workspace.py::test_request_bounds_precede_csrf_parsing tests/test_taxonomy_workspace.py::test_authentication_csrf_overview_and_templates tests/test_taxonomy_registry.py::test_application_startup_does_not_require_or_load_registry`:
  **3 passed** after the final taxonomy-only request-bound addition, including
  one new case. Aggregate covered: 41 M5.1 + 30 M5.2 + 1 existing deployment cases.
- `node --test tests/js/taxonomy.test.js`: **4 passed** (format/duplicate-key
  preservation, invalid input, safe bounded syntax highlighting).

All Python commands use `PYTHONPATH=.`. Existing SQLAlchemy Query.get warnings
were not changed. Python/JS syntax, template compilation/rendering, responsive/
semantic structure, XML and diff checks are part of this focused checkpoint.
No full test suite, migrations, dependencies, scanner/product assignment changes,
M4 publishing/recovery/gallery changes, Relationships changes, Woo calls, commits,
tags, pushes or Docker builds occurred. M5.3 remains unimplemented.

## Startup and setup

`run.py` creates the Flask application. The application factory configures Flask-SQLAlchemy, Flask-Login, CSRF protection, the main blueprint, and upgrades SQLite to the current Alembic migration head. `db.create_all()` is no longer used. Missing databases are initialized from migrations; a matching unversioned Phase 0 database is backed up and adopted at the frozen baseline.

A new installation follows `/` → `/setup` → `/initial-settings` → `/initial-scan`. Setup creates the initial administrator and stores the product root, output root, and public image URL prefix. The initial-scan screen classifies the configured catalogue as new, requiring reconstruction, ready, or ambiguous. It shows collection/product/marker/projection counts and enables only a safe recommended action.

Production startup requires an explicitly supplied non-placeholder `SECRET_KEY`.
The application never generates or persists it. `/app/instance`, `/catalogue`,
and `/output` remain three separate required mounts; storage, backup, operation,
temporary-file, and Docker-log limits are documented in
[Storage and Retention](STORAGE_RETENTION.md).

Phase 2.5 optionally recognizes a fourth, real `/intake` mount for authenticated
pre-catalogue image previews. The image and entrypoint do not create a fallback
directory. Missing intake storage never blocks startup or the established app;
the Catalogue Intake workspace simply reports unavailable.

## Catalogue Intake

Phase 2.5 Milestones 2–6 add authenticated routes at `/image-preparation`,
`/image-preparation/group`, `/image-preparation/folders`, and
`/image-preparation/rename`, plus `/image-preparation/metadata`. RC4 adds the
separate `/image-preparation/import-structured` path for a complete existing
folder hierarchy. It copies a digest-revalidated tree through hidden staging
into a new suffix-safe Prepared result while preserving the source. Review mode
enters folder review; final-structure mode enters image renaming after stricter
structure validation. Existing metadata is preserved byte-for-byte and does
not cause later stages to be skipped. These workspaces browse only
the canonical `/intake` root and render intake-relative breadcrumbs, supported,
hidden, corrupt, unsupported, unreadable, and unsafe-entry counts.

Grouping previews show the exact legacy trailing-number base beside the trimmed,
safe proposed folder, identify single-image groups, case/normalization conflicts,
and scanner-reserved Parent proposals, and display every future destination below
`Prepared/<source folder>/`. Rename previews validate an independent filename
prefix, show legacy and recommended names, hierarchy components, Parent ownership,
sequence scope, complete destinations, and global flattened-output collisions.
Visible collection metadata improves compatibility confidence; missing metadata
is reported rather than guessed.

All discovery and proposal ordering is deterministic. Request-scoped proposal
digests change with safe source identity or proposal inputs. Previews write no
files, folders, thumbnails, metadata, scanner markers, database rows, operation
history, or Discord events. They do not invoke the scanner or browse `/catalogue`.

A valid grouping preview may now be explicitly confirmed. The server recomputes
the proposal and digest, acquires the dedicated Intake mutation lock, copies
unchanged source images into private operation-owned staging, verifies the exact
tree, and atomically promotes it without replacement to a duplicate-safe
`Prepared/<source basename>/` result. Source files remain unchanged. Bounded
operation progress and one terminal Discord summary are recorded; notification
failure is non-fatal. Group names remain provisional, and the completed status
is **Grouping complete — folder review required**.

The Folder Naming and Structure Editor now advances the same visible Prepared
working result rather than creating another normal-progression copy. It supports
validated collection/product/variation/Parent renames, new empty folders, and
explicit removal of empty proposed folders. Case/Unicode collisions, unsafe
paths, duplicate Parent variants, non-empty removal, unsupported depth, and
future flattened filename collisions block confirmation. Swaps and case-only
renames are isolated inside operation-owned staging; unchanged image bytes and
the complete tree are verified before rollback-protected same-name promotion.
The terminal status is **Folder structure confirmed — image renaming required**.

An eligible folder-confirmed result can then be renamed in place through the
same hidden staging/rollback model. Final filenames use a validated normalized
prefix, all scanner-relevant hierarchy components, collection-root Parent
ownership, deterministic per-directory sequences, and lowercase source
extensions. A two-stage temporary/final rename supports cycles and case changes
without overwrite. Complete paths, image readability, count, and bytes are
verified before promotion. Proven superseded predecessors may be removed only
after explicit acknowledgement and verified success; uncertain or referenced
lineage is preserved. The terminal status is **Images renamed — metadata
required**.

The Prepared Metadata Builder then creates or corrects the authoritative shared
`product_info.json` in that same working result. It reuses the established
schema and complete collection-field inventory, offers guided and actual-authored
Advanced JSON modes, preserves unknown authored content, and validates folder
hierarchy without invoking the scanner. Save uses deterministic digest
revalidation, the shared Intake lock, hidden staging, atomic metadata writing,
unchanged image/tree verification, and rollback-protected same-name promotion.
The terminal status is **Metadata complete — validation required**.

Final validation and catalogue handoff now revalidate the complete Prepared
tree, metadata, image readability and scanner-facing hierarchy, show the exact
catalogue-relative create/replace destination, and require explicit
acknowledgement. Single Variable image depth follows only the ordered
`image_attributes`: exact sources are Ready, scanner-supported broader sources
and Parent preview fallback are warnings, and genuinely unresolved sources are
blocking. Non-image attributes do not create image-folder levels. The existing catalogue/scanner lock is acquired before the
Intake mutation lock. A byte-identical copy is verified in hidden catalogue
staging; replacement uses protected rollback and no merge. The Prepared result
remains unchanged. Success records **Catalogue handoff complete** and directs
the user to **Run Append Scan** manually. No scan, marker, SKU allocation,
database projection, output write, conversion, or upload occurs.

Catalogue Intake completion and Prepared-result views derive a single prominent
next action from that durable state. Signed result tokens are revalidated on
every navigation request, so stale, missing, failed, interrupted,
recovery-required, and ineligible results cannot enter a later stage. The
mapping is folder review → image renaming → metadata creation/editing → final
validation → Scanner. These GET links perform no mutation, and opening Scanner
after handoff does not start Append Scan.
See [Catalogue Intake](CATALOGUE_INTAKE.md).

## Scanner modes

- **append** processes products without `.scanned` and products carrying `.update`.
- **update** uses the same selection rule and reuses parent/variation SKUs from `.scanned`.
- **full** forces processing and regenerates SKUs using index counters.
- **shared collection refresh** explicitly forces every product in one collection
  while reusing marker identities. A shared JSON editor save invokes this mode;
  ordinary append and individual-update selection remain unchanged.
- **reconstruction** resolves the complete catalogue with marker and database
  identity reuse, disables SKU-index reset, creates a persistent SQLite backup,
  then updates the full projection in one controlled transaction.

Intentional full regeneration remains a separate warning-labelled action. The UI
and route require explicit confirmation because it retains the scanner's existing
SKU-reset behaviour. An empty database never selects it automatically.

The scanner supports exact collection types `Simple`, `Variable Collection`, and `Single Variable`.
Resolved product titles now apply the documented product/shared/folder fallback
contract, treating blank authored titles as absent. Collection display identity
continues to come from the collection folder basename. Append assignment is
protected by isolated multi-collection regression coverage and continues to use
portable source provenance rather than either title.

## Operation control

Append, product update, shared collection update, full, and reconstruction operation types share a non-blocking process-local lock. A conflicting request receives HTTP `409` with the active operation type and identifier before it changes catalogue files. Operation history is persistent and records bounded diagnostic fields and lifecycle counts; startup marks unfinished rows interrupted and requiring review. This control is intentionally limited to the documented single-worker, single-replica runtime.

Routine successful history is retained for at least 180 days and the newest
1,000 entries; resolved failure history is retained for at least 365 days.
Active, pending, unresolved-recovery, and newest-per-type records are protected.
Process memory retains 20 ordinary completed runs, while active/recovery runs and
their completion summaries remain protected. Each live log queue is bounded to
2,000 lines and approximately 2 MiB.

Phase 2 Milestone 7 presents this control through authenticated Scanner,
Operations history, and Operation Detail workspaces. Canonical starts expose
only Append, Update, and intentional Full, require explicit confirmation, and
repeat safe mount/database/lock checks server-side. Operations are sorted and
paginated in SQLite; detail combines durable summaries/items with bounded
process-local progress and redacted log snapshots. Safe retries return to the
confirmed Scanner flow and create a new history record. Cancellation remains
unsupported because process termination would weaken marker/database recovery.
See [Scanner, Operations, and Discord](SCANNER_OPERATIONS.md).

Ordinary scan ingestion adds one operation item per emitted parent. Successful items are committed with their parent transaction. A failed parent is rolled back and receives a separate sanitized failed item; the operation becomes `partial` when other parents succeeded or `failed` when none did.

Production scans stage `.scanned.pending` before database ingestion and finalize `.scanned` only after the corresponding parent commits. Database failures retain/recreate `.update`; marker-finalization failures retain pending identity. The next operation finalizes already committed intents before scanning and retries only unresolved products with preserved parent/variation SKUs. Marker and index JSON replacements are atomic.

Reconstruction does not rewrite a valid `.scanned`, reset `sku_index.json`, or
remove an existing `.update`. Database identity overlays supplement old marker
payloads for newly discovered variation combinations, so repeated reconstruction
does not allocate another SKU. Only genuinely unmarked products stage and finalize
a new marker. Outstanding pre-existing pending state makes the result partial and
`recovery_required` rather than falsely successful.

The authored `product_info.json` contract is now represented by collection and
partial-override JSON Schemas, a complete field inventory, fictional examples,
minimal/type-specific templates, and an authenticated in-app reference. Editor
saves validate before any backup, marker, operation lock, or scan side effect.
This is intentionally not scanner-wide strict enforcement; protected inheritance,
aliases, unknown collection types, and known discrepancies remain unchanged.

## Verified catalogue/database consistency

At the audit baseline, the live local catalogue and SQLite database agreed for 11 parent SKUs and 49 variation SKUs. Database integrity passed. Titles, types, mapped prices, dates, dimensions, descriptions, images, variation attributes, and supported modifier results agreed for the currently ingested subset.

The real catalogue and database are never part of the repository or container image.

## Web UI

Authentication, initial settings, the initial scan screen, collection-grouped
Products browser, raw JSON viewing, JSON editor, and metadata reference exist.

Phase 2 Milestone 1 adds an original responsive application shell based on
semantic design tokens. Bootstrap, application
JavaScript, and the project-owned SVG icon sprite are served locally without a
runtime CDN dependency. The permanent shell uses a desktop sidebar, compact
tablet rail, and a five-destination mobile bottom bar whose More action opens an
accessible off-canvas menu. Workspaces not implemented yet render explicit
`Planned` pages instead of missing templates or misleading functionality.
Legacy route aliases resolve safely. The setup folder browser is authenticated.

`DESIGN_SYSTEM.md` supersedes the interim Milestone 1.1 dark-first treatment.
The application is now light-first: warm canvas, white cards/forms/tables, dark
primary actions, restrained lime and teal, and deep-slate feature panels only
where they clarify hierarchy. JSON textareas, metadata examples, scanner logs,
table group headers, mobile navigation, and honest summary panels retain a
purposeful dark treatment. The original project logo is not redesigned.

Phase 2 Milestone 2 completes the local setup journey without redirecting away
from its result. Initial append/full scans and identity-preserving
reconstruction now finish on an honest summary with projection totals,
warnings, failures, and routes to Dashboard, Products, or the operation detail
already present on the page. A shared accessible operation-progress component
is used by setup and existing product metadata updates.

The scan runner's process-local progress payload retains its Phase 1 keys and
adds presentation-only operation type, stage, current collection, elapsed time,
collection/product/variation counts, warnings, and failures. These observations
do not change scanner selection, row resolution, operation locking, marker
coordination, ingestion, or persistent operation history. Reconstruction
remains synchronous in Phase 2 and publishes the same normalized completion
shape only after its existing controlled operation returns. Durable progress,
background reconstruction, and the full Operations workspace remain deferred.

Phase 2 Milestone 3 replaces the Dashboard placeholder with a read-only
catalogue-health view derived from the existing SQLite projection,
`CatalogueOperation` history, and the process-local operation state. It reports
real collection, parent-product, variation, active/missing, override, metadata
gap, recent-operation, and recently updated-product facts. Catalogue
availability is the share of projected parent products and variations whose
`catalogue_status` is `active`; metadata gaps are simple field-completeness
signals for active parents, not schema validation. Empty databases have honest
initial-scan actions. The Dashboard does not invent trends, sales, users, or a
WooCommerce connection, and does not add persistence or scanner side effects.

Phase 2 Milestone 4 replaces the flat Products table with a read-only,
collection-grouped browser over the existing SQLite projection. Collection
headers report filtered parent, variation, active/missing, and last-update
facts. Parent rows show genuine type, SKU, projected price/range, lifecycle,
thumbnail/fallback, metadata provenance, variation count, timestamp, and the
existing metadata actions. Title/SKU, collection, type, lifecycle, metadata
source, and Dashboard metadata-issue filters are URL-backed and parent results
are paginated on the server. Variation attributes, price, stock quantity,
lifecycle, provenance, and timestamps are fetched only when a variable parent
is expanded. Desktop uses grouped relational rows, while tablet and mobile use
collection-preserving product cards. This milestone adds no model, migration,
scanner, ingestion, marker, SKU, or filesystem behaviour.

The Milestone 4 image-display follow-up serves genuine source images from the
mounted catalogue through authenticated opaque product and variation routes.
The catalogue file is authoritative; Woo-facing `.webp` URLs are hints and may
differ from the source extension or name. Simple and variable parent thumbnails
follow scanner image order, then safe folder discovery. A variable parent with
no usable parent image uses its first ordered valid variation source, while an
expanded variation keeps its variation-specific source and uses the parent only
as a fallback.

Single Variable parent media is discovered from the reserved collection-root
`parent` directory using case-insensitive recognition (`parent/`, `Parent/`,
`PARENT/`, or mixed case). Actual source casing is preserved, and multiple
case-variants are rejected as ambiguous before attribute-folder interpretation.
Parent and variation ownership stays separate in markers,
emitted rows, ordered URL galleries, portable source assets, reconstruction,
and authenticated UI previews. Generated output files are not required for UI
resolution after ingestion.
Products and Dashboard Recent Products share the same safe
fallback presentation.

The Dashboard and Products "Missing images" signal means an active parent has
no safe, resolvable source image on either the parent or any variation. It does
not treat a missing emitted URL as proof that source imagery is absent, and it
does not invent variation-level completeness diagnostics. Woo-facing image
references remain ordinary SQLite text; source image bytes are not copied to
SQLite, `/app/instance`, or the production image.

Phase 2 Milestone 5 adds an authenticated resolved Product Detail workspace and
guided source editors without changing metadata ownership. Product Detail is
read-only: it combines the SQLite parent/variation projection with the
collection metadata source, optional partial product override, bounded relevant
operation history, and catalogue-backed image diagnostics. Parent identity is
shown before ordered variation children. Large variation sets render 24 at a
time and load further pages on demand.

Collection Metadata editing targets the one collection-level
`product_info.json` that may affect several products. Its affected-product
preview is bounded and paginated. Product Override editing targets only the
optional partial document for one product; inherited collection values remain
visible but are written only when the user explicitly enables an override.
Removing an enabled override field reveals its inherited value, and `{}`
remains a valid minimal override. Both editors default to guided contract-aware
fields and expose a deliberate Advanced JSON mode with parsing, formatting,
search, line numbers, highlighted preview, schema validation, duplicate-save
protection, and unsaved-change warnings.

Every save still uses the established validation, operation lock, collision-safe
metadata backup, atomic replacement, `.update`/shared-refresh orchestration, and
scanner projection workflow. Product and variation rows are never edited as the
authoritative source. Source references shown in the UI are catalogue-relative;
absolute host/container paths and temporary `/output` identities are not shown.
Ordered parent and variation image diagnostics keep ownership distinct and show
the stored final website URL as read-only text. The app does not upload,
convert, regenerate, or remotely verify images.

Local catalogue lifecycle and future publishing intent are presented as
separate concepts. `Product.catalogue_status` supplies Active, Missing, and
other existing local lifecycle labels. Resolved metadata `live` supplies
Published or Draft intent and records whether the value came from a product
override, collection metadata through inheritance, or the scanner default.

Phase 2 Milestone 9 completes the targeted release-candidate pass: canonical
product-title fallback, deterministic Append collection-assignment regression
coverage, shared centred action content, UK English interface copy, and mocked
Discord event/routing verification. Scanner cancellation remains unsupported;
only one catalogue mutation may run; live progress persists independently of the
browser; Discord delivery detail is not guaranteed across every restart;
multi-replica mutation execution, WooCommerce synchronisation, image upload or
conversion, filesystem collection management, confirmed pre-catalogue file mutation,
and remote media management remain outside Phase 2. Phase 3 Milestone 1 is
described below.
`Product.published` is the normalized projection of that resolved intent; it is
not evidence that a product currently exists or is published in WooCommerce.

Phase 2 Milestone 6 replaces the Collections placeholder with an authenticated,
server-backed Collections browser and resolved Collection Detail workspace.
Existing `Collection.id` supplies safe route identity while portable relative
paths supply provenance. Browser cards aggregate genuine product/variation,
lifecycle, publishing-intent, override, metadata-health, image-coverage, and
last-update facts with search, filters, sorting, and pagination. Collection
Detail summarizes the authoritative shared metadata source, affected products,
image diagnostics, and bounded scoped operation history, and links to Product
Detail and the existing Collection Metadata Editor. It adds no model or
migration and performs no collection filesystem mutation. See `COLLECTIONS.md`.
Collection-facing UI consistently uses the folder basename from portable
collection provenance as its title. The shared JSON `title` remains product
metadata, and changing it does not rename a collection or alter its integer route
identity. Nested duplicate basenames remain distinct and are disambiguated with
safe relative provenance where needed.

## Database projection

- The active path populates Collection → Product → Variation for all three exact collection types.
- Portable catalogue-relative source and JSON paths are stored separately from runtime absolute paths.
- Every emitted parent and variation row is retained as JSON; commonly queried pricing, inventory, publication, taxonomy, SEO, image, and attribute values are also normalized.
- Existing Product, Variation, and Woo placeholder identities are retained during ordinary row updates.
- Every committed parent's emitted variation set is authoritative. Stale
  variations become `missing` rather than being deleted, and matching rows are
  restored in place if emitted again.
- Products become `missing` only after a completely resolved and successful full
  scan, reconstruction, or collection-limited shared refresh. Append and
  individual product updates never reconcile unseen products.

Missing rows retain internal/SKU/Woo identity, provenance, relationships, and
timestamps. Product restoration matches portable `source_relpath` before SKU;
variation restoration matches its emitted attribute identity before SKU.

Scanner characterization also confirms that variation modifier sale prices are not emitted by the variation row builder, authored shipping class is emitted as blank, list ordering is not stable, unknown collection types yield no rows, editor relationship-key names differ from the row builder, and Woo rows are limited to five attribute slots. These remain protected discrepancies pending separate contract decisions.

## Integrations

WooCommerce-compatible rows and store-scoped verified identity tables exist.
Phase 3 Milestone 1 adds read-only WooCommerce/WordPress REST discovery, and
Milestone 4 adds a separately guarded, explicitly confirmed controlled publisher.
Optional Discord webhooks can receive
scanner start, clean/warning completion, failure, metadata, override, and the
existing product-ingest events. Delivery uses bounded process-local retry and
does not alter scanner success. Delivery state is not durable after restart.

## Known operational risks

- Multi-worker or multi-replica catalogue mutation is not supported; the lock is process-local.
- Scanner execution remains process-local, while bounded live progress and logs
  are persisted with the operation for safe cross-worker presentation.
- `/settings` is an authenticated, read-only view of safe application state,
  mount health, scanner locking/progress, Discord configuration booleans, and
  existing retention rules. It never renders configured paths, webhook values,
  secrets, or an environment dump. Future modules remain availability-aware
  placeholders until their approved milestones are implemented.

The protected scanner discrepancies and intentional full-scan semantics remain
unchanged.

Catalogue Intake warning-only completions retain their next-step navigation.
The shared helper requires zero blocking/failure findings, revalidates the
durable Prepared identity and current stage, and leaves destination validation
authoritative. Bounded grouped warning details appear on Prepared-result cards,
Operation Detail, and completed handoff review without changing validation,
  mutation, scanning, or Discord behavior.

Phase 3 Milestone 1 adds the authenticated `/woocommerce` workspace. Optional
store URL and API credentials are read exclusively from `WOO_STORE_URL`,
`WOO_CONSUMER_KEY`, and `WOO_CONSUMER_SECRET`; missing configuration does not
block startup. Opening the workspace is offline. The explicit Test Connection
action creates one retained operation, discovers the public WordPress REST index,
selects the highest advertised `wc/vN` namespace, and performs minimal bounded
authenticated GET checks for publishing and later resource groups. A central
request guard rejects mutation, TLS verification is enabled, redirects remain
same-origin, and raw indexes/responses are never retained. Verified reads,
advertised write methods, and unverified credential write permission are shown
as separate concepts. Only the bounded Milestone 4 workflow may issue reviewed
product/taxonomy writes; media upload, orders, broad synchronization, and other
remote mutation remain unimplemented.

The Phase 3 Milestone 1 API-index compatibility hotfix applies an explicit 8 MiB
decompressed limit only to the public WordPress `/wp-json/` discovery index.
Ordinary capability reads remain capped at 1 MiB. Streaming counts decompressed
chunks regardless of `Content-Length` or content encoding, closes responses on
abort, and reduces the decoded index to bounded relevant route/method summaries
before any operation state is retained.

New Woo connection tests persist bounded structured capability-limit findings,
including safe status codes and roadmap-derived current/future impact. Exact
limitations now appear in the Woo workspace, Operation Detail, bounded logs,
and one grouped Discord terminal summary. Historical count-only operations retain
a controlled detail-unavailable message. The shared light-card primitive also
resets inherited foreground text to the design-system light-surface token, so
light health metric cards remain readable inside purposeful dark panels.

Phase 3 Milestone 2 adds an entirely local Product Relationships editor to
Product Detail. Ordered cross-sell and upsell SKU lists are authored in the
appropriate catalogue JSON and projected for bounded database search and preview,
prevent self/duplicate/invalid links, retain broken references for repair, and
support recoverable all-file mutual cross-sell families. Scanner-emitted relationship text
columns remain untouched. No Woo request, payload generation, media action,
scanner invocation, or Catalogue Intake mutation occurs. A later two-pass
publisher will persist Woo product IDs and then translate these local edges.

The Milestone 2 follow-up adds the authenticated `/relationships` catalogue
workspace and signed mutual cross-sell family builder. JSON remains the durable
source and SQLite remains a reconstructable, searchable projection. Revision
`0006_relationship_workspace` adds indexed source-kind and last-change metadata
without changing authored relationship shape or scanner fields.

Phase 3 Milestone 3 adds an authenticated `/woocommerce/preview` workspace.
Opening it is offline; only explicit preview generation performs bounded,
cached Woo GET requests. The in-memory plan maps resolved local metadata to the
managed Woo v3 product and variation fields, classifies exact-ID/exact-SKU
identity outcomes, compares only managed remote fields, and separates Pass 1
identity-producing work from Pass 2 relationship IDs. Complete payloads and raw
responses are not persisted. Operation history retains only bounded counts,
store hostname/fingerprint, builder/mapping versions, and deterministic source
and plan digests. Revision `0007_woo_sync_identity` provides the minimal
store-scoped identity projection used by controlled publishing. Preview itself
does not write, create taxonomy, upload media, link IDs, or publish.

Phase 3 Milestone 4 adds controlled two-pass publishing for one to ten explicitly
selected eligible parent products. Final confirmation regenerates the exact
Milestone 3 plan, requires an unchanged digest and current store identity, shows
the bounded write estimate, and requires another acknowledgement when a selected
product has Published intent. Pass 1 resolves exact taxonomy identities, creates
or updates parents and variations, verifies managed fields through follow-up
GETs, and persists store-scoped IDs only after verification. Pass 2 translates
ordered local cross-sell/upsell SKUs to verified current-store Woo IDs;
unresolved targets remain visible and are never guessed. Operations retain
bounded progress, per-product outcomes, and recovery state rather than full
payloads or responses. No DELETE, media upload, scanner, Catalogue Intake, or
catalogue JSON mutation is part of this workflow.

The controlled-publish Operation Detail now has a complete server-normalized
view model throughout queued, running and terminal states and refreshes its
result panel on the terminal live-state transition. New Woo REST failures retain
only bounded structured code/message/status and field diagnostics with stage,
local object context and retry/reconciliation guidance. HTTP 400 remains a
confirmed non-uncertain rejection. Older generic failures remain readable; raw
response bodies, payloads, credentials, headers and full URLs are never stored.

Woo parent and variation dimension payloads now use builder contract
`phase3-m4-taxonomy-reconcile-v1`. Numeric catalogue projection values are serialized as
canonical decimal strings in Publish Preview and the exact controlled write;
remote dimensions use the same normalization for managed-field comparison. A
pre-write guard refuses numeric or non-canonical dimension values locally, and
the builder-version change invalidates earlier previews without changing the
authored JSON schema, scanner projection, or catalogue data.

Controlled publishing resolves stored final website image URLs to existing
WordPress Media Library attachments through bounded GET-only `wp/v2/media`
queries. Only one exact normalized `source_url` match is accepted; parent,
gallery, and variation payloads use the verified attachment `id`, preserve
ordering/ownership, and are revalidated before write. Missing or ambiguous
identity blocks publishing instead of falling back to `src`, preventing normal
controlled publishing from importing duplicate `-1.webp` attachments. No media
upload, deletion, binary persistence, authored media ID, migration, or dependency
was added. When readable through Woo settings, the store's configured default
product category is used only to normalize intentionally empty local categories;
explicit authored categories remain exact-ID managed state.

Taxonomy publishing now reconciles categories, tags, global attributes, and
attribute-scoped terms before every create or resume. Global `pa_` attribute
slugs normalize to the authored identity, successful create IDs are retained
through bounded direct/read-list verification, and uncertain retained writes
cannot trigger duplicate POSTs. Product reads prefer raw edit-context content;
a narrow structural `cg_accordion` comparison avoids false drift when Woo only
returns rendered HTML. Default-category equivalence is shared by known-ID,
exact-SKU, post-write, and recovery paths, with a bounded Store API inference
only when Woo settings omit the configured ID. Operation items and stage logs
now report selected taxonomy failures and zero-work skips accurately.
