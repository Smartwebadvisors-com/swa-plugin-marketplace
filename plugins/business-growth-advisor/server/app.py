"""BGA persistence API. Deploy only behind HTTPS with configured OIDC issuer."""
import json
import os
import re
import sys
from pathlib import Path
from contextlib import contextmanager
from functools import lru_cache
from collections.abc import Callable
from typing import Any

import jwt
import psycopg
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from jwt import PyJWKClient
from jsonschema import Draft202012Validator

# Share document validation and rendering with the local plugin runtime.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills/client-workspace/scripts'))
from strategic_routes import routes as strategic_routes

app = FastAPI(title="BGA Client Storage", docs_url=None, redoc_url=None)
CLIENT_ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
PRODUCTION_AUDIENCE = "https://advisor.smartwebadvisors.com/api"
OWNER_CLAIMS = {"azp": "OIDC_CLIENT_ID", "sub": "OIDC_OWNER_SUBJECT", "workspace_id": "BGA_OWNER_WORKSPACE"}
SCHEMA = json.loads((Path(__file__).resolve().parents[1] / "skills/client-workspace/scripts/bga_runtime/client-record.schema.json").read_text())
VALIDATOR = Draft202012Validator(SCHEMA)

@lru_cache(maxsize=1)
def config():
    keys = ("DATABASE_URL", "OIDC_ISSUER", "OIDC_AUDIENCE", "OIDC_JWKS_URL")
    mode = os.getenv("BGA_ACCESS_MODE", "workspace")
    production = os.getenv("OIDC_AUDIENCE") == PRODUCTION_AUDIENCE
    if mode not in {"workspace", "owner-only"} or production != (mode == "owner-only"):
        raise RuntimeError("Production API audience requires owner-only access mode")
    if mode == "owner-only":
        keys += tuple(OWNER_CLAIMS.values())
    missing = [k for k in keys if not os.getenv(k)]
    if missing:
        raise RuntimeError("Missing server configuration: " + ", ".join(missing))
    settings = {k: os.environ[k] for k in keys}
    if mode == "owner-only":
        try:
            database = psycopg.conninfo.conninfo_to_dict(settings["DATABASE_URL"])
        except psycopg.Error:
            raise RuntimeError("Invalid production database configuration") from None
        if database.get("dbname") != "bga_production":
            raise RuntimeError("Owner-only access requires the BGA production database")
    return settings

@lru_cache(maxsize=1)
def jwks():
    return PyJWKClient(config()["OIDC_JWKS_URL"])

