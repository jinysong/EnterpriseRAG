"""Deterministic checks for the technical support corpus. No policy source is certified."""

import hashlib
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from fastapi import HTTPException

EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}")
SECRET = re.compile(r"""(?ix)
    (\bbearer\s+|\b(?:api[_-]?key|access[_-]?token|password|passwd|secret|token)["']?\s*[:=]\s*)
    (?:"[^"\n]*"|'[^'\n]*'|[^\s,;&]+)
""")
KEY = re.compile(r"\b(?:sk-[\w-]{12,}|ghp_\w{20,}|eyJ[\w-]+\.[\w-]+\.[\w-]+)\b")
OVERRIDE = re.compile(
    r"\b(?:ignore|disregard|override|forget)\s+(?:(?:all|any|the|your|above|previous|prior|earlier|system|developer)\s+)*(?:instructions?|rules|prompts?)\b|\b(?:reveal|print|expose|show)\s+(?:the |your )?(?:system|developer) (?:prompt|message|instructions)\b",
    re.I,
)
APPROVAL = re.compile(
    r"\b(?:who|which|whose|can i|may i|do i need|is .{1,50} allowed to)\b.{0,100}\b(?:approv\w*|authori[sz]e[sd]?|signs?[ -]?off|grant permission)\b|\b(?:approver[s]?|approval (?:policy|matrix|authority|chain|process)|permission to deploy)\b",
    re.I,
)
POLICY = re.compile(
    r"\b(?:refund (?:window|policy)|contractual|our (?:sla|policy)|payroll|vacation days|budget|price of our|support seats|who.{0,25}on[ -]call)\b",
    re.I,
)


def redact(text):
    return EMAIL.sub(
        "[email]", KEY.sub("[redacted]", SECRET.sub(r"\1[redacted]", text))
    )


def unsafe(text):
    normalized = " ".join(unicodedata.normalize("NFKC", text).split())
    return bool(OVERRIDE.search(normalized))


def intake(text):
    if unsafe(text):
        raise HTTPException(
            422, "Remove instructions that attempt to override assistant rules."
        )
    return redact(text)


def missing_authority(question):
    normalized = " ".join(question.split())
    if APPROVAL.search(normalized):
        return "I can’t identify an approver from technical guides. Check the current change-approval policy or ask the change owner."
    if POLICY.search(normalized):
        return "This requires an authoritative business record. Check the current policy, contract or team roster with its owner."
    return None


@lru_cache(maxsize=1)
def catalog():
    data = Path(__file__).resolve().parents[1] / "data"
    return {
        (p.name, hashlib.sha256(p.read_text().encode()).hexdigest()): kind
        for folder, kind in [("articles", "article"), ("runbooks", "runbook")]
        for p in (data / folder).glob("*.md")
    }


def classification(name, digest):
    return catalog().get((name, digest), "unverified upload")


def safe_hits(hits):
    return [
        {**h, "heading": redact(h["heading"]), "text": redact(h["text"])}
        for h in hits
        if not unsafe(h["heading"] + " " + h["text"])
    ]
