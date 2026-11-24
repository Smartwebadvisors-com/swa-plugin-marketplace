-- CI only. Add strategic revisions to the pre-migration client before pg_dump.
INSERT INTO strategic_report_versions
 (workspace_id, client_id, plan_id, version, status, operation, actor_id, payload)
VALUES ('synthetic-backup-workspace', 'synthetic-restore-check', '32aa3f7b-3675-41bb-8206-d63908d98d37',
        1, 'draft', 'create', 'synthetic-author',
        '{"schema_version":1,"client_id":"synthetic-restore-check","business_name":"Backup Test","evidence":[{"id":"baseline","statement":"Collection pending","classification":"unknown"}]}');
INSERT INTO strategic_report_versions
 (workspace_id, client_id, plan_id, version, status, operation, actor_id, payload, source_version)
SELECT workspace_id, client_id, plan_id, 2, 'approved', 'approve', 'synthetic-reviewer', payload, version
FROM strategic_report_versions
WHERE workspace_id='synthetic-backup-workspace' AND client_id='synthetic-restore-check' AND version=1;
