"""Synthetic HTTP contract tests: actual FastAPI routing and OAuth scope enforcement."""
import importlib.util
import unittest
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

spec = importlib.util.spec_from_file_location("bga_http_app", Path(__file__).with_name("app.py"))
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

# Reuse the offline cursor: no network, production database, or credentials.
from test_security import FakeCursor


class HttpContractTests(unittest.TestCase):
    def setUp(self):
        self.cursor = FakeCursor()
        self.db_patch = patch.object(api, "db", return_value=nullcontext(self.cursor))
        self.db_patch.start()
        self.addCleanup(self.db_patch.stop)
        self.client = TestClient(api.app)
        self.addCleanup(self.client.close)
        self.record = {
            "schema_version": 2,
            "client_id": "qa-http-client",
            "profile": {"business_name": "Synthetic HTTP Test"},
            "actions": [{"priority": "P1", "owner": "Owner A", "stop_condition": "No capacity"}],
            "decisions": [{"decision": "Initial"}],
        }

    def set_identity(self, workspace, scopes):
        api.app.dependency_overrides[api.identity] = lambda: (
            workspace, "synthetic-user", {"scope": scopes}
        )
        self.addCleanup(api.app.dependency_overrides.clear)

    def test_http_create_read_update_and_workspace_isolation(self):
        self.set_identity("workspace-a", "read:clients write:clients")
        created = self.client.post("/v1/clients", json=self.record)
        self.assertEqual(created.status_code, 201, created.text)
        self.assertEqual(created.json()["record_version"], 1)
        fetched = self.client.get("/v1/clients/qa-http-client")
        self.assertEqual(fetched.status_code, 200)
        self.assertEqual(fetched.json(), self.record)
        changed = {**self.record, "actions": self.record["actions"] + [
            {"priority": "P2", "owner": "Owner B", "stop_condition": "Low margin"}
        ]}
        updated = self.client.put("/v1/clients/qa-http-client", json=changed, headers={"If-Match": "1"})
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()["record_version"], 2)
        self.assertEqual(self.client.get("/v1/clients/qa-http-client").json(), changed)
        self.assertEqual(self.client.put("/v1/clients/qa-http-client", json=changed, headers={"If-Match": "1"}).status_code, 409)
        api.app.dependency_overrides[api.identity] = lambda: (
            "workspace-b", "synthetic-user", {"scope": "read:clients write:clients"}
        )
        self.assertEqual(self.client.get("/v1/clients/qa-http-client").status_code, 404)

    def test_http_missing_scopes_denied(self):
        self.set_identity("workspace-a", "read:clients")
        self.assertEqual(self.client.post("/v1/clients", json=self.record).status_code, 403)
        self.assertEqual(self.client.get("/v1/clients/qa-http-client").status_code, 404)
        api.app.dependency_overrides[api.identity] = lambda: (
            "workspace-a", "synthetic-user", {"scope": "write:clients"}
        )
        self.assertEqual(self.client.get("/v1/clients/qa-http-client").status_code, 403)

    def test_http_missing_auth_denied(self):
        self.assertEqual(self.client.get("/v1/clients/qa-http-client").status_code, 401)


if __name__ == "__main__":
    unittest.main()
