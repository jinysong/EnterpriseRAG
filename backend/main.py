import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from pydantic import BaseModel, ConfigDict, Field

from . import providers, rag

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
    except (
        psycopg.errors.UndefinedTable,
        psycopg.errors.UndefinedFunction,
        psycopg.errors.UndefinedColumn,
    ):
        reason = "schema_unavailable"
    except psycopg.Error:
        reason = "database_unavailable"
    else:
        return {"status": "ready"}
    return JSONResponse({"status": "unavailable", "reason": reason}, status_code=503)


class Article(BaseModel):
    source: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,96}\.md$")
    markdown: str = Field(min_length=1, max_length=50000, pattern=r"^[^\x00]+$")


class Query(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=1500, pattern=r"^[^\x00]+$")


@app.exception_handler(providers.APIError)
def provider_error(request, exc):
    error = providers.provider_failure(exc)
    return JSONResponse({"detail": error.detail}, status_code=error.status_code)


@app.exception_handler(psycopg.Error)
def database_error(request, exc):
    return JSONResponse({"detail": "Database unavailable"}, status_code=503)


@app.post("/documents")
def index_article(article: Article):
    return rag.ingest(connect, article.source, article.markdown)


@app.get("/sources/{chunk_id}", response_class=PlainTextResponse)
def source(chunk_id: int):
    with connect() as db:
        row = db.execute(
            """
            SELECT d.source_path, v.revision, c.heading, c.body FROM chunks c
            JOIN document_versions v ON v.id=c.version_id
            JOIN documents d ON d.id=v.document_id
            WHERE c.id=%s AND d.tenant='local'
        """,
            (chunk_id,),
        ).fetchone()
    if not row:
        raise HTTPException(404, "Passage unavailable or superseded")
    return f"{row[0]} · revision {row[1]}\n{row[2]}\n\n{row[3]}"


def retrieve(request, question, model):
    hits = rag.search(connect, question, model)
    for hit in hits:
        hit["url"] = str(request.url_for("source", chunk_id=hit["id"]))
    return hits


@app.post("/search")
def search(query: Query, request: Request):
    return retrieve(request, query.question, providers.model_name())


@app.post("/ask")
def ask(query: Query, request: Request):
    model = providers.model_name()
    hits = retrieve(request, query.question, model)
    return rag.answer(query.question, hits, model)


@app.get("/demo", response_class=FileResponse)
def demo():
    return FileResponse(Path(__file__).resolve().parents[1] / "frontend/demo.html")
