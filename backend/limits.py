"""Bounded per-process rolling minute limits for local deployments."""

from collections import deque
from threading import Lock
from time import monotonic

from fastapi import HTTPException

windows = {}
lock = Lock()


def admit(key, limit):
    with lock:
        now = monotonic()
        if len(windows) >= 10000 and key not in windows:
            for old in list(windows):
                if windows[old][-1] <= now - 60:
                    del windows[old]
            if len(windows) >= 10000:
                raise HTTPException(
                    429, "Busy. Retry later", headers={"Retry-After": "60"}
                )
        window = windows.setdefault(key, deque())
        while window and window[0] <= now - 60:
            window.popleft()
        if len(window) >= limit:
            raise HTTPException(
                429,
                "Request limit reached",
                headers={"Retry-After": str(int(60 - (now - window[0])) + 1)},
            )
        window.append(now)
