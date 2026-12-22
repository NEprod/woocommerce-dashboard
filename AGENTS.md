# TLCDashboard

## Project boundaries

- Shopify is the operating store. The repository name and retained WooCommerce
  paths reflect history. Keep TLC_WOO_RECOVERY_ENABLED unset outside deliberate
  legacy recovery or isolated tests. Do not introduce new Woo dependencies, drop historical
  identifiers or remove recovery paths during unrelated work.
- Keep authored product data in the catalogue and its shared and override
  `product_info.json` files. Preserve the registry, SKU identities, image
  ownership and marker contracts. SQLite also owns operational data such as
  stock movements, orders and verification receipts. A rescan cannot restore it.
- Use current code, migrations and tests to check dated notes. Resolve the
  migration head from tracked revisions. A second copy of a revision is a
  working-tree problem, not a reason to merge heads. Inspect untracked files
  before testing or packaging. Never discard a differing copy automatically.
- Use disposable instances, fictional catalogues and mocked integrations for
  tests. Keep live stores, credentials, customer files and mounted production
  data out of fixtures. Historical release instructions grant no new approval.

## Test scope

- By default, run regression checks for the changed parts and workflows directly affected by them. Apply this scope to release sweeps too. Reserve whole-dashboard runs and unrelated product benchmarks for explicit requests. Keep build, migration and publication verification relevant to the release.

## Interface work

Before creating or changing a page, read `docs/UI_CONSISTENCY_PLAN.md` and
`docs/ASSETS.md`, then the relevant component section of `docs/DESIGN_SYSTEM.md`.
Use the 16 December 2026 layout refinements alongside the 29 November palette
and shell. These supersede conflicting older visual examples. Behaviour and
safety contracts remain unchanged.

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
- The 114 entries in `tests/fixtures/ui_audit_manifest.json` and the ledger in
  `docs/UI_CONSISTENCY_PLAN.md` are a historical baseline. Compare affected
  current routes, templates, partials and generated controls with that baseline.
  Cover later additions such as Hero and Adaptive Stock separately. Count layout
  wrappers through their consumers. Distinguish source review, server-rendered
  HTML, browser interaction and physical print/device checks in results.
- Preserve the form/link/inline-script snapshots in the UI audit tests. Update
  them only for an explicitly authorised workflow change, not to pass a visual fix.
  Keep the reviewed 0f51c70 differences separate in tests/fixtures/ui_audit_0f51c70.json.
- Optional details must open for relevant warnings/active non-default filters.
  Do not collapse live progress/logs or scanner controls merely to reduce text.
- Keep implementation and validation within the requested scope. Check affected
  desktop/mobile layouts and interactions. A requested full audit may inspect
  the whole product without expanding permission to change workflows.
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

## New pages and sections · 16 December 2026

Apply these rules to additions inside existing pages as well as new routes.
Use the screen rules in `app/static/assets/css/custom.css` and inspect the
corresponding template before adding styles.

- Use the available content width inside the shell gutters. Align warnings,
  forms and panels to the same edges. Limit paragraph line length separately.
  Pair related fields when space allows and stack them on narrow screens.
  See `inventory/workflow.html` for Move Stock and its scanner controls.
- Use `page-header` or `page-heading` for the page title. Use `ui-section-title`
  for standalone sections. Match Production’s plain bold charcoal headings on
  cream and white surfaces. No decorative gold bars, lines or title pills.
  Keep semantic fieldset legends inside the card with clear space below.
  Use `table-panel-header` for full-width table headings. Reserve compact
  pills for navigation, filters and short labelled states.
- Use full-width dashboard summary rows with accessible group names. Avoid
  redundant titles above self-labelled counts. Wrap cards on smaller screens. Use
  existing spacing tokens and 44px controls. Group Operations shortcuts by
  task and match the spacing and button corners on Production.
- Check input and action top edges in each row after scripts load. Include
  long labels, scan buttons, edit warnings and helper text. Use the shared
  `workshop-fields` grid for Operations. Height alone does not ensure alignment.
- Use wrapping action rows with a visible gap between buttons. Test populated
  repeatable sections, including Alternative runs with several materials,
  duplicate/remove actions, open disclosures and dialogs. Keep related
  fields together and avoid nesting a second card around each repeated row.
- Follow `system_tasks.html` and `operations.html` for compact rows, aligned
  times, visible actions and readable errors. Highlight real changes and
  nonzero exceptions using existing tokens, retaining text for every state.
  Wrap long comparison tables in `table-responsive` so they scroll horizontally
  inside the panel. Check the first and last columns, fixed mobile navigation,
  keyboard access and document overflow at phone and wide desktop widths.

## Local cleanup after every Docker Hub push

- Use a dedicated temporary Buildx builder and a unique temporary directory
  outside the project for release builds. Track the local images, verification
  containers and temporary files created during the release.
- After every push, verify the published tags and finish the release checks.
  Before reporting completion, remove the release's temporary containers,
  unused local image references (including verification pulls), dedicated
  builder and its cache, and disposable build and test files. If a check fails,
  retain any evidence needed to diagnose it and clean up the rest.
- Confirm Docker targets the local machine. Never use a system-wide prune or
  force removal. Preserve the project folder, persistent volumes, unrelated
  builds and containers, Docker credentials, Docker Hub images and Unraid.
- Check local disk usage before and after cleanup. Report space recovered
  and any leftovers that could not be safely removed.

## Catalogue Intake

On success, link to the next tool in `STAGES` with the resulting folder path.
Keep explicit acceptance at each step. On failure or partial completion,
show the error and a review link for the current tool. Never auto-run a move.
Do not create hidden folders or persistent staging parents in Intake or the
catalogue. Keep cross-filesystem transfers verifiable and resumable. Preserve
originals and existing recovery data until the installed copy is verified.
