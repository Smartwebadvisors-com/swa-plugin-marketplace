#!/usr/bin/env python3
"""Public, read-only BGA staging readiness checks. No secrets, authentication or writes."""
import json
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = "https://advisor.smartwebadvisors.com"
AUTH0 = "https://dev-qh3bxdit2ii2d1r0.us.auth0.com"
AUDIENCE = "https://api.smartwebadvisors.com/bga"

def get(url):
    req = Request(url, headers={"User-Agent": "BGA-staging-readiness/1.0"})
    with urlopen(req, timeout=15) as response:
        return response.status, response.headers.get("Content-Type", ""), response.read(300000).decode("utf-8", "replace")

def check(name, fn):
    try:
        ok, note = fn()
    except (HTTPError, URLError, TimeoutError, ValueError, OSError) as exc:
        ok, note = False, type(exc).__name__
    print(("PASS" if ok else "BLOCKED") + " " + name + ": " + note)
    return ok

def homepage():
    status, typ, body = get(BASE + "/")
    ok = status == 200 and "<title>Business Growth Advisor</title>" in body and 'id="login-button"' in body
    return ok, "staging dashboard visible" if ok else "dashboard not served (placeholder or unexpected content)"

def javascript():
    status, typ, body = get(BASE + "/app.js")
    ok = status == 200 and "javascript" in typ.lower() and "AUTH_DOMAIN" in body
    return ok, "dashboard JavaScript served" if ok else "app.js not served as JavaScript"

def api():
    try:
        status, typ, body = get(BASE + "/api/v1/clients")
        return False, "unauthenticated API returned HTTP " + str(status) + " (expected 401/403)"
    except HTTPError as exc:
        return exc.code in (401, 403), "unauthenticated API HTTP " + str(exc.code)

def oidc():
    _, _, body = get(AUTH0 + "/.well-known/openid-configuration")
    config = json.loads(body)
    issuer = AUTH0 + "/"
    keys = config.get("jwks_uri", "")
    return config.get("issuer") == issuer and keys.startswith("https://"), "OIDC discovery issuer and JWKS URL" if config.get("issuer") == issuer else "OIDC issuer mismatch"

if __name__ == "__main__":
    results = [check("HTTPS dashboard", homepage), check("dashboard assets", javascript),
               check("unauthenticated API denial", api), check("Auth0 discovery", oidc)]
    print("Staging readiness:", sum(results), "/", len(results), "public checks passed")
    print("Not tested: live Auth0 token, workspace claims, database CRUD, backups or deployment.")
    sys.exit(0 if all(results) else 1)
