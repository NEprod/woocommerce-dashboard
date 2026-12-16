# Focused UI consistency plan — 29 November 2026

## Layout review — 16 December 2026

Production is the reference for plain section titles, field legends and
Operations shortcuts. Use the same heading hierarchy for content inserted
by JavaScript. Keep dark table headers legible, with no decorative gold rule.
Align controls below wrapped labels and keep helper text in its own row.

- Source scan covered the tracked templates, application stylesheets and
  scripts, including the generators for repeatable forms. Check the live DOM
  for table wrappers added by `operator-table-scroll.js`.
- Browser checks used fictional data on loopback. The expanded pass covered
  77 page states at 320, 390, 768, 1024, 1280 and 1680 pixels. The 114-page
  ledger below includes pages outside this rendered set.
- Run `tests/browser/production_alignment.browser.mjs` with the organisation
  and production section fixtures. Exercise populated alternative runs,
  long material labels, file controls, duplicate/remove, costing dialogs,
  keyboard navigation and dashboard summaries. A blank form alone cannot
  verify these states.

## Hero Shopify preparation — 11 December 2026

Subsequent explicit approval on 11 December authorises publishing this tested
preparation update to main/develop and Docker. This does not authorise setting
hero values, editing/publishing a theme, enabling a live hero scheduler or
updating Unraid. The opt-in upload setting remains off in new installations.

Authorised scope: create eight empty merchant-owned SHOP metafield definitions
under `tlc_hero`, prepare new desktop/mobile images in Shopify Files, and show
how to connect a theme later. Shared panels, real summary counts, explicit
consequential labels, visible uncertainty/legacy-quality warnings and existing
44px controls are reused. Print, Production, image-card geometry and historical
audit snapshots remain unchanged.

The preparation page is administrator-only and GET is local/read-only. Setup
creates only missing compatible definitions; it refuses conflicts and does not
write or clear existing values. Merchant ownership permits the theme and other
merchant tools to use the same definitions independently of the dashboard app.
The eight definitions were created and verified on Tender Loving Creations on
11 December; readback confirmed there were no `tlc_hero` values. No live theme
edit or active hero assignment was made.

New artwork selections keep a full-resolution metadata-free master alongside
the existing preview. Preparation retains store-bound campaign/role/content-hash
and Shopify file ID receipts. Unchanged images are reused for subsequent saves
and annual runs, with zero image upload requests for text/date-only changes.
Changed artwork adds a new file; existing files are never replaced or deleted.
File processing is not called failure. Uncertain creation is reconciled by ID /
deterministic filename instead of blind retry. Legacy preview-only campaigns
need one-time original selection or explicit preview-quality consent before the
first upload; retained Shopify references need no repeated selection.

Upload-on-save is opt-in after definition/access verification. Local campaign
saves succeed independently of upload failure, with visible pending/recovery
messages. No hero metafield value mutation, theme writer, scheduler activation
or release push is authorised by this preparation stage. Theme-picker support
for shop-level fields is not assumed: an unpublished duplicate may need a
one-time Liquid binding. Prepared definitions remain empty pending separate
approval of preview values. No real campaign files are present in this local
workspace, so real image uploads must use the saved artwork on the deployed
dashboard or merchant-provided files; fictional test artwork is never uploaded
to the real store.

Verification: 20 focused preparation cases cover full-resolution retention,
definition compatibility/idempotence, file processing and uncertain creation,
stale forms, legacy consent, source safety, permissions/CSRF, stored references,
text/date-only reuse, changed-image uploads and local-save survival on failure.
The existing 36 local schedule/calendar cases and 177 historical presentation/
source contracts also passed. Four targeted shared adapter cases passed for
original byte uploads, credential/redirect protection, single-attempt mutation
transport and fixed-operation allowlists. Six new GraphQL operations validate
against pinned Admin API 2026-10. Browser checks at 1440px and 390px cover the
local create/save flow, preparation consent, retained IDs, no duplicate upload
on text saves, exactly one new file for changed artwork, warning visibility,
touch targets, field-map scrolling and fixed mobile navigation. Both preparation
screenshots were inspected. These are fake-store upload checks, not a claim
that real campaign images were uploaded or the live theme was tested/changed.

## Local hero campaign iteration — 6 December 2026

### Occasion calendar addition — 6 December 2026

Explicitly authorised local expansion: 33 occasion presets, year-specific date
recommendations, approval notices and Settings → Occasions & Events. Existing
white panels, one forest summary, gold accents, labelled controls and fixed
mobile navigation are reused; no new styling system. Custom annual campaigns
and release/fallback behaviour remain unchanged. Linked moving occasions need
explicit approval per year; approving another year retains previous approvals.

Recommendations/settings/check history live in a separate local instance file.
The dedicated worker checks local rules daily (configurable 12/24/48 hours) and
two allowlisted official organiser pages weekly (7/14/30 days). Settings must be
saved to activate automatic checks; Check now is an explicit bounded read.
No web-search/AI service or arbitrary reference URL fetching is introduced.
Unpublished/ambiguous dates remain unconfirmed; last known dates survive failed
lookups. The check history records attempts and failures. School dates require
a council/school calendar for North East England, not a fabricated regional date.
Manual school anchors are shared by related recommendations only.

Only the editor's explicit date approval can change campaign windows. Daily
library checks cannot change content, artwork, enabled state or dates. One
Dashboard notice per enabled linked occasion covers recommendation changes and
120/90/60/30/14-day review milestones before banner start. Notifications are
in-dashboard, not email/Discord. Source checks are recommendations, not confirmed
dispatch or delivery cut-offs. Shopify and Unraid are out of scope; release to
main/develop and Docker is explicitly requested for this addition.

The original iteration description below records its earlier, timer-free state.

