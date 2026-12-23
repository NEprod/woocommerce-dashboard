# Option B · workshop release register

Base revision c40ff04. The first workshop checkpoint has been published. Deployment to Unraid remains separate. No existing material has been classified automatically. Certification, safety documentation and evidence exports are outside this work.

## Phase 2 · Reliability and performance

| Milestone | Local status | Evidence and limits |
|---|---|---|
| List performance | Implemented | One and twelve fictional materials each took eight SQL statements. Previously the same lists took eight and thirty. Signed ledger totals are tested against individual balances. Images stay on their own endpoint. |
| Replenishment | Implemented for ordinary stock | One and twelve sample items took seven statements each, previously six and sixty-one. Reservations, demand after picks, planned output and incoming purchases are separate. Receipts are grouped in sets of up to 500 IDs. A reversed purchase receipt restores incoming quantity. Complex manufacturing recommendations may still require more reads. |
| Low stock | Confirmed | Warn at or below the minimum. Cards and batch planning show physical stock. Replenishment uses available stock after reservations and accounts for demand and incoming plans. Aim for the saved target, falling back to the minimum. Whole packs or runs may exceed the target. |
| Scanner and publishing | Regression scope only | Preserve current recovery, approval, retry and publishing limits. Production-sized scan and publication timings, UTC and legacy ORM cleanup remain open. |

## Phase 4 · Workshop library and production

| Milestone | Local status | How to review |
|---|---|---|
| 4.1–4.2 · Types and settings | Implemented | Main Settings → Brands & workshop settings. Administrators can add, archive and restore suggestions. Archiving keeps existing item text. Suggestions accept custom values. |
| 4.3–4.7 · Material forms | Implemented | Production → Workshop library. Try a filament with brand, range, polymer, HEX, colour, spool weight, diameter and temperatures. Try wood with species, board, grade and sheet dimensions. Acrylic, sheet, paper, resin and consumable profiles are also available. |
| Colour and cost comparison | Implemented | Search by colour, brand or range. Compare configured mass prices per kg and sheets per m². The display uses purchase pack rates. A colour never identifies a unique stock item. Duplicate and conflicting filament matches require review. |
| 4.10–4.12, 4.16 · Components and recipes | Implemented for component and standalone BOM forms | Types cover bought and made parts with distinct barcodes. Add a missing item in a new tab, return to the unsaved form, choose Find stock, then select the item deliberately. No automatic recipe save, purchase, receipt or publication. Other catalogue editors keep their existing entry flows. |
| Machine trials | Implemented | Item → Price history & machine trials. Record a compatible printer or laser, settings, units and result. Retests append a new entry. A trial never starts a machine or applies settings to a job. |
| Purchasing history | Implemented for changes | Subsequent edits to pack or supplier settings preserve before and after values. Historical prices are not reconstructed. Existing receipt values remain separate. |
| Stock identity and batches | Pooled stock retained | Number the production run. Use the receipt reason or reference for an optional supplier lot. Spools and sheets of the same stock item share a balance. No individual spool tracking or supplier-lot-to-print trace is claimed. |
| 4.21 · Compatibility | Implemented locally | 0034 adds nullable profiles and choices. 0035 adds append-only workshop history. The offline development copy includes both. Populated downgrades are protected. A rescan cannot restore this data. |
| 4.22 · Acceptance | Local checks only | Desktop and phone browser fixtures cover brands, type-dependent fields, HEX search, dimensions, keyboard entry of a machine trial, component entry and the standalone BOM picker. Physical equipment, barcode hardware and print output remain unverified. |

Existing items appear under Unclassified until an operator selects a type. Changing an assigned type requires confirmation. Stock units, quantities and BOMs retain their existing rules. Saved suggestions are shared, while each item retains its own values.

## Phase 3 · Navigation and Hero

- The admin dashboard groups current order, stock, recovery and incident links under Today’s work. Groups can overlap. Historical totals are excluded from these shortcuts.
- Hero → Schedule simulator provides the next 24 elapsed hours in London time, including uncovered periods and fallback. Tests cover both UK clock changes. Local preparation checks distinguish shop mismatch, missing definitions and artwork receipts. A receipt cannot prove current remote availability.
- 23 December 2026 · [Hero local planning and handoff](HERO_HANDOFF.md) implemented locally. Monthly calendar, confirmed moves, paused year copies, custom promotions, priority rotation, artwork warnings, link builder, announcement and countdown previews, staged snapshots and previous-version restore. Explicit read-only verification covers the staged file IDs. The next joint step is a read-only baseline of the current shop and theme.
- No active metafield write, theme change, calendar rewrite or automatic publication. Manual storefront pilot, rollback rehearsal against a review store and whole-product navigation acceptance remain open.

