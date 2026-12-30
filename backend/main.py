import os
from pathlib import Path
from typing import Literal
from uuid import UUID, uuid4

import psycopg
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field

from . import providers, rag
from .incidents import router as incidents_router
from .uploads import extract

load_dotenv()
app = FastAPI(title="EnterpriseRAG")
app.include_router(incidents_router)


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
                WITH workspace AS (
                    SELECT request_id, conversation_id, question, result, model,
                           created_at, feedback FROM chat_turns LIMIT 0
                )
                SELECT d.source_path, d.index_text, v.revision, c.heading, vector_dims(e.embedding)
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


def retrieve(request, question, model, strategy="guided"):
    hits = rag.search(connect, question, model, strategy)
    for hit in hits:
        hit["url"] = str(request.url_for("source", chunk_id=hit["id"]))
    return hits


@app.post("/search")
def search(
    query: Query,
    request: Request,
    strategy: Literal["vector", "hybrid", "rerank", "guided"] = "guided",
):
    return retrieve(request, query.question, providers.model_name(), strategy)


@app.post("/ask")
def ask(query: Query, request: Request):
    model = providers.model_name()
    hits = retrieve(request, query.question, model)
    return rag.answer(query.question, hits, model)


@app.get("/demo", response_class=FileResponse)
def demo():
    return FileResponse(Path(__file__).resolve().parents[1] / "frontend/demo.html")


@app.middleware("http")
async def identify(request: Request, call_next):
    request.state.request_id = str(uuid4())
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    return response


@app.get("/documents")
def library():
    model = providers.model_name()
    with connect() as db:
        records = db.execute("""
            SELECT d.id, d.source_path, d.title, v.revision, v.created_at,
                   count(c.id), d.index_text IS NOT NULL, e.model
            FROM documents d JOIN document_versions v ON v.document_id=d.id
            JOIN chunks c ON c.version_id=v.id JOIN embeddings e ON e.chunk_id=c.id
            WHERE d.tenant='local'
            GROUP BY d.id,v.id,e.model ORDER BY v.created_at DESC
        """).fetchall()
    return {
        "model": model,
        "documents": [
            {
                "id": i,
                "source": s,
                "title": t,
                "revision": r,
                "indexed_at": ts,
                "chunks": n,
                "reindexable": saved,
                "active": m == model,
            }
            for i, s, t, r, ts, n, saved, m in records
        ],
    }


@app.post("/documents/upload")
def upload(file: UploadFile):
    return rag.ingest(connect, *extract(file))


@app.post("/documents/{doc_id}/reindex")
def reindex(doc_id: int, revision: int):
    with connect() as db:
        row = db.execute(
            "SELECT source_path,index_text FROM documents WHERE id=%s AND tenant='local'",
            (doc_id,),
        ).fetchone()
    if not row:
        raise HTTPException(404, "Document no longer exists.")
    if row[1] is None:
        raise HTTPException(409, "Upload the original file again to enable reindexing.")
    return rag.ingest(connect, *row, expected=(doc_id, revision))


@app.delete("/documents/{doc_id}")
def remove(doc_id: int, revision: int):
    with connect() as db:
        row = db.execute(
            "SELECT source_path FROM documents WHERE id=%s AND tenant='local'",
            (doc_id,),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Document no longer exists.")
        db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", row)
        current = rag.current(db, row[0])
        if not current or current[:2] != (doc_id, revision):
            raise HTTPException(409, "Document changed. Refresh the library.")
        db.execute("DELETE FROM documents WHERE id=%s", (doc_id,))
    return {"status": "deleted"}


class ChatQuery(Query):
    conversation_id: UUID


class Rating(BaseModel):
    feedback: Literal["helpful", "incorrect"] | None


@app.post("/chat")
def chat(query: ChatQuery, request: Request):
    model = providers.model_name()
    hits = retrieve(request, query.question, model)
    result = rag.answer(query.question, hits, model)
    rid = request.state.request_id
    with connect() as db:
        db.execute(
            """INSERT INTO chat_turns(request_id, conversation_id, question, result, model)
                      VALUES (%s,%s,%s,%s,%s)""",
            (rid, query.conversation_id, query.question, Jsonb(result), model),
        )
    return {
        **result,
        "request_id": rid,
        "question": query.question,
        "feedback": None,
        "model": model,
    }


@app.get("/conversations")
def conversations():
    with connect() as db:
        return [
            {"id": i, "title": t}
            for i, t in db.execute("""
            SELECT conversation_id,(array_agg(question ORDER BY created_at))[1]
            FROM chat_turns GROUP BY conversation_id ORDER BY max(created_at) DESC
        """)
        ]


@app.get("/conversations/{thread}")
def history(thread: UUID):
    with connect() as db:
        turns = [
            {**result, "request_id": i, "question": q, "feedback": f, "model": m}
            for i, q, result, f, m in db.execute(
                """
                SELECT request_id,question,result,feedback,model FROM chat_turns
                WHERE conversation_id=%s ORDER BY created_at""",
                (thread,),
            )
        ]

        ids = [hit["id"] for turn in turns for hit in turn["sources"]]
        active = {
            row[0]
            for row in db.execute("SELECT id FROM chunks WHERE id=ANY(%s)", (ids,))
        }
        for turn in turns:
            for hit in turn["sources"]:
                hit["archived"] = hit["id"] not in active
        return turns


@app.delete("/conversations/{thread}")
def clear(thread: UUID):
    with connect() as db:
        db.execute("DELETE FROM chat_turns WHERE conversation_id=%s", (thread,))
    return {"status": "deleted"}


@app.put("/feedback/{request_id}")
def rate(request_id: UUID, rating: Rating):
    with connect() as db:
        if not db.execute(
            "UPDATE chat_turns SET feedback=%s WHERE request_id=%s RETURNING request_id",
            (rating.feedback, request_id),
        ).fetchone():
            raise HTTPException(404, "Answer no longer exists.")
    return rating