Validation for the occasion addition: 36 focused local schedule/calendar/storage/
permission/CSRF cases and 177 unchanged historical source contracts pass (213).
Desktop 1440px and mobile 390px browser checks cover the original create/upload/
release flow plus settings, shared school anchors, source-failure history,
recommendation loading, custom-date retention, additive year approval, review
notices, 44px controls, overflow and fixed mobile navigation. Settings and editor
screenshots were visually inspected. The two official-source parsers were also
verified against their public pages, without any Shopify request. Tests/builds
use a clean tracked snapshot; unrelated working files are excluded.

New, explicitly authorised planning feature: Tools → Hero Campaigns and an
administrator-only Dashboard summary. Uses existing shell, panels, summary
cards, forest actions, gold accents and 44px controls. Desktop/mobile artwork,
eyebrow, heading, body and CTA preview are grouped as one campaign. Hero preview
cropping is illustrative and does not change catalogue image-card geometry.

Local instance files only: annual MM-DD occasions, one-off 2/4-week releases,
paused drafts, an optional single evergreen fallback and 15/30/60-minute rotation
(default 30). The chosen-time simulator is deterministic, with London calendar
boundaries and UTC rotation slots. No live timer, Shopify upload, API definition,
background task, product availability verification or theme modification exists
in this iteration. Saved local preview WebP files are limited to 1600px; a future
Shopify upload stage must settle full-resolution source handling explicitly.

The historical 114-page ledger remains a record of the previous visual pass,
not an inventory of these newly authorised feature pages. Existing control/link/
inline-script snapshots stay unchanged, except the test explicitly allows the
new Dashboard navigation destination; the original links remain protected.

Acceptance: 16 focused schedule/storage/permission/CSRF cases and 177 historical
presentation/source contracts pass. Browser checks exercised creation, both image
uploads, local text/CTA preview, type/date/duration selection, save and local
schedule at 1440px and 390px, including 44px controls, overflow and fixed mobile
navigation. Desktop schedule and mobile editor screenshots were inspected.
These are representative local previews, not Shopify or physical-device tests.
No release, Docker publication or Unraid update is authorised for this iteration.

Status: the full 114-page audit is reconciled in the completion ledger below.
This remains a presentation-only pass. The earlier shared release was partial;
its historical validation is preserved separately.

## Full audit reconciliation and completion — 29 November 2026

The earlier shared presentation release was **partial**, not a page-by-page
completion of the approved report. The authoritative completion inventory is now
`tests/fixtures/ui_audit_manifest.json`: exactly **114 page templates**, excluding
only the three shared layout wrappers. Their partials/layouts are checked through
their consumers. No page is silently dropped because it is conditional or legacy.

- **40 updated:** outstanding visual recommendations implemented directly or via
  their shared partials. All existing fields, values, actions and scripts remain.
- **68 already aligned:** individually reconciled against the original report;
  existing approved surfaces, grouping and safe disclosures are retained.
- **6 protected:** approved Production reference, Materials/Components/catalogue
  image lists and four print/label templates remain byte-for-byte unchanged.

"Already aligned" is not a claim that every state was browser-rendered. The
ledger records each recommendation outcome; source/control checks cover every
entry. Desktop/mobile rendering coverage is reported separately below. There is
no claim of physical Safari certification or every possible live-data state.

### Deliberate safety-preserving interpretations

- Interactive operation progress/log regions stay visible: collapsing them can
  change polling/scroll-follow behavior and hinder operational troubleshooting.
- Scanner camera/manual fallback and errors stay visible, not hidden for tidiness.
- Checkpoint/automatic-publishing consequences and costing/waste qualifications
  stay visible where the explanation is needed to approve or interpret the work.
- Configuration groups containing Missing entries open initially; non-healthy
  collection validation and unavailable registry/navigation findings stay open.
- "Where to change" is consolidated only when every row has the same destination.
  Mixed groups retain their per-row instruction column, preserving association.
- Secondary filters retain all GET values; active non-default filters open their
  disclosure. No search/filter/publishing algorithm or event handler is changed.

These are explicit applications of the merchant's safety constraints, not
unreported outstanding redesign tasks. No feature, model, route, schema,
calculation, application Python or application JavaScript change is included.

### Page-by-page disposition

