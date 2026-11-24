# Strategic reports API

Business Growth Advisor 0.8.0 keeps schema-v2 client records as the parent. The strategic document uses its own [version 1 schema](../skills/client-workspace/scripts/bga_runtime/strategic-report.schema.json). An existing record remains readable before and after the additive migration. Multiple plans can belong to one client. Each revision captures the version, approval state, operation, actor, timestamp, source version where applicable and the original report, including its citations.

## Requests

All endpoints are under `/v1/clients/{client_id}/strategic-plans`. Use a staging Auth0 bearer token with the API audience and trusted `workspace_id` claim. Read requests require `read:clients`. Create, update and restore require `write:clients`. Approving requires the separately granted `approve:strategic-reports` scope. Use the configured Auth0 access flow and keep tokens out of shell arguments, URLs, files and logs.

| Method and suffix | Result |
| --- | --- |
| `GET /` (base path, without trailing slash) | Latest metadata for each plan. Optional `limit` and `offset`. |
| `POST /` (base path, without trailing slash) | Create version 1 as a draft. Request body is the strategic report JSON. An optional UUID `Idempotency-Key` makes retries from the same actor and unchanged payload return the same initial revision. |
| `GET /{plan_id}` | Load the latest full revision. Add `?version=N` to retrieve a historical version. |
| `GET /{plan_id}/history` | List revision audit metadata newest first. Optional `limit` and `offset`. |
| `PUT /{plan_id}` | Append a draft from a replacement document. |
| `POST /{plan_id}/approve` | Append an approved copy of the current draft. |
| `POST /{plan_id}/restore/{source_version}` | Append an earlier document as a new draft. |
| `GET /{plan_id}/export` | Download a revision. Set `format=json\|pdf\|markdown`, `kind`, `edition=leadership\|consultant`, and optionally `version=N`. |
| `GET /{plan_id}/marketing-handoff` | Export Marketing Powerhouse JSON from an approved revision with at least one segment and a marketing priority. The latest revision is the default. Add `?version=N` for an explicitly selected historical approval. |

Send the latest observed integer `If-Match` with update, approve and restore. A stale version returns 409. Reload before retrying. Approval is specific to a revision. Editing or restoring creates a draft that needs its own approval. Workspace identity comes from the token. Requests for another workspace's plan return 404.

Use `combined`, `business_model_canvas`, `value_proposition_canvas`, `customer_profile`, `value_map`, `customer_scoring`, `validation_plan`, `recommendations` or `marketing` as the export kind. The combined consultant JSON is the portable source for import. Other JSON exports represent the selected report as titled sections and entries. Reimport creates a draft under the matching existing client. An exported document carries report content. Revision history and approval provenance remain in the database backup. PDF exports include a single-page leadership edition and a complete consultant edition. The PDF uses a typographic Smart Web Advisors header and standard fonts. Verify glyph coverage for client text that requires a different script before distribution.

## Migration, recovery and rollback

1. Confirm the dedicated staging database and approved `main` commit. Take an encrypted backup. Restore it to a disposable database first and confirm that representative existing client records open.
2. Have the database administrator apply [001_strategic_reports.sql](migrations/001_strategic_reports.sql) with `psql -v ON_ERROR_STOP=1`. A fresh installation applies [schema.sql](schema.sql) first. Run the migration again if needed. It is transactional and additive.
3. As database owner, grant the configured BGA API role `SELECT, INSERT` on `strategic_report_versions`. Keep ownership, update, truncate and delete privileges with the administrator. Preserve the existing role's client table permissions. Verify both the grants and the service identity.
4. Review the updated requirements file and refresh the dedicated staging venv. Record the requirements blob through the existing [restricted staging runbook](../deploy/README.md). Configure `approve:strategic-reports` according to the Auth0 API's permission policy and grant it only to designated reviewers. Verify the claim with a real authorized Auth0 access token.
5. Through the restricted staging process, verify the loopback health check. Use two synthetic accounts in separate workspaces to exercise create, read, approval, latest and historical exports, cross-workspace denial and report restoration. Confirm a regular writer cannot approve. Take and restore an encrypted backup to a disposable database and verify the original report, history, approval audit and evidence.

For code rollback, stop staging and deploy a reviewed revert commit on `main` through the existing fast-forward process. Restore the prior requirements/venv marker if required. The pre-development reference is `024a15175be5db1b744f23960f4b9bcf46f5dddf`. Keep the additive table and its history in place when reverting application code. To recover missing report data, use a tested backup in an isolated database first and validate the selected workspace and revision before any administrative recovery into staging.

## Marketing Powerhouse

The handoff carries client identity, the approved plan and version, segments, value propositions, positioning, offers, objectives, priorities, constraints, metrics and relevant evidence. A revision approval authorizes use of the plan and preserves the recorded classification of its claims. Supply the exported brief to the correct Marketing Powerhouse brand workspace for manual review. The receiving strategy skill documents the review procedure. The marketplace contains no BGA-to-Marketing Powerhouse transfer or authenticated cross-plugin storage connector.
