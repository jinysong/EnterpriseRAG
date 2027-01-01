from unittest.mock import Mock
from uuid import uuid4

import httpx2 as httpx
import pytest
from fastapi import HTTPException
from openai import RateLimitError

from backend import limits, providers
from backend import observability as obs


def test_rolling_limit(monkeypatch):
    key = uuid4()
    clock = Mock(side_effect=[0, 1, 60])
    monkeypatch.setattr(limits, "monotonic", clock)
    limits.admit(key, 1)
    with pytest.raises(HTTPException) as err:
        limits.admit(key, 1)
    assert err.value.status_code == 429
    limits.admit(key, 1)


def test_metering(monkeypatch):
    token = obs.current.set({})
    try:
        monkeypatch.setenv("RAG_INPUT_USD_PER_MILLION", "3")
        obs.usage("input", 1000)
        obs.usage("input", 2000)
        assert obs.current.get()["estimated_usd"] == pytest.approx(0.009)
        monkeypatch.delenv("RAG_OUTPUT_USD_PER_MILLION", raising=False)
        obs.usage("output", 20)
        assert obs.current.get()["unpriced"]
    finally:
        obs.current.reset(token)


def test_retry_ceiling():
    exc = RateLimitError(
        "busy",
        response=httpx.Response(
            429,
            request=httpx.Request("POST", "https://example.test"),
            headers={"retry-after": "0"},
        ),
        body=None,
    )
    call = Mock(side_effect=exc)
    with pytest.raises(RateLimitError):
        providers.request_with_retry(call)
    assert call.call_count == 2
    assert providers.provider_failure(exc).status_code == 503
    exc.response.headers["retry-after"] = "120"
    call.reset_mock()
    with pytest.raises(RateLimitError):
        providers.request_with_retry(call)
    assert call.call_count == 1