| Page template | Disposition | Recommendation outcome | Verification |
| --- | --- | --- | --- |
| `auth/forgot_password.html` | updated | Consistent 44px return action; honest unavailable recovery message retained. | Source/contracts |
| `auth/login.html` | updated | Existing split identity/form preserved; shared control and keyboard-focus treatment applied to form panel. | Source/contracts |
| `auth/reset_password.html` | already aligned | Inherits the unavailable-recovery screen; no reset workflow invented. | Source/contracts |
| `automatic_publishing.html` | updated | Existing enabled/paused state, scope, authority form and separate confirmations remain; explicit authority section added. | Desktop/mobile + contracts |
| `collection_detail.html` | updated | Source/image facts consolidated; obsolete Woo label removed; non-healthy validation opens visibly; 44px filters and existing action destinations retained. | Desktop/mobile + contracts |
| `collections.html` | updated | Square cards retained; icon counts retained; secondary GET filters/sorting disclosed, automatically open for active non-default choices. | Desktop/mobile + contracts |
| `commerce_settings.html` | updated | Credential-method help separated from state/configuration; token-type, private-storage, deployment ownership and connection testing remain visible. | Desktop/mobile + contracts |
| `customisation_invalid.html` | updated | Shared error/title surface; exact blocker, unchanged-source explanation and safe return remain. | Source/contracts |
| `customisation_templates.html` | updated | Saved library and current unsaved draft visually distinguished; revision warnings and collapsed advanced JSON retained. | Desktop/mobile + contracts |
| `dashboard.html` | already aligned | Existing contrast, truthful recent Orders table and count destinations retained; independent safety/evidence qualifiers are not redundant and remain visible. | Desktop/mobile + contracts |
| `edit_products.html` | already aligned | Approved grouped/mobile tables, forest group headers, scoped refresh labels and explicit publishing actions preserved. | Desktop/mobile + contracts |
| `editor.html` | already aligned | Compatibility fields, existing tabs and save actions preserved; shared screen control/card baseline retained, no workflow replacement. | Source/contracts |
| `image_preparation/direct_index.html` | updated | Stage icons and forest-emphasised entry card; independent-stage wording, readiness and conflicts remain visible. | Desktop/mobile + contracts |
| `image_preparation/direct_result.html` | updated | Actual outcome leads; operation identity secondary; installation/registration failure warnings and retry semantics unchanged. | Source/contracts |
| `image_preparation/direct_stage.html` | updated | Source, stage settings/proposal and acceptance visibly separated; shared before/after table, collisions and exact acceptance fields retained. | Desktop/mobile + contracts |
| `image_preparation/folders.html` | already aligned | Existing Folder Naming and Structure page retains current/proposed cards, original file-conflict/acceptance warnings and historical scope; shared card/control spacing only, no new sequence or resume behavior. | Source/contracts |
| `image_preparation/folders_edit.html` | already aligned | Existing Edit Folder Structure page retains current/proposed cards, original file-conflict/acceptance warnings and historical scope; shared card/control spacing only, no new sequence or resume behavior. | Source/contracts |
| `image_preparation/group.html` | already aligned | Existing Grouping preview page retains current/proposed cards, original file-conflict/acceptance warnings and historical scope; shared card/control spacing only, no new sequence or resume behavior. | Source/contracts |
| `image_preparation/handoff.html` | already aligned | Existing Catalogue Handoff page retains current/proposed cards, original file-conflict/acceptance warnings and historical scope; shared card/control spacing only, no new sequence or resume behavior. | Source/contracts |
| `image_preparation/handoff_history.html` | already aligned | Existing {{ 'Catalogue Destination' if catalogue_open else 'Review Handoff' }} page retains current/proposed cards, original file-conflict/acceptance warnings and historical scope; shared card/control spacing only, no new sequence or resume behavior. | Source/contracts |
| `image_preparation/handoff_review.html` | already aligned | Existing Final Validation page retains current/proposed cards, original file-conflict/acceptance warnings and historical scope; shared card/control spacing only, no new sequence or resume behavior. | Source/contracts |
| `image_preparation/import_structured.html` | already aligned | Existing Import Existing Structured Folder page retains current/proposed cards, original file-conflict/acceptance warnings and historical scope; shared card/control spacing only, no new sequence or resume behavior. | Source/contracts |
| `image_preparation/index.html` | already aligned | Existing Catalogue Intake page retains current/proposed cards, original file-conflict/acceptance warnings and historical scope; shared card/control spacing only, no new sequence or resume behavior. | Source/contracts |
| `image_preparation/metadata.html` | already aligned | Existing Prepared Metadata Builder page retains current/proposed cards, original file-conflict/acceptance warnings and historical scope; shared card/control spacing only, no new sequence or resume behavior. | Source/contracts |
| `image_preparation/metadata_edit.html` | already aligned | Existing {{ 'Edit' if preview and preview.existing else 'Create' }} Product Metadata page retains current/proposed cards, original file-conflict/acceptance warnings and historical scope; shared card/control spacing only, no new sequence or resume behavior. | Source/contracts |
| `image_preparation/preparation_result.html` | already aligned | Outcome, partial completed changes, retained originals and next tool already visible in white receipt panels; no success inferred from colour. | Source/contracts |
| `image_preparation/rename.html` | already aligned | Existing Rename Images page retains current/proposed cards, original file-conflict/acceptance warnings and historical scope; shared card/control spacing only, no new sequence or resume behavior. | Source/contracts |
| `inventory/batch.html` | updated | Status/planned/available output facts emphasised; existing state-dependent completion/removal action retained. | Desktop/mobile + contracts |
| `inventory/batch_label.html` | protected | Original print dimensions, encoding and batch identity untouched. | Print + exact source |
| `inventory/batch_operation.html` | already aligned | Existing review/confirm panels and actual materials table retained; accepted output, consumption and stock constraints unchanged. | Desktop/mobile + contracts |
| `inventory/blocked.html` | already aligned | Existing explicit failure and safe fresh-preview action retained; no automatic retry or changed transaction. | Source/contracts |
| `inventory/bom_planner.html` | updated | Known profit/loss has correct contrast; chosen-price facts emphasised; loaded product/SKU, independent-copy notice, advisory prices, cost tables and calculations retained. | Desktop/mobile + contracts |
| `inventory/component_group.html` | already aligned | Existing shared settings, component table and separate-component consequence retained; standard panel/legend hierarchy applies. | Desktop/mobile + contracts |
| `inventory/costing_settings.html` | already aligned | Existing channel defaults/fees, costing defaults, equipment and payment profile sections already separate; calculation and unknown-versus-zero qualifiers retained. | Desktop/mobile + contracts |
| `inventory/create_batches.html` | already aligned | Existing create-label form separate from recommendation table; planned-not-stock context and recipe estimates retained. | Desktop/mobile + contracts |
| `inventory/edit_item.html` | already aligned | Existing identity/storage, purchase, specifications and recipe fieldsets already separate; same fields, barcode consequences, photo preview and save/cancel retained. | Desktop/mobile + contracts |
| `inventory/edit_location.html` | already aligned | Existing standard form with parent/barcode controls and unchanged submission. | Desktop/mobile + contracts |
| `inventory/history.html` | already aligned | Existing forest filters, item/action/time/receipt comparisons preserved with shared spacing and controls. | Desktop/mobile + contracts |
| `inventory/home.html` | protected | Unchanged approved landing: three forest priority cards, white supporting tiles, gold/task icons and all original destinations. | Desktop/mobile + contracts |
| `inventory/item.html` | updated | Stock/purchase/recipe/specifications retain all facts; Edit, Stock Card and History lead, labels/maintenance form a separate visible group; full costing tables and waste qualifiers retained. | Desktop/mobile + contracts |
| `inventory/items.html` | protected | Protected square contained image cards, purchased/manufactured and stock facts, toolbar and existing catalogue/list distinction. | Desktop/mobile + contracts |
| `inventory/label.html` | protected | Original screen/print label dimensions, controls and encoding untouched. | Print + exact source |
| `inventory/location.html` | updated | Held stock remains primary; child locations now supporting link cards; built-in versus named Unassigned warning retained. | Desktop/mobile + contracts |
| `inventory/locations.html` | already aligned | Existing forest filter bar, location/barcode identity and row actions retained; no new image cards. | Desktop/mobile + contracts |
| `inventory/lookup.html` | already aligned | Primary lookup/camera/manual fallback already clear; HTTPS and camera diagnostics unchanged; no hiding interactive scanner region. | Desktop/mobile + contracts |
| `inventory/preview.html` | updated | Expected/counted/difference facts emphasised; before/after movements, no-stock-changed qualifier, destination warnings and confirmation intact. | Desktop/mobile + contracts |
| `inventory/retired_bundle.html` | already aligned | Historical label and original data remain accessible; no operational replacement or conversion invented. | Source/contracts |
| `inventory/stock_card.html` | protected | Original stock-card layout, image, dimensions, barcode and warning geometry untouched. | Print + exact source |
| `inventory/transaction.html` | updated | Immutable facts/movement rows retained; receipt technical identity secondary and accessible; reversal destination unchanged. | Desktop/mobile + contracts |
| `inventory/upload_error.html` | updated | Shared error/title hierarchy; previous saved record/image unchanged notice and safe catalogue return retained. | Source/contracts |
| `inventory/workflow.html` | already aligned | Existing item, quantity, source/destination and review fieldsets preserved and consistently titled; source/destination labels and distinct output/actual-material sections retained; all verification/reason controls unchanged. | Source/contracts |
| `metadata_editor.html` | updated | Existing section/save/inheritance/BOM arrangement preserved; 44px controls, known profit hierarchy and shared warnings retained; no collapse of editable or blocking regions. | Desktop/mobile + contracts |
| `metadata_reference.html` | updated | Section anchors, primary reference table header and white code examples; existing example loader and field data unchanged. | Desktop/mobile + contracts |
| `operation_detail.html` | updated | Outcome/recovery and cancellation warning visible; optional ownership explanation disclosed; live progress and logs remain visible to preserve polling/follow behavior. | Desktop/mobile + contracts |
| `operation_issues.html` | updated | Causes, resolution and unresolved-scope warnings remain visible; technical identity secondary; counting distinctions and actions preserved. | Desktop/mobile + contracts |
| `operations.html` | already aligned | Existing separate task-run and operation sections, filters, historical outcomes and scan/publish links retained; history not reclassified as current failures. | Desktop/mobile + contracts |
| `order_work/detail.html` | already aligned | Customer/delivery, proof, picking/production, shortages and unresolved matching remain available; standard section/action styling only. | Source/contracts |
| `order_work/index.html` | already aligned | Existing lookup, camera/manual fallback, order table and truthful empty row retained. | Desktop/mobile + contracts |
| `order_work/replenishment.html` | updated | Existing six counts/filter links; selected filter identified; nonzero low/out counts amber/red; stock/reservations/demand/plans table unchanged. | Desktop/mobile + contracts |
| `order_work/sheet.html` | protected | Original print-specific layout and geometry untouched; no coloured print surfaces. | Source/contracts |
| `order_work/webhooks.html` | already aligned | Existing receiver/subscription health, configuration and diagnostics sections retained; public URL/secret/signature/status projection warnings not hidden. | Desktop/mobile + contracts |
| `orders/detail.html` | already aligned | Existing fulfilment heading action and customer/delivery/purchase cards retained; personalisations stay attached to lines and technical snapshots remain secondary. | Source/contracts |
| `orders/index.html` | already aligned | Existing order table/filter form and repair disclosure retained; sync/reconciliation warnings and test-order inventory consequences visible. | Desktop/mobile + contracts |
| `packaging/edit.html` | updated | Dimensions/weight and Shopify ID sections clearly headed; internal/purchase options already secondary; original package type hooks, fit and ID verification warnings retained. | Desktop/mobile + contracts |
| `packaging/index.html` | already aligned | Existing filter/table/actions and Royal Mail help retained; stale-source/readiness and unverified-ID warnings remain visible. | Desktop/mobile + contracts |
| `packaging/usage.html` | updated | Assignments lead; clear existing edit/return links; archive is supporting, with original dependent-count and confirmation hooks. | Source/contracts |
| `planned.html` | updated | Neutral Planned badge on existing feature panel; no unavailable workflow presented as operational. | Source/contracts |
| `product_detail.html` | already aligned | Existing identity/thumbnail/current state/Review & Sync summary already first; source comparisons and technical details secondary; effective tables/variation imagery preserved. | Desktop/mobile + contracts |
| `promotions/edit.html` | already aligned | Existing offer, dates, quantity tiers, qualifying/excluded/reward groups and combinations already separate; type/eligibility JS and uncertainty warnings unchanged. | Desktop/mobile + contracts |
| `promotions/index.html` | already aligned | Existing saved-plan table, create action and local-not-live warning retained; scope and contribution labels not reinterpreted. | Desktop/mobile + contracts |
| `promotions/review.html` | updated | Existing scope counts now concise summary cards; price/cost/contribution table and uncertainty/loss/manual-publication warnings retained. | Desktop/mobile + contracts |
| `publishing_events.html` | updated | Full-width shared history table; actual outcome/product/time leads; complete original receipt and verification qualifiers retained. | Desktop/mobile + contracts |
| `publishing_queue.html` | updated | Full-width shared table/header; unchanged filters, reasons, safe next actions and uncertain/recovery distinctions. | Desktop/mobile + contracts |
| `publishing_scan.html` | already aligned | Affected product, source checkpoint and scan/automatic-write consequences remain visible; mixed safety/authority explanation not hidden. | Desktop/mobile + contracts |
| `relationships.html` | updated | Existing table and forest filters preserved; current local-versus-publication introduction replaces outdated platform-only phrasing; broken target warnings retained. | Desktop/mobile + contracts |
| `relationships_mutual.html` | updated | Selection, proposal and explicit confirmation headings; optional transaction mechanics disclosed; same acknowledgement and JS selectors. | Desktop/mobile + contracts |
| `scanner.html` | updated | Meaningful append/update/full icons; existing selected-mode emphasis and readiness retained; reconstruction/full-scan scope and all confirmations unchanged. | Desktop/mobile + contracts |
| `scheduled_task_history.html` | already aligned | Existing progress, final outcome and raw checkpoint/evidence sections separate; polling nodes remain visible and unchanged. | Source/contracts |
| `scheduled_tasks.html` | already aligned | Enabled/interval visually separate inside original per-task form; independent Save, prerequisites, unsaved state, activity and technical UTC details retained. | Desktop/mobile + contracts |
| `settings.html` | updated | Overview first; configuration groups disclosed with Missing groups initially open; repeated where-to-change values consolidated without losing unique instructions; image-storage copy corrected. | Desktop/mobile + contracts |
| `setup/initial_settings.html` | updated | Existing readiness grouping and next-step actions retained; obsolete publishing-unavailable claim corrected without granting authority; all identity/storage/isolation blockers visible. | Source/contracts |
| `setup/setup.html` | updated | Existing Login-like form rhythm preserved; consistent focus/controls and accurate separate publishing authority copy; setup requirements unchanged. | Source/contracts |
| `shopify_delete.html` | already aligned | Full destructive text, exact SKU and acknowledgement retained; no green/icon-only destructive action. | Source/contracts |
| `shopify_discovery.html` | updated | Optional coverage explanation disclosed; bounded read scope, next-page controls, duplicate/similar-title/adoption warnings remain visible. | Desktop/mobile + contracts |
| `shopify_draft_identity.html` | already aligned | Existing actual retained state/next safe read action first, complete receipts and technical IDs in existing details; no recovery automation added. | Desktop/mobile + contracts |
| `shopify_drafts.html` | already aligned | Existing proposed changes/blockers first, matching/technical evidence secondary, explicit signed approval and all 15 scopes/details preserved. | Desktop/mobile + contracts |
| `shopify_native_dimensions.html` | already aligned | Existing local-versus-readback evidence and narrow reviewed form retained; no packing/calculation/schema change. | Source/contracts |
| `shopify_package_correction.html` | already aligned | Existing old/new assignment, narrow approval and prior-protected-issue warnings retained. | Source/contracts |
| `shopify_stage_review.html` | already aligned | Existing current/proposed lifecycle/channels or regular/sale/expiry values explicit; all discovered memberships, timing/authority warnings and acknowledgements preserved. | Source/contracts |
| `system_status.html` | updated | Compact runtime/environment/scanner overview before original evidence tables; unknown evidence remains neutral rather than a confirmed failure. | Desktop/mobile + contracts |
| `system_tasks.html` | already aligned | Existing task table, separate enabled/running/outcome labels, configuration/history links and accessible Run Now retained. | Desktop/mobile + contracts |
| `taxonomy/advanced.html` | already aligned | Existing technical editor toolbar, find/format/validation feedback and signed review retained; shared spacing/44px fields. | Desktop/mobile + contracts |
| `taxonomy/attribute_identity.html` | already aligned | Local/source identity and retained remote verification remain distinct; existing read-only reconcile and advanced evidence retained. | Source/contracts |
| `taxonomy/edit.html` | updated | Identity/lifecycle and storefront role/presentation/compatibility sections clearer; square collection image preview; all fields and removal consequences retained. | Desktop/mobile + contracts |
| `taxonomy/error.html` | already aligned | Existing failure, retained unsaved source and safe fresh-review guidance remain visible; no retry or vocabulary loss. | Source/contracts |
| `taxonomy/import.html` | already aligned | Existing source-upload/review scope and explicit confirmation retained; no automatic installation/adoption. | Source/contracts |
| `taxonomy/index.html` | already aligned | Inherits current workspace; no parallel taxonomy workflow introduced. | Source/contracts |
| `taxonomy/review.html` | updated | Current/proposed documents share a responsive comparison group; exact proposal and replacement/removal warnings and confirmation preserved. | Source/contracts |
| `taxonomy/shopify.html` | already aligned | Current mapping workspace inherited; no new registration or authority behavior. | Source/contracts |
| `taxonomy/sync.html` | already aligned | Existing local/saved/proposed grouping and reviewed controls retained; shared spacing only, compatibility scope unchanged. | Source/contracts |
| `taxonomy/sync_result.html` | already aligned | Original per-item success/failure/uncertainty and regenerate-preview guidance retained; no historical result reclassified. | Source/contracts |
| `taxonomy/sync_review.html` | already aligned | Exact selected actions, IDs, signature and acknowledgement preserved; shared white review surfaces. | Source/contracts |
| `taxonomy/variation_proposal.html` | already aligned | Existing proposed attribute/term groups and affected-child context retained; all identity/compatibility and save acknowledgements preserved. | Source/contracts |
| `taxonomy/workspace.html` | updated | Icon counts retained; existing collection images shown beside definitions, tags separated; registry issues initially open; no registration or publication change. | Desktop/mobile + contracts |
| `woo_sync.html` | already aligned | Existing local identity, remote comparison and two-pass publishing controls retained; no Shopify/legacy workflow conflation. | Source/contracts |
| `woocommerce.html` | already aligned | Existing WooCommerce Connection screen retains platform-specific read/review/approval actions, stale/uncertain-write warnings and original receipts; shared spacing/control treatment only. | Source/contracts |
| `woocommerce_link_candidate_review.html` | already aligned | Existing Review &amp; Link screen retains platform-specific read/review/approval actions, stale/uncertain-write warnings and original receipts; shared spacing/control treatment only. | Source/contracts |
| `woocommerce_preview.html` | already aligned | Existing Build Publish Preview screen retains platform-specific read/review/approval actions, stale/uncertain-write warnings and original receipts; shared spacing/control treatment only. | Source/contracts |
| `woocommerce_preview_blocked.html` | already aligned | Existing Publishing prerequisites need attention screen retains platform-specific read/review/approval actions, stale/uncertain-write warnings and original receipts; shared spacing/control treatment only. | Source/contracts |
| `woocommerce_preview_estimate.html` | already aligned | Existing Confirm Preview Scope screen retains platform-specific read/review/approval actions, stale/uncertain-write warnings and original receipts; shared spacing/control treatment only. | Source/contracts |
| `woocommerce_preview_operation.html` | already aligned | Existing Publish Plan screen retains platform-specific read/review/approval actions, stale/uncertain-write warnings and original receipts; shared spacing/control treatment only. | Source/contracts |
| `woocommerce_preview_product.html` | already aligned | Existing {{ product_plan.title }} screen retains platform-specific read/review/approval actions, stale/uncertain-write warnings and original receipts; shared spacing/control treatment only. | Source/contracts |
| `woocommerce_publish_confirm.html` | already aligned | Existing Review Final Confirmation screen retains platform-specific read/review/approval actions, stale/uncertain-write warnings and original receipts; shared spacing/control treatment only. | Source/contracts |
| `woocommerce_unlink_review.html` | already aligned | Existing Unlink from WooCommerce screen retains platform-specific read/review/approval actions, stale/uncertain-write warnings and original receipts; shared spacing/control treatment only. | Source/contracts |

