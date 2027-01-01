"""Authenticated loopback client for manual smoke tests and corpus imports."""

import json
from getpass import getpass
from http.cookiejar import CookieJar
from urllib.request import HTTPCookieProcessor, Request, build_opener


def session():
    opener = build_opener(HTTPCookieProcessor(CookieJar()))

    def post(route, data):
        request = Request(
            "http://127.0.0.1:8000/" + route,
            json.dumps(data).encode(),
            {"Content-Type": "application/json"},
        )
        with opener.open(request, timeout=300) as response:
            return json.load(response)

    post(
        "auth/login",
        dict(
            tenant=input("Workspace [local]: ") or "local",
            username=input("Username: "),
            password=getpass(),
        ),
    )
    return post
