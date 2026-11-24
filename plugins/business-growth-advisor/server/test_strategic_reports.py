"""Strategic planning acceptance tests with portable and real PostgreSQL coverage."""
import base64
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from io import BytesIO
import json
import os
from pathlib import Path
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
import jwt
import psycopg
from pypdf import PdfReader

import app as api
from bga_runtime import strategic, strategic_pdf, workflow

REFERENCE = Path(__file__).resolve().parents[1] / "skills/strategic-business-planning/references/smart-web-advisors.json"


def example():
    report = json.loads(REFERENCE.read_text(encoding="utf-8"))
    report["client_id"] = "synthetic-strategy"
    report["business_name"] = "Synthetic Agency & Studio"
    for item in report["evidence"]:
        if item.get("source"):
            item["source"] = {"name": "Synthetic source", "locator": "synthetic record 1"}
    return report


class StrategicRuntimeTests(unittest.TestCase):
    def test_reference_preserves_missing_data(self):
        report = json.loads(REFERENCE.read_text(encoding="utf-8"))
        self.assertIsNone(strategic.scores(report)[0]["pain"][0]["score"])
        self.assertIsNone(strategic.scores(report)[0]["qualification"][0]["score"])
        doc = strategic.markdown(report)
        for term in ("Unknown / awaiting evidence", "Hypothesis", "Verified fact", "2026-11-24"):
            self.assertIn(term, doc)

    def test_rubric_zero_rounding_and_invalid_inputs(self):
        report = example()
        segment = report["segments"][0]
        segment["profile"]["pains"][0]["factors"] = {"severity": 0, "frequency": 1, "urgency": 3}
        segment["qualification"][0]["factors"] = {"fit": 4, "need": 3, "ability_to_buy": 4, "decision_access": 1}
        values = strategic.scores(report)[0]
        self.assertEqual(values["pain"][0]["score"], 33.3)
        self.assertEqual(values["qualification"][0]["score"], 75)
        segment["profile"]["pains"][0]["factors"]["severity"] = True
        with self.assertRaises(ValueError):
            strategic.validate(report)

    def test_evidence_dates_and_identity(self):
        original = example()
        variants = [
            ("unresolved evidence", lambda r: r["segments"][0]["customer"]["evidence_refs"].append("missing")),
            ("duplicate evidence", lambda r: r["evidence"].append(r["evidence"][0])),
            ("required citation", lambda r: r["evidence"][0].pop("source")),
            ("null byte", lambda r: r.update(decision="one\x00two")),
            ("invalid date", lambda r: r["validation"][0].update(due_date="2026-02-30")),
            ("invalid review order", lambda r: r["validation"][0].update(due_date="2026-06-02", review_date="2026-06-01")),
        ]
        for label, mutate in variants:
            with self.subTest(label=label), self.assertRaises(ValueError):
                report = deepcopy(original)
                mutate(report)
                strategic.validate(report)
        with self.assertRaisesRegex(ValueError, "does not match"):
            strategic.validate(original, "different-client")

    def test_customer_reported_does_not_become_verified(self):
        report = example()
        report["evidence"][0]["classification"] = "customer_reported"
        result = strategic.markdown(report, "marketing")
        self.assertIn("Customer-reported", result)
        self.assertNotIn("Verified fact", result)

    def test_all_formats_and_content(self):
        report = example()
        for kind in strategic.KINDS:
            with self.subTest(kind=kind):
                lead = PdfReader(BytesIO(strategic_pdf.render(report, kind, "leadership")))
                self.assertEqual(len(lead.pages), 1)
                self.assertIn("SMART WEB ADVISORS", lead.pages[0].extract_text())
                consultant = PdfReader(BytesIO(strategic_pdf.render(report, kind, "consultant")))
                text = " ".join(page.extract_text() for page in consultant.pages)
                self.assertIn(strategic.TITLES[kind], text)
                self.assertIn("Synthetic Agency & Studio", text)
        combined = PdfReader(BytesIO(strategic_pdf.render(report, "combined", "consultant")))
        text = " ".join(page.extract_text() for page in combined.pages)
        for label in ("Business Model Canvas", "Qualified inquiries", "Review date", "Source", "Hypothesis"):
            self.assertIn(label.lower(), text.lower())
        report["decision"] = "W" * 1000
        report["business_name"] = "W" * 200
        self.assertEqual(len(PdfReader(BytesIO(strategic_pdf.render(report, "combined", "leadership"))).pages), 1)

    def test_shared_runtime_keeps_legacy_client_record(self):
        report = example()
        record = {"client_id": report["client_id"], "profile": {"business_name": report["business_name"]},
                  "decisions": [{"decision": "legacy history"}]}
        original = deepcopy(record)
        result = workflow.execute({"operation": "strategic_report", "record": record, "report": report,
                                   "edition": "leadership", "include_pdf": True})
        self.assertEqual(record, original)
        self.assertEqual(result["report"], report)
        self.assertEqual(len(PdfReader(BytesIO(base64.b64decode(result["pdf_base64"]))).pages), 1)

    def test_exports_escape_markup_and_filter_handoff_evidence(self):
        report = example()
        report["decision"] = "<script>alert(1)</script>"
        report["marketing"]["metrics"] = [{"text": "Qualified inquiries", "evidence_refs": [],
                                            "unit": "count", "baseline": 0, "target": 3}]
        report["evidence"].append({"id": "private-detail", "classification": "unknown",
                                   "statement": "Unrelated to the marketing brief"})
        self.assertNotIn("<script>", strategic.markdown(report))
        payload = strategic.handoff(report, "example-plan", 4)
        self.assertEqual(payload["approved_plan"]["version"], 4)
        self.assertNotIn("private-detail", {item["id"] for item in payload["evidence"]})
        self.assertEqual(payload["delivery"], "manual_review_and_import")
        self.assertEqual(payload["metrics"][0]["baseline"], 0)
        self.assertIn("Baseline — 0", strategic.markdown(report, "marketing"))


