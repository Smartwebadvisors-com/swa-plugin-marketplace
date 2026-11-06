# Portable client campaign record
Keep one client per record. Use assets/campaign-record.template.json through ../SKILL.md, or the initializer, then replace only known fields. The bundled validator enforces structural and handoff fields, not factual truth or legal approval.

## Fields
- schema_version: 1.0; client_id and campaign_id: stable lowercase identifiers; record_version: increment for real saved changes; updated_at: actual ISO timestamp from successful save.
- brand_profile_ref: exact accessible approved profile reference and version when available; do not substitute another client's record. Unknown fields stay empty and provisional.
- objective, audience: use a status of hypothesis or confirmed with source refs. Do not infer observed buyers from a proposed persona.
- offer: actual offer, known exclusions, verified proof refs; cta: wording and destination. These support review; they do not automatically populate posts.
- timezone: destination account's confirmed IANA timezone for scheduled export; timezone_confirmed: false until verified. Do not substitute the execution server's timezone.
- tracking: utm_medium and utm_campaign. Each item owns its platform-specific source and post-level utm_content. Never change approved campaign naming silently.
- items: item_id, post_id, client_id, platform, content, angle, destination_url, tracking_enabled, utm_source, utm_content, scheduled_at, editorial_status, approval_status, media_required, media, source_refs.
- editorial_status: draft or reviewed; approval_status: pending or approved. These are recorded assertions requiring actual review evidence; scripts cannot confer approval.
- media: kind (image/video/gif), filename, url, client_id. Keep private/local filenames separate from importer URLs. No credentials or personal customer details.
- history_refs: actual retrieved prior records; performance: source, period, timezone, metric definitions and data, attribution and limitations; change_log: actual version changes, evidence and reviewer.

## Continuity and storage
Retrieve the current record before revision, keep an immutable previous version where practical, and save a new version only after verifying no newer source version supersedes it. For conflicts compare versions and reconcile rather than silently overwrite. Store reusable deliverables through the available persistent file system, never claim chat memory is a database. Do not create a new Site or database without a separate user request.

## Validation limits
Offline validation catches client mismatches, duplicate item IDs, blank copy, invalid URLs, unreviewed copy, placeholders, malformed schedules and media combinations. URLs passing validation have not been fetched. Names and identities can still be wrong despite a passing client_id; visually and semantically inspect actual assets and approved brand references. Missing media URLs are reported for manual attachment and block automated media readiness, not useful text drafts.
