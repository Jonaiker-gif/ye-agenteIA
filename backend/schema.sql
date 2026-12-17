-- Private schema: never add `ye` to Supabase's exposed Data API schemas.
CREATE SCHEMA IF NOT EXISTS extensions;
CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions;
CREATE SCHEMA IF NOT EXISTS ye;
REVOKE ALL ON SCHEMA ye FROM PUBLIC, anon, authenticated;
CREATE TABLE IF NOT EXISTS ye.conversations (
    session_id uuid PRIMARY KEY,
    user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE RESTRICT,
    session_name text NOT NULL DEFAULT 'Nueva conversación',
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS conversations_owner_date ON ye.conversations(user_id, updated_at DESC);
ALTER TABLE ye.conversations ENABLE ROW LEVEL SECURITY;
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies
        WHERE schemaname='ye' AND tablename='conversations' AND policyname='own_conversations'
    ) THEN
        CREATE POLICY own_conversations ON ye.conversations TO authenticated
            USING ((SELECT auth.uid()) = user_id) WITH CHECK ((SELECT auth.uid()) = user_id);
    END IF;
END;
$$;
CREATE TABLE IF NOT EXISTS ye.documents (
    id text PRIMARY KEY,
    document_path text NOT NULL,
    content text NOT NULL,
    source text NOT NULL,
    page integer,
    embedding_model text NOT NULL,
    embedding extensions.vector(768) NOT NULL
);
CREATE INDEX IF NOT EXISTS documents_vector ON ye.documents USING hnsw (embedding extensions.vector_cosine_ops);
ALTER TABLE ye.documents ENABLE ROW LEVEL SECURITY;
CREATE TABLE IF NOT EXISTS ye.daily_usage (
    user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE RESTRICT,
    day date NOT NULL,
    messages integer NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, day)
);
ALTER TABLE ye.daily_usage ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON ALL TABLES IN SCHEMA ye FROM PUBLIC, anon, authenticated;
ALTER DEFAULT PRIVILEGES IN SCHEMA ye REVOKE ALL ON TABLES FROM PUBLIC, anon, authenticated;
