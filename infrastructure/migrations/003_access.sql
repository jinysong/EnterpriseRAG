BEGIN;
CREATE TABLE IF NOT EXISTS accounts (
    id uuid PRIMARY KEY,
    tenant text NOT NULL,
    username text NOT NULL,
    password_hash text NOT NULL,
    role text NOT NULL CHECK (role IN ('viewer','engineer','admin')),
    active boolean NOT NULL DEFAULT true,
    generation integer NOT NULL DEFAULT 0,
    UNIQUE(tenant,username)
);
ALTER TABLE documents ADD COLUMN IF NOT EXISTS min_role integer NOT NULL DEFAULT 1 CHECK(min_role BETWEEN 1 AND 3);
ALTER TABLE chat_turns ADD COLUMN IF NOT EXISTS owner_id uuid REFERENCES accounts(id) ON DELETE CASCADE;
CREATE INDEX IF NOT EXISTS chat_owner ON chat_turns(owner_id,conversation_id);
CREATE TABLE IF NOT EXISTS access_events (
    occurred_at timestamptz NOT NULL DEFAULT now(),
    actor uuid NOT NULL,
    request_id uuid NOT NULL,
    action text NOT NULL,
    target text NOT NULL
);
COMMIT;
