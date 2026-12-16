# Production files and adaptive planning

## Attach the shared folder

In Unraid add an optional **Path** named **Production Files**, with container path `/production-files`, read-only access and the Unraid host directory containing the designs. Both templates include the path for new installations. For Compose set `PRODUCTION_FILES_HOST` and use `compose.production-files.yaml` alongside `compose.yaml`. Keep the same folder structure on the Mac. The dashboard never copies, moves or modifies production files.

Under **Production & Costing Settings**, enter the actual Mac mount or synced location, for example `/Volumes/TLC/03_Print_Designs`. Selecting `3d_printer/Santa/x1.3mf` in the container then opens `/Volumes/TLC/03_Print_Designs/3d_printer/Santa/x1.3mf` on that Mac. The saved selection is relative. Existing manual references remain readable. Hidden paths, symlinks and missing files have no launch link. The share must be mounted on both systems.

## Open on Mac

Under **Main Settings → Mac production folder**, download **TLC Open Production File** and open it on the Mac. Review the action, select **Add Shortcut** and keep its name. If required, enable **Allow Running Scripts** in Shortcuts → Settings → Advanced.

Select **Choose folder on Mac** or run the shortcut directly. Choose the specific designs folder in Finder and confirm it. Paste the copied path into **Mac production folder** and save the production files and stock settings. The shortcut remembers the approved folder locally. Run it again directly to change folders. The dashboard path is shared, so use matching mount paths on each Mac.

If the first launch is from a file link, the shortcut asks for the folder before checking the file. Only open files you recognise. Other websites can invoke shortcuts too. The opener checks the resolved path and allowed extension and requests confirmation before opening. It never changes dashboard settings.

The source is [production-opener.applescript](../scripts/production-opener.applescript). After reviewing edits, run `python3 scripts/build_production_shortcut.py` on macOS to compile-check the script and sign the downloadable shortcut.

**Open on Mac** uses the default app for the file. It never sends jobs to a machine. If the shortcut is unavailable, copy the Mac path into Finder using Shift-Command-G. Apple documents the [Shortcuts URL scheme](https://support.apple.com/en-euro/guide/shortcuts-mac/apd624386f42/mac).

## Linking and estimating

- Choose a project file and optionally a sliced file for each component run. Effective BOM rows show linked component files. The order view offers the component's current available runs. Batch labels retain their planned file references, without storing file contents.
- In the collection or product BOM editor attach independent files even without stock items. Collection and local attachments are combined. Remove links at their original owner. Product links are captured when the order workflow is prepared. Existing frozen orders stay unchanged.
- **Read sliced 3MF** reads Bambu metadata for one plate. Review the machine, colour profiles, grams and time, then match inventory materials. Optional remembered matches are browser-local. A blank allowance defaults to zero on pricing import. Check any existing allowance to avoid double counting waste. Confirm output quantity manually. Alternative runs use the same material list in grams. Different parts on different plates may need separate components.
- Selecting a file does not import it. Applying a plate changes the form only. Save explicitly. When a file changes, re-read and review the plate. Illustrator files are links only. **Read project details** shows PSD/PSB pixel dimensions and colour information or LightBurn layers and shape counts. These are reference values, not machine instructions.

## Matching filament from material notes

Use the existing material **Description**. For example, `Bambu Lab PETG Basic - Black - 1kg Refill - 30105 (Hex: #000000)`. The importer reads the material type, range and HEX code. It leaves the description unchanged. Only active materials stocked in grams or kilograms are considered.

- One matching type, range and HEX gives an exact match. A unique match for type and HEX with a different or unknown range is shown as a suggestion.
- To offer a substitute colour, keep the original HEX and append `(Match Hex: #FFFFFF)` to the description. Repeat the extra tag for other colours. A primary colour takes priority over a substitute.
- If several candidates are equally suitable, select one manually. Compatible saved browser choices take priority. The importer checks the current material identity and rejects remembered matches that conflict with the type or colour in the notes.
- Check the selections and weights before applying. Stock and saved component recipes do not change during matching.

## LightBurn notes

Open Preview in LightBurn and check the runtime for the selected machine. In **File → Show Notes** add any of these example fields using the correct values for the job, then save the project.

```text
TLC Minutes=12.5
TLC Material=Birch plywood
TLC Thickness=3 mm
TLC Pieces=1
```

Use decimal minutes for the entire run. For example, 12 minutes and 30 seconds is 12.5. **Read project details** lets you apply minutes and pieces to a component run after review. Select the stock material and enter actual sheet usage separately. Material and thickness are displayed as reference information. A project without these notes can still be linked and costed manually.

## Adaptive stock

Open **Production & Operations → Adaptive Stock** to recalculate from locally imported orders. Enable a component to include its reusable demand across products, or enable a product to include its manufactured requirements. A mapped finished stock item supersedes its ingredients. Personalised products contribute only to explicitly enabled reusable components. Direct files alone never create inventory. Sales use the currently verified SKU and BOM. Unmatched lines are reported. Paid fulfilled or locally dispatched sales are counted once, including imported historical fulfilments awaiting local reconciliation. Test, refunded, redacted and cancelled orders do not count.

The defaults require three separate orders within 30 days across at least two days, and some demand within 14 days. The lower of the 14 and 30 day rates is multiplied by days of cover and rounded up. The default cap is 20 spare pieces. One shared seasonal period is configurable. Quantities include open work and reservations without deducting the same requirement twice. Resolve immediate shortages in Replenishment first. Existing labels count towards supply. When estimates are complete, compare whole-run cost, then surplus, runs and machine time. The cap and 40-run limit apply. Material shortages are advisory. Only explicit approval creates labels. Nothing here updates Shopify or moves physical stock.
