# Canonical client record — schema v2

The authoritative contract and JSON operations are in ../scripts/bga_runtime/README.md. Runtime validation is in ../scripts/bga_runtime/record_schema.py and the machine-readable contract is ../scripts/bga_runtime/client-record.schema.json.

Preserve client_id, local version, created_at/updated_at and append-only decisions. Profile includes business identity/model, territory, goal, period/currency, constraints and presentation mode. Sections: intake; evidence; sources; assumptions; diagnosis; recommendations; calculations; metrics; actions; experiments; market_research; meeting; plan; report_sections; extensions; next_review. Recommendations/calculations are now persistable sections, not renderer-only additions.

Unknown business inputs are allowed, kept explicit and reported by readiness. Structural validity is not business verification. Duplicate nonblank IDs in key sections fail. Nonfinite JSON values, mixed identity and invalid versions fail. Every recommendation should state evidence level/rationale and what would change it; detailed missing fields remain visible. Metrics specify name/definition/unit/source/period/baseline/target/actual; zero is not missing.

Legacy v1 records normalize to v2 in memory, preserving values/history and the existing local counter. A guarded write stores v2 and increments that counter. Do not recreate historical records as new files with version 1. Optional scripts/client_records.py still supports create/read/update against an explicit external local directory: updates require --expected-version N, only allowed sections can change, and decision appends rather than replacing history. Locks, private files, containment and atomic replacement remain. Never automatically remove a stale lock.

A local record is not a provider-saved record. Keep the actual durable file ID/version/link separately in the host handoff, using provider guards as well as local guards. Use available host materialization to restore, and preserve the same durable identity on replacement.
