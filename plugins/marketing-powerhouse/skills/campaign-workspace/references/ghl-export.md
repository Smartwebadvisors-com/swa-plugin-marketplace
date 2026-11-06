# HighLevel Social Planner handoff
Checked 2026-11-01 against official HighLevel documentation:
- https://help.gohighlevel.com/support/solutions/articles/155000005411-prerequisite-for-bulk-csv-basic-and-advance-csv
- https://help.gohighlevel.com/support/solutions/articles/155000005542-social-planner-advanced-csv-for-bulk-scheduling
- Basic sample retrieved from https://storage.googleapis.com/highlevel-staging.appspot.com/social-media-posting/CSV%20Import%20Sample%20-%20CSV%20Import%20Sample.csv
Refresh the official sample when actual import behavior differs or a later platform change is relevant. The exporter deliberately supports basic feed posts only. Advanced posts, reels, stories, carousels, thumbnails and platform-specific controls require current templates and a separate validation path; never silently flatten these into basic feed posts.

## Exact basic headers
postAtSpecificTime (YYYY-MM-DD HH:mm:ss), content, link (OGmetaUrl), imageUrls, gifUrl, videoUrls
Keep these headers; use csv.DictWriter so quotes, commas and caption newlines survive. Use UTF-8. A blank schedule imports as a draft according to HighLevel's documentation. Default draft export blanks all dates even if proposed dates are in the campaign record.

## Media and links
Use real directly accessible HTTPS media URLs, not sandbox links, computer file paths, Library viewer links, or Drive sharing pages. Verify actual retrieval, type and dimensions before calling media ready. Offline validation checks syntax only. Until retrieval succeeds, flag media accessibility as unverified. An image filename by itself cannot attach an image through CSV.
If files exist but URLs are unavailable, export text drafts and a checklist mapping item_id/post_id to filenames and the exact CSV file/spreadsheet row. Deliver the actual available separate media files alongside the handoff when requested, using stable matching filenames. Explain that images must be uploaded and attached or their URLs supplied before publishing. If no required media file or URL exists, label it missing, not generated. Never invent URLs or claim upload success.
For this initial exporter use at most one image, one video or one GIF per item; do not mix types. Destination links are appended once to caption text, with link (OGmetaUrl) blank, to avoid the documented link/media interaction. UTM parameters belong on the destination URL; there are no extra UTM CSV columns.

## Channels, tracking and schedules
Use one platform per CSV so captions and utm_source remain platform-specific. Split into <=90 rows. For now the bundled exporter supports Facebook and LinkedIn basic feed handoffs; other channels are delivered in a manual checklist. Alignable must not be represented as connected to GHL.
Use a stable post_id across variants and distinct item_id per variant. Preserve existing non-UTM query parameters and URL fragments; replace only the four configured UTM fields. Do not append an untracked destination to the caption before export; the exporter adds the final tracked URL. Check the final CTA and URL against the approved active brand.
Scheduled export requires editorial review, actual recorded copy approval, a confirmed destination timezone, and an offset-bearing scheduled_at for every supported item. Convert timestamps to that timezone and require a future buffer. Reject DST-ambiguous local times because the CSV cannot encode their offset reliably. Recheck dates immediately before import; exporting is not scheduling authorization.

## Review and import
Inspect captions/media/links and actual current platform limits; do not silently truncate. Verify the exact location and social accounts in GHL. Import a small draft batch first when a supported sandbox is available, inspect GHL processing errors and returned drafts, and only then proceed within authorized scope. Do not run production tests or send content merely to validate the plugin.
Report stages separately: files generated; offline checks passed; media retrieval checked or unverified; GHL import tested or untested; scheduling/publishing executed or not executed. A passing file check proves only the first two stages.
