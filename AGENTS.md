# TLCDashboard interface work

Before creating or changing a page, read `docs/UI_CONSISTENCY_PLAN.md` and
`docs/ASSETS.md`, then the relevant component section of `docs/DESIGN_SYSTEM.md`.
The 29 November 2026 direction in the consistency plan overrides older visual
guidance where they disagree; behaviour and safety contracts remain unchanged.

- Keep the established cream/forest/gold palette and semantic status colours.
- Reuse existing components and tokens; do not add a styling framework or a
  page-specific theme. Preserve the existing desktop/mobile tables and square
  Collections/Materials/Components image cards.
- Target 44px standard single-line inputs/selects and aligned action controls
  at all widths. Do not apply fixed heights to textareas, checkboxes or radios.
- Familiar icon-only actions need accessible names, keyboard focus and tooltips;
  unfamiliar, destructive and consequential publishing actions retain text.
- Keep primary facts/actions visible; put optional explanations and diagnostics
  behind labelled disclosure controls. Never hide blocking or safety warnings.
- Work in the requested page batch only. Validate affected desktop/mobile
  layouts and interactions; do not run broad audits or unrelated refactors.
- Do not publish images, push releases or update Unraid unless requested for
  the current work. Report what was checked versus merely planned.
