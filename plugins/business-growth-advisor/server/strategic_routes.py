"""Workspace-scoped, append-only strategic planning storage and exports."""
import json
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response
from psycopg.types.json import Jsonb

from bga_runtime import strategic, strategic_pdf


def routes(db, read_clients, write_clients, approve_reports):
    router = APIRouter(prefix="/v1/clients/{client_id}/strategic-plans",
                       dependencies=[Depends(private_response)])
    Reader = Annotated[tuple, Depends(read_clients)]
    Writer = Annotated[tuple, Depends(write_clients)]
    Approver = Annotated[tuple, Depends(approve_reports)]

    @router.get("")
    def plans(client_id: str, principal: Reader, limit: int = Query(50, ge=1, le=100),
              offset: int = Query(0, ge=0)):
        workspace, _ = principal
        with db() as cur:
            require_client(cur, workspace, client_id)
            cur.execute(
                """SELECT DISTINCT ON (plan_id) plan_id, version, status, operation, actor_id, created_at, source_version
                   FROM strategic_report_versions WHERE workspace_id=%s AND client_id=%s
                   ORDER BY plan_id, version DESC LIMIT %s OFFSET %s""",
                (workspace, client_id, limit, offset),
            )
            return {"items": [metadata(row) for row in cur.fetchall()], "limit": limit, "offset": offset}

    @router.post("", status_code=201)
    def create(client_id: str, report: dict, principal: Writer, idempotency_key: UUID | None = Header(None)):
        workspace, actor = principal
        validated(report, client_id)
        with db() as cur:
            require_client(cur, workspace, client_id, lock=idempotency_key is not None)
            plan_id = idempotency_key or uuid4()
            return append(cur, workspace, client_id, plan_id, 1, "draft", "create", actor, report)

    @router.get("/{plan_id}")
    def get(client_id: str, plan_id: UUID, principal: Reader, version: int | None = Query(None, ge=1)):
        workspace, _ = principal
        with db() as cur:
            return load(cur, workspace, client_id, plan_id, version)

    @router.get("/{plan_id}/history")
    def history(client_id: str, plan_id: UUID, principal: Reader,
                limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0)):
        workspace, _ = principal
        with db() as cur:
            cur.execute(
                """SELECT plan_id, version, status, operation, actor_id, created_at, source_version
                   FROM strategic_report_versions WHERE workspace_id=%s AND client_id=%s AND plan_id=%s
                   ORDER BY version DESC LIMIT %s OFFSET %s""",
                (workspace, client_id, plan_id, limit, offset),
            )
            rows = cur.fetchall()
            if not rows and not offset:
                raise HTTPException(404, "Strategic plan not found")
            if not rows:
                load(cur, workspace, client_id, plan_id)
        return {"items": [metadata(row) for row in rows], "limit": limit, "offset": offset}

    def revise(client_id, plan_id, principal, if_match, operation, report=None, source_version=None):
        workspace, actor = principal
        expected = observed_version(if_match)
        if report is not None:
            validated(report, client_id)
        with db() as cur:
            # Serialize this client's revisions to make the observed-version check atomic.
            require_client(cur, workspace, client_id, lock=True)
            current = load(cur, workspace, client_id, plan_id)
            if current["version"] != expected:
                raise HTTPException(409, "Strategic plan version conflict")
            if operation == "approve":
                if current["status"] != "draft":
                    raise HTTPException(409, "Only the current draft can be approved")
                source_version = current["version"]
                report = current["report"]
            if operation == "restore":
                if source_version >= current["version"]:
                    raise HTTPException(422, "Select an earlier version to restore")
                report = load(cur, workspace, client_id, plan_id, source_version)["report"]
            status = "approved" if operation == "approve" else "draft"
            return append(cur, workspace, client_id, plan_id, expected + 1, status, operation,
                          actor, report, source_version)

    @router.put("/{plan_id}")
    def update(client_id: str, plan_id: UUID, report: dict, principal: Writer, if_match: str | None = Header(None)):
        return revise(client_id, plan_id, principal, if_match, "update", report)

    @router.post("/{plan_id}/approve")
    def approve(client_id: str, plan_id: UUID, principal: Approver, if_match: str | None = Header(None)):
        return revise(client_id, plan_id, principal, if_match, "approve")

    @router.post("/{plan_id}/restore/{source_version}")
    def restore(client_id: str, plan_id: UUID, source_version: int, principal: Writer,
                if_match: str | None = Header(None)):
        if source_version < 1:
            raise HTTPException(422, "Source version must be positive")
        return revise(client_id, plan_id, principal, if_match, "restore", source_version=source_version)

    @router.get("/{plan_id}/export")
    def export(client_id: str, plan_id: UUID, principal: Reader, version: int | None = Query(None, ge=1),
               format: Literal["json", "pdf", "markdown"] = "json",
               kind: Literal["combined", "business_model_canvas", "value_proposition_canvas", "customer_profile",
                             "value_map", "customer_scoring", "validation_plan", "recommendations", "marketing"] = "combined",
               edition: Literal["leadership", "consultant"] = "consultant"):
        workspace, _ = principal
        with db() as cur:
            saved = load(cur, workspace, client_id, plan_id, version)
        report = saved["report"]
        if format == "json":
            document = report
            if (kind, edition) != ("combined", "consultant"):
                document = {
                    "schema_version": 1, "client_id": client_id, "business_name": report["business_name"],
                    "plan_id": str(plan_id), "version": saved["version"], "status": saved["status"],
                    "kind": kind, "edition": edition, "title": strategic.TITLES[kind],
                    "sections": [{"heading": heading, "entries": entries}
                                 for heading, entries in strategic.edition(report, kind, edition)],
                }
            data = json.dumps(document, ensure_ascii=False, allow_nan=False, indent=2)
            mime, suffix = "application/json", "json"
        elif format == "pdf":
            data = strategic_pdf.render(report, kind, edition, saved)
            mime, suffix = "application/pdf", "pdf"
        else:
            data = strategic.markdown(report, kind, edition)
            mime, suffix = "text/markdown", "md"
        filename = f"{plan_id}-v{saved['version']}-{kind}-{edition}.{suffix}"
        return Response(data, media_type=mime, headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        })

    @router.get("/{plan_id}/marketing-handoff")
    def marketing_handoff(client_id: str, plan_id: UUID, principal: Reader, version: int | None = Query(None, ge=1)):
        workspace, _ = principal
        with db() as cur:
            saved = load(cur, workspace, client_id, plan_id, version)
        if saved["status"] != "approved":
            raise HTTPException(409, "An approved strategic plan version is required")
        try:
            return strategic.handoff(saved["report"], str(plan_id), saved["version"])
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from None

    return router


