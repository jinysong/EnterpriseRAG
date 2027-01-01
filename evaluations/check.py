"""Report section retrieval and abstention separately against the running API."""

import json
from pathlib import Path

from backend.client import session


def main():
    send = session()

    def post(route, question):
        return send(route, {"question": question})

    cases = json.loads(Path(__file__).with_name("questions.json").read_text())
    scores = {"Recall@5": [], "Abstention": []}
    for case in cases:
        question, expected = case["question"], case["source"]
        if expected is None:
            passed = post("ask", question)["status"] == "clarify"
            scores["Abstention"].append(passed)
        else:
            hits = post("search", question)
            labels = [
                h["source"] + "#" + h["heading"].split(" > ")[-1].lower() for h in hits
            ]
            passed = expected in labels
            scores["Recall@5"].append(passed)
        print("PASS" if passed else "MISS", question)
    for name, values in scores.items():
        print(f"{name}: {sum(values)}/{len(values)}")


if __name__ == "__main__":
    main()
