# Focused UI consistency plan — 29 November 2026

Status: first three page batches approved and implemented; focused validation recorded
below. This is a visual consistency pass, not a workflow redesign.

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
