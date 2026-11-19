"""Regression tests for canonical record preservation (no database required)."""
import copy
import importlib.util
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

APP_PATH = Path(__file__).with_name("app.py")
spec = importlib.util.spec_from_file_location("bga_storage_app", APP_PATH)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class Cursor:
    def __init__(self):
        self.records = {}
        self.audit = []
        self.result = None

    def execute(self, sql, params=()):
        if sql.startswith("INSERT INTO client_records"):
            workspace, client, payload = params
            key = (workspace, client)
            if key in self.records:
                self.result = None
            else:
                self.records[key] = (1, json.loads(payload))
                self.result = (1,)
        elif sql.startswith("INSERT INTO client_audit"):
            self.audit.append(params)
        elif sql.startswith("SELECT payload FROM client_records"):
            record = self.records.get(tuple(params))
            self.result = (copy.deepcopy(record[1]),) if record else None
        elif sql.startswith("SELECT record_version,payload"):
            record = self.records.get(tuple(params))
            self.result = copy.deepcopy(record) if record else None
        elif sql.startswith("UPDATE client_records"):
            payload, revision, workspace, client = params
            self.records[(workspace, client)] = (revision, json.loads(payload))
        else:
            raise AssertionError("Unexpected SQL: " + sql)

    def fetchone(self):
        return self.result


class PreservationTests(unittest.TestCase):
    def setUp(self):
        self.cursor = Cursor()
        self.principal = ("workspace-test", "actor-test")
        self.patch = patch.object(module, "db", return_value=self._db())
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def _db(self):
        from contextlib import nullcontext
        return nullcontext(self.cursor)

    def test_create_get_update_preserves_payload_version(self):
        original = {
            "schema_version": 2,
            "client_id": "qa-landscaping-001",
            "profile": {"business_name": "Sample Valley Landscaping"},
            "version": 17,
            "actions": [{"priority": "P1", "owner": "Owner A", "stop_condition": "Stop A"}],
            "decisions": [{"decision": "Initial"}],
        }
        before = copy.deepcopy(original)
        created = module.create(original, principal=self.principal)
        self.assertEqual(created["record_version"], 1)
        self.assertEqual(original, before)
        self.assertEqual(module.get(original["client_id"], principal=self.principal), before)
        changed = copy.deepcopy(before)
        changed["actions"].append({"priority": "P2", "owner": "Owner B"})
        updated = module.update(original["client_id"], changed, if_match="1", principal=self.principal)
        self.assertEqual(updated["record_version"], 2)
        self.assertEqual(module.get(original["client_id"], principal=self.principal), changed)
        self.assertEqual(changed["version"], 17)
        with self.assertRaises(HTTPException) as error:
            module.update(original["client_id"], changed, if_match="1", principal=self.principal)
        self.assertEqual(error.exception.status_code, 409)

    def test_missing_optional_version_remains_missing(self):
        record = {"schema_version": 2, "client_id": "qa-no-version", "profile": {"business_name": "Test"}}
        module.create(record, principal=self.principal)
        self.assertNotIn("version", module.get(record["client_id"], principal=self.principal))


if __name__ == "__main__":
    unittest.main()
