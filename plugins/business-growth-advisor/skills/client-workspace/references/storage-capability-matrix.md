# Storage capability matrix and evidence requirements

Use this matrix before stating that a client record was saved, persisted, or resumed. Do not confuse the GitHub plugin source repository with a customer-record database.

| Mechanism | What it establishes | What it does not establish | Evidence required |
| --- | --- | --- | --- |
| Local runtime JSON file | Saved within a specific execution filesystem | Access after the container/session ends | Exact path, successful write/read and environment |
| Downloaded canonical JSON export | Portable record can be re-imported in a future conversation | Automatic retrieval by client ID or server-side database | Downloadable artifact and schema/identity checks |
| ChatGPT conversation attachment | File was provided to this conversation | Plugin-managed persistence or future automatic lookup | Attachment/file reference and successful import |
| ChatGPT Library file | User-controlled stored file can be accessed where supported | Automatic plugin database indexing or cross-client permissions | Confirmed Library reference, read permissions and re-import |
| Connected provider storage/database | Durable record retrievable through that provider | Storage in other providers or automatic backups | Provider, record ID, successful write/read, version and access policy |
| GitHub plugin repository | Versioned source code and test evidence | Storage of client consulting records | Commit/PR and CI run |

## Required save/resume disclosure

For every client handoff, state:
1. **Where saved**: provider name or exact local path, or portable export only.
2. **What was saved**: client ID, schema version, record version, report and source status.
3. **How to reopen**: attach/re-import JSON in a new conversation, or provider lookup only if actually configured and tested.
4. **What is not verified**: persistence, cross-session access, isolation, backups or access controls as applicable.
5. **What changed**: compare the original and resumed record, identify any field loss, and never silently reset version or replace unknowns with zero.

## Synthetic acceptance evidence

The `qa-landscaping-001` synthetic record was successfully exported and recovered from an uploaded JSON file, with matching client ID, schema v2, 20 inquiries, 8 bookings, 12 unresolved, 40% observed booking rate and priorities P1–P3. That demonstrates **portable file-based recovery**. It does **not** demonstrate a plugin-managed database. The source record's `provider_storage` was pending.

The local two-client isolation regression passed in GitHub Actions on commit `12e52cc`, run `44336674619`. That tests the local implementation, not a remote provider's permission model.

Do not place real client records or secrets in the plugin's source repository. Use a supported, authorized private provider for durable records, with version conflict handling, access controls and retention policy before describing managed persistence as available.