## Phase 5 · Files, fulfilment and costs

- Production & Costing accepts an optional Windows drive or shared folder for copying a checked path. Mac links remain available. The dashboard never connects to the Windows share.
- On a batch with linked files, choose Check production files. Review size and SHA-256 and explicitly record versions. The save repeats the check and rejects changed bytes or stale review. Each file must be nonempty and at most 256 MiB. The check is optional, retains no file contents and cannot restore an earlier file.
- Compare run quantities on a manufactured component for one, five, ten or a custom target. The comparison uses whole runs, including excess output. A completed batch compares frozen planned usage with the receipt and shows recorded material cost per accepted piece when possible. No accepted pieces means no per-piece result.
- Order Fulfilment → Order profit worksheet shows picks net of controlled returns. Enter confirmed GBP revenue and costs, including explicit zeros. The result is temporary. It is not a historical report. A pick alone is insufficient evidence of actual cost. Automatic reconciliation of fees, labour, overhead and refunds, historical profit reporting and additional dispatch integrations remain open.
- Existing picking, proof, barcode and dispatch controls remain in place. No new stock postings, machine commands, external messages or store updates are triggered by these reviews.

## Before deployment

Review the local workflows and outstanding decisions first. For a future release, verify an operational backup and isolated restore before migration. Keep catalogue data, operational SQLite and linked files together for recovery. The release did not run a production migration, change the live store or update Unraid.

## Local verification · 22 December 2026

- The first five-part Python run passed 4,189 cases, skipped 15 and reported two failures. The Windows field was separated from historical controls and covered by its own rendered check. The earlier migration assertion now requires every original column and value plus exactly one null profile on each inventory row. New choice and history tables must be empty. The original UI snapshots were preserved.
- Reruns covered 411 affected cases, 54 migration cases, four reconciliation scales and 304 cases after the threshold decision. Counting each test identity once using its latest result gives **4,199 passed, 12 skipped, zero outstanding failures**. These are overlapping runs across local revisions. Eleven retired discount mutation checks and one optional external reference check were skipped. The suite still emits warnings.
- All 401 JavaScript checks passed. Chrome at 1440 and 390 pixels covered 39 Production views per width, workshop forms, local Hero schedules and uploads, order lookup with a simulated camera, partial picks, the worksheet, navigation and overflow. No live shop, physical printer, scanner or network share was tested.
- With 1,000 synthetic products, the existing reference reuse path made 4,375 mocked requests compared with 20,125 without reuse. Classifications matched across 15, 100, 500 and 1,000 products. These results do not measure live Shopify costs.
- Boundary example verified with disposable stock. At 200 g available, a 200 g minimum and an 800 g target, the suggestion is 600 g. Planning that amount retains the warning but suppresses another suggestion. Planning alone leaves the ledger unchanged.


## Publication verified · 22 December 2026

- GitHub main and develop both resolved to `d98c9a10c6de6cb051922ea82a31b0e3894b892b`. Docker Hub `neprod/woocommerce-dashboard:develop` and `:latest` both resolved to `sha256:a22437bcb83213c1d452845019e1c0958f54abd32b07cad86a81d5d3c6ac7e42`. Both architectures booted from each published digest check.
- Fresh export of this single commit passed 4,196 Python checks and 401 JavaScript checks with no failures. The default run skipped 11 retired writes, one external reference and three optional scaling cases tested separately during development. Desktop and phone browser fixtures passed again.
- Network-disabled Docker checks passed fresh setup, upgrade from 0033 to 0035, restart, backup restoration and repeat upgrade on both architectures. The fictional inventory, recipe, planned batch and movements survived. No existing item was classified.
- Previous Git revision `c40ff04dcb3d069e65bb5db0552cdca63f1cf2ab` and previous Docker index `sha256:0b8adc1c36fa85c4a676286762f17854dfb678df5f0b753532662d5ab8cc32e6`. Take a verified pre-upgrade backup before deployment. Restoring an older image alone does not reverse schema changes. Preserve any subsequent operational changes separately before considering a restore.
- Temporary builder, cache, verification containers and local image references removed. Original Docker image inventory verified unchanged. No system-wide prune.

## Material presets and sliced 3MF matching

Published follow-up to the first workshop release. Migration 0036 creates an empty preset table. It leaves existing materials and units alone. Back up operational data before a future deployment. Downgrade refuses to discard populated presets.

