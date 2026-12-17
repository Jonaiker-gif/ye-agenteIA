-- Administrator-only provisioning. Passwords are configured separately and never
-- committed or included in migration history. Login without a password cannot connect.
CREATE ROLE ye_backend LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
CREATE ROLE ye_ingest LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
GRANT CONNECT ON DATABASE postgres TO ye_backend, ye_ingest;
GRANT USAGE ON SCHEMA ye, extensions TO ye_backend, ye_ingest;
GRANT USAGE ON SCHEMA auth TO ye_backend;
GRANT EXECUTE ON FUNCTION auth.uid() TO ye_backend;

GRANT SELECT, INSERT, UPDATE, DELETE ON ye.conversations TO ye_backend;
GRANT SELECT, INSERT, UPDATE ON ye.daily_usage TO ye_backend;
GRANT SELECT ON ye.documents TO ye_backend;
GRANT SELECT, INSERT, UPDATE, DELETE ON ye.checkpoints, ye.checkpoint_blobs,
    ye.checkpoint_writes TO ye_backend;
GRANT SELECT, INSERT, UPDATE ON ye.documents TO ye_ingest;

CREATE POLICY backend_own_conversations ON ye.conversations TO ye_backend
    USING ((SELECT auth.uid()) = user_id) WITH CHECK ((SELECT auth.uid()) = user_id);
CREATE POLICY backend_own_usage ON ye.daily_usage TO ye_backend
    USING ((SELECT auth.uid()) = user_id) WITH CHECK ((SELECT auth.uid()) = user_id);
CREATE POLICY backend_read_knowledge ON ye.documents FOR SELECT TO ye_backend USING (true);
CREATE POLICY ingest_knowledge ON ye.documents TO ye_ingest USING (true) WITH CHECK (true);

CREATE POLICY backend_own_checkpoints ON ye.checkpoints TO ye_backend
    USING (EXISTS (SELECT 1 FROM ye.conversations c
        WHERE c.session_id::text = thread_id AND c.user_id = (SELECT auth.uid())))
    WITH CHECK (EXISTS (SELECT 1 FROM ye.conversations c
        WHERE c.session_id::text = thread_id AND c.user_id = (SELECT auth.uid())));
CREATE POLICY backend_own_blobs ON ye.checkpoint_blobs TO ye_backend
    USING (EXISTS (SELECT 1 FROM ye.conversations c
        WHERE c.session_id::text = thread_id AND c.user_id = (SELECT auth.uid())))
    WITH CHECK (EXISTS (SELECT 1 FROM ye.conversations c
        WHERE c.session_id::text = thread_id AND c.user_id = (SELECT auth.uid())));
CREATE POLICY backend_own_writes ON ye.checkpoint_writes TO ye_backend
    USING (EXISTS (SELECT 1 FROM ye.conversations c
        WHERE c.session_id::text = thread_id AND c.user_id = (SELECT auth.uid())))
    WITH CHECK (EXISTS (SELECT 1 FROM ye.conversations c
        WHERE c.session_id::text = thread_id AND c.user_id = (SELECT auth.uid())));
