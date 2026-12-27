BEGIN;
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE documents (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tenant text NOT NULL,
    source_path text NOT NULL,
    title text NOT NULL,
    UNIQUE (tenant, source_path)
);

CREATE TABLE document_versions (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id bigint NOT NULL REFERENCES documents ON DELETE CASCADE,
    revision integer NOT NULL CHECK (revision > 0),
    content_hash text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (document_id, revision)
);

CREATE TABLE chunks (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    version_id bigint NOT NULL REFERENCES document_versions ON DELETE CASCADE,
    position integer NOT NULL CHECK (position >= 0),
    heading text NOT NULL,
    body text NOT NULL,
    UNIQUE (version_id, position)
);

CREATE TABLE embeddings (
    chunk_id bigint REFERENCES chunks ON DELETE CASCADE,
    model text NOT NULL,
    embedding vector(1536) NOT NULL,
    PRIMARY KEY (chunk_id, model)
);
COMMIT;