def private_response(response: Response):
    response.headers["Cache-Control"] = "private, no-store"


def validated(report, client_id):
    try:
        strategic.validate(report, client_id)
    except (ValueError, TypeError, RecursionError) as exc:
        raise HTTPException(422, str(exc)) from None


def observed_version(value):
    if value is None or not value.isascii() or not value.isdecimal() or len(value) > 10 or int(value) < 1:
        raise HTTPException(428, "If-Match must be the observed integer strategic plan version")
    return int(value)


def require_client(cur, workspace, client_id, lock=False):
    query = "SELECT 1 FROM client_records WHERE workspace_id=%s AND client_id=%s"
    cur.execute(query + (" FOR UPDATE" if lock else ""), (workspace, client_id))
    if cur.fetchone() is None:
        raise HTTPException(404, "Client not found")


def metadata(row):
    plan_id, version, status, operation, actor, created, source = row[:7]
    return {"plan_id": str(plan_id), "version": version, "status": status, "operation": operation,
            "actor": actor, "created_at": created.isoformat(), "source_version": source}


def load(cur, workspace, client_id, plan_id, version=None):
    query = """SELECT plan_id, version, status, operation, actor_id, created_at, source_version, payload
               FROM strategic_report_versions WHERE workspace_id=%s AND client_id=%s AND plan_id=%s"""
    args = (workspace, client_id, plan_id)
    if version is None:
        cur.execute(query + " ORDER BY version DESC LIMIT 1", args)
    else:
        cur.execute(query + " AND version=%s", (*args, version))
    row = cur.fetchone()
    if row is None:
        raise HTTPException(404, "Strategic plan version not found")
    return {**metadata(row), "report": row[7]}


def append(cur, workspace, client_id, plan_id, version, status, operation, actor, report, source_version=None):
    cur.execute(
        """INSERT INTO strategic_report_versions
           (workspace_id, client_id, plan_id, version, status, operation, actor_id, payload, source_version)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
           ON CONFLICT (workspace_id, client_id, plan_id, version) DO NOTHING
           RETURNING plan_id, version, status, operation, actor_id, created_at, source_version""",
        (workspace, client_id, plan_id, version, status, operation, actor, Jsonb(report), source_version),
    )
    row = cur.fetchone()
    if row:
        return metadata(row)
    if operation == "create":
        existing = load(cur, workspace, client_id, plan_id, 1)
        if existing["actor"] == actor and existing.pop("report") == report:
            return existing
    raise HTTPException(409, "Strategic plan version conflict")
