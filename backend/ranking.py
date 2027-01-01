"""Ranking strategies share the same corpus, embedding and per-hit cosine scores."""

from functools import lru_cache

from fastapi import HTTPException

from . import guardrails
from .access import OPERATOR

RERANKER = "Xenova/ms-marco-MiniLM-L-6-v2"
MODES = ("vector", "hybrid", "rerank", "guided")


@lru_cache(maxsize=1)
def encoder():
    from fastembed.rerank.cross_encoder import TextCrossEncoder

    return TextCrossEncoder(RERANKER, threads=2)


def fuse(dense, lexical):
    scores = {}
    by_id = {}
    for ranking in (dense, lexical):
        for position, hit in enumerate(ranking, 1):
            key = hit["id"]
            scores[key] = scores.get(key, 0) + 1 / (60 + position)
            by_id[key] = hit
    return [
        dict(by_id[key], rrf=scores[key])
        for key in sorted(scores, key=scores.get, reverse=True)
    ]


def rank(connect, question, model, vector, mode, user=OPERATOR):
    if mode not in MODES:
        raise HTTPException(422, "Unknown retrieval strategy")
    base = """
        SELECT c.id,d.source_path,v.revision,c.heading,c.body,
               1-(e.embedding <=> %s::vector) AS score,d.id AS document_id,v.content_hash
        FROM embeddings e JOIN chunks c ON c.id=e.chunk_id
        JOIN document_versions v ON v.id=c.version_id
        JOIN documents d ON d.id=v.document_id
        WHERE d.tenant=%s AND d.min_role<=%s AND e.model=%s
    """

    def hits(rows):
        return guardrails.safe_hits(
            [
                {
                    "id": i,
                    "source_type": guardrails.classification(s, digest),
                    "document_id": doc,
                    "source": s,
                    "revision": r,
                    "heading": h,
                    "text": t,
                    "score": score,
                }
                for i, s, r, h, t, score, doc, digest in rows
            ]
        )

    with connect() as db:
        dense = hits(
            db.execute(
                base + " ORDER BY score DESC,c.id LIMIT 20",
                (str(vector), user.tenant, user.level, model),
            )
        )
        if mode == "vector" or not dense:
            return dense[:5]
        # OR over sanitized lexemes, retaining code tokens like 42P01 and ECONNREFUSED.
        lexical = hits(
            db.execute(
                """
            WITH terms AS (
                SELECT to_tsquery('english',string_agg(quote_literal(term),' | ')) AS q
                FROM unnest(tsvector_to_array(to_tsvector('english',%s))) AS term
            ), candidates AS ("""
                + base
                + """)
            SELECT candidates.* FROM candidates CROSS JOIN terms
            WHERE to_tsvector('english',heading||' '||body) @@ q
            ORDER BY ts_rank_cd(to_tsvector('english',heading||' '||body),q) DESC,id LIMIT 20
        """,
                (question, str(vector), user.tenant, user.level, model),
            )
        )
    pool = fuse(dense, lexical)
    if mode == "rerank":
        shortlist = pool[:10]
        try:
            scores = encoder().rerank(
                question, [h["heading"] + "\n" + h["text"] for h in shortlist]
            )
            for h, score in zip(shortlist, scores, strict=True):
                h["cross_score"] = float(score)
        except Exception as exc:
            raise HTTPException(503, "Cross-encoder unavailable") from exc
        return sorted(shortlist, key=lambda h: h["cross_score"], reverse=True)[:5]
    if mode == "guided":
        # Preserve the strongest semantic match and its diagnosis, then fill from RRF.
        best = dense[0]
        diagnostic = [
            h
            for h in pool
            if h["source"] == best["source"]
            and h["heading"].lower().endswith(" > diagnosis")
        ]
        selected = list({h["id"]: h for h in [best, *diagnostic[:1], *pool]}.values())[
            :5
        ]
        if best["source"].startswith("rb-"):
            selected[0]["guided_runbook"] = True
        return selected
    return pool[:5]
