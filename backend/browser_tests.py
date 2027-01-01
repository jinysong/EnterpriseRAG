"""Run Playwright against local services with a disposable workspace."""

import os
import secrets
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

from . import admin, main


def cleanup(tenant):
    with main.connect() as db:
        db.execute(
            "DELETE FROM access_events WHERE actor IN (SELECT id FROM accounts WHERE tenant=%s)",
            (tenant,),
        )
        db.execute("DELETE FROM documents WHERE tenant=%s", (tenant,))
        db.execute("DELETE FROM accounts WHERE tenant=%s", (tenant,))


if __name__ == "__main__":
    tenant = "test_" + uuid4().hex
    password = secrets.token_urlsafe(32)
    admin.bootstrap(tenant, "tester", password)
    try:
        subprocess.run(
            ["node", "demo.mjs"] if sys.argv[1:] == ["--demo"] else ["npm", "test"],
            cwd=Path(__file__).resolve().parents[1] / "frontend",
            env={**os.environ, "TEST_TENANT": tenant, "TEST_PASSWORD": password},
            check=True,
        )
    finally:
        cleanup(tenant)
