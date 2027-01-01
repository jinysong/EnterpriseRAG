"""Replay the released guided baseline and fail on individual regressions."""

import json

from .benchmark import ROOT, evaluate


def check():
    regressions = []
    for split in ("questions", "development", "holdout"):
        current = evaluate(split, ("guided",))
        rows = current["experiments"]["guided"]["cases"]
        print(split)
        if split == "questions":
            for row in rows:
                if (row["source"] and not row["rank"]) or (
                    not row["source"] and row["decision"] != "clarify"
                ):
                    regressions.append(row["question"])
            continue
        baseline = json.loads((ROOT / "results" / f"{split}.json").read_text())
        if current["corpus_sha256"] != baseline["corpus_sha256"]:
            raise SystemExit("Corpus differs from the released experiment")
        prior = baseline["experiments"]["guided"]["cases"]
        for a, b in zip(prior, rows, strict=True):
            target = b["source"]
            if (a["question"], a["source"]) != (b["question"], target):
                raise SystemExit("Labels or ordering changed")
            if a["decision"] != b["decision"] or a["selected"] != b["selected"]:
                print(
                    "Changed",
                    b["question"],
                    a["decision"],
                    "->",
                    b["decision"],
                    b["top"],
                    b["cosine"],
                )
            if target and target not in b["selected"]:
                print("Citation miss", b["question"], b["selected"])
            if (
                (a["rank"] and not b["rank"])
                or (target in a["selected"] and target not in b["selected"])
                or (not target and b["decision"] != "clarify")
            ):
                regressions.append(b["question"])
    if regressions:
        raise SystemExit(f"Review failures: {regressions}")


if __name__ == "__main__":
    check()
