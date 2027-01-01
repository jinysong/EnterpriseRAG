"""Upload the bundled examples to the running local API."""

from pathlib import Path

from .client import session


def main():
    post = session()
    data = Path(__file__).resolve().parents[1] / "data"
    for path in sorted([*data.glob("articles/*.md"), *data.glob("runbooks/*.md")]):
        print(
            path.name,
            post("documents", {"source": path.name, "markdown": path.read_text()}),
        )


if __name__ == "__main__":
    main()
