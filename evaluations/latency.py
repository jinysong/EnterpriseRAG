"""Serial loopback answer latency, including session checks and trace persistence."""

import json
import math
import secrets
from time import perf_counter
from uuid import uuid4

import httpx2

from backend import access, main, providers

from .benchmark import ROOT


def measure():
    password = secrets.token_urlsafe(32)
    name = uuid4().hex
    with main.connect() as db:
        actor = access.register(
            db, "local", access.Member(username=name, password=password, role="viewer")
        )
    try:
        with httpx2.Client(base_url="http://127.0.0.1:8000", timeout=120) as client:
            client.post(
                "/auth/login",
                json=dict(username=name, password=password, tenant="local"),
            ).raise_for_status()
            library = client.get("/documents").raise_for_status().json()
            if library["model"] != providers.LOCAL or len(library["documents"]) != 70:
                raise SystemExit("Use the 70-document local demo")
            cases = json.loads((ROOT / "holdout.json").read_text())

            def ask(question):
                return (
                    client.post("/ask", json={"question": question})
                    .raise_for_status()
                    .json()
                )

            ask("warm up")
            times = []
            for case in cases * 3:
                start = perf_counter()
                result = ask(case["question"])
                times.append(1000 * (perf_counter() - start))
                if (result["status"] == "clarify") != (case["source"] is None):
                    raise SystemExit("Unexpected answer decision")
            times.sort()
            print(
                f"{len(times)} serial requests, p50 {times[29]:.1f} ms, p95 {times[math.ceil(0.95 * len(times)) - 1]:.1f} ms, max {times[-1]:.1f} ms"
            )
    finally:
        with main.connect() as db:
            db.execute("DELETE FROM accounts WHERE id=%s", (actor.id,))


if __name__ == "__main__":
    measure()
