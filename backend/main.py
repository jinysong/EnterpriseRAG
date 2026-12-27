import os

import psycopg
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import JSONResponse

load_dotenv()
app = FastAPI(title="EnterpriseRAG")


def connect():
    return psycopg.connect(
        host="127.0.0.1",
        port=os.getenv("POSTGRES_PORT", "55432"),
        user="rag",
        dbname="rag",
        password=os.environ["POSTGRES_PASSWORD"],
        connect_timeout=3,
        options="-c statement_timeout=2000",
    )


@app.get("/health")
def health():
    return {"status": "alive"}


@app.get("/ready", responses={503: {"description": "Database or schema unavailable"}})
def ready():
    try:
        with connect() as db:
            db.execute("""
                SELECT d.source_path, v.revision, c.heading, vector_dims(e.embedding)
                FROM documents d
                JOIN document_versions v ON v.document_id = d.id
                JOIN chunks c ON c.version_id = v.id
                JOIN embeddings e ON e.chunk_id = c.id
                LIMIT 0
            """)
    except KeyError:
        reason = "missing_configuration"
    except (psycopg.errors.UndefinedTable, psycopg.errors.UndefinedFunction,
            psycopg.errors.UndefinedColumn):
        reason = "schema_unavailable"
    except psycopg.Error:
        reason = "database_unavailable"
    else:
        return {"status": "ready"}
    return JSONResponse({"status": "unavailable", "reason": reason}, status_code=503)