### Make the first preset

1. Open a material such as PETG Basic Black and choose **Save as preset**. For an unclassified material, choose a preset type first. This leaves its saved classification alone.
2. If the settings are still being entered, use **Save current settings as preset** on the edit form. The new tab includes shared settings only. Saving a preset does not save the open material.
3. Check the name, brand, range, finish and technical fields. Filament includes polymer, diameter, tare, spool weight, nozzle, bed and drying settings. Sheet materials can include dimensions. Check or remove optional purchase defaults before saving.
4. In Settings → Material presets, create or edit additional presets. Archive a preset to remove it from the picker. Restore it to reuse it.

### Add another colour

On a new material choose the preset and **Apply preset**. If the preset was just added in another tab, use **Refresh presets** first. Alternatively use **Duplicate for another colour** from a saved material. Enter the colour name and HEX, then scan a new barcode or leave it blank for a generated code. A new name is suggested from the range or polymer and colour. Manual names are preserved. Colour aliases, supplier SKU, URL, photos, stock and history are never copied. Blank defaults skip fields. Check any retained values when switching presets.

### Review existing materials

Editing a preset alone does not propagate changes. Choose **Review material updates**, select up to 100 active materials with the same type and unit and compare the fields. Check brand and range yourself. Pack changes are opt-in and can affect future cost estimates. A signed comparison expires after ten minutes and changes invalidate it. Confirmation records permanent workshop history. The update does not post stock, change a barcode, edit a recipe or publish anything.

### Import a plate

Use **Read sliced 3MF** for a sliced Bambu file. The importer checks polymer and primary HEX, recognises the brand from the slot vendor or profile, and uses the range to distinguish candidates. Bambu, Bambu Lab and BBL are treated as the same brand. Add up to 16 alternative HEX codes on the individual filament. Those matches are labelled for review. Only active filament records in grams or kilograms supply suggestions. Notes are ignored. Copy any codes held only in notes into Colour HEX or Alternative HEX codes. New materials require a type. Existing unclassified records keep their saved specifications until you choose a type. Reading a file again refreshes suggestions without changing saved recipes. A remembered selection cannot override a different current match. Check ambiguous, missing or conflicting entries manually. Choosing **Apply plate to this run** updates the open form only.

Local validation on 22 December covered 478 Python checks across workshop, migration, UI, order, BOM, costing and dashboard suites plus 401 JavaScript checks. Both the existing workshop and new preset workflows passed in Chrome at 1440 and 390 pixels with fictional data, including copying unsaved defaults, applying a signed review, importing a test plate and ignoring a stale browser preference. No production files, physical machines or live store were used. See the release record below for subsequent verification.


### Preset release verified · 22 December 2026

GitHub main and develop resolved to `46491cef891d6d5a9fb68ebb525f576aebe4e084`. Docker Hub develop and latest shared index `sha256:9c3e575af248ead3ce81e051d864bdee249127d5c5f01ec1f3c30e7f72a408ad`. Both platforms booted from each tag's verified digest. Previous release d98c9a1 remains the pre-upgrade reference.

The standard Python run passed 4,207 checks with 15 skips and no failures. The skips covered 11 retired writes, one optional external reference and three opt-in scaling cases. A separate mocked comparison passed at 15, 100 and 500 products. The unrelated 1,000-product benchmark was stopped at the operator's request. All 401 JavaScript checks and the desktop and phone fixtures passed. Isolated AMD64 and ARM64 checks verified fresh setup, restart, migration from 0035 to 0036, restore and repeat upgrade. All prior inventory rows were unchanged. Docker cleanup restored the initial local image inventory. No live migration or Unraid deployment.

## Machine profiles and production file review · 23 December 2026

Published and verified on 23 December 2026. Migration 0037 adds optional fields on existing equipment and a separate machine history table. Existing equipment IDs, recipes and stock balances stay intact. The offline development copy preserves the new data. A populated downgrade requires a backup restore.

