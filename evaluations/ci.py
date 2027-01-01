"""Re-run ingestion, SQL retrieval and decisions with frozen local BGE vectors."""

import argparse
import hashlib
import json
from unittest.mock import patch

import numpy as np

from backend import main, providers, rag

from .benchmark import ROOT
from .guardrails import check

FIXTURE = ROOT / "bge-fixture.npz"


def key(text):
    return hashlib.sha256(text.encode()).hexdigest()


def articles():
    for folder in ("articles", "runbooks"):
        yield from sorted((ROOT.parent / "data" / folder).glob("*.md"))


def refresh():
    inputs = ["warm up"]
    for path in articles():
        _, parts = rag.parse(path.read_text(), path.name)
        inputs.extend(h[:180] + "\n" + body for h, body in parts)
    for split in ("questions", "development", "holdout"):
        inputs.extend(
            case["question"]
            for case in json.loads((ROOT / f"{split}.json").read_text())
        )
    inputs = list(dict.fromkeys(inputs))
    vectors = providers.embed(inputs, providers.LOCAL)
    np.savez_compressed(
        FIXTURE,
        **{
            key(text): np.asarray(v[:384], dtype="float32")
            for text, v in zip(inputs, vectors, strict=True)
        },
    )


def evaluate():
    if providers.model_name() != providers.LOCAL:
        raise SystemExit("Local mode required")
    with main.connect() as db:
        if (
            db.execute(
                "SELECT 1 FROM documents WHERE tenant='local' LIMIT 1"
            ).fetchone()
            or db.execute(
                "SELECT 1 FROM accounts WHERE tenant='local' LIMIT 1"
            ).fetchone()
        ):
            raise SystemExit("Use an empty disposable CI database")
    with np.load(FIXTURE, allow_pickle=False) as fixture:

        def cached(texts, model):
            if model != providers.LOCAL:
                raise ValueError("Unexpected provider")
            return [fixture[key(text)].tolist() + [0.0] * 1152 for text in texts]

        with patch.object(providers, "embed", cached):
            for path in articles():
                rag.ingest(main.connect, path.name, path.read_text())
            check()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    if args.refresh:
        refresh()
    else:
        evaluate()
