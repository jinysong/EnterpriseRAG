"""Collect only operational metadata. Context is shared with FastAPI worker threads."""

import json
import logging
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
from time import perf_counter
from uuid import UUID

from fastapi import APIRouter, HTTPException
from psycopg.types.json import Jsonb

from .access import User
from .triage import next_check

router = APIRouter(prefix="/operations")
current = ContextVar("trace", default=None)
log = logging.getLogger("uvicorn.error")


def mark(**fields):
    data = current.get()
    if data is not None:
        data.update(fields)


@contextmanager
def stage(name):
    start = perf_counter()
    try:
        yield
    except Exception:
        if (data := current.get()) is not None:
            data.setdefault("failure", name)
        raise
    finally:
        if (data := current.get()) is not None:
            times = data.setdefault("stages_ms", {})
            times[name] = round(times.get(name, 0) + (perf_counter() - start) * 1000, 2)


def timed(name):
    def decorate(function):
        @wraps(function)
        def wrapped(*args, **kwargs):
            with stage(name):
                return function(*args, **kwargs)

        return wrapped

    return decorate


def record_answer(result):
    mark(
        decision=result["status"],
        reason=result.get("reason"),
        citations=[h["id"] for h in result["sources"]],
    )
    return result


def save(connect, request, status, elapsed, data):
    route = getattr(request.scope.get("route"), "path", "unknown")
    if route.startswith("/operations") or route in {"/ready", "/health"}:
        return
    rid = request.state.request_id
    actor = getattr(request.state, "actor", None)
    if status >= 400:
        data.setdefault("failure", "permission" if status == 403 else "request")
    event = dict(
        request_id=rid, route=route, status=status, elapsed_ms=elapsed, detail=data
    )
    if not actor:
        if status >= 400:
            log.warning(json.dumps(event))
        return
    try:
        with connect() as db:
            db.execute(
                "INSERT INTO request_traces(request_id,actor,route,status,elapsed_ms,detail) VALUES (%s,%s,%s,%s,%s,%s)",
                (rid, actor.id, route, status, elapsed, Jsonb(data)),
            )
    except Exception:
        # A telemetry outage must not change the result of a business operation.
        log.warning(json.dumps(event))


@router.get("/traces/{request_id}")
def lookup(request_id: UUID, user: User):
    from .main import connect

    user.require("engineer")
    with connect() as db:
        row = db.execute(
            """SELECT t.request_id,t.created_at,t.route,t.status,t.elapsed_ms,t.detail
        FROM request_traces t JOIN accounts a ON t.actor=a.id
        WHERE a.tenant=%s AND t.request_id=%s AND (t.actor=%s OR %s)""",
            (user.tenant, request_id, user.id, user.role == "admin"),
        ).fetchone()
    if not row:
        raise HTTPException(404, "Trace unavailable")
    result = dict(
        zip(
            ("request_id", "created_at", "route", "status", "elapsed_ms", "detail"),
            row,
            strict=True,
        )
    )

    return {**result, "next_check": next_check(result["status"], result["detail"])}


def usage(kind, count):
    import math
    import os

    data = current.get()
    if data is None:
        return
    if type(count) is not int:
        data["unpriced"] = True
        return
    tokens = data.setdefault("tokens", {})
    tokens[kind] = tokens.get(kind, 0) + count
    try:
        rate = float(os.environ[f"RAG_{kind.upper()}_USD_PER_MILLION"])
        if not math.isfinite(rate) or rate < 0:
            raise ValueError
    except (KeyError, ValueError):
        data["unpriced"] = True
    else:
        data["estimated_usd"] = data.get("estimated_usd", 0) + rate * count / 1_000_000


@router.get("/summary")
def summary(user: User):
    from .main import connect

    user.require("engineer")
    scope = """ FROM request_traces t JOIN accounts a ON a.id=t.actor
        WHERE a.tenant=%s AND (t.actor=%s OR %s)
        AND t.created_at>=now()-interval '24 hours'
        AND t.route IN ('/chat','/ask','/search','/documents/upload','/documents','/documents/{doc_id}/reindex')
        AND t.detail->>'method'='POST' """
    params = (user.tenant, user.id, user.role == "admin")
    with connect() as db:
        counts = db.execute(
            """SELECT count(*),count(*) FILTER(WHERE t.status>=400),
        count(*) FILTER(WHERE detail->>'decision'='clarify'),
        count(*) FILTER(WHERE t.status>=400 AND route LIKE '/documents%%'),
        percentile_disc(0.95) WITHIN GROUP (ORDER BY elapsed_ms) FILTER(WHERE route IN ('/chat','/ask') AND status<400),
        coalesce(sum(coalesce((detail#>>'{tokens,embedding}')::bigint,0)+
        coalesce((detail#>>'{tokens,input}')::bigint,0)+coalesce((detail#>>'{tokens,output}')::bigint,0)),0),
        CASE WHEN bool_or(detail ? 'unpriced') THEN NULL ELSE coalesce(sum((detail->>'estimated_usd')::float),0) END
        """
            + scope,
            params,
        ).fetchone()
        recent = db.execute(
            """SELECT request_id,created_at,route,status,elapsed_ms,
        coalesce(detail->>'failure',detail->>'reason',detail->>'decision','ok') """
            + scope
            + " ORDER BY created_at DESC LIMIT 40",
            params,
        ).fetchall()
    return {
        **dict(
            zip(
                (
                    "requests",
                    "errors",
                    "clarifications",
                    "ingestion_errors",
                    "p95_ms",
                    "tokens",
                    "estimated_usd",
                ),
                counts,
                strict=True,
            )
        ),
        "recent": [
            dict(
                zip(
                    ("id", "time", "route", "status", "ms", "outcome"), row, strict=True
                )
            )
            for row in recent
        ],
    }
