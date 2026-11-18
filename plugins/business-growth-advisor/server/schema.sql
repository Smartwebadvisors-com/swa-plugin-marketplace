CREATE TABLE IF NOT EXISTS client_records (
 workspace_id text NOT NULL,
 client_id text NOT NULL,
 record_version integer NOT NULL CHECK (record_version >= 1),
 payload jsonb NOT NULL,
 created_at timestamptz NOT NULL DEFAULT now(),
 updated_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(workspace_id,client_id)
);
CREATE TABLE IF NOT EXISTS client_audit (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 workspace_id text NOT NULL,
 client_id text NOT NULL,
 actor_id text NOT NULL,
 operation text NOT NULL,
 old_version integer,
 new_version integer NOT NULL,
 created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS client_audit_lookup ON client_audit(workspace_id,client_id,id);
