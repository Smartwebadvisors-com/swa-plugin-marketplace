# Business Growth Advisor: persistent storage implementation plan

Status: design/proposed; no hosted database or live API is provisioned by this change.

## Objective
Allow an authenticated, authorized workspace user to save and reopen a canonical schema-v2 client record by client ID in a new conversation. Do not store client data in this GitHub repository.

## Recommended deployment
Use the existing Hostinger VPS (subject to access verification) to host a small HTTPS API and PostgreSQL database. Deploy application code through CI only after review; store database credentials in a secret manager or host environment, never in Git. Back up encrypted database snapshots with tested restore and defined retention.

## Tenant-safe record contract
- Primary key: (workspace_id, client_id); both supplied workspace identity and user identity MUST be derived from verified server-side authentication, not a user-controlled request body.
- Fields: workspace_id, client_id, schema_version=2, record_version, payload JSONB, created_at, updated_at, created_by, updated_by.
- Immutable append-only audit table: workspace_id, client_id, actor_id, operation, old_version, new_version, timestamp, request_id.
- Enforce unique (workspace_id, client_id); prevent duplicates and cross-tenant reads.
- Validate canonical schema v2 and matching client_id before write. Preserve unknowns as null and all prior sections and decisions.

## API contract (proposed)
- POST /v1/clients: create; returns 201 and version 1, or 409 duplicate.
- GET /v1/clients/{client_id}: authorized workspace lookup; 404 when not found or not accessible.
- PUT /v1/clients/{client_id}: requires If-Match with observed record version; transactionally update if matching, else 409 conflict. Never silently overwrite.
- GET /v1/clients/{client_id}/history: authorized audit history.
- GET /health: service liveness; no sensitive record details.

Every endpoint requires authenticated user, workspace authorization, rate limiting, structured logs without client payloads, and HTTPS. A plugin tool/connector must be configured to call these endpoints; a GitHub repository alone does not connect ChatGPT to the API.

## Acceptance gates
1. Confirm VPS and database access, backups and authorized identity provider.
2. Deploy to staging with synthetic records only.
3. Create qa-landscaping-001 once, reject duplicate, retrieve unchanged canonical v2 record.
4. Check 20 inquiries, 8 booked jobs, 12 unresolved, 40% booking rate and P1/P2/P3 with owner, dates, metrics, stop conditions.
5. Update with observed version, reject stale version; preserve unrelated sections and append-only history.
6. Verify workspace B cannot read/update workspace A records, including guessed client IDs.
7. Test backup/restore and secret rotation.
8. Connect authenticated plugin tool and demonstrate new-conversation lookup by ID without JSON upload.
9. Record test evidence, deployment version and provider location. Only then label persistence verified.

## Explicit limitations
This document does not implement or deploy the API, database, authentication or plugin connector. No production or real-client records were migrated. Existing portable JSON export remains the recovery fallback until all gates pass.
