#!/usr/bin/env python3
"""Root-owned BGA privileged read-only preflight. Install outside Git checkout.

No user arguments, no shell, no systemd writes, no API startup, no credential
output, no repository code execution. Writes a sanitized report only.
"""
import datetime as dt
import json
import os
import pwd
import socket
import stat
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen

ENV = Path("/etc/bga/bga.env")
OUTPUT = Path("/var/lib/bga-preflight/status.json")
REQUIRED = ("DATABASE_URL", "OIDC_ISSUER", "OIDC_AUDIENCE", "OIDC_JWKS_URL")


def check(name, passed, detail):
    return {"check": name, "status": "PASS" if passed else "FAIL", "detail": detail}


def run(argv, timeout=60, output=None):
    return subprocess.run(argv, stdout=output or subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=timeout, check=False)


def main():
    if os.geteuid() != 0:
        raise SystemExit("Must be installed and run by root; not by GitHub Actions")
    results = []
    mode = ENV.stat().st_mode if ENV.exists() else 0
    results.append(check("protected config", ENV.is_file() and not (mode & 0o007),
                         "present and inaccessible to other users" if ENV.is_file() and not (mode & 0o007) else "missing or unsafe permissions"))
    values = {}
    if ENV.is_file():
        for line in ENV.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip().strip('"').strip("'")
    results.append(check("required config keys", all(values.get(k) for k in REQUIRED),
                         "required keys present (redacted)" if all(values.get(k) for k in REQUIRED) else "missing keys"))
    try:
        issuer = values["OIDC_ISSUER"]
        jwks = values["OIDC_JWKS_URL"]
        assert urlparse(issuer).scheme == "https"
        assert urlparse(jwks).scheme == "https"
        assert urlparse(issuer).hostname == urlparse(jwks).hostname
        with urlopen(issuer.rstrip("/") + "/.well-known/openid-configuration", timeout=10) as response:
            discovery = json.load(response)
        with urlopen(jwks, timeout=10) as response:
            keys = json.load(response).get("keys", [])
        good = discovery.get("issuer") == issuer and discovery.get("jwks_uri") == jwks and bool(keys)
        results.append(check("Auth0 discovery/JWKS", good, "issuer and signing-key endpoint consistent" if good else "issuer/JWKS mismatch"))
    except Exception:
        results.append(check("Auth0 discovery/JWKS", False, "discovery or key retrieval failed"))

    # PostgreSQL logical archive is written as root-owned bytes, never made
    # readable to the runner. Listing is not a restore test.
    try:
        with tempfile.TemporaryDirectory(prefix="bga-audit-") as folder:
            archive = Path(folder) / "db.dump"
            with archive.open("wb") as stream:
                dumped = run(["runuser", "-u", "postgres", "--", "pg_dump", "-Fc", "bga_clients"],
                             timeout=120, output=stream)
            listed = run(["pg_restore", "-l", str(archive)], timeout=30) if dumped.returncode == 0 else None
            content = listed.stdout.decode(errors="replace") if listed and listed.returncode == 0 else ""
            good = dumped.returncode == 0 and listed is not None and listed.returncode == 0 and all(
                ("TABLE public " + table) in content for table in ("client_records", "client_audit"))
            results.append(check("temporary backup archive", good,
                                 "archive inspected; NOT a restore/off-host backup" if good else "dump or archive inspection failed"))
    except Exception:
        results.append(check("temporary backup archive", False, "dump or archive inspection failed"))

    results.append(check("service account", "bga_service" in [p.pw_name for p in pwd.getpwall()],
                         "service identity exists or missing"))
    results.append(check("API unit inactive", run(["systemctl", "is-active", "--quiet", "bga-api.service"]).returncode != 0,
                         "API is not active" if run(["systemctl", "is-active", "--quiet", "bga-api.service"]).returncode != 0 else "API is active; review required"))
    report = {
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "production_activated": False,
        "scope": "root-owned local diagnostics only; no deployment or activation",
        "checks": results,
        "not_verified": ["signed user JWT and workspace isolation", "real restore test", "encrypted off-host backups", "production security approval"],
    }
    # Publicly readable sanitized status, atomically replaced. No credentials,
    # commands, environment values or client records in the report.
    OUTPUT.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=OUTPUT.parent, prefix=".status-", delete=False) as handle:
        temp = Path(handle.name)
        json.dump(report, handle, indent=2)
        handle.write("\n")
    os.chmod(temp, 0o644)
    os.replace(temp, OUTPUT)
    print("Sanitized report:", OUTPUT)
    print("Checks:", len(results), "failures:", sum(x["status"] == "FAIL" for x in results))
    return 0 if all(x["status"] == "PASS" for x in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
