"""Identity is derived from a signed session and a fresh account lookup."""

import os
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal
from uuid import UUID, uuid4

import jwt
import psycopg
from fastapi import Depends, HTTPException, Request, Response
from pwdlib import PasswordHash
from pydantic import BaseModel, Field

Role = Literal["viewer", "engineer", "admin"]
LEVEL = {"viewer": 1, "engineer": 2, "admin": 3}
COOKIE = "erag_session"
HASH = PasswordHash.recommended()
# A random per-process key supports single-process localhost without a checked-in secret.
EPHEMERAL = secrets.token_urlsafe(48)


def signing_key():
    key = os.getenv("RAG_JWT_SECRET") or EPHEMERAL
    if len(key) < 32:
        raise HTTPException(503, "Invalid session configuration")
    return key


@dataclass(frozen=True)
class Actor:
    id: UUID
    tenant: str
    username: str
    role: Role

    @property
    def level(self):
        return LEVEL[self.role]

    def require(self, role):
        if self.level < LEVEL[role]:
            raise HTTPException(403, "Insufficient workspace permissions")


# CLI evaluation jobs run directly under the local database operator.
OPERATOR = Actor(UUID(int=0), "local", "offline", "admin")

Name = Annotated[str, Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$")]


class Login(BaseModel):
    tenant: Name
    username: Name
    password: str = Field(min_length=12, max_length=256)


class Member(BaseModel):
    username: Name
    password: str = Field(min_length=12, max_length=256)
    role: Role


class Change(BaseModel):
    role: Role
    active: bool


class Permission(BaseModel):
    role: Role


def register(db, tenant, member):
    account = Actor(uuid4(), tenant, member.username.lower(), member.role)
    try:
        db.execute(
            "INSERT INTO accounts(id,tenant,username,password_hash,role) VALUES (%s,%s,%s,%s,%s)",
            (
                account.id,
                tenant,
                account.username,
                HASH.hash(member.password),
                account.role,
            ),
        )
    except psycopg.errors.UniqueViolation as exc:
        raise HTTPException(409, "Account already exists") from exc
    return account


def event(db, user, request, action, target):
    db.execute(
        "INSERT INTO access_events(actor,request_id,action,target) VALUES(%s,%s,%s,%s)",
        (user.id, request.state.request_id, action, str(target)),
    )


def login(db, form, response: Response):
    row = db.execute(
        "SELECT id,password_hash,generation FROM accounts WHERE tenant=%s AND username=%s AND active",
        (form.tenant, form.username.lower()),
    ).fetchone()
    if not row or not HASH.verify(form.password, row[1]):
        raise HTTPException(401, "Invalid credentials")
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {
            "sub": str(row[0]),
            "ver": row[2],
            "iat": now,
            "exp": now + timedelta(hours=1),
            "aud": "enterprise-rag",
        },
        signing_key(),
        algorithm="HS256",
    )
    response.set_cookie(
        COOKIE,
        token,
        httponly=True,
        samesite="strict",
        max_age=3600,
        secure=os.getenv("RAG_HTTPS") == "1",
    )
    return {"status": "signed_in"}


def identify(request: Request):
    from .main import connect

    token = request.cookies.get(COOKIE)
    if not token:
        raise HTTPException(401, "Sign in required")
    try:
        claims = jwt.decode(
            token,
            signing_key(),
            algorithms=["HS256"],
            audience="enterprise-rag",
            options={"require": ["exp", "iat", "sub", "ver"]},
        )
        uid = UUID(claims["sub"])
    except (jwt.InvalidTokenError, ValueError) as exc:
        raise HTTPException(401, "Sign in again") from exc
    with connect() as db:
        row = db.execute(
            "SELECT tenant,username,role FROM accounts WHERE id=%s AND generation=%s AND active",
            (uid, claims["ver"]),
        ).fetchone()
    if not row:
        raise HTTPException(401, "Sign in again")
    request.state.actor = Actor(uid, *row)
    if request.method == "POST" and request.url.path.startswith(
        ("/ask", "/chat", "/search", "/documents")
    ):
        from .limits import admit

        admit(("model", uid), 120)
    return request.state.actor


User = Annotated[Actor, Depends(identify)]
