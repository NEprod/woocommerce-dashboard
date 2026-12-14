# Manufacturing and BOM upgrade

## Before deployment

Use a clean checkout. Back up the SQLite database and the catalogue JSON files together while writes are stopped. Migration `0033_manufacturing` adds a component settings table and a nullable immutable run snapshot. It does not recalculate existing records. Downgrade refuses to discard populated manufacturing data. Restore the paired backup and previous application version if rollback is needed after new records have been saved. Preserve a copy of later transactions for reconciliation first.

## Setting up a component

1. In Production & Costing Settings, give each physical machine a name and exact model. Enter one or more comma-separated production methods in Category, e.g. Laser cutting, Laser engraving. Use consistent spelling. The method list comes from active machines.
2. In the component editor, select the method and pricing machine. Set the duration in minutes for a whole pricing run. Enter the quantity produced and material totals **for the whole pricing run**. A matching set such as all black parts for one angel can be one component. Enter the total weight for each colour including purge and tower. For one set, use a yield of one.
3. Leave additional allowance blank to use the BOM default. Enter 0 if no further waste allowance is needed. This applies when the BOM uses component runs. Existing manual BOMs retain their own settings.
4. Add alternative runs as needed. Enter **whole-run** minutes and material totals for each colour in the recipe units. A draft needs a machine and quantity but can omit usage and time. Only complete runs are available to plan. Use a separate equipment profile for a different process on the same machine. File references are plain text.
5. In component groups, enter the allocated minutes per run and material quantities per good component for each separate component. For one mixed plate of matching sets, use one component per set to avoid charging the plate repeatedly. Group creation does not automatically split a multi-output plate or link separate stock receipts.

## Catalogue and costing

- Existing BOMs keep manual processes until upgraded. In Production & Costing, choose **Use component runs and check for overlaps**. Check the preview and remove duplicated manual processes, including those inherited from the collection. Keep both only for genuinely independent processes. Matching equipment IDs trigger a warning and incomplete calculated cost. Different profiles or different IDs for the same physical machine require manual review.
- Direct paper or UV printing can use a production process in the editor. Enter the machine duration and optional ink cost in pounds per machine minute. Use a measured rate for the print profile. Blank means no separate ink charge. Electricity uses the equipment watts and tariff. Both follow the same batch allocation. Do not enter the same ink again as a material.
- The pricing recipe supplies the baseline cost. Alternatives never select a new retail price. The comparison uses zero opening stock and one repeated configuration per component, minimising spend across those choices. It does not combine configurations, consider current reservations or schedule machines. Whole-run spend includes surplus. Unit profit allocates only used pieces and assumes each item sells separately. Unavailable alternatives are excluded.
- Intake and collection preferences start made to order. Product checkboxes override each preference independently. Use collection restores that preference. Adaptive and seasonal preferences now feed [local demand recommendations](PRODUCTION_FILES.md). Only approved recommendations create labels. Shopify availability stays unchanged. Component stock maintenance controls existing minimum and target planning independently. Order requirements still apply.

## Recreating older components

Filter Components by **Needs recreating**. The button replaces Edit on manufactured records without a saved run. It opens a new component with the original name, category, specification, description, storage location and material choices. Copying the image is optional. Start with one piece and enter fresh quantities and time. A blank barcode generates a new one. Stock targets, history, batch settings and BOM references stay with the original.

Switch each affected BOM to the new barcode and check its pricing before retiring the original. Use View Component to archive or restore the original. Delete unused item requires confirmation and blocks references and history. Legacy recipes remain available for existing work until archived.

## Workshop

Select a component and a saved run in Create Production. Each run can store a project path, plate number and sliced file path. The [production file picker](PRODUCTION_FILES.md) stores relative links and offers optional plate import. Check the totals, estimated cost and shortages across all labels. Material availability excludes reservations. A shortage is advisory and planning does not reserve materials. Replenishment compares repeated runs of each available size, preferring least surplus, then fewer runs, then shorter machine time.

Create Production reserves labels and saves the planned run. Select another configuration to change the expected consumption. Review actual quantities, failures and optional runtime on completion. Receipts retain material valuation. Recorded minutes do not post electricity to the stock ledger. Physical stock moves only on confirmed transactions.

## Verification on 13 December 2026

The working directory contains unrelated edits and duplicate files ending in ` 2.py`. With the duplicate migrations present, Alembic reports multiple heads. None were deleted. Tests used isolated SQLite databases, temporary catalogues and source copies excluding those duplicate files. No live migration, store changes or release took place.

| Check | Result |
|---|---|
| Affected Python tests across 19 modules | 207 passed, 4 failed |
| Focused clean source run including only upgrade changes over HEAD | 34 passed across manufacturing, catalogue BOM workspace and Shopify full BOM tests |
| Migration | Existing record preservation test passed. Fresh Docker database reached 0033_manufacturing |
| Docker | Local isolated build 204c849ad09c started without networking or host mounts. Setup returned HTTP 200 |
| Chrome desktop and mobile | 3 fixture-based browser tests passed at 1440 and 390 px |
| Source checks | Reviewed the UI ledger, manifest, affected templates, recipe data, timing, order preparation, batch snapshots and costing paths. Git whitespace check passed |

Chrome exercised creating and editing a component, selecting its method and machine, adding an alternative with blank totals, opening the group editor, changing run quantities in production planning, checking inventory preferences in direct intake, and selecting stock preferences and timing in both editors. Component detail, list, costing settings and planner pages were also checked for document overflow. These were sampled states. The browser run did not exercise every save, warning, archived reference, scanner or print state. Server tests covered persistence, costing and stock movement separately.

All four failures also occurred on a separate archive of the original commit.

- `test_inventory.py` expects an edit containing a different barcode to redirect. It returned HTTP 400.
- `test_inventory.py` expects the word “immutable” from a rejected identity update. The database rejected the change with an audit requirement instead.
- `test_product_bom_options.py` for Single Variable blocked the review but did not report the expected competing replacement message.
- `test_intake_direct.py` for Single Variable reported a product requiring recovery during registration.

Do not treat Single Variable registration or the affected barcode and review paths as release-verified. Test a paired staging backup and review these failures before production deployment. The original 13 December checks predate adaptive forecasting and file imports. Automatic migration of catalogue files, mixed-output stock splitting and historical order-to-batch allocation remain outside scope.
