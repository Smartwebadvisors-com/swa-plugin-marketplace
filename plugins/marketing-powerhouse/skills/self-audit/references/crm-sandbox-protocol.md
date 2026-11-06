# CRM isolated sandbox protocol
Purpose: prove authorized create/read/update/delete operations without touching production.
Preconditions: sandbox account explicitly identified, operator authorization, least-privilege test credentials, fake synthetic contacts only, unique run prefix, snapshot/cleanup plan and rollback owner. Without all prerequisites mark BLOCKED; do not simulate a successful run.
Sequence: confirm sandbox identity -> create synthetic contact -> read back and compare ID/fields -> update safe test field -> read back -> delete test contact -> confirm deletion -> log sanitized receipts and timestamps.
Stop immediately if account identity is uncertain, production data is visible unexpectedly, permission scope exceeds authorization, or cleanup fails. Never send real messages, create live automations, publish campaigns, or incur billable events during testing.
Pass only when each requested operation and cleanup have independently observable receipts. Otherwise partial/failed/blocked with reason.
