BEGIN;
ALTER TABLE documents ADD COLUMN IF NOT EXISTS index_text text;

CREATE TABLE IF NOT EXISTS chat_turns (
    request_id uuid PRIMARY KEY,
    conversation_id uuid NOT NULL,
    question text NOT NULL,
    result jsonb NOT NULL,
    model text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    feedback text CHECK (feedback IN ('helpful', 'incorrect'))
);
CREATE INDEX IF NOT EXISTS chat_thread ON chat_turns (conversation_id, created_at);
COMMIT;
