import os
from uuid import uuid4

import pytest

from backend import access, main


@pytest.fixture(autouse=True)
def isolated_actor(request, monkeypatch):
    if request.module.__name__.split(".")[-1] not in {
        "test_rag",
        "test_workspace",
        "test_quality",
    }:
        yield
        return
    actor = access.OPERATOR
    saved = (
        request.node.name == "test_revision_conflict_and_saved_feedback"
        and os.getenv("LIVE_DB") == "1"
    )
    if saved:
        with main.connect() as db:
            actor = access.register(
                db,
                "local",
                access.Member(username=uuid4().hex, password=uuid4().hex, role="admin"),
            )
    monkeypatch.setitem(main.app.dependency_overrides, access.identify, lambda: actor)
    try:
        yield
    finally:
        if saved:
            with main.connect() as db:
                db.execute("DELETE FROM accounts WHERE id=%s", (actor.id,))
