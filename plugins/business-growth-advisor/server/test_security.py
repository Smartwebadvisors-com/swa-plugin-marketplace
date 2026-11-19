"""Offline security regression tests; synthetic records only, no live database."""
import copy
import importlib.util
import json
import unittest
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch
from fastapi import HTTPException

spec = importlib.util.spec_from_file_location("bga_security_app", Path(__file__).with_name("app.py"))
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)


class FakeCursor:
    def __init__(self):
        self.records = {}
        self.audit = []
        self.result = None

    def execute(self, sql, params=()):
        if sql.startswith("INSERT INTO client_records"):
            workspace, client, payload = params
            key = (workspace, client)
            self.result = None if key in self.records else (1,)
            if self.result:
                self.records[key] = (1, json.loads(payload))
        elif sql.startswith("INSERT INTO client_audit"):
            self.audit.append(params)
        elif sql.startswith("SELECT payload FROM client_records"):
            row = self.records.get(tuple(params))
            self.result = (copy.deepcopy(row[1]),) if row else None
        elif sql.startswith("SELECT record_version,payload"):
            self.result = copy.deepcopy(self.records.get(tuple(params)))
        elif sql.startswith("UPDATE client_records"):
            payload, version, workspace, client = params
            self.records[(workspace, client)] = (version, json.loads(payload))
        elif sql.startswith("SELECT 1 FROM client_records"):
            self.result = (1,) if tuple(params) in self.records else None
        elif sql.startswith("SELECT actor_id,operation"):
            workspace, client = params
            self.result = [row for row in self.audit if row[0] == workspace and row[1] == client]
        else:
            raise AssertionError("Unexpected SQL: " + sql)

    def fetchone(self):
        return self.result

    def fetchall(self):
        return []


