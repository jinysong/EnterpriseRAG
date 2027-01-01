import os
from pathlib import Path
from time import perf_counter
from typing import Literal
from uuid import UUID, uuid4

import psycopg
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, field_validator
from starlette.concurrency import run_in_threadpool

from . import access, guardrails, providers, rag
from . import observability as obs
from .access import User
from .incidents import router as incidents_router
from .uploads import extract

load_dotenv()
app = FastAPI(title="EnterpriseRAG")
app.include_router(obs.router)
app.include_router(incidents_router, dependencies=[Depends(access.identify)])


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
                           created_at, feedback,owner_id FROM chat_turns LIMIT 0
                )
                SELECT (SELECT detail FROM request_traces LIMIT 1),(SELECT role FROM accounts LIMIT 1),d.min_role,d.source_path,d.index_text, v.revision, c.heading, vector_dims(e.embedding)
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

    @field_validator("question")
    @classmethod
    def sanitize(cls, value):
        return guardrails.intake(value)


@app.exception_handler(providers.APIError)
def provider_error(request, exc):
    error = providers.provider_failure(exc)
    return JSONResponse({"detail": error.detail}, status_code=error.status_code)


@app.exception_handler(psycopg.Error)
def database_error(request, exc):
    obs.mark(failure="database")
    return JSONResponse({"detail": "Database unavailable"}, status_code=503)


@app.post("/documents")
def index_article(article: Article, user: User):
    return rag.ingest(connect, article.source, article.markdown, user=user)


@app.get("/sources/{chunk_id}", response_class=PlainTextResponse)
def source(chunk_id: int, user: User):
    with connect() as db:
        row = db.execute(
            """
            SELECT d.source_path, v.revision, c.heading, c.body FROM chunks c
            JOIN document_versions v ON v.id=c.version_id
            JOIN documents d ON d.id=v.document_id
            WHERE c.id=%s AND d.tenant=%s AND d.min_role<=%s
        """,
            (chunk_id, user.tenant, user.level),
        ).fetchone()
    if not row:
        raise HTTPException(404, "Passage unavailable or superseded")
    return guardrails.intake(f"{row[0]} · revision {row[1]}\n{row[2]}\n\n{row[3]}")


def retrieve(request, question, model, user, strategy="guided"):
    hits = rag.search(connect, question, model, strategy, user)
    for hit in hits:
        hit["url"] = str(request.url_for("source", chunk_id=hit["id"]))
    return hits


@app.post("/search")
def search(
    query: Query,
    request: Request,
    user: User,
    strategy: Literal["vector", "hybrid", "rerank", "guided"] = "guided",
):
    return retrieve(request, query.question, providers.model_name(), user, strategy)


@app.post("/ask")
def ask(query: Query, request: Request, user: User):
    model = providers.model_name()
    hits = retrieve(request, query.question, model, user)
    return obs.record_answer(rag.answer(query.question, hits, model))


@app.get("/demo", response_class=FileResponse)
def demo():
    return FileResponse(Path(__file__).resolve().parents[1] / "frontend/demo.html")


@app.middleware("http")
async def identify(request: Request, call_next):
    request.state.request_id = str(uuid4())
    if (
        request.method not in {"GET", "HEAD", "OPTIONS"}
        and request.headers.get("sec-fetch-site") == "cross-site"
    ):
        return JSONResponse({"detail": "Cross-site request denied"}, status_code=403)
    data = {"method": request.method}
    token = obs.current.set(data)
    start = perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
    finally:
        obs.current.reset(token)
        await run_in_threadpool(
            obs.save,
            connect,
            request,
            status,
            round((perf_counter() - start) * 1000, 2),
            data,
        )
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Request-ID"] = request.state.request_id
    return response


