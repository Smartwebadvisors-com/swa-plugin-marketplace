# Business Growth Advisor — Phase 2 release gates

Status: NOT production ready. No production API activation authorized by this document.

## Evidence already obtained
- Disposable PostgreSQL CI tests passed (reported by operator).
- On Hostinger, synthetic CRUD, version conflicts, audit and cross-workspace isolation passed.
- Hostinger integration reported PASS; synthetic client rows and audit entries were rolled back.
- API was inactive at the time of the reported integration check.
- Restricted GitHub runner has read-only access to sanitized reports, not credentials.

## Gate A — real Auth0 token and tenant authorization (NOT VERIFIED)
1. Administrator configures an Auth0 API audience, application, and server-side trusted workspace assignment.
2. Validate an actual Auth0-issued RS256 access token with expected issuer, audience, expiry, subject, and workspace claim.
3. Prove workspace_id is derived from a trusted server-side assignment; do not trust a client-editable user metadata field or request body.
4. With two independently issued test identities/workspaces, verify same-client-ID isolation for create/get/update/history through HTTP.
5. Verify expired, wrong audience, missing workspace, and tampered tokens are denied.
6. Do not paste access tokens, refresh tokens, client secrets, or private keys into GitHub issues, Actions logs, or chat.
Pass evidence: sanitized results and redacted configuration metadata only.

## Gate B — restore (NOT VERIFIED)
1. Administrator chooses a disposable PostgreSQL database with an explicitly different name from bga_clients and trendsignal.
2. Make a consistent encrypted backup, transfer to approved off-host storage, and verify retention/access controls.
3. Restore into the disposable database, never overwrite bga_clients or another existing database.
4. Compare schema, representative row counts and data integrity without publishing client records.
5. Verify restore time, recovery point and documented recovery procedure.
6. Remove temporary restore database after verification and retain sanitized evidence.
Note: pg_restore -l archive inspection alone is NOT a restore test.

## Gate C — HTTPS API staging (NOT VERIFIED)
1. Review systemd unit, environment-file permissions and least-privilege service account.
2. Stage service on 127.0.0.1:8765 only after gates A and B; do not expose it publicly.
3. Configure dedicated HTTPS reverse-proxy hostname, certificates, request-size limits, timeouts, rate limits and access logs with token redaction.
4. Validate health, authenticated CRUD, unauthorized denial, cross-workspace denial and restart behavior over HTTPS.
5. Confirm existing apps on ports 3000, 3002 and 3003 and the trendsignal database are unchanged.
6. Require separate explicit approval before production activation.

## Gate D — consulting dashboard (NOT STARTED)
- Auth0 login/logout and session expiry.
- Workspace-scoped client list, create, open and update.
- Import/export canonical schema-v2 JSON, retaining all three priorities, owners, dates, metrics and stop conditions.
- Optimistic version conflict UX and append-only decision history.
- Assessment intake, three-priority 30-day plan, reviews, audit timeline and export.
- Human-readable errors, accessibility and end-to-end test with two separate workspaces.
- No claim of persistent client storage until live API and dashboard tests pass.

## Operational rules
- Never put privileged DB credentials into GitHub Actions or allow the runner to run sudo.
- Never execute mutable repository checkout code as root without a separate administrator review.
- Use synthetic records for tests, protect actual client records, and do not claim rollbacks reverse sequence counters.
- A green CI check or sanitized PASS report does not authorize production launch.
