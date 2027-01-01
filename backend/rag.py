import hashlib
from functools import lru_cache

import tiktoken
from fastapi import HTTPException
from markdown_it import MarkdownIt

from . import guardrails, providers, ranking
from . import observability as obs
from .access import OPERATOR


@lru_cache(maxsize=1)
def tokenizer():
    try:
        return tiktoken.get_encoding("cl100k_base")
    except Exception as exc:
        raise HTTPException(503, "Tokenizer unavailable") from exc


def windows(body):
    encoding = tokenizer()
    tokens = encoding.encode_ordinary(body)
    start = 0
    while start < len(tokens):
        end = min(start + 500, len(tokens))
        # Avoid slicing through a multi-token UTF-8 character.
        while True:
            try:
                yield encoding.decode(tokens[start:end], errors="strict")
                break
            except UnicodeDecodeError:
                end -= 1
        if end == len(tokens):
            return
        start = end - 75
        while encoding.decode_single_token_bytes(tokens[start])[0] & 0xC0 == 0x80:
            start -= 1


def parse(markdown, fallback):
    if fallback.lower().endswith((".txt", ".pdf")):
        # A log line beginning with # is evidence, not a Markdown heading.
        is_pdf = fallback.lower().endswith(".pdf")
        pages = markdown.split("\f") if is_pdf else [markdown]
        chunks = []
        for number, body in enumerate(pages, 1):
            path = f"{fallback} > Page {number}" if is_pdf else fallback
            if body.strip():
                chunks.extend((path, chunk) for chunk in windows(body))
        if not chunks or len(chunks) > 128:
            raise HTTPException(422, "Expected 1 to 128 nonempty chunks")
        return fallback, chunks
    lines = markdown.splitlines(keepends=True)
    stack, chunks = [], []
    title = None
    cursor = 0

    def flush(stop):
        body = "".join(lines[cursor:stop]).strip()
        path = " > ".join(text for _, text in stack) or fallback
        if body:
            chunks.extend((path, part) for part in windows(body))

    tokens = MarkdownIt().parse(markdown)
    for i, token in enumerate(tokens):
        if token.type != "heading_open":
            continue
        flush(token.map[0])
        cursor = token.map[1]
        level = int(token.tag[1:])
        label = tokens[i + 1].content.strip() or fallback
        if level == 1 and title is None:
            title = label
        while stack and stack[-1][0] >= level:
            stack.pop()
        stack.append((level, label))
    flush(len(lines))
    if not chunks or len(chunks) > 128:
        raise HTTPException(422, "Expected 1 to 128 nonempty chunks")
    return title or fallback, chunks


def current(db, source, user):
    record = db.execute(
        "SELECT min_role FROM documents WHERE tenant=%s AND source_path=%s",
        (user.tenant, source),
    ).fetchone()
    if record and record[0] > user.level:
        raise HTTPException(403, "Document unavailable")
    return db.execute(
        """
        SELECT d.id, v.revision, v.content_hash, e.model
        FROM documents d JOIN document_versions v ON d.id=v.document_id
        JOIN chunks c ON c.version_id=v.id JOIN embeddings e ON e.chunk_id=c.id
        WHERE d.tenant=%s AND d.source_path=%s
        ORDER BY v.revision DESC LIMIT 1
    """,
        (user.tenant, source),
    ).fetchone()