### Completion verification

The source snapshots in `tests/fixtures/ui_audit_contracts.json` retain original
form/control attributes, original link destinations and inline scripts across
all 167 tracked template resources, plus exact hashes for eight protected
reference/card/print sources. They must not be regenerated to conceal a visual
regression. The 177 presentation/source checks and 41 distinct focused rendering/
functional cases pass (218 checks in total). These use temporary fixtures only.

Browser checks cover 74 before/after views at both 1440px and 390px, 38 additional
rich/conditional states at both widths, 39 Production views at both widths,
seven navigation/settings routes at 1440px/1024px/390px, and populated Orders at
desktop/mobile. Checks include keyboard focus, native filter disclosure and GET
submission, settings-save interception, responsive overflow, fixed navigation,
44px controls, artwork containment, and protected print/barcode geometry.
Final Collection, Intake and Taxonomy screenshots were visually inspected.

Each ledger row distinguishes desktop/mobile rendering from source/contracts
only; conditional and legacy states not rendered here are not browser-certified.
Fixture-only updates enable template reload and complete a fictional notification
record; no application behavior changes. No full backend suite, live Shopify
write, inventory movement or Unraid update is performed for this visual release.

## Earlier shared presentation pass (partial) — 29 November 2026

Merchant explicitly approved applying the audited direction across the app,
preserving every working workflow. The Production landing is the unchanged
reference. Shared screen-only presentation in the existing stylesheet standardises
spacing, rounded surfaces, plain Production-style headings without gold
rules, action rows and 44px single-line controls. It does not replace table layouts,
change JavaScript hooks or introduce another theme/framework.

