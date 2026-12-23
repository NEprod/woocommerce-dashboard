# Homepage Hero review · 23 December 2026

## Where we stopped

Tools → Hero Campaigns is an administrator workspace. The local planner can select and stage a version. The published dashboard still needs a separate release before these additions are available there.

The [11 December record](UI_CONSISTENCY_PLAN.md) reports eight Shopify definitions and empty values then. Current values, theme bindings, uploaded artwork and the active theme are unverified. No live access was used during this review. Do not rerun setup based on missing local receipts alone.

The existing editor already covered desktop and mobile artwork, alt text, calls to action, recurring occasions, two or four week launches, a fallback, rotation, upload receipts and a theme field map. The 24-hour simulator remains useful for checking every change between monthly calendar samples.

## Planning decisions

| Request | Local result | Review before going live |
|---|---|---|
| Monthly calendar | Each day shows London noon, eligible banners, waiting campaigns and gaps. Choose the day for a rehearsal. | Check the actual launch time in the simulator. |
| Drag scheduling | Drag a launch or one-off promotion, or use the move form on touch or keyboard. Confirm the date. Duration is preserved. | Annual dates and approved occasions stay in the editor. |
| Multiple banners | Equal slots at 15, 30 or 60 minutes. Priority banners take all slots while eligible. The fallback covers gaps. | Decide whether the storefront should rotate or show just one banner. No scheduler runs against Shopify. |
| Product launches | Use New release for two or four weeks, Promotion for 1–366 inclusive days. | Check the product will be public when the campaign starts. |
| Product and collection links | Build the button path from a handle or enter the destination directly. | Verify the public domain, full URL and actual destination. No catalogue sync or guessed handle. |
| Announcement bars | Preview campaign-specific text, optional remaining time and separate image focus on desktop and mobile. | These options go beyond the eight fields. Check the theme's existing bar, accessibility and controls before choosing a design. |
| Warnings | Check the next 30 days, uncovered time, image descriptions and missing files. Rehearsal checks image hashes and dimensions. | Inspect actual crops and contrast. A local image may still need a verified public file. |
| Next-year copies | A paused copy gets a new identity. Fixed annual windows become single promotions. Leap day starts clamp to 28 February when necessary. Moving dates need fresh approval. | Check overlaps with the original recurring campaign. Confirm school dates with the council or school. |
| Future preview | Storefront rehearsal shows a representative layout at a chosen London time. Ambiguous and missing clock-change times are rejected. | Compare with the actual unpublished theme. |
| Restore | Stage two versions, then restore the previous local Hero in one click. This swaps snapshots and leaves the schedule alone. | Live recovery needs an independently captured storefront baseline and a separately approved restore. |

## First pilot together

1. **Read only.** Confirm shop ID and domain, active theme name and ID, and current Hero section and announcement settings. Inspect all eight shop definitions and values under `tlc_hero`. Capture desktop_image, mobile_image, eyebrow, heading, body, cta_label, cta_url and image_alt, including absent values and retained file IDs. Record what the storefront looks like now. Stop on unexpected content or identity.
2. **Agree a fallback and one example.** Choose a covered date, review desktop and phone, then stage locally. Preserve the instance Hero folder, originals and preparation receipts. Keep upload-on-save off or choose Save without uploading artwork. Check each blank separately, especially the mobile fallback.
3. **Agree on theme isolation.** After approval, duplicate the current theme and identify how its Hero reads data. Shop fields are shared across themes. Use isolated sample content or a review store until every live consumer is known. Keep the existing theme available for rollback.
4. **Review Files separately.** Uploading can make artwork public. Obtain approval before uploading. Reuse matching campaign, role and hash receipts. Reconcile uncertain creation before retrying. Check staged files reads definitions and retained IDs including previously ready files. It cannot establish live values or theme bindings.
5. **Rehearse and stop.** On the agreed isolated target, check crops, keyboard navigation, headings, contrast, CTA, mobile fallback, announcement conflicts, expiry and rollback. Restore the baseline and verify it. A theme switch alone cannot restore shared shop values.
6. **Separate publishing decision.** Recheck the baseline for intervening edits. Agree the exact changes, rollback owner and timing. A future live writer needs change detection, explicit approval, readback and recovery of the prior values including absent fields. Leave automation for a later decision after a successful manual pilot.

## Evidence

Hero-only server and service tests use disposable storage and a fake Shopify adapter. Desktop and mobile Chrome runs use fictional campaigns at 1440 and 390 pixels. These checks cover the local UI, permissions, date handling, priority, staging, restoration, shop mismatch, missing IDs, readback and upload consent. Physical devices, actual store settings, real file availability and theme rendering remain unverified.