class SecurityTests(unittest.TestCase):
    def setUp(self):
        self.cursor = FakeCursor()
        self.patcher = patch.object(api, "db", return_value=nullcontext(self.cursor))
        self.patcher.start()
        self.addCleanup(self.patcher.stop)
        self.record = {
            "schema_version": 2,
            "client_id": "qa-landscaping-001",
            "profile": {"business_name": "Synthetic Landscaping"},
            "actions": [
                {"priority": "P1", "owner": "A", "due_date": "2026-12-01", "review_date": "2026-12-05", "metric": "20 inquiries", "stop_condition": "No capacity"},
                {"priority": "P2", "owner": "B", "due_date": "2026-12-08", "review_date": "2026-12-12", "metric": "8 bookings", "stop_condition": "Cost too high"},
                {"priority": "P3", "owner": "C", "due_date": "2026-12-15", "review_date": "2026-12-20", "metric": "40% booking", "stop_condition": "Quality decline"}
            ],
            "decisions": [{"decision": "Initial"}],
            "inquiries": 20, "booked_jobs": 8, "unresolved_inquiries": 12,
        }

    def assert_http(self, code, action):
        with self.assertRaises(HTTPException) as error:
            action()
        self.assertEqual(error.exception.status_code, code)

    def test_tenant_isolation_and_round_trip(self):
        a, b = ("tenant-a", "actor-a"), ("tenant-b", "actor-b")
        original = copy.deepcopy(self.record)
        self.assertEqual(api.create(original, principal=a)["record_version"], 1)
        self.assertEqual(api.get(original["client_id"], principal=a), original)
        self.assert_http(404, lambda: api.get(original["client_id"], principal=b))
        self.assert_http(404, lambda: api.update(original["client_id"], original, if_match="1", principal=b))
        self.assert_http(404, lambda: api.history(original["client_id"], principal=b))
        self.assertEqual(api.create(original, principal=b)["record_version"], 1)
        self.assertEqual(api.get(original["client_id"], principal=b), original)
        changed = copy.deepcopy(original)
        changed["actions"][0]["owner"] = "New Owner"
        self.assertEqual(api.update(original["client_id"], changed, if_match="1", principal=a)["record_version"], 2)
        self.assertEqual(api.get(original["client_id"], principal=a), changed)
        self.assertEqual(api.get(original["client_id"], principal=b), original)
        self.assert_http(409, lambda: api.update(original["client_id"], changed, if_match="1", principal=a))
        self.assert_http(409, lambda: api.create(original, principal=a))
        self.assertEqual(api.get(original["client_id"], principal=b), original)

    def test_append_only_decisions_and_id_consistency(self):
        principal = ("tenant-a", "actor-a")
        api.create(self.record, principal=principal)
        rewritten = copy.deepcopy(self.record)
        rewritten["decisions"] = []
        self.assert_http(422, lambda: api.update(self.record["client_id"], rewritten, if_match="1", principal=principal))
        self.assert_http(428, lambda: api.update(self.record["client_id"], self.record, if_match=None, principal=principal))
        wrong = copy.deepcopy(self.record)
        wrong["client_id"] = "another-client"
        self.assert_http(422, lambda: api.update(self.record["client_id"], wrong, if_match="1", principal=principal))

    def test_bearer_required_and_invalid_token(self):
        self.assert_http(401, lambda: api.identity(None))
        self.assert_http(401, lambda: api.identity("Basic something"))
        with patch.object(api, "jwks") as jwks:
            from jwt import InvalidTokenError
            jwks.return_value.get_signing_key_from_jwt.side_effect = InvalidTokenError()
            self.assert_http(401, lambda: api.identity("Bearer invalid"))

    def test_oauth_scope_authorization(self):
        from fastapi.params import Depends as DependsParam
        read = api.read_clients.__defaults__[0]
        write = api.write_clients.__defaults__[0]
        self.assertIsInstance(read, DependsParam)
        self.assertIsInstance(write, DependsParam)
        read_principal = ("tenant-a", "actor-a", {"scope": "read:clients"})
        write_principal = ("tenant-a", "actor-a", {"scope": "write:clients"})
        self.assertEqual(api.read_clients(read_principal), ("tenant-a", "actor-a"))
        self.assertEqual(api.write_clients(write_principal), ("tenant-a", "actor-a"))
        self.assert_http(403, lambda: api.write_clients(read_principal))
        self.assert_http(403, lambda: api.read_clients(write_principal))
        self.assert_http(403, lambda: api.read_clients(("tenant-a", "actor-a", {"scope": "read:clients-extra"})))
        self.assert_http(403, lambda: api.read_clients(("tenant-a", "actor-a", {})))

    def test_routes_enforce_correct_scopes(self):
        """Exercise actual FastAPI dependency wiring, not only helper functions."""
        expected = {
            ("POST", "/v1/clients"): api.write_clients,
            ("GET", "/v1/clients"): api.read_clients,
            ("GET", "/v1/clients/{client_id}"): api.read_clients,
            ("PUT", "/v1/clients/{client_id}"): api.write_clients,
            ("GET", "/v1/clients/{client_id}/history"): api.read_clients,
        }
        for (method, path), required in expected.items():
            with self.subTest(method=method, path=path):
                route = next(
                    r for r in api.app.routes
                    if getattr(r, "path", None) == path and method in getattr(r, "methods", set())
                )
                self.assertTrue(
                    any(dep.call is required for dep in route.dependant.dependencies),
                    "Route missing required OAuth scope dependency",
                )

    def test_workspace_claim_required(self):
        class Key:
            key = "mock-key"
        with patch.object(api, "jwks") as jwks, patch.object(api, "config") as cfg, patch.object(api.jwt, "decode") as decode:
            jwks.return_value.get_signing_key_from_jwt.return_value = Key()
            cfg.return_value = {"OIDC_AUDIENCE": "test-aud", "OIDC_ISSUER": "https://issuer.example/"}
            decode.return_value = {"sub": "test-user"}
            self.assert_http(403, lambda: api.identity("Bearer synthetic"))
            decode.return_value = {"sub": "test-user", "workspace_id": "tenant-a"}
            self.assertEqual(api.identity("Bearer synthetic"), ("tenant-a", "test-user", {"sub": "test-user", "workspace_id": "tenant-a"}))
            self.assertEqual(decode.call_args.kwargs["algorithms"], ["RS256"])
            self.assertEqual(decode.call_args.kwargs["audience"], "test-aud")


if __name__ == "__main__":
    unittest.main()
