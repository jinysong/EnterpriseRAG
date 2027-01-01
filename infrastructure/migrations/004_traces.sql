BEGIN;
CREATE TABLE IF NOT EXISTS request_traces (
 request_id uuid PRIMARY KEY,
 actor uuid NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
 created_at timestamptz NOT NULL DEFAULT now(),
 route text NOT NULL,
 status integer NOT NULL,
 elapsed_ms double precision NOT NULL,
 detail jsonb NOT NULL
);
CREATE INDEX IF NOT EXISTS trace_time ON request_traces(created_at DESC);
CREATE INDEX IF NOT EXISTS trace_actor ON request_traces(actor,created_at DESC);
COMMIT;