def ingest(connect, source, markdown, *, user=OPERATOR, expected=None):
    user.require("engineer")
    markdown = guardrails.intake(markdown)
    model = providers.model_name()
    digest = hashlib.sha256(markdown.encode()).hexdigest()
    with connect() as db:
        before = current(db, source, user)
        if expected is not None and (not before or before[:2] != expected):
            raise HTTPException(409, "Document changed. Refresh the library.")
        if expected is None and before and before[2:] == (digest, model):
            # Backfill Step 2 rows from verified input, without invalidating old links.
            db.execute(
                "UPDATE documents SET index_text=%s WHERE id=%s AND index_text IS NULL",
                (markdown, before[0]),
            )
            return {
                "status": "unchanged",
                "document_id": before[0],
                "revision": before[1],
            }

    title, parts = parse(markdown, source)
    inputs = [heading[:180] + "\n" + body for heading, body in parts]
    obs.mark(model=model, chunks=len(inputs))
    with obs.stage("embedding"):
        vectors = providers.embed(inputs, model)
    with connect() as db:
        # Serialize writers per article. Never hold a DB connection during inference.
        db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (source,))
        latest = current(db, source, user)
        if latest != before:
            if latest and latest[2:] == (digest, model):
                return {
                    "status": "unchanged",
                    "document_id": latest[0],
                    "revision": latest[1],
                }
            raise HTTPException(
                409, "Article changed during indexing. Retry with latest content."
            )
        doc_id = db.execute(
            """
            INSERT INTO documents(tenant, source_path, title, index_text) VALUES (%s, %s, %s, %s)
            ON CONFLICT (tenant, source_path) DO UPDATE SET title=excluded.title, index_text=excluded.index_text RETURNING id
        """,
            (user.tenant, source, title, markdown),
        ).fetchone()[0]
        revision = before[1] + 1 if before else 1
        db.execute(
            """DELETE FROM chunks USING document_versions v
                      WHERE chunks.version_id=v.id AND v.document_id=%s""",
            (doc_id,),
        )
        version = db.execute(
            """
            INSERT INTO document_versions(document_id, revision, content_hash)
            VALUES (%s,%s,%s) RETURNING id
        """,
            (doc_id, revision, digest),
        ).fetchone()[0]
        for position, ((heading, body), vector) in enumerate(
            zip(parts, vectors, strict=True)
        ):
            chunk = db.execute(
                """
                INSERT INTO chunks(version_id, position, heading, body)
                VALUES (%s,%s,%s,%s) RETURNING id
            """,
                (version, position, heading, body),
            ).fetchone()[0]
            db.execute(
                "INSERT INTO embeddings VALUES (%s,%s,%s::vector)",
                (chunk, model, str(vector)),
            )
    return {
        "status": "indexed",
        "document_id": doc_id,
        "revision": revision,
        "chunks": len(parts),
    }


def search(connect, question, model, mode="guided", user=OPERATOR):
    question = guardrails.intake(question)
    obs.mark(model=model, strategy=mode)
    with obs.stage("embedding"):
        vector = providers.embed([question], model)[0]
    with obs.stage("retrieval"):
        hits = ranking.rank(connect, question, model, vector, mode, user)
    obs.mark(
        candidates=[
            {"chunk": h["id"], "score": round(h["score"], 5), "revision": h["revision"]}
            for h in hits
        ]
    )
    return hits


@obs.timed("answer")
def answer(question, hits, model):
    abstain = {
        "status": "clarify",
        "answer": "I need more evidence. Can you share the "
        "affected system, exact error or relevant policy document?",
        "sources": [],
    }
    question = guardrails.intake(question)
    missing = guardrails.missing_authority(question)
    if missing:
        return {**abstain, "reason": "missing_authority", "answer": missing}
    hits = guardrails.safe_hits(hits)
    threshold = 0.60 if model == providers.LOCAL else 0.35
    # Broad triage templates produced false positives on unsupported policy questions.
    if model == providers.LOCAL and hits and hits[0].get("guided_runbook"):
        threshold = 0.67
    obs.mark(threshold=threshold)
    if not hits or hits[0]["score"] < threshold:
        return abstain
    evidence = [h for h in hits if h["source"] == hits[0]["source"]]
    if model == providers.LOCAL:
        evidence.sort(
            key=lambda h: h["heading"].split(" > ")[-1].lower() != "diagnosis"
        )
        selected = evidence[:2]
        body = "\n\n".join(h["text"] for h in selected)
        return {"status": "extractive", "answer": body, "sources": selected}
    with obs.stage("generation"):
        result = providers.generate(question, evidence)
    if not result or not result.citations or not result.answer.strip():
        return abstain
    if guardrails.unsafe(result.answer):
        return abstain
    allowed = {h["id"]: h for h in evidence}
    if any(i not in allowed for i in result.citations):
        raise HTTPException(502, "Invalid model citation")
    return {
        "status": "generated",
        "answer": guardrails.redact(result.answer),
        "sources": [allowed[i] for i in dict.fromkeys(result.citations)],
    }
