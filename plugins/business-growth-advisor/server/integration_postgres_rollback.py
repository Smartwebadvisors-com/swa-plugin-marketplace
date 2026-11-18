#!/usr/bin/env python3
"""Opt-in live PostgreSQL API integration test. Synthetic data; transaction ROLLBACK.
Never invoked by the standard GitHub runner. Requires DATABASE_URL supplied securely.
Does not start the API, expose a port, change schema, or touch other databases.
"""
import copy
import json
import os
import sys
import uuid
from contextlib import contextmanager
from unittest.mock import patch

import psycopg
from fastapi import HTTPException
import app


def expect(code, fn):
    try:
        fn()
    except HTTPException as exc:
        assert exc.status_code == code, f"expected HTTP {code}, got {exc.status_code}"
    else:
        raise AssertionError(f"expected HTTP {code}")


def main():
    dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        raise SystemExit("SKIP: DATABASE_URL not supplied")
    client = "qa-" + uuid.uuid4().hex[:16]
    a = "qa-tenant-a-" + uuid.uuid4().hex
    b = "qa-tenant-b-" + uuid.uuid4().hex
    record = {
        "schema_version": 2,
        "client_id": client,
        "profile": {"business_name": "SYNTHETIC TEST - NO REAL CLIENT"},
        "actions": [
            {"priority": "P1", "owner": "A", "due_date": "2026-12-01", "review_date": "2026-12-05", "metric": "20 inquiries", "stop_condition": "Stop A"},
            {"priority": "P2", "owner": "B", "due_date": "2026-12-08", "review_date": "2026-12-12", "metric": "8 bookings", "stop_condition": "Stop B"},
            {"priority": "P3", "owner": "C", "due_date": "2026-12-15", "review_date": "2026-12-20", "metric": "40% booking", "stop_condition": "Stop C"},
        ],
        "decisions": [{"decision": "Initial"}],
        "inquiries": 20, "booked_jobs": 8, "unresolved_inquiries": 12,
    }
    with psycopg.connect(dsn, autocommit=False, connect_timeout=5) as conn:
        # Refuse any database other than the dedicated BGA database.
        assert conn.execute("SELECT current_database()").fetchone()[0] == "bga_clients", "Wrong database"
        @contextmanager
        def test_db():
            with conn.cursor() as cur:
                yield cur
        try:
            with patch.object(app, "db", test_db):
                assert app.create(copy.deepcopy(record), principal=(a, "synthetic-a"))["record_version"] == 1
                assert app.get(client, principal=(a, "synthetic-a")) == record
                expect(404, lambda: app.get(client, principal=(b, "synthetic-b")))
                expect(404, lambda: app.update(client, record, if_match="1", principal=(b, "synthetic-b")))
                expect(404, lambda: app.history(client, principal=(b, "synthetic-b")))
                assert app.create(copy.deepcopy(record), principal=(b, "synthetic-b"))["record_version"] == 1
                # Exercise the dashboard listing against actual PostgreSQL with
                # two independent workspaces and a shared synthetic client ID.
                listing_a = app.list_clients(limit=100, offset=0, principal=(a, "synthetic-a"))
                listing_b = app.list_clients(limit=100, offset=0, principal=(b, "synthetic-b"))
                assert len([x for x in listing_a["items"] if x["client_id"] == client]) == 1
                assert len([x for x in listing_b["items"] if x["client_id"] == client]) == 1
                assert all(x["client_id"] != client for x in app.list_clients(limit=100, offset=0, principal=("qa-empty-" + uuid.uuid4().hex, "synthetic-c"))["items"])
                assert listing_a["items"][0]["business_name"] == "SYNTHETIC TEST - NO REAL CLIENT"
                assert any(x["record_version"] == 1 for x in listing_a["items"] if x["client_id"] == client)
                changed = copy.deepcopy(record)
                changed["actions"][0]["owner"] = "Changed"
                assert app.update(client, changed, if_match="1", principal=(a, "synthetic-a"))["record_version"] == 2
                assert app.get(client, principal=(a, "synthetic-a")) == changed
                assert app.get(client, principal=(b, "synthetic-b")) == record
                expect(409, lambda: app.update(client, changed, if_match="1", principal=(a, "synthetic-a")))
                expect(409, lambda: app.create(record, principal=(a, "synthetic-a")))
                assert len(app.history(client, principal=(a, "synthetic-a"))) == 2
                assert len(app.history(client, principal=(b, "synthetic-b"))) == 1
            print("PASS: PostgreSQL CRUD, listing, three priorities, version conflict, audit and workspace isolation")
        finally:
            conn.rollback()
    # A separate connection proves synthetic records were not persisted.
    with psycopg.connect(dsn, connect_timeout=5) as conn:
        assert conn.execute(
            "SELECT count(*) FROM client_records WHERE client_id=%s AND workspace_id IN (%s,%s)",
            (client, a, b)
        ).fetchone()[0] == 0
        assert conn.execute(
            "SELECT count(*) FROM client_audit WHERE client_id=%s AND workspace_id IN (%s,%s)",
            (client, a, b)
        ).fetchone()[0] == 0
    print("PASS: transaction rolled back; no synthetic records or audit entries retained")
    print("NOT TESTED: live signed Auth0 token, API HTTP/TLS, restore, off-host backup")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("FAIL: integration check (" + type(exc).__name__ + "); no credentials printed", file=sys.stderr)
        raise SystemExit(1)
