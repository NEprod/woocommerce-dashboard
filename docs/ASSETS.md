# UI assets and reusable components

This is an index, not a second theme. See [UI_CONSISTENCY_PLAN.md](UI_CONSISTENCY_PLAN.md)
for the agreed direction and rollout scope.

## Palette

Runtime authority: `app/static/assets/css/custom.css`. Approved palette mapping:
[tlc-brand-colours.md](tlc-brand-colours.md). Older navy/lime decorative examples
in DESIGN_SYSTEM are not permission to restore the old palette.

| Role | Agreed colour |
| --- | --- |
| Canvas | Warm Cream `#F8F3E7` |
| Primary actions, navigation, strong headers | Forest Green `#1F3D2E` |
| Dark hover | `#294D3B` |
| Main text | Charcoal `#2E2E2E` |
| Supporting text | `#5F6B64` |
| Accent/focus | Muted Gold `#D4B574` |
| Decorative accent only | Antique Brass `#B08D57` |
| Cards and input fills | White |

Use existing semantic variables, not new literal colours in page styles. Status
success/warning/error/information colours remain separate from decorative brand
colours. Brass is not a suitable small-text colour on cream.

## Existing building blocks

| Need | Reuse |
| --- | --- |
| Runtime tokens, shared controls, cards | `app/static/assets/css/custom.css` |
| Icon rendering | `app/templates/includes/icons.html` |
| Local SVG icon set | `app/static/assets/img/icons/app-icons.svg` |
| Shell and navigation | `app/templates/layouts/base.html` and its existing includes |
| Collection image cards | `app/templates/collections.html`, `collection-card` classes |
| Materials/components image cards | `app/templates/inventory/items.html`, same collection-card classes |
| Inventory heading/fields | `app/templates/inventory/_fields.html` |
| Production landing cards | `app/templates/inventory/home.html` tile macro; scoped `.workshop-home` styles in `inventory.css` |
| Reference table behaviour | Existing Products/Recent Products tables; preserve mobile presentation |
| Count summaries | `app/templates/includes/summary.html`, using existing `dashboard-stat-card` / `dashboard-stat-icon` classes and existing values/links |

The `ui-consistent` content scope in `custom.css` is screen-only and does not
style the navigation shell, approved Production landing or inventory image lists.
`ui-summary-primary` gives a deliberately selected count forest/gold emphasis;
other summaries stay white. It is not a stock-health or success status.

Completion patterns in that same stylesheet: `ui-section-title` for restrained
plain bold Production headings without decorative rules, `ui-key-facts` for existing key/value facts,
`ui-more-filters` for secondary GET filters, `ui-guidance` for optional native
details, and `ui-taxonomy-image` for square contained existing collection artwork.
Selected filter links use `aria-current` and a gold outline; actual nonzero low/
out-of-stock counts use the existing warning/error tokens. Never infer success
from an unknown value or recolour every supporting card as primary.

Use the existing icon macro and SVG stroke style. Save already has `icon-save`;
refresh has `icon-run`, and edit has `icon-edit`. Reuse `icon_action` from the
same template include for compact links with hover/focus help. Check the sprite
before adding symbols; extend the same local set rather than importing a library.
Icon-only buttons need an accessible action/target name, a hover/focus tooltip,
and a 44px target. Keep saving/loading/disabled states understandable.

Production task symbols in the same sprite: `printer`, `receive`, `move`,
`clipboard-check`, `flag`, `layers`, `location` and `minus-circle`. Use
`arrow-right` as a decorative open cue, not a separately nested button. Cards
retain visible action names; the SVGs are decorative for assistive technology.
The Production landing page uses `is-primary-action` on Order Fulfilment,
Create Production and Complete a Planned Batch: forest surface, inverse text,
gold icon accents. This denotes a primary destination, never stock/status health.

Images use existing local inventory/catalogue image routes and fallback states.
Keep image areas square with the whole image visible; do not introduce cropping,
new upload/storage mechanisms or third-party placeholder services.

The separately authorised Hero Campaigns planner is an exception for banner
previews only: its local content-addressed WebP artwork is stored in persistent
instance `hero-campaigns/`, using the existing bounded image optimiser. Desktop
and portrait mobile previews illustrate cover cropping; existing image cards are
unchanged. `.hero-workspace` scopes this preview geometry using shared tokens.
Do not treat its local schedule or previews as verified Shopify publication.

Hero artwork now also retains a separate full-resolution, metadata-free WebP
source (20 MP / 19 MB encoded bound) for explicitly authorised Shopify Files
preparation. Historical 1600px previews are not originals. Once uploaded, a
store-bound campaign/role/hash receipt retains its Shopify file ID; unchanged
images are reused without requiring another selection, even on annual reruns.
Only changed artwork creates a new file. Heading/body/date/alt edits do not
replace existing files. Upload-on-save is opt-in; no active metafield writer,
theme modification or remote hero scheduler is part of preparation.

## Reference intent

The five merchant-supplied photos from 29 November 2026 guide rounded surfaces,
grouping, restrained pills and clear information hierarchy, not their colours,
charts, sample content or exact compositions. No new raster assets are required.
These written rules remain usable without access to temporary chat attachments.
