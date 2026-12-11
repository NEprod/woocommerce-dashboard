# TLCDashboard interface work

Before creating or changing a page, read `docs/UI_CONSISTENCY_PLAN.md` and
`docs/ASSETS.md`, then the relevant component section of `docs/DESIGN_SYSTEM.md`.
The 29 November 2026 direction in the consistency plan overrides older visual
guidance where they disagree; behaviour and safety contracts remain unchanged.

- Keep the established cream/forest/gold palette and semantic status colours.
- Use the approved Production landing as the visual reference: a cream canvas,
  restrained forest emphasis, white supporting cards and small gold accents.
  Do not recolour every summary or table as a primary surface.
- Reuse existing components and tokens; do not add a styling framework or a
  page-specific theme. Preserve the existing desktop/mobile tables and square
  Collections/Materials/Components image cards.
- Target 44px standard single-line inputs/selects and aligned action controls
  at all widths. Do not apply fixed heights to textareas, checkboxes or radios.
- Familiar icon-only actions need accessible names, keyboard focus and tooltips;
  unfamiliar, destructive and consequential publishing actions retain text.
- Keep primary facts/actions visible; put optional explanations and diagnostics
  behind labelled disclosure controls. Never hide blocking or safety warnings.
- Visual work must preserve form names/values/actions, JS hooks, permissions and
  all operational information. Do not change business logic or API contracts.
- Keep the permanently fixed mobile navigation, print/barcode geometry and
  stock-card dimensions. Screen-only styles must not leak into print layouts.
- Use `includes/summary.html` for count cards, supplying existing values/links.
  Do not invent metrics, statuses or workflows to fill a layout.
- Consult the 114-page ledger in `docs/UI_CONSISTENCY_PLAN.md` and
  `tests/fixtures/ui_audit_manifest.json`. Report source checks separately from
  browser-rendered states; do not equate a shared style change with full sign-off.
- Preserve the form/link/inline-script snapshots in the UI audit tests. Update
  them only for an explicitly authorised workflow change, not to pass a visual fix.
- Optional details must open for relevant warnings/active non-default filters.
  Do not collapse live progress/logs or scanner controls merely to reduce text.
- Work in the requested page batch only. Validate affected desktop/mobile
  layouts and interactions; do not run broad audits or unrelated refactors.
- Do not publish images, push releases or update Unraid unless requested for
  the current work. Report what was checked versus merely planned.
- Hero occasion recommendations/checks are separate from saved campaigns.
  Never silently rewrite campaign dates/content from the calendar library;
  moving occasions require explicit approval per year. North East school dates
  need a confirmed council/school anchor, not a region-wide guess.
- Hero Shopify preparation retains store-bound image hashes and file IDs per
  campaign/role. Reuse unchanged images on later saves/runs; never replace files
  already used by a theme. Upload-on-save is opt-in and cannot write active hero
  metafields or theme files. Reconcile uncertain creation before any retry.
