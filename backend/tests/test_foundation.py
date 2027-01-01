import json
import os
from pathlib import Path
from unittest.mock import patch

import psycopg
import pytest
from fastapi.testclient import TestClient

from backend.main import app, connect

client = TestClient(app)
root = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    "error, reason",
    [
        (psycopg.OperationalError("private"), "database_unavailable"),
        (psycopg.errors.UndefinedTable("private"), "schema_unavailable"),
        (KeyError("private"), "missing_configuration"),
    ],
)
def test_failure_is_isolated(error, reason):
    with patch("backend.main.connect", side_effect=error) as mock:
        assert client.get("/health").json() == {"status": "alive"}
        mock.assert_not_called()
        response = client.get("/ready")
        assert response.status_code == 503
        assert response.json() == {"status": "unavailable", "reason": reason}


def test_ready_checks_schema():
    with patch("backend.main.connect") as mock:
        assert client.get("/ready").json() == {"status": "ready"}
        query = mock.return_value.__enter__.return_value.execute
        query.assert_called_once()
        sql = query.call_args.args[0]
        assert all(
            token in sql for token in ("chat_turns", "index_text", "vector_dims")
        )


def test_sources():
    articles = {p.name: p.read_text() for p in (root / "data/articles").glob("*.md")}
    questions = json.loads((root / "evaluations/questions.json").read_text())
    assert len(articles) >= 10
    assert sum(q["source"] is None for q in questions) >= 2
    covered = set()
    for case in questions:
        if case["source"] is None:
            continue
        name, heading = case["source"].split("#")
        assert f"## {heading}" in articles[name].lower().splitlines()
        covered.add(name)
    assert covered == articles.keys()


@pytest.mark.skipif(os.getenv("LIVE_DB") != "1", reason="requires Compose database")
def test_live_database():
    assert client.get("/ready").status_code == 200
    with connect() as db:
        assert db.execute("SELECT '[1,2]'::vector <-> '[4,6]'::vector").fetchone() == (
            5,
        )
