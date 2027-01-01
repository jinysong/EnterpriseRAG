"""Local synthetic incident lookup. Historical fixes are never applied automatically."""

import json
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field, field_validator

from .guardrails import redact

router = APIRouter()
DATA = Path(__file__).resolve().parents[1] / "data"
STOP = set(
    "a an the in is of at how why i with are do for my our and what can me after when it to from this during does on not has".split()
)


def words(text):
    return [
        w
        for w in re.findall(r"[a-z0-9_]+", text.lower())
        if len(w) > 1 and w not in STOP
    ]


@lru_cache(maxsize=1)
def index():
    corpus = json.loads((DATA / "support-tickets/synthetic.json").read_text())
    items = []
    freq = Counter()
    for case in corpus:
        counts = Counter(
            words(
                " ".join(
                    case[k] for k in ("title", "symptoms", "log", "evidence", "article")
                )
            )
        )
        freq.update(counts.keys())
        items.append((case, counts))
    return items, freq, sum(c.total() for _, c in items) / len(items)


def similar(question):
    items, freq, avg = index()
    terms = set(words(question))
    scored = []
    for case, counts in items:
        score = 0
        for term in terms & counts.keys():
            tf = counts[term]
            weight = math.log(1 + (len(items) - freq[term] + 0.5) / (freq[term] + 0.5))
            score += (
                weight * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 * counts.total() / avg))
            )
        if score:
            scored.append((score, case))
    return [
        dict(case, score=round(score, 3))
        for score, case in sorted(scored, key=lambda pair: -pair[0])[:5]
    ]


class Incident(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    symptoms: str = Field(min_length=1, max_length=1500)
    evidence: str = Field(default="", max_length=3000)
    attempted: str = Field(default="", max_length=1500)
    questions: str = Field(default="", max_length=1500)

    @field_validator("*")
    @classmethod
    def sanitize(cls, value):
        return redact(value)


@router.post("/tickets/search")
def search(case: Incident):
    return similar(case.symptoms + " " + case.evidence)


@router.post("/escalations/draft")
def draft(case: Incident):
    matches = search(case)
    return {
        "draft": "\n\n".join(
            [
                "Symptoms\n" + case.symptoms,
                "Observed evidence\n" + (case.evidence or "No evidence recorded yet."),
                "Attempted fixes\n" + (case.attempted or "No attempts recorded."),
                "Open questions\n"
                + (
                    case.questions
                    or "What is the affected scope, first failure time and last known good state?"
                ),
                "Possible analogues · synthetic, unverified\n"
                + (
                    "\n".join(
                        f"{m['id']} — {m['title']} ({m['runbook']})"
                        for m in matches[:3]
                    )
                    or "No matching examples."
                ),
            ]
        )
    }
