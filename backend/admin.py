"""Provision a workspace's initial administrator using local database access."""

import argparse
from getpass import getpass

from . import access, main


def bootstrap(tenant, username, password):
    form = access.Login(tenant=tenant, username=username, password=password)
    with main.connect() as db:
        db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (tenant,))
        if db.execute("SELECT 1 FROM accounts WHERE tenant=%s", (tenant,)).fetchone():
            raise SystemExit(
                "Workspace already initialized. Ask its administrator to register a member."
            )
        return access.register(
            db,
            tenant,
            access.Member(username=form.username, password=password, role="admin"),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("tenant")
    parser.add_argument("username")
    args = parser.parse_args()
    secret = getpass("New administrator password (12–256 characters): ")
    if secret != getpass("Confirm password: "):
        raise SystemExit("Passwords differ")
    if not 12 <= len(secret) <= 256:
        raise SystemExit("Use 12–256 characters")
    print(bootstrap(args.tenant, args.username, secret))
