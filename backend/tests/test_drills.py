"""Failure injection exists only inside this test process."""

import os
import time
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import httpx2
import psycopg
import pytest
from fastapi.testclient import TestClient
from openai import RateLimitError

from backend import admin, main, providers
from backend.browser_tests import cleanup

pytestmark = pytest.mark.skipif(
    os.getenv("LIVE_DB") != "1", reason="disposable test workspace"
)
vector = [1.0] + [0.0] * 1535
query = {"question": "Which Orchid relay is blinking?"}


@pytest.fixture
def lab(monkeypatch):
    tenant = uuid4().hex
    password = uuid4().hex
    monkeypatch.setenv("RAG_PROVIDER", "local")
    monkeypatch.setattr(providers, "embed", lambda texts, model: [vector] * len(texts))
    admin.bootstrap(tenant, "investigator", password)
    try:
        client = TestClient(main.app)
        assert client.post(
            "/auth/login",
            json=dict(tenant=tenant, username="investigator", password=password),
        ).is_success
        yield client
    finally:
        cleanup(tenant)


def inspect(client, response):
    rid = response.headers["x-request-id"]
    row = client.get("/operations/traces/" + rid).json()
    assert row["status"] == response.status_code
    print(
        row["route"],
        rid,
        row["status"],
        row["detail"].get("stages_ms"),
        row["next_check"],
    )
    return row


def publish(client, color):
    return client.post(
        "/documents",
        json={
            "source": "relay.md",
            "markdown": "# Orchid\n## Diagnosis\nInspect the " + color + " relay.",
        },
    )


def test_database_outage(lab, monkeypatch, caplog):
    with monkeypatch.context() as fault:
        fault.setattr(
            main, "connect", Mock(side_effect=psycopg.OperationalError("synthetic"))
        )
        assert (
            lab.get("/health").status_code == 200
            and lab.get("/ready").status_code == 503
        )
        result = lab.post("/ask", json=query)
        assert (
            result.status_code == 503 and result.headers["x-request-id"] in caplog.text
        )
        assert "synthetic" not in result.text
    assert lab.get("/ready").status_code == 200
    assert lab.post("/ask", json=query).is_success


def test_stale_index_and_failed_ingest(lab):
    first = publish(lab, "amber").json()
    old = lab.post("/ask", json=query).json()
    assert "amber" in old["answer"]
    failed = lab.post("/documents/upload", files={"file": ("relay.md", b"")})
    assert failed.status_code == 422
    assert "extracted text" in inspect(lab, failed)["next_check"]
    assert "amber" in lab.post("/ask", json=query).json()["answer"]
    assert publish(lab, "blue").json()["revision"] == first["revision"] + 1
    assert lab.get(old["sources"][0]["url"]).status_code == 404
    assert "blue" in lab.post("/ask", json=query).json()["answer"]
    assert lab.get("/operations/summary").json()["ingestion_errors"] == 1


def test_slow_embedding_and_policy(lab, monkeypatch):
    publish(lab, "amber")

    def delayed(*args):
        time.sleep(0.08)
        return [vector]

    with monkeypatch.context() as fault:
        fault.setattr(providers, "embed", delayed)
        slow = inspect(lab, lab.post("/ask", json=query))
        assert slow["detail"]["stages_ms"]["embedding"] >= 75
    assert lab.post("/ask", json=query).is_success
    response = lab.post("/ask", json={"question": "Who approves Orchid deployment?"})
    trace = inspect(lab, response)
    assert trace["detail"]["candidates"][0]["score"] == 1
    assert not trace["detail"]["citations"] and "policy owner" in trace["next_check"]


def test_provider_throttle_and_usage(lab, monkeypatch):
    # Re-enable the real provider adapter around an in-memory SDK transport.
    monkeypatch.setattr(providers, "embed", REAL_EMBED)
    monkeypatch.setattr(providers, "model_name", lambda: providers.REMOTE)
    monkeypatch.setenv("RAG_EMBEDDING_USD_PER_MILLION", "2")
    monkeypatch.setenv("RAG_INPUT_USD_PER_MILLION", "3")
    monkeypatch.setenv("RAG_OUTPUT_USD_PER_MILLION", "6")
    api = Mock()
    monkeypatch.setattr(providers, "client", lambda: api)
    embed = api.embeddings.create
    embed.return_value = SimpleNamespace(
        usage=SimpleNamespace(total_tokens=10),
        data=[SimpleNamespace(index=0, embedding=vector)],
    )
    assert publish(lab, "amber").is_success
    generate = api.responses.parse
    generate.side_effect = RateLimitError(
        "busy",
        response=httpx2.Response(
            429,
            request=httpx2.Request("POST", "https://example.test"),
            headers={"retry-after": "0"},
        ),
        body=None,
    )
    failed = lab.post("/ask", json=query)
    assert failed.status_code == 503 and generate.call_count == 2
    trace = inspect(lab, failed)
    assert (
        trace["detail"]["failure"] == "generation"
        and "throttled" in trace["next_check"]
    )
    chunk = trace["detail"]["candidates"][0]["chunk"]
    generate.side_effect = None
    for size in (1000, 10000):
        generate.return_value = SimpleNamespace(
            usage=SimpleNamespace(input_tokens=size, output_tokens=100),
            output_parsed=providers.Answer(
                answer="Inspect the amber relay", citations=[chunk]
            ),
        )
        response = lab.post("/ask", json=query)
        assert response.json()["status"] == "generated"
        assert inspect(lab, response)["detail"]["estimated_usd"] == pytest.approx(
            (20 + size * 3 + 600) / 1e6
        )
    assert lab.get("/operations/summary").json()["tokens"] == 11240


REAL_EMBED = providers.embed
