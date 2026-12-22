# Phase 1 verification · 22 December 2026

[Current register](../ROADMAP.md) · [Recovery access](../CURRENT_STATE.md#legacy-recovery-access)

**Local result.** 4,180 Python cases passed, 12 skipped and none failed across the final 4,192 test IDs. All 401 JavaScript checks passed. Eleven skips protect the retired Shopify discount mutation workflow. One optional read-only bootstrap test requires external taxonomy references that were deliberately absent. These results predate publication.

## Disposition

Keep the recovered source. A full revert would reintroduce the confirmed draft problem, remove the duplicate-source guard and put unrelated earlier edits at risk. The original audit usefully identified failures, but its raw failure count included older expectations. Treat the HTML and CSV registers as the starting position. The 21 December independent review records the earlier decision point.

## What changed

| Area | Decision and observable result |
|---|---|
| Shopify interrupted creation | The remote product already existed while its initial variant was still blank. An absent variant image was being compared with the eventual target. A verified blank initial variant can be reviewed again. Unexpected media, ambiguous writes and changed source still block recovery. The operator must approve a fresh review. |
| Shopify verification | Include the handle in the signed legacy availability review so it matches revalidation. Bound automatic processing polls for resumed simple products, excluding image upload slices. On exhaustion inspect the receipt before retrying. Pending native measurement capability prevents a complete notification. Preserve genuine drift and only suppress the specific known parked-draft conflict with matching evidence. |
| Catalogue and Operations | Limit ORM cache reuse to a request. Use one paged result with a total and reuse joined collection data. Restore the original eight-query ceiling. Cover the last page, past-end page and no matches. Keep additive child attributes separate from clearing the owning shared list. |
| Legacy Woo | New setup selects Shopify. Existing platform settings, IDs and past evidence remain intact. Default route and transport checks prevent accidental legacy calls. The explicit recovery flag can enable real writes on a legacy installation. Keep it unset in routine use. |
| Redundant files | No application or test callers found for json_io, linking, paths, group_images_window, json_editor_window or rename_files_window under app/utils. Exclude those six from the server image and retain the sources. Keep legacy templates covered by the historical audit, password recovery helpers and Intake recovery code. |
| Interface history | Keep all 114 historical manifest entries and the original contracts. The separate 0f51c70 fixture records the reason and prior revision for each reviewed difference across 13 templates and three protected files. No script exemptions. The CSS difference concerned screen layout. Preserve the print contracts. |
| Upgrade safety | Verify the source guard during image construction. Align the offline development-copy schema with the tracked migration chain. Protect operational SQLite data separately from the authored catalogue. Never treat the source bundle as an operational backup. |

## Checks with isolated data

- A clean local Docker build used a restricted server-only context. The entrypoint rejected a missing secret. A disposable non-root process without network or host mounts reached setup twice, verified SQLite integrity, and restored a test row. A separate 0032 upgrade to 0033, restore and repeat upgrade preserved a fictional BOM scenario and version. The image excluded all six retired helpers. The temporary image and dedicated builder were removed.
- All 401 JavaScript checks passed using Chromium where a browser was required. Browser tests used loopback fixtures. The navigation sweep recorded 75 successful page and viewport combinations. Production recorded 39 page views at each of 1440 and 390 pixels. Counts overlap. The UI contract tests cover source and markup separately.
- A fictional interrupted Shopify product retained its ID, one creation, 53 uploads and 53 images. Review performed no variant writes. After explicit approval and browser disconnection the worker verified all 14 variants.
- Catalogue Intake passed desktop and mobile grouping, naming, metadata, acceptance and scoped registration. Hero passed scheduling, previews, opt-in preparation, remembered file IDs and changed-image handling. Production passed keyboard focus and overflow checks. Stock cards passed screen and print geometry checks.
- Fulfilment passed manual and simulated camera lookup, webhook dialog interaction, print preview and mobile navigation. Changing stage did not issue stock. Replaying a confirmed partial pick produced exactly one stock transaction and one pick.

- Automatic publishing settings had a real phone overlap. At 390 × 844 the Save button ended at pixel 782 while navigation started at 764. Moving explanatory text and adding screen-only scroll clearance kept the control accessible. The page passed keyboard focus and a trial click without submitting. Queue paging, filtered event details and the release schedule passed. The fictional policy stayed disabled.

## How to interpret the suite

The initial five Python batches passed 4,174 cases and skipped 15. During the run, a migration test became two tests covering both the old upgrade and the current head. Additional tests covered out-of-range Operations pages and a manufacturing upgrade with a restore. A focused rerun passed 409 checks including those additions, UI contracts, publishing safety and legacy access. The final collection contained 4,192 cases. Matching by test ID accounted for all of them and removed the superseded migration case. The two runs overlap.

The opt-in mock reconciliation benchmark subsequently passed all four sizes, including the three initially skipped. Both paths classified every product identically. These are request counts from a simulated adapter, not live costs or a measured speedup over the previous release.

| Products | Without reference reuse | With reference reuse |
|---:|---:|---:|
| 15 | 302 | 68 |
| 100 | 2,013 | 447 |
| 500 | 10,063 | 2,197 |
| 1,000 | 20,125 | 4,375 |

The five batches emitted 61,102 warnings. A separate 37-case sample passed and showed repeated Python UTC timestamp and SQLAlchemy Query.get deprecations. Schedule the migration to supported APIs with explicit tests for UTC storage, elapsed durations, identity loading and missing records. The sample does not classify every warning.

## Boundaries for release

No live store, mounted instance, production worker, customer file or physical printer was used. Chromium emulation leaves physical camera, label alignment, other browser engines and device keyboards unverified. Local ARM64 Docker checks do not verify a published multi-platform image. Hero activation, the individual shop listing requiring source review and workshop profile changes remain separate roadmap work.

Before release, review the exact file list, exclude private audit material and unrelated unpaired files, verify branch tips and agree on the candidate. Preserve the deployed image digest, instance and catalogue with matching identities. If a live upgrade is approved later, quiesce writes for the backup and restore window, verify the migrated copy and reconcile any pending remote writes before allowing automation. Never roll back a database over newer stock or order activity without reconciliation.