- **Physical machines.** In Production & Costing Settings, give each printer or laser a unique code. Use Add profile for another mode on the same machine. The code stays fixed once assigned. Enter average electrical watts separately from any hourly ownership cost. Log cumulative meter readings and maintenance manually.
- **Manufactured parts.** Browse a sliced 3MF on the production files mount and select a plate. A unique active model and nozzle combination can suggest a printer. Existing selections take precedence. Check warnings, filament matches and finished quantity. Use the object count only when each object makes one finished piece. A missing filament can be created in another tab using a preset. Refresh matches resets filament selections. Apply updates the unsaved run. Save the component separately.
- **Cost review.** Uses configured pack prices, material allowance, watts and tariff. Latest recorded trials are advisory. Missing costs leave the estimate incomplete. An optional hourly machine rate appears separately and does not change BOMs, batch costs or the stock ledger. Labour, fees and actual profitability remain separate work.
- **File changes.** Review compares the chosen plate with the existing run and checks path, file identity, size and modification time again before applying. This is a change indicator. Use the existing batch SHA-256 check for content verification. No file is uploaded or executed.
- **Artwork.** Products and collections can link LightBurn (.lbrn, .lbrn2), Illustrator (.ai) and Photoshop (.psd, .psb) directly, even without components. Source labels distinguish shared and product links. Project paths also remain available on manufactured runs. LightBurn and Photoshop inspection is optional. Illustrator is link-only. Retain these links through future production and fulfilment work.

Local checks used fictional records only. 22 focused Python checks passed, including migration from 0036, offline copy, machine history, costing, changed files and order links. Chrome at 1440 and 390 pixels covered equipment, 3MF review, ambiguous printers, changed-file rejection, alternative runs and saving and reopening five artwork formats. No hardware, live shop, mounted production library, release or Unraid deployment was tested. Certification remains excluded.

## Receiving planned purchases · 23 December 2026

Stock & Replenishment Tracker → Receive delivery, or open a material or bought component and choose its expected delivery. Receive Stock fills the quantity still due in stock units. Reduce it for a partial delivery, verify a destination or choose Unassigned, review and confirm. The receipt and plan link commit together. The preview checks the outstanding balance again under the stock lock. A reversal restores the expected amount on an active plan. Extra quantities can be received separately.

If stock was already received, open the matching Receive Stock transaction in Stock History and use Link existing receipt. This reduces the expected quantity without posting stock again. Opening balances, stock counts and manufactured batches remain separate. Existing records are never matched automatically.

Eight targeted Python checks and five receiving JavaScript checks passed. Chrome verified the 20 → 14 → 0 expected and 0 → 6 → 20 physical sequence for a material and a bought component at desktop and phone widths respectively. No real delivery or scanner was used.

### Workshop release verified · 23 December 2026

GitHub main and develop matched `653437c1e81fc505b509ee4899034d92666b7104`. Docker Hub latest and develop returned identical indexes at `sha256:c5965c85eb290e47b92bd24cb18f5ca16c2006d378a022d4f8c0b4b86cd4b3eb`. Published AMD64 and ARM64 images passed isolated setup, restart and 0036 → 0037 upgrade checks. No Unraid or live database changes.

Clean export verification passed 30 targeted Python cases and five receiving JavaScript checks. Two additional fictional glue checks reproduced and reconciled expected deliveries in pieces and millilitres. Browser results are recorded above. Release cleanup restored the Docker baseline and removed the temporary export.

## Manufactured component editor · 23 December 2026

Implemented locally. Choose a component type and enter the raw materials in the pricing run or review a sliced 3MF. Each row shows available material details. The finished part needs no colour. Each stock item still needs its own recipe quantity for costing and consumption. Existing saved part colours and brand details remain accessible under Finished part specifications.

Selecting a printed or laser-cut part suggests an available production method. Check the method and machine before saving. Manual choices and saved runs are preserved. Purchased components and raw materials retain their existing profile fields.

## Purchased component types and file attachments · 23 December 2026

Local change. All eleven purchased types have optional fields specific to the part. Choose Glue / adhesive for items such as B-7000. Container size describes one package. Purchasing and the stock unit still govern costs and quantities. Switches, packaging, purchased printed parts and laser-cut parts offer an optional colour section. Earlier details outside the new field list stay on the record while its type is unchanged. Check the warning before confirming any type change.

Purchased components and filament presets each hold up to two private PDF attachments, 10 MB each. For filament, open Edit preset to retrieve the shared files. Applying a preset leaves the files with the preset. No files are copied onto individual colours. Other materials and manufactured components have no attachment fields. These are files only, with no certification decisions or automation.

Migration 0038 adds an attachment table. Keep a verified database backup before deployment. Files count towards database and backup size. The offline development copy excludes these private files and expects an upgraded source backup. Remove attachments explicitly before deleting an unused component or archive it to retain them.

New purchased components require an explicit type. Choose Other component to enter general category and specification fields. Existing unclassified records remain editable, and previously saved general details are retained when those fields are hidden.
