-- CI only. Assert restored schema-v2 client and strategic revision provenance.
DO $$
BEGIN
 IF NOT EXISTS (
   SELECT 1 FROM client_records
   WHERE workspace_id='synthetic-backup-workspace' AND client_id='synthetic-restore-check'
     AND payload->'profile'->>'business_name'='Backup Test' AND record_version=1
 ) THEN
   RAISE EXCEPTION 'Existing client record was not recovered';
 END IF;
 IF NOT EXISTS (
   SELECT 1 FROM strategic_report_versions approved
   JOIN strategic_report_versions draft
   ON (approved.workspace_id, approved.client_id, approved.plan_id, approved.source_version)
      = (draft.workspace_id, draft.client_id, draft.plan_id, draft.version)
   WHERE approved.workspace_id='synthetic-backup-workspace' AND approved.client_id='synthetic-restore-check'
     AND approved.version=2 AND approved.status='approved' AND approved.operation='approve'
     AND approved.actor_id='synthetic-reviewer' AND approved.payload=draft.payload
     AND approved.payload #>> '{evidence,0,id}'='baseline' AND draft.operation='create'
 ) THEN
   RAISE EXCEPTION 'Strategic report revisions, audit or evidence were not recovered';
 END IF;
END $$;