@app.get("/documents")
def library(user: User):
    model = providers.model_name()
    with connect() as db:
        records = db.execute(
            """
            SELECT d.id, d.source_path, d.title, v.revision, v.created_at,
                   count(c.id), d.index_text IS NOT NULL, e.model,d.min_role
            FROM documents d JOIN document_versions v ON v.document_id=d.id
            JOIN chunks c ON c.version_id=v.id JOIN embeddings e ON e.chunk_id=c.id
            WHERE d.tenant=%s AND d.min_role<=%s
            GROUP BY d.id,v.id,e.model ORDER BY v.created_at DESC
        """,
            (user.tenant, user.level),
        ).fetchall()
    return {
        "model": model,
        "documents": [
            {
                "id": i,
                "source": s,
                "title": guardrails.redact(t),
                "revision": r,
                "indexed_at": ts,
                "chunks": n,
                "reindexable": saved,
                "active": m == model,
                "min_role": level,
            }
            for i, s, t, r, ts, n, saved, m, level in records
        ],
    }


@app.post("/documents/upload")
def upload(file: UploadFile, user: User):
    user.require("engineer")
    return rag.ingest(connect, *extract(file), user=user)


@app.post("/documents/{doc_id}/reindex")
def reindex(doc_id: int, revision: int, user: User):
    user.require("engineer")
    with connect() as db:
        row = db.execute(
            "SELECT source_path,index_text FROM documents WHERE id=%s AND tenant=%s AND min_role<=%s",
            (doc_id, user.tenant, user.level),
        ).fetchone()
    if not row:
        raise HTTPException(404, "Document no longer exists.")
    if row[1] is None:
        raise HTTPException(409, "Upload the original file again to enable reindexing.")
    return rag.ingest(connect, *row, user=user, expected=(doc_id, revision))


