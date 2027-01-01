"""Replay two corpus regressions with local embeddings and session-only tables."""

import hashlib
from pathlib import Path

from backend import main, providers, rag

ARTICLES = Path(__file__).resolve().parents[1] / "data/articles"
TCP = "Why is a TCP connection refused immediately?"
POLICY = "Who approves our production changes?"
# Only the two superseded sections are needed to reconstruct the affected guides.
ORIGINAL = {
    "tcp.md": (
        "Diagnosis",
        """```sh
ss -lnt 'sport = :443'
```

Run on the server. An empty list means no local listener. A loopback binding only accepts local traffic.

Compare `getent ahosts api.example.test` on the client with the intended service address. A process listening on IPv4 may leave IPv6 clients without a matching listener. If the listener exists, determine whether an intermediary actively rejected the request.""",
        "52ff4237f0d045f7562b647baa4fb1bcfe07f08cdf367b41bea44870f5d4194b",
    ),
    "k8s-rollout.md": (
        "Resolution",
        """Pause further release changes while confirming the faulty revision. Correct the specific failure or use the approved rollback plan after checking migration compatibility. Verify available replicas match desired replicas and a representative request reaches the intended revision.""",
        "3971289d615696be4bf4abf88c8abf3a9bf634b0d2d0d1cd5f8c930a0b6b3630",
    ),
}


def previous(source):
    section, text, digest = ORIGINAL[source]
    prefix, remainder = (ARTICLES / source).read_text().split(f"## {section}\n\n")
    result = (
        prefix
        + f"## {section}\n\n"
        + text
        + "\n\n## "
        + remainder.split("\n\n## ", 1)[1]
    )
    if hashlib.sha256(result.encode()).hexdigest() != digest:
        raise ValueError(
            f"{source} changed. Use the expansion commit for historical replay."
        )
    return result


def replay():
    questions = {
        q: str(providers.embed([q], providers.LOCAL)[0]) for q in (TCP, POLICY)
    }
    with main.connect() as db:
        db.execute("""CREATE TEMP TABLE candidates(
            source text, heading text, body text, embedding vector(1536), variant text
        ) ON COMMIT DROP""")
        for source in ORIGINAL:
            parts = rag.parse(previous(source), source)[1]
            vectors = providers.embed(
                [h[:180] + "\n" + body for h, body in parts], providers.LOCAL
            )
            with db.cursor() as cur:
                cur.executemany(
                    "INSERT INTO pg_temp.candidates VALUES (%s,%s,%s,%s::vector,'before')",
                    [
                        (source, h, body, str(v))
                        for (h, body), v in zip(parts, vectors, strict=True)
                    ],
                )
        db.execute(
            """
            INSERT INTO pg_temp.candidates
            SELECT d.source_path, c.heading, c.body, e.embedding,
                   CASE WHEN d.source_path = ANY(%s) THEN 'after' ELSE 'both' END
            FROM documents d JOIN document_versions v ON v.document_id=d.id
            JOIN chunks c ON c.version_id=v.id JOIN embeddings e ON e.chunk_id=c.id
            WHERE d.tenant='local' AND e.model=%s AND d.source_path NOT LIKE 'rb-%%'
        """,
            (list(ORIGINAL), providers.LOCAL),
        )
        hashes = dict(
            db.execute(
                """
            SELECT DISTINCT d.source_path, v.content_hash
            FROM documents d JOIN document_versions v ON v.document_id=d.id
            JOIN chunks c ON c.version_id=v.id JOIN embeddings e ON e.chunk_id=c.id
            WHERE d.tenant='local' AND e.model=%s AND d.source_path NOT LIKE 'rb-%%'
        """,
                (providers.LOCAL,),
            ).fetchall()
        )
        expected = {
            p.name: hashlib.sha256(p.read_text().encode()).hexdigest()
            for p in ARTICLES.glob("*.md")
        }
        if hashes != expected:
            raise ValueError(
                "Active local revisions differ from bundled articles. Check the index."
            )
        counts = db.execute(
            "SELECT count(distinct source), count(*) FROM pg_temp.candidates WHERE variant <> 'before'"
        ).fetchone()
        if counts != (50, 200):
            raise ValueError(
                "Expected 50 local articles and 200 chunks. Use the bundled index."
            )
        for variant, omit_timeout in [
            ("before", True),
            ("before", False),
            ("after", False),
        ]:
            print("\n", variant, "without net-timeout.md" if omit_timeout else "all 50")
            for question, vector in questions.items():
                if omit_timeout and question == POLICY:
                    continue
                rows = db.execute(
                    """
                    SELECT source, heading, body, 1 - (embedding <=> %s::vector) AS score
                    FROM pg_temp.candidates WHERE variant IN ('both', %s)
                    AND NOT (%s AND source='net-timeout.md')
                    ORDER BY score DESC, source, heading
                """,
                    (vector, variant, omit_timeout),
                ).fetchall()
                hits = [
                    {"source": s, "heading": h, "text": t, "score": v}
                    for s, h, t, v in rows
                ]
                result = rag.answer(question, hits[:5], providers.LOCAL)
                historical = (
                    "extractive" if hits and hits[0]["score"] >= 0.60 else "clarify"
                )
                print(question, "Step 2", historical, "current", result["status"])
                for rank, h in enumerate(hits, 1):
                    label = h["source"] + "#" + h["heading"].split(" > ")[-1].lower()
                    if rank <= (8 if question == TCP else 5):
                        print(f"{rank:2} {label:35} {h['score']:.6f}")


if __name__ == "__main__":
    replay()
