import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from backend import incidents, main, providers, rag, ranking

client = TestClient(main.app)
root = Path(__file__).parents[2]


def test_corpus_and_split():
    items, _, _ = incidents.index()
    assert len({item["id"] for item, _ in items}) == 100
    assert len({item["runbook"] for item, _ in items}) == 20
    for item, _ in items:
        assert (root / "data" / "articles" / item["article"]).is_file()
        assert (root / "data" / "runbooks" / item["runbook"]).is_file()
    seen = set()
    for split, size in (("development", 30), ("holdout", 20)):
        cases = json.loads((root / "evaluations" / (split + ".json")).read_text())
        assert len(cases) == size
        for case in cases:
            assert case["question"] not in seen
            seen.add(case["question"])
            if case["source"]:
                source, heading = case["source"].split("#")
                assert (
                    "## " + heading
                    in (root / "data/articles" / source)
                    .read_text()
                    .lower()
                    .splitlines()
                )


def test_rrf_rewards_shared_candidate_once():
    a, b, c = ({"id": i} for i in range(3))
    result = ranking.fuse([a, b], [c, b])
    assert [r["id"] for r in result] == [1, 0, 2]
    assert result[0]["rrf"] == pytest.approx(2 / 62)


def test_guided_retrieval_promotes_diagnosis_and_keeps_cosine():
    connect = MagicMock()
    rows = [
        (
            i,
            "guide.md",
            1,
            "Guide > " + ("Diagnosis" if i == 7 else "Symptoms"),
            "example",
            0.95 - i / 100,
            1,
            "example",
        )
        for i in range(9)
    ]
    connect.return_value.__enter__.return_value.execute.side_effect = [rows, rows[::-1]]
    hits = ranking.rank(connect, "symptoms", providers.LOCAL, [1], "guided")
    assert [h["id"] for h in hits[:2]] == [0, 7]
    assert len({h["id"] for h in hits}) == 5
    assert hits[0]["score"] == 0.95
    assert rag.answer("symptoms", hits, providers.LOCAL)["sources"][0]["id"] == 7


def test_guided_template_boundary():
    hit = {
        "score": 0.615,
        "source": "rb-deadline.md",
        "guided_runbook": True,
        "heading": "Triage",
        "text": "check timings",
    }
    assert rag.answer("policy", [hit], providers.LOCAL)["status"] == "clarify"
    assert (
        rag.answer("policy", [dict(hit, score=0.7)], providers.LOCAL)["status"]
        == "extractive"
    )


def test_ticket_draft_does_not_present_historical_fixes_as_attempts():
    case = {
        "symptoms": "SQLSTATE 53300 too_many_connections",
        "evidence": "lab replica scale-up",
    }
    matches = client.post("/tickets/search", json=case).json()
    assert matches[0]["runbook"] == "rb-pool.md"
    draft = client.post("/escalations/draft", json=case).json()["draft"]
    assert "No attempts recorded" in draft and matches[0]["id"] in draft
    assert matches[0]["resolution"] not in draft
    assert (
        client.post("/tickets/search", json={"symptoms": "zzzznonexistent"}).json()
        == []
    )
    assert client.post("/tickets/search", json={"symptoms": " "}).status_code == 422
