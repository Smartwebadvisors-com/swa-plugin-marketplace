---
name: client-workspace
description: Create, resume and update isolated Business Growth Advisor client records with source provenance, decision history, action tracking, version conflicts and reliable save/resume handoffs.
---

# Client continuity
Read ../business-consulting/references/operating-rules.md once and references/record-contract.md. Use the canonical schema and operations in scripts/bga_runtime/README.md. The same record carries intake, sources, assumptions, recommendations, calculations, metrics, plans, decisions and reports. Schema-v1 reads migrate in memory without discarding known content/history; never reset an existing client's version.

## Resume and update
Retrieve the active client's latest known durable file/version through available host storage, then materialize it for runtime work if needed. A local file is not automatically durable. Use the supported provider workflow to preserve identity and version guards. If storage is unavailable, return the complete portable record and state the specific limitation.

Use the runtime resume operation for an existing local record. Validate identity, sources/periods and recent decisions. Draft changes preserve unrelated sections and append decisions with reasons/evidence. Runtime save requires create=true only for a genuinely new record; updates require the observed local version. Provider versions and local versions are separate. On conflict read current data and reconcile, never force overwrite. Local record scripts remain available for compatibility with the expanded shared schema.

Keep records outside plugin source and never package actual client data. Restore existing durable records through host materialization rather than recreate them as version 1. Imported evidence remains reported/unreviewed until actually reconciled; calculated output does not validate its inputs.

## Handoff
Give current record/version and successful durable link when available; changes actually made; next three actions; missing evidence; and review timing. Distinguish report generation, local saving, durable saving, reminders and external actions. Mark completion only with actual evidence. Reports must use the same updated record rather than a divergent copy.

## Persistence truth and portable recovery

Use references/storage-capability-matrix.md to classify the actual storage capability before promising continuity. A downloadable JSON record, a ChatGPT conversation attachment, a Library file, a plugin-managed remote database, and a local runtime file are **different storage mechanisms**. Do not imply one exists because another exists.

For file-based recovery, return the exported canonical JSON and explain how to upload it in a new conversation; report whether the resumed content came from that upload. Record client ID, schema version, record version and file identity; compare all material fields and identify changes. If provider persistence is not configured and successfully verified, state **plugin-managed persistence not verified/unavailable**. Never claim an automatic cross-conversation lookup by client ID alone.