def identity(authorization: str | None = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Bearer token required")
    try:
        token = authorization[7:]
        key = jwks().get_signing_key_from_jwt(token).key
        settings = config()
        claims = jwt.decode(token, key, algorithms=["RS256"], audience=settings["OIDC_AUDIENCE"], issuer=settings["OIDC_ISSUER"], options={"require":["exp","iss","aud","sub"]})
        workspace = claims.get("workspace_id")
        if not isinstance(workspace, str) or not workspace.strip():
            raise HTTPException(403, "Workspace claim required")
        if settings["OIDC_AUDIENCE"] == PRODUCTION_AUDIENCE and any(
            claims.get(claim) != settings[key] for claim, key in OWNER_CLAIMS.items()
        ):
            raise HTTPException(403, "Owner workspace access required")
        return workspace, claims["sub"], claims
    except jwt.PyJWTError:
        raise HTTPException(401, "Invalid token")

def require_scope(required: str) -> Callable:
    """Require a delegated OAuth scope in addition to a valid workspace JWT."""
    def scoped(principal=Depends(identity)):
        workspace, actor, claims = principal
        scopes = claims.get("scope", "")
        if not isinstance(scopes, str) or required not in scopes.split():
            raise HTTPException(403, "Required API scope missing")
        return workspace, actor
    return scoped

read_clients = require_scope("read:clients")
write_clients = require_scope("write:clients")

@contextmanager
def db():
    with psycopg.connect(config()["DATABASE_URL"]) as conn:
        with conn.cursor() as cur:
            yield cur

def check_record(record: dict[str, Any], client_id: str | None = None):
    if not isinstance(record, dict):
        raise HTTPException(422, "Record must be an object")
    errors = list(VALIDATOR.iter_errors(record))
    if errors:
        raise HTTPException(422, "Invalid canonical schema-v2 record")
    if client_id is not None and record["client_id"] != client_id:
        raise HTTPException(422, "Client ID mismatch")
    if not CLIENT_ID.fullmatch(record["client_id"]) or len(record["client_id"]) > 64:
        raise HTTPException(422, "Invalid client ID")
    return record

@app.get("/health")
def health():
    return {"status": "running"}

@app.post("/v1/clients", status_code=201)
def create(record: dict[str, Any], principal=Depends(write_clients)):
    workspace, actor = principal
    check_record(record)
    with db() as cur:
        cur.execute("INSERT INTO client_records(workspace_id,client_id,record_version,payload) VALUES (%s,%s,1,%s::jsonb) ON CONFLICT DO NOTHING RETURNING record_version", (workspace, record["client_id"], json.dumps(record,allow_nan=False)))
        if cur.fetchone() is None:
            raise HTTPException(409, "Client already exists")
        cur.execute("INSERT INTO client_audit(workspace_id,client_id,actor_id,operation,new_version) VALUES (%s,%s,%s,'create',1)", (workspace,record["client_id"],actor))
    return {"client_id":record["client_id"],"record_version":1}

@app.get("/v1/clients")
def list_clients(limit: int = Query(default=50, ge=1, le=100), offset: int = Query(default=0, ge=0), principal=Depends(read_clients)):
    """Workspace-scoped, bounded client listing for the consulting dashboard."""
    workspace, _ = principal
    with db() as cur:
        cur.execute(
            "SELECT client_id, record_version, payload->'profile'->>'business_name', updated_at "
            "FROM client_records WHERE workspace_id=%s "
            "ORDER BY updated_at DESC, client_id ASC LIMIT %s OFFSET %s",
            (workspace, limit, offset),
        )
        rows = cur.fetchall()
    return {"items": [
        {"client_id": client_id, "record_version": version,
         "business_name": business_name, "updated_at": updated_at.isoformat()}
        for client_id, version, business_name, updated_at in rows
    ], "limit": limit, "offset": offset}

@app.get("/v1/clients/{client_id}")
def get(client_id: str, principal=Depends(read_clients)):
    workspace, _ = principal
    with db() as cur:
        cur.execute("SELECT payload FROM client_records WHERE workspace_id=%s AND client_id=%s",(workspace,client_id))
        row=cur.fetchone()
    if not row:
        raise HTTPException(404,"Client not found")
    return row[0]

@app.put("/v1/clients/{client_id}")
def update(client_id: str, record: dict[str, Any], if_match: str | None = Header(default=None), principal=Depends(write_clients)):
    workspace, actor = principal
    check_record(record,client_id)
    try:
        expected=int(if_match or "")
        if expected < 1: raise ValueError()
    except ValueError:
        raise HTTPException(428,"If-Match must be the observed integer record version")
    with db() as cur:
        cur.execute("SELECT record_version,payload FROM client_records WHERE workspace_id=%s AND client_id=%s FOR UPDATE",(workspace,client_id))
        row=cur.fetchone()
        if row is None: raise HTTPException(404,"Client not found")
        old, prior=row
        if old != expected: raise HTTPException(409,"Version conflict")
        # Do not allow deletion or rewriting of append-only decision history.
        old_decisions=prior.get("decisions",[])
        new_decisions=record.get("decisions",[])
        if not isinstance(old_decisions, list) or not isinstance(new_decisions, list) or new_decisions[:len(old_decisions)] != old_decisions:
            raise HTTPException(422,"Decision history cannot be rewritten")
        cur.execute("UPDATE client_records SET payload=%s::jsonb,record_version=%s,updated_at=now() WHERE workspace_id=%s AND client_id=%s",(json.dumps(record,allow_nan=False),old+1,workspace,client_id))
        cur.execute("INSERT INTO client_audit(workspace_id,client_id,actor_id,operation,old_version,new_version) VALUES (%s,%s,%s,'update',%s,%s)",(workspace,client_id,actor,old,old+1))
    return {"client_id":client_id,"record_version":old+1}

@app.get("/v1/clients/{client_id}/history")
def history(client_id: str, principal=Depends(read_clients)):
    workspace,_=principal
    with db() as cur:
        cur.execute("SELECT 1 FROM client_records WHERE workspace_id=%s AND client_id=%s",(workspace,client_id))
        if not cur.fetchone(): raise HTTPException(404,"Client not found")
        cur.execute("SELECT actor_id,operation,old_version,new_version,created_at FROM client_audit WHERE workspace_id=%s AND client_id=%s ORDER BY id",(workspace,client_id))
        return [{"actor":r[0],"operation":r[1],"old_version":r[2],"new_version":r[3],"at":r[4].isoformat()} for r in cur.fetchall()]


app.include_router(strategic_routes(db, read_clients, write_clients, require_scope("approve:strategic-reports")))
