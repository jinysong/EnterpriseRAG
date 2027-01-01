import os
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import Mock

import httpx2 as httpx
import pytest
from fastapi.testclient import TestClient
from openai import APITimeoutError

from backend import main, providers, rag

client = TestClient(main.app)
query = {"question": "How do I troubleshoot restarts?"}
hit = dict(
    id=23,
    source="demo.md",
    revision=1,
    heading="Diagnosis",
    text="Check logs",
    score=0.88,
)


@pytest.fixture(autouse=True)
def use_local(monkeypatch):
    monkeypatch.setenv("RAG_PROVIDER", "local")


def test_overlap_and_nested_paths():
    text = "one" + " two" * 600
    title, parts = rag.parse(
        "# Test\n## Logs\n### App\n" + text + "\n## Code\n```sh\n# comment\n```",
        "test.md",
    )
    assert title == "Test"
    assert [p[0] for p in parts] == ["Test > Logs > App"] * 2 + ["Test > Code"]
    encode = rag.tokenizer().encode_ordinary
    left, right = [encode(p[1]) for p in parts[:2]]
    assert len(left) == 500
    assert left[-75:] == right[:75]
    assert left + right[75:] == encode(text)


def test_unicode_and_blank_input():
    assert all("�" not in part for part in rag.windows("🌱" * 800))
    assert client.post("/ask", json={"question": "  "}).status_code == 422
    assert (
        client.post(
            "/documents", json={"source": "a.md", "markdown": "# Empty"}
        ).status_code
        == 422
    )


@pytest.mark.parametrize("hits", [[], [dict(hit, score=0.12)]])
def test_insufficient_evidence(monkeypatch, hits):
    monkeypatch.setattr(rag, "search", lambda *args: hits)
    result = client.post("/ask", json=query).json()
    assert result["status"] == "clarify" and result["sources"] == []


@pytest.mark.parametrize("ids, status", [([23], 200), ([23, 99], 502), ([], 200)])
def test_remote_citations(monkeypatch, ids, status):
    monkeypatch.setattr(providers, "model_name", lambda: providers.REMOTE)
    monkeypatch.setattr(rag, "search", lambda *args: [hit.copy()])
    stub = Mock()
    stub.responses.parse.return_value.output_parsed = providers.Answer(
        answer="Read logs", citations=ids
    )
    monkeypatch.setattr(providers, "client", lambda: stub)
    response = client.post("/ask", json=query)
    assert response.status_code == status
    if ids == [23]:
        assert response.json()["sources"][0]["url"] == "http://testserver/sources/23"
    elif not ids:
        assert response.json()["status"] == "clarify"


def test_timeout(monkeypatch):
    error = APITimeoutError(request=httpx.Request("POST", "https://example.test"))
    monkeypatch.setattr(providers, "embed", Mock(side_effect=error))
    response = client.post("/ask", json=query)
    assert response.status_code == 504 and "example.test" not in response.text


@pytest.mark.skipif(os.getenv("LIVE_DB") != "1", reason="requires pgvector")
def test_article_lifecycle(monkeypatch):
    # Temporary tables shadow the application tables only for this connection.
    sql = (
        Path(__file__).parents[2] / "infrastructure/migrations/001_foundation.sql"
    ).read_text()
    with main.connect() as db:
        ddl = sql[sql.index("CREATE TABLE") : sql.index("COMMIT;")]
        db.execute(ddl.replace("CREATE TABLE", "CREATE TEMP TABLE"))

        db.execute(
            "ALTER TABLE pg_temp.documents ADD COLUMN index_text text, ADD COLUMN min_role integer DEFAULT 1"
        )

        @contextmanager
        def connect():
            with db.transaction():
                yield db

        monkeypatch.setattr(main, "connect", connect)
        embed = Mock(
            side_effect=lambda texts, model: [[1.0] + [0.0] * 1535 for _ in texts]
        )
        monkeypatch.setattr(providers, "embed", embed)
        article = {"source": "test.md", "markdown": "# A\n## Diagnosis\nOld advice"}
        first = client.post("/documents", json=article).json()
        assert first["revision"] == 1
        assert client.post("/documents", json=article).json()["status"] == "unchanged"
        assert embed.call_count == 1
        source = client.post("/ask", json=query).json()["sources"][0]
        assert "Old advice" in client.get(source["url"]).text
        article["markdown"] = "# A\n## Diagnosis\nNew advice"
        embed.side_effect = lambda *_: [[1.0]]
        assert client.post("/documents", json=article).status_code == 503
        assert "Old advice" in client.get(source["url"]).text
        monkeypatch.setattr(
            providers,
            "embed",
            lambda texts, model: [[1.0] + [0.0] * 1535 for _ in texts],
        )
        new = client.post("/documents", json=article).json()
        assert new["document_id"] == first["document_id"] and new["revision"] == 2
        assert client.get(source["url"]).status_code == 404
        results = client.post("/search", json=query).json()
        assert [h["text"] for h in results] == ["New advice"]