Existing stock, Collections and Taxonomy counts use the dashboard summary-card
language and local icons. One deliberately important summary may use forest/gold;
supporting counts remain white. Counts, destinations and filters are unchanged.
Dashboard recent orders use a real table with a truthful empty row. Order detail
groups the existing fulfilment link with its header actions. Intake stage cards
gain recognition icons, not a new sequence or requirement. Settings overview now
precedes the full configuration inventory; all rows/statuses remain visible.
Only Royal Mail import instructions move into a labelled disclosure; stale-source
and unverified-package warnings remain outside it. Image-storage guidance now
distinguishes catalogue files from inventory images stored in the database.

Protected unchanged areas: Production landing, Materials/Components image-card
lists, fixed mobile navigation, print/barcode geometry and stock-card dimensions.
Complex publishing/recovery/permission panels, BOM calculations and operational
warnings retain their content and controls; no attempt was made to simplify
them by changing workflows or hiding important information. Existing correct
pages inherit the shared baseline without gratuitous template rewrites.

Verification uses clean temporary snapshots because the working directory has
unrelated duplicate/untracked files. They are not removed or committed. All
existing 165 HTML templates plus the new summary partial compile. Before/after
browser comparisons cover 74 representative page views at each of 1440px and
390px, checking form/control contracts, 44px single-line fields, overflow, fixed
navigation, editor save-bar clearance, unchanged protected card/reference
geometry, and print/barcode geometry. The existing Production test additionally
covers 39 views at both widths, including its own receipt and count preview.
Settings/navigation checks cover seven routes at 1440px, 1024px and 390px with
an intercepted fictional task-save request; no scheduled task is run.
Populated Orders checks at desktop/mobile verify recent order links and amounts,
the unchanged fulfilment destination, keyboard focus and the forest/gold action
focus treatment (rather than the vendor stylesheet's blue fallback). Dashboard,
Taxonomy, Collections and populated Order screenshots were visually inspected.

24 distinct focused Python cases pass for UI summaries/templates, preserved
destinations/cards, print markup, collection filtering/pagination, editor save
contracts, order safety/escaping, taxonomy semantics and package controls.
An existing order-count test also fails identically on the original revision:
it expects an `include_test` argument to override the saved policy, which the
current backend deliberately does not do. No backend or test-policy fix is
included in this visual-only release. No full backend suite, physical-device
certification, live Shopify write, stock movement or Unraid update is performed.

## Second batch — dashboard summaries and Operations overview

Merchant requested Orders and Stock match the local catalogue pills more closely
and approved continuing the next bounded batch. Orders/Stock now use the same
white metric surfaces, icons, sizing and mobile horizontal layout as the local
catalogue summary, without an extra outer card. All counts, filters, sync warnings,
test-order context and explanatory disclosures remain unchanged.

Production & Operations overview now groups the existing destinations into
Orders & stock planning, Stock operations and Manage inventory. It uses shared
card/radius/spacing and local icon assets. All 15 destinations and their task
descriptions are retained; no inventory action or route behaviour changed.

Four focused Python checks passed (summary markup/destinations and healthy
webhook warning behaviour). Browser checks passed at 1440px and 390px: identical
summary styling/responsive layout, all icons, count-help disclosure, three overview
groups, all destinations and no document overflow. Desktop Operations and mobile
Dashboard screenshots were inspected. Validation used a disposable outbound-blocked
local fixture; no live data, Unraid or publishing operations were performed.

## Third batch — Products and Collections listings

Both listing headers now use the shared page title/description rhythm and
reciprocal listing navigation. Filters align labels and actions with 44px controls,
forest surfaces and existing spacing/radius tokens. Products keeps labels visible
after selection. Collections retains its responsive filter grid; Products retains
its wrapping toolbar. Existing field names, values, GET submission, pagination,
square image cards, product tables and publishing controls remain unchanged.

Refresh Visible/All keep their scope labels and existing handlers, with the
existing refresh icon added. There is no new refresh or publishing behaviour.

Validation: 12 focused Python cases passed for the combined UI batch, collection
filter/sort/pagination and product issue filters. Local-only browser checks passed
at 1440px and 390px for labelled 44px inputs/actions, focus, GET filtering,
collection card proportions, product tables and refresh scope labels. Desktop
Products and mobile Collections screenshots were inspected. No full regression
suite or live Shopify operation was run. The merchant approved publishing this
batch with the second batch to main/develop and both Docker tags, not to Unraid.

## Agreed direction

### Production landing refinement — 29 November 2026

Merchant requested a more substantial presentation clean-up of the main
Production & Operations page only. Removed nested group boxes in favour of
individual white rounded cards on cream, retaining the same three labelled
sections. Cards use an icon tile, visible action heading, existing description
and a decorative open arrow. Task-specific local SVGs replace repeated box
symbols for production, receiving, moving, counting, opening and locations.
No new page palette, framework, route, form or behaviour was introduced.

The focused destination test passed: all 15 links and all 13 card labels/
descriptions remain, with no new form or action button. Local browser checks
passed at 1440px and 390px for white card surfaces, headings, available decorative
SVGs, distinct task symbols, focus feedback and no horizontal overflow. Both
screenshots were visually inspected. Validation made no live stock/store writes.
Merchant subsequently requested a Production-section layout pass and publishing
to main/develop and both Docker tags; Unraid remains merchant-controlled.

### Production-section layout and emphasis pass

The shared inventory heading now uses the standard page-title/page-lede classes.
Inventory panels, list surfaces and spacing use existing tokens; 44px controls
are retained. Locations and Stock History filters match the existing Materials/
Components toolbar. Per-piece/batch component breakdowns use shared forest table
headers and rounded table panels; quantities, costs and table content are unchanged.
Existing responsive table scrolling and BOM mobile row layout remain intact.
Materials/Components image mini cards and print-card geometry are preserved.

Per merchant feedback, Order Fulfilment, Create Production and Complete a Planned
Batch are forest-green cards with inverse text and gold icon accents. Supporting
cards remain white. This is action emphasis, not a new operational status.

Focused verification: 39 Production page views at each of 1440px and 390px passed
heading, 44px visible control, themed-table, preserved mini-card and document
overflow checks, with no JavaScript page errors. Coverage includes inventory
lists/details/editors, group editor, locations/editors, lookup, populated history
and receipt, review-only count preview, batch planning/detail/completion, costing,
standalone BOM, empty order fulfilment and replenishment, and six stock operations
both before and after item selection. It does not certify every order/proof state
or live data combination. Green landing cards also passed the focused icon/focus/
destination checks at both widths. Component detail and costing screenshots were
visually reviewed. No source data, costing, inventory or publishing logic changed.
Seven focused Python cases passed across destination/mini-card contracts,
component cost display, inventory access/navigation/CSRF and print-card markup.
The stock-card check used the existing barcode dependency in a temporary test
directory; no project dependencies or deployed environment were changed.

Keep TLC's current cream canvas, forest green structural surfaces/actions, gold
accents, white cards and existing semantic status colours. The palette is recorded
in [ASSETS.md](ASSETS.md) and [tlc-brand-colours.md](tlc-brand-colours.md).

Borrow the supplied references' calm rounded boxes, aligned card groups, concise
headings and restrained pills. Do not copy their dark themes, neon colours, fake
metrics, charts or decorative complexity. Existing spacing/radius tokens remain
the starting point; avoid inventing a new card style per page.

- Standard single-line inputs/selects: 44px at desktop and mobile; adjacent
  action buttons align. Icon-only controls: 44px square or circular targets.
  Preserve native checkbox/radio sizing, expanding multi-selects and textareas.
- Page rhythm: title/short context, grouped actions, filters where applicable,
  then primary content. No disconnected summary block above the page title.
- Keep useful facts, current state and next action visible. Secondary technical
  detail belongs in clearly labelled expandable Help/Details/History areas.
  Errors, unsaved changes, shared-scope consequences and recovery warnings stay
  visible. Do not delete information or hide it using blanket CSS selectors.
- Use icon-only save/edit/refresh where the action is familiar and unambiguous.
  Provide accessible names, visible focus, hover/focus tooltips and clear loading
  feedback. Preserve labels for unfamiliar actions, destructive actions and
  consequential store publishing. Do not turn the mobile navigation into icons only.
- Preserve the existing table presentation on desktop and mobile, including
  full-width section headers, row relationships, labels and action accessibility.
- Preserve Collections/Materials/Components cards, square uncropped images,
  stock/status pills and existing links to individual pages.

This direction takes precedence over DESIGN_SYSTEM's older 48px mobile sizing
and navy/lime decorative examples. The existing 44px shared token is retained.
Other component, responsive, accessibility and functional contracts still apply.

## Bounded findings from code

| Area | Evidence | Intended adjustment |
| --- | --- | --- |
| Shared control heights | `custom.css`: shared token 44px; mobile minimum formerly 48px | Keep 44px and reconcile conflicting mobile rules |
| Dashboard | `dashboard.html`: Stock & Replenishment panel precedes page header; separate stock/order/catalogue groups | Put title first, group decision-relevant summaries consistently; use existing counts and links only |
| Materials/components top area | `inventory/items.html`: separate action row and plain workshop search form | Align heading/actions and use the established filter treatment; keep GET filters and fields unchanged |
| Materials/components cards | Same template already uses `collections-grid` / `collection-card` | Preserve, do not rebuild |
| Icon controls | Existing icon macro/sprite; `.icon-button` already 44px | Reuse set; accessible 44px edit action with hover/focus help on inventory cards |
| Written guidance | Design system and operator register still contain legacy palette/sizing guidance | Explicit precedence plus repository instructions; avoid rewriting historical implementation notes |

These are source-confirmed findings, not a completed visual audit of every route.

## Implementation order and limits

1. **Shared foundation:** reconcile 44px sizing for standard inputs/selects and
   adjacent controls; establish reusable icon-action styling with accessible
   labelling. Check representative editor/filter controls before applying wider.
2. **First page batch:** Dashboard and Materials/Components headers/filters only.
   Keep existing cards, tables, numbers, navigation destinations and workflows.
3. **Focused acceptance:** compare desktop (1440px) and mobile (390px), checking
   keyboard focus, overflow, control alignment, disclosures, image proportions and
   save-bar/bottom-navigation clearance. Exercise only affected local interactions.
4. **Remaining pages:** inspect one named page group at a time against these
   components. Record concrete differences before changing them. Do not use this
   plan as permission for a speculative full-app redesign.

Merchant approved this first batch and confirmed 44px on 29 November 2026.
Stop for a decision only if a change would remove useful information,
change a workflow or require a new design choice. No new palette needs approval.

## Verification and handoff

Use disposable local fixtures, not live product saves, scans, Shopify actions or
Unraid deployments. Reuse existing focused UI/browser tests for the affected
components. No full regression run or broad technical audit. Record which pages
and viewport sizes were actually checked; do not infer whole-app compliance.

Update this plan with completed batches and checks. Update ASSETS only when a
reusable component/asset changes. AGENTS.md points future page work here so the
same rules are consulted without relying on chat memory.

## First batch completed — 29 November 2026

- Kept the existing 44px token; reconciled general, toolbar, Inventory and editor
  mobile minimums. Standard single-line controls use the token as their height.
- Dashboard title now leads; the six existing stock destinations/counts use
  the same summary-card language as the existing order figures.
- Inventory listing actions sit with the heading; filters reuse the forest
  toolbar. Existing image cards, stock facts and routes remain unchanged.
- Added a local edit SVG and reusable `icon_action` link macro with an accessible
  name, keyboard focus ring and hover/focus tooltip. Used only for card Edit;
  Stock Card, View and Add retain explicit text. No save/publish workflow changed.
- Three focused Python tests passed in a clean temporary source snapshot:
  `test_ui_consistency_batch.py` and `test_component_cards.py`. The working copy
  contains unrelated duplicate migration files; these were excluded from the
  snapshot, not deleted or modified.
- `tests/browser/ui_consistency.browser.mjs` passed at 1440px and 390px for
  Dashboard, Materials and Components: no document overflow, stock destinations,
  filter submission, square contained images, edit naming/focus/tooltips, 44px
  controls, and unaffected textarea/multi-select/checkbox sizing. Representative
  desktop Dashboard and mobile Materials screenshots were visually inspected.
  These are Chromium viewport checks, not a physical-device/Safari certification.
- No table markup, calculations, inventory data or Shopify logic changed.
  Validation did not deploy to Unraid. Merchant subsequently approved publishing
  this batch to main/develop and both Docker tags; Unraid remains merchant-controlled.

## Collection type correction — 13 December 2026

Merchant authorised correcting Simple / Variable Collection in the existing
collection editor before variation setup. The shared selector and server guard
now check all indexed children, authored drivers/modifiers/image folders,
retained variation rows and scan markers. Unindexed/linked folders, legacy
child-layout overrides and pending scans remain blocked with an explanation.
Single Variable still requires a separate reviewed folder conversion; SKU
prefixes remain protected. Existing shared acknowledgement, signed revision,
backup, atomic save and collection-only rescan are reused unchanged.

252 focused save/scanner/permission/source-contract checks pass, including real
scans in both directions retaining parent IDs, SKUs, source paths and overrides.
Desktop (1440px) and mobile (390px) fictional browser checks pass for enabled and
locked modes, keyboard access, 44px controls, correct save patch and overflow;
both screenshots were inspected. Browser save was intercepted; real save/scan
coverage is from isolated automated fixtures, not live catalogue writes.
No Shopify hero values, theme files or Unraid installation were changed.
