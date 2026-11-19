"""Offline dashboard listing regression tests. No live database or secrets."""
import datetime as dt
import importlib.util
import unittest
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("bga_listing_app", Path(__file__).with_name("app.py"))
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)


class ListingCursor:
    def __init__(self):
        self.rows = [
            ("workspace-a", "client-one", 2, "First Company", dt.datetime(2026, 11, 18, 12, tzinfo=dt.timezone.utc)),
            ("workspace-a", "client-two", 1, "Second Company", dt.datetime(2026, 11, 17, 12, tzinfo=dt.timezone.utc)),
            ("workspace-b", "client-secret", 3, "Other Workspace", dt.datetime(2026, 11, 19, 12, tzinfo=dt.timezone.utc)),
        ]
        self.result = []

    def execute(self, sql, params=()):
        assert "FROM client_records WHERE workspace_id=%s" in sql
        assert "LIMIT %s OFFSET %s" in sql
        workspace, limit, offset = params
        assert isinstance(limit, int) and isinstance(offset, int)
        visible = sorted((r for r in self.rows if r[0] == workspace), key=lambda r: (-r[4].timestamp(), r[1]))
        self.result = [(r[1], r[2], r[3], r[4]) for r in visible[offset:offset + limit]]

    def fetchall(self):
        return self.result


class ClientListingTests(unittest.TestCase):
    def setUp(self):
        self.cursor = ListingCursor()
        self.db_patch = patch.object(api, "db", return_value=nullcontext(self.cursor))
        self.db_patch.start()
        self.addCleanup(self.db_patch.stop)

    def test_workspace_isolation(self):
        a = api.list_clients(limit=50, offset=0, principal=("workspace-a", "user-a"))
        b = api.list_clients(limit=50, offset=0, principal=("workspace-b", "user-b"))
        self.assertEqual([x["client_id"] for x in a["items"]], ["client-one", "client-two"])
        self.assertEqual([x["client_id"] for x in b["items"]], ["client-secret"])
        self.assertNotIn("Other Workspace", str(a))
        self.assertNotIn("First Company", str(b))

    def test_pagination_and_metadata(self):
        page1 = api.list_clients(limit=1, offset=0, principal=("workspace-a", "user-a"))
        page2 = api.list_clients(limit=1, offset=1, principal=("workspace-a", "user-a"))
        empty = api.list_clients(limit=1, offset=2, principal=("workspace-a", "user-a"))
        self.assertEqual(page1["items"][0]["record_version"], 2)
        self.assertEqual(page1["items"][0]["business_name"], "First Company")
        self.assertEqual(page1["items"][0]["updated_at"], "2026-11-18T12:00:00+00:00")
        self.assertEqual(page2["items"][0]["client_id"], "client-two")
        self.assertEqual(empty["items"], [])
        self.assertEqual(page2["limit"], 1)
        self.assertEqual(page2["offset"], 1)

    def test_empty_page_retains_requested_pagination(self):
        result = api.list_clients(limit=10, offset=100, principal=("workspace-a", "user-a"))
        self.assertEqual(result["items"], [])
        self.assertEqual(result["limit"], 10)
        self.assertEqual(result["offset"], 100)

    def test_route_declares_authentication_and_query_bounds(self):
        route = next(r for r in api.app.routes if getattr(r, "path", "") == "/v1/clients" and "GET" in getattr(r, "methods", set()))
        self.assertEqual(route.endpoint, api.list_clients)
        params = {p.name: p for p in route.dependant.query_params}
        # Pydantic v2 stores numeric constraints in field metadata rather than Query.ge/le.
        limit_meta = params["limit"].field_info.metadata
        offset_meta = params["offset"].field_info.metadata
        self.assertTrue(any(getattr(m, "ge", None) == 1 for m in limit_meta))
        self.assertTrue(any(getattr(m, "le", None) == 100 for m in limit_meta))
        self.assertTrue(any(getattr(m, "ge", None) == 0 for m in offset_meta))
        self.assertTrue(route.dependant.dependencies)

if __name__ == "__main__":
    unittest.main()
