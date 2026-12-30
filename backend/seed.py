"""Upload the bundled examples to the running local API."""

import json
from pathlib import Path
from urllib.request import Request, urlopen


def main():
    data = Path(__file__).resolve().parents[1] / "data"
    for path in sorted([*data.glob("articles/*.md"), *data.glob("runbooks/*.md")]):
        body = json.dumps({"source": path.name, "markdown": path.read_text()}).encode()
        request = Request(
            "http://127.0.0.1:8000/documents",
            body,
            {"Content-Type": "application/json"},
        )
        with urlopen(request, timeout=300) as response:
            print(path.name, json.load(response))


if __name__ == "__main__":
    main()
