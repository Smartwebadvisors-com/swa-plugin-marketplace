-- Apply as the staging database owner after taking a verified backup.
BEGIN;
CREATE TABLE IF NOT EXISTS strategic_report_versions (
 workspace_id text NOT NULL,
 client_id text NOT NULL,
 plan_id uuid NOT NULL,
 version integer NOT NULL CHECK (version >= 1),
 status text NOT NULL CHECK (status IN ('draft', 'approved')),
 operation text NOT NULL CHECK (operation IN ('create', 'update', 'approve', 'restore')),
 actor_id text NOT NULL,
 created_at timestamptz NOT NULL DEFAULT now(),
 source_version integer,
 payload jsonb NOT NULL CHECK (jsonb_typeof(payload) = 'object'),
 PRIMARY KEY (workspace_id, client_id, plan_id, version),
 FOREIGN KEY (workspace_id, client_id) REFERENCES client_records(workspace_id, client_id),
 FOREIGN KEY (workspace_id, client_id, plan_id, source_version)
   REFERENCES strategic_report_versions(workspace_id, client_id, plan_id, version),
 CHECK ((status = 'approved') = (operation = 'approve')),
 CHECK ((operation = 'create') = (version = 1)),
 CHECK ((operation IN ('approve', 'restore')) = (source_version IS NOT NULL)),
 CHECK (source_version IS NULL OR source_version < version)
);
COMMIT;