@app.delete("/documents/{doc_id}")
def remove(doc_id: int, revision: int, user: User):
    user.require("engineer")
    with connect() as db:
        row = db.execute(
            "SELECT source_path FROM documents WHERE id=%s AND tenant=%s AND min_role<=%s",
            (doc_id, user.tenant, user.level),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Document no longer exists.")
        db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", row)
        current = rag.current(db, row[0], user)
        if not current or current[:2] != (doc_id, revision):
            raise HTTPException(409, "Document changed. Refresh the library.")
        db.execute("DELETE FROM documents WHERE id=%s", (doc_id,))
    return {"status": "deleted"}


class ChatQuery(Query):
    conversation_id: UUID


class Rating(BaseModel):
    feedback: Literal["helpful", "incorrect"] | None


@app.post("/chat")
def chat(query: ChatQuery, request: Request, user: User):
    model = providers.model_name()
    hits = retrieve(request, query.question, model, user)
    result = obs.record_answer(rag.answer(query.question, hits, model))
    rid = request.state.request_id
    with connect() as db:
        db.execute(
            """INSERT INTO chat_turns(request_id, conversation_id, question, result, model,owner_id)
                      VALUES (%s,%s,%s,%s,%s,%s)""",
            (rid, query.conversation_id, query.question, Jsonb(result), model, user.id),
        )
    return {
        **result,
        "request_id": rid,
        "question": query.question,
        "feedback": None,
        "model": model,
    }


@app.get("/conversations")
def conversations(user: User):
    with connect() as db:
        return [
            {"id": i, "title": guardrails.redact(t)}
            for i, t in db.execute(
                """
            SELECT conversation_id,(array_agg(question ORDER BY created_at))[1]
            FROM chat_turns WHERE owner_id=%s GROUP BY conversation_id ORDER BY max(created_at) DESC
        """,
                (user.id,),
            )
        ]


@app.get("/conversations/{thread}")
def history(thread: UUID, user: User):
    with connect() as db:
        turns = [
            {**result, "request_id": i, "question": q, "feedback": f, "model": m}
            for i, q, result, f, m in db.execute(
                """
                SELECT request_id,question,result,feedback,model FROM chat_turns
                WHERE owner_id=%s AND conversation_id=%s ORDER BY created_at""",
                (user.id, thread),
            )
        ]

        permitted = {
            r[0]
            for r in db.execute(
                "SELECT id FROM documents WHERE tenant=%s AND min_role<=%s",
                (user.tenant, user.level),
            )
        }
        for turn in turns:
            turn["question"] = guardrails.redact(turn["question"])
            turn["answer"] = guardrails.redact(turn["answer"])
            clean = guardrails.safe_hits(turn["sources"])
            if len(clean) != len(turn["sources"]) or guardrails.unsafe(turn["answer"]):
                turn.update(
                    answer="Evidence withheld for review.",
                    sources=[],
                    status="restricted",
                )
            else:
                turn["sources"] = clean
            if any(hit.get("document_id") not in permitted for hit in turn["sources"]):
                turn.update(
                    answer="Source access was revoked or the document was deleted.",
                    sources=[],
                    status="restricted",
                )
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
def clear(thread: UUID, user: User):
    with connect() as db:
        db.execute(
            "DELETE FROM chat_turns WHERE conversation_id=%s AND owner_id=%s",
            (thread, user.id),
        )
    return {"status": "deleted"}


@app.put("/feedback/{request_id}")
def rate(request_id: UUID, rating: Rating, user: User):
    with connect() as db:
        if not db.execute(
            "UPDATE chat_turns SET feedback=%s WHERE request_id=%s AND owner_id=%s RETURNING request_id",
            (rating.feedback, request_id, user.id),
        ).fetchone():
            raise HTTPException(404, "Answer no longer exists.")
    return rating


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    return JSONResponse({"detail": "Invalid request fields"}, status_code=422)


@app.post("/auth/login")
def login(form: access.Login, response: Response, request: Request):
    from .limits import admit

    admit(("login", request.client.host if request.client else "local"), 30)
    with connect() as db:
        return access.login(db, form, response)


@app.get("/auth/me")
def me(user: User):
    return user


@app.post("/auth/logout")
def logout(user: User, response: Response):
    with connect() as db:
        db.execute(
            "UPDATE accounts SET generation=generation+1 WHERE id=%s", (user.id,)
        )
    response.delete_cookie(access.COOKIE)
    return {"status": "signed_out"}


@app.get("/members")
def members(user: User):
    user.require("admin")
    with connect() as db:
        rows = db.execute(
            "SELECT id,username,role,active FROM accounts WHERE tenant=%s ORDER BY username",
            (user.tenant,),
        )
        return [dict(id=i, username=n, role=r, active=a) for i, n, r, a in rows]


@app.post("/members", status_code=201)
def create_member(user: User, form: access.Member, request: Request):
    user.require("admin")
    with connect() as db:
        member = access.register(db, user.tenant, form)
        access.event(db, user, request, "register:" + member.role, member.id)
        return member


@app.patch("/members/{uid}")
def update_member(uid: UUID, user: User, form: access.Change, request: Request):
    user.require("admin")
    if uid == user.id:
        raise HTTPException(409, "Cannot change your own access")
    with connect() as db:
        if not db.execute(
            "UPDATE accounts SET role=%s,active=%s,generation=generation+1 WHERE id=%s AND tenant=%s",
            (form.role, form.active, uid, user.tenant),
        ).rowcount:
            raise HTTPException(404, "Unknown member")
        access.event(db, user, request, f"membership:{form.role}:{form.active}", uid)
        return {"status": "updated"}


@app.put("/documents/{doc_id}/access")
def document_access(doc_id: int, user: User, form: access.Permission, request: Request):
    user.require("admin")
    with connect() as db:
        row = db.execute(
            "SELECT source_path FROM documents WHERE id=%s AND tenant=%s",
            (doc_id, user.tenant),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Unknown document")
        db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", row)
        if not db.execute(
            "UPDATE documents SET min_role=%s WHERE id=%s AND tenant=%s",
            (access.LEVEL[form.role], doc_id, user.tenant),
        ).rowcount:
            raise HTTPException(404, "Unknown document")
        access.event(db, user, request, "minimum:" + form.role, doc_id)
        return {"status": "updated"}
