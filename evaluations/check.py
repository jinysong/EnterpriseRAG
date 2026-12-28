"""Report section retrieval and abstention separately against the running API."""

import json
from pathlib import Path
from urllib.request import Request, urlopen


def post(route, question):
    request = Request(
        f"http://127.0.0.1:8000/{route}",
        json.dumps({"question": question}).encode(),
        {"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=120) as response:
        return json.load(response)


def main():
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
