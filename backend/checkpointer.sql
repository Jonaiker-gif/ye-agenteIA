-- Provision once as the project administrator, before starting the app.
-- Matches langgraph-checkpoint-postgres 3.3.0, migrations 0..9, final schema.
-- No rows, policies or existing constraints are removed.
CREATE TABLE IF NOT EXISTS ye.checkpoint_migrations (v integer PRIMARY KEY);
CREATE TABLE IF NOT EXISTS ye.checkpoints (
    thread_id text NOT NULL,
    checkpoint_ns text NOT NULL DEFAULT '',
    checkpoint_id text NOT NULL,
    parent_checkpoint_id text,
    type text,
    checkpoint jsonb NOT NULL,
    metadata jsonb NOT NULL DEFAULT '{}',
    PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id)
);
CREATE TABLE IF NOT EXISTS ye.checkpoint_blobs (
    thread_id text NOT NULL,
    checkpoint_ns text NOT NULL DEFAULT '',
    channel text NOT NULL,
    version text NOT NULL,
    type text NOT NULL,
    blob bytea,
    PRIMARY KEY (thread_id, checkpoint_ns, channel, version)
);
CREATE TABLE IF NOT EXISTS ye.checkpoint_writes (
    thread_id text NOT NULL,
    checkpoint_ns text NOT NULL DEFAULT '',
    checkpoint_id text NOT NULL,
    task_id text NOT NULL,
    idx integer NOT NULL,
    channel text NOT NULL,
    type text,
    blob bytea NOT NULL,
    task_path text NOT NULL DEFAULT '',
    PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id, task_id, idx)
);
CREATE INDEX IF NOT EXISTS checkpoints_thread_id_idx ON ye.checkpoints(thread_id);
CREATE INDEX IF NOT EXISTS checkpoint_blobs_thread_id_idx ON ye.checkpoint_blobs(thread_id);
CREATE INDEX IF NOT EXISTS checkpoint_writes_thread_id_idx ON ye.checkpoint_writes(thread_id);
INSERT INTO ye.checkpoint_migrations(v)
SELECT generate_series(0, 9) ON CONFLICT DO NOTHING;
ALTER TABLE ye.checkpoint_migrations ENABLE ROW LEVEL SECURITY;
ALTER TABLE ye.checkpoints ENABLE ROW LEVEL SECURITY;
ALTER TABLE ye.checkpoint_blobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE ye.checkpoint_writes ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON ye.checkpoint_migrations, ye.checkpoints, ye.checkpoint_blobs,
    ye.checkpoint_writes FROM PUBLIC, anon, authenticated;