@unittest.skipUnless(os.getenv("BGA_STRATEGIC_TEST_DB") == "disposable", "requires a disposable PostgreSQL fixture")
class StrategicPostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    def setUp(self):
        self.workspace = f"synthetic-strategy-{uuid4()}"
        self.other = f"synthetic-strategy-{uuid4()}"
        self.actor = "synthetic-author"
        self.report = example()
        self.client_id = self.report["client_id"]
        self.path = f"/v1/clients/{self.client_id}/strategic-plans"
        self.record = {"schema_version": 2, "client_id": self.client_id,
                       "profile": {"business_name": self.report["business_name"]},
                       "decisions": [{"decision": "Pre-upgrade decision"}]}
        self.settings = {"OIDC_ISSUER": "https://synthetic-issuer.example/",
                         "OIDC_AUDIENCE": "https://synthetic-api.example/", "DATABASE_URL": os.environ["DATABASE_URL"]}
        self.enterContext(patch.object(api, "config", return_value=self.settings))
        mock = self.enterContext(patch.object(api, "jwks"))
        mock.return_value.get_signing_key_from_jwt.return_value = SimpleNamespace(key=self.key.public_key())
        self.client = self.enterContext(TestClient(api.app))
        self.headers = self.signed()
        for workspace in (self.workspace, self.other):
            resp = self.client.post("/v1/clients", json=self.record, headers=self.signed(workspace=workspace))
            self.assertEqual(resp.status_code, 201, resp.text)
        self.addCleanup(self.remove_synthetic)

    def remove_synthetic(self):
        with psycopg.connect(self.settings["DATABASE_URL"]) as conn:
            for table in ("strategic_report_versions", "client_audit", "client_records"):
                conn.execute(f"DELETE FROM {table} WHERE workspace_id IN (%s, %s)", (self.workspace, self.other))

    def signed(self, workspace=None, scope="read:clients write:clients approve:strategic-reports", version=None, **claims):
        body = {"iss": self.settings["OIDC_ISSUER"], "aud": self.settings["OIDC_AUDIENCE"],
                "sub": self.actor, "scope": scope, "workspace_id": workspace or self.workspace,
                "exp": datetime.now(timezone.utc) + timedelta(minutes=5), **claims}
        token = jwt.encode(body, self.key, algorithm="RS256")
        return {"Authorization": f"Bearer {token}", **({"If-Match": str(version)} if version is not None else {})}

    def create(self, headers=None):
        response = self.client.post(self.path, json=self.report, headers=headers or self.headers)
        self.assertEqual(response.status_code, 201, response.text)
        return f"{self.path}/{response.json()['plan_id']}"

    def test_reports_versions_import_export_recovery_and_existing_client(self):
        plan = self.create()
        self.assertEqual(len(self.client.get(self.path, headers=self.headers).json()["items"]), 1)
        self.assertEqual(self.client.get(plan + "/marketing-handoff", headers=self.headers).status_code, 409)
        edited = deepcopy(self.report)
        edited["decision"] = "A different proposed decision"
        self.assertEqual(self.client.put(plan, json=edited, headers=self.headers).status_code, 428)
        self.assertEqual(self.client.put(plan, json=edited, headers=self.signed(version=1)).json()["version"], 2)
        self.assertEqual(self.client.put(plan, json=edited, headers=self.signed(version=1)).status_code, 409)
        approval = self.client.post(plan + "/approve", headers=self.signed(version=2))
        self.assertEqual(approval.json()["status"], "approved")
        self.assertEqual(approval.json()["source_version"], 2)
        self.assertEqual(self.client.post(plan + "/approve", headers=self.signed(version=3)).status_code, 409)
        pdf = self.client.get(plan + "/export?format=pdf&edition=leadership", headers=self.headers)
        self.assertEqual(len(PdfReader(BytesIO(pdf.content)).pages), 1)
        self.assertIn("no-store", pdf.headers["Cache-Control"])
        selected = self.client.get(plan + "/export?kind=customer_profile&edition=leadership", headers=self.headers)
        self.assertEqual(selected.json()["kind"], "customer_profile")
        exported = self.client.get(plan + "/export", headers=self.headers)
        self.assertEqual(exported.json(), edited)
        imported = self.client.post(self.path, content=exported.content, headers={**self.headers, "Content-Type": "application/json"})
        self.assertEqual(imported.status_code, 201)
        restored = self.client.post(plan + "/restore/1", headers=self.signed(version=3))
        self.assertEqual((restored.json()["version"], restored.json()["status"]), (4, "draft"))
        self.assertEqual(self.client.get(plan, headers=self.headers).json()["report"], self.report)
        self.assertEqual(self.client.get(plan + "/marketing-handoff", headers=self.headers).status_code, 409)
        handoff = self.client.get(plan + "/marketing-handoff?version=3", headers=self.headers)
        self.assertEqual(handoff.json()["approved_plan"]["version"], 3)
        history = self.client.get(plan + "/history", headers=self.headers).json()["items"]
        self.assertEqual([item["operation"] for item in history], ["restore", "approve", "update", "create"])
        self.assertTrue(all(item["actor"] == self.actor for item in history))
        self.assertEqual(self.client.get(f"/v1/clients/{self.client_id}", headers=self.headers).json(), self.record)

    def test_signed_scopes_and_workspace_isolation(self):
        plan = self.create()
        for path in (plan, plan + "/history", plan + "/export", plan + "/marketing-handoff"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 401)
                self.assertEqual(self.client.get(path, headers=self.signed(workspace=self.other)).status_code, 404)
        self.assertEqual(self.client.put(plan, json=self.report, headers=self.signed(workspace=self.other, version=1)).status_code, 404)
        self.assertEqual(self.client.get(plan, headers=self.signed(scope="write:clients")).status_code, 403)
        self.assertEqual(self.client.put(plan, json=self.report, headers=self.signed(scope="read:clients", version=1)).status_code, 403)
        denied = self.client.post(plan + "/approve", headers=self.signed(scope="read:clients write:clients", version=1))
        self.assertEqual(denied.status_code, 403)
        self.assertEqual(self.client.get(plan, headers=self.signed(aud="wrong")).status_code, 401)
        mismatched = self.client.post(self.path, json={**self.report, "client_id": "different-client"}, headers=self.headers)
        self.assertEqual(mismatched.status_code, 422)

    def test_concurrent_update_and_idempotent_import(self):
        headers = {**self.headers, "Idempotency-Key": str(uuid4())}
        plan = self.create(headers)
        self.assertEqual(plan, self.create(headers))
        conflict = self.client.post(self.path, json={**self.report, "decision": "Different JSON"}, headers=headers)
        self.assertEqual(conflict.status_code, 409)

        def update(variant):
            return self.client.put(plan, json={**self.report, "decision": variant}, headers=self.signed(version=1)).status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(update, ("First revision", "Second revision"))), [200, 409])
        self.assertEqual(len(self.client.get(plan + "/history", headers=self.headers).json()["items"]), 2)
