#!/usr/bin/env python3
"""BGA deployment preflight and optional inactive systemd staging.

Default: read-only checks. --stage-systemd writes an INACTIVE unit only.
Never starts services, opens ports, changes nginx, DNS, firewall, or existing apps.
"""
import argparse
import datetime as dt
import json
import os
import pwd
import shutil
import socket
import subprocess
import sys
from pathlib import Path
from urllib.request import urlopen

ROOT = Path("/opt/bga")
SERVER = ROOT / "repository/plugins/business-growth-advisor/server"
ENV = Path("/etc/bga/bga.env")
UNIT = Path("/etc/systemd/system/bga-api.service")
REPORT_DIR = ROOT / "deployment-reports"


def command(args, timeout=30, env=None):
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout, env=env)


def load_env():
    values = {}
    for line in ENV.read_text().splitlines():
        if not line or line.lstrip().startswith("#"):
            continue
        key, sep, value = line.partition("=")
        if sep:
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage-systemd", action="store_true", help="Install inactive unit, never enable/start")
    parser.add_argument("--backup-check", action="store_true", help="Create and inspect temporary logical backup; delete afterward")
    args = parser.parse_args()
    checks = []
    def record(name, ok, note):
        checks.append({"check": name, "status": "PASS" if ok else "FAIL", "note": note})
        print(("[PASS] " if ok else "[FAIL] ") + name + ": " + note)

    record("service account", any(p.pw_name == "bga_service" for p in pwd.getpwall()), "bga_service present or missing")
    record("python environment", (ROOT / "venv/bin/python").is_file(), "virtualenv executable")
    record("application files", (SERVER / "app.py").is_file() and (SERVER / "test_app.py").is_file(), "API and regression tests")
    record("secret file", ENV.is_file() and (ENV.stat().st_mode & 0o007) == 0 if ENV.exists() else False, "present with no other-user permissions")
    values = load_env() if ENV.is_file() else {}
    required = ("DATABASE_URL", "OIDC_ISSUER", "OIDC_AUDIENCE", "OIDC_JWKS_URL")
    record("configuration keys", all(values.get(k) for k in required), "required keys present (values redacted)")
    record("issuer HTTPS", values.get("OIDC_ISSUER", "").startswith("https://"), "HTTPS required")
    record("JWKS HTTPS", values.get("OIDC_JWKS_URL", "").startswith("https://"), "HTTPS required")

    if all(values.get(k) for k in ("OIDC_ISSUER", "OIDC_JWKS_URL")):
        try:
            with urlopen(values["OIDC_ISSUER"].rstrip("/") + "/.well-known/openid-configuration", timeout=10) as response:
                discovery = json.load(response)
            with urlopen(values["OIDC_JWKS_URL"], timeout=10) as response:
                jwks = json.load(response)
            ok = (discovery.get("issuer") == values["OIDC_ISSUER"]
                  and discovery.get("jwks_uri") == values["OIDC_JWKS_URL"]
                  and bool(jwks.get("keys")))
            record("OIDC discovery/JWKS", ok, "issuer and JWKS endpoint consistency")
        except Exception as exc:
            record("OIDC discovery/JWKS", False, type(exc).__name__)
    else:
        record("OIDC discovery/JWKS", False, "configuration missing")

    py = str(ROOT / "venv/bin/python")
    if Path(py).is_file():
        result = command([py, "-m", "unittest", "discover", "-s", str(SERVER), "-p", "test_*.py", "-v"], timeout=45)
        record("regression tests", result.returncode == 0, "passed" if result.returncode == 0 else "failed; inspect tests locally")
        if values.get("DATABASE_URL"):
            test = ("import psycopg,sys; "
                    "c=psycopg.connect(sys.argv[1],connect_timeout=5); "
                    "r=c.execute('SELECT current_database()').fetchone()[0]; "
                    "assert r=='bga_clients'; c.close()")
            result = command([py, "-c", test, values["DATABASE_URL"]], timeout=15)
            record("database connection", result.returncode == 0, "bga_clients accessible" if result.returncode == 0 else "connection failed")
    else:
        record("regression tests", False, "Python unavailable")
        record("database connection", False, "Python unavailable")

    record("port 8765 available", port_free(8765), "local staging port; no listener started")
    backup_ok = False
    if args.backup_check:
        if not shutil.which("pg_dump") or not shutil.which("pg_restore"):
            record("temporary backup verification", False, "pg_dump or pg_restore missing")
        elif os.geteuid() != 0:
            record("temporary backup verification", False, "requires root to run as postgres")
        else:
            import tempfile
            # postgres must be able to traverse the temporary directory.
            # tempfile.TemporaryDirectory defaults to 0700 root-owned and
            # causes pg_dump -f to fail before it can write the archive.
            with tempfile.TemporaryDirectory(prefix="bga-backup-check-") as directory:
                os.chmod(directory, 0o700)
                target = str(Path(directory) / "bga_clients.dump")
                # Write the archive via pg_dump stdout to a root-owned file.
                # This avoids granting postgres access to a root-private dir.
                with open(target, "wb") as output:
                    dump = subprocess.run(
                        ["runuser", "-u", "postgres", "--", "pg_dump", "-Fc", "bga_clients"],
                        stdout=output, stderr=subprocess.PIPE, timeout=120
                    )
                inspect = command(["pg_restore", "-l", target], timeout=30) if dump.returncode == 0 else None
                backup_ok = (
                    dump.returncode == 0 and inspect is not None
                    and inspect.returncode == 0
                    and "client_records" in inspect.stdout
                    and "client_audit" in inspect.stdout
                )
                record(
                    "temporary backup verification",
                    backup_ok,
                    "archive inspected and deleted; NOT a restore or off-host backup"
                    if backup_ok else
                    ("pg_dump failed: " + dump.stderr.decode(errors="replace")[:250]
                     if dump.returncode != 0 else "pg_restore archive inspection failed")
                )
    else:
        record("temporary backup verification", True, "not requested; use --backup-check")

    staged = False
    if args.stage_systemd:
        if os.geteuid() != 0:
            record("systemd staging", False, "requires root")
        elif UNIT.exists():
            record("systemd staging", False, "unit already exists; refusing overwrite")
        elif not all(c["status"] == "PASS" for c in checks):
            record("systemd staging", False, "preflight failed; refusing stage")
        else:
            content = """[Unit]
Description=Business Growth Advisor API (inactive staging)
After=network-online.target postgresql.service
Wants=network-online.target

[Service]
Type=simple
User=bga_service
Group=bga_service
WorkingDirectory=/opt/bga/repository/plugins/business-growth-advisor/server
EnvironmentFile=/etc/bga/bga.env
ExecStart=/opt/bga/venv/bin/uvicorn app:app --host 127.0.0.1 --port 8765
Restart=on-failure
RestartSec=5
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/opt/bga/deployment-reports
UMask=0077

[Install]
WantedBy=multi-user.target
"""
            UNIT.write_text(content)
            UNIT.chmod(0o644)
            result = command(["systemctl", "daemon-reload"], timeout=20)
            staged = result.returncode == 0
            record("systemd staging", staged, "inactive unit installed; NOT enabled or started" if staged else "daemon reload failed")

    report = {
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "mode": {"stage_systemd": args.stage_systemd, "backup_check": args.backup_check},
        "production_activated": False,
        "checks": checks,
        "remaining_manual_gates": [
            "Review Auth0 client application and custom workspace claim issuance",
            "Verify signed-token and cross-workspace authorization tests",
            "Verify real PostgreSQL API CRUD using synthetic records",
            "Configure and test encrypted off-host backups and a real restore",
            "Review HTTPS proxy, rate limits, logging, DNS, and firewall",
            "Approve production activation separately",
        ],
    }
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    os.chmod(REPORT_DIR, 0o750)
    destination = REPORT_DIR / ("preflight-" + dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + ".json")
    destination.write_text(json.dumps(report, indent=2) + "\n")
    destination.chmod(0o640)
    print("Report:", destination)
    print("Production activation: NOT performed")
    return 0 if all(c["status"] == "PASS" for c in checks) else 1


def port_free(port):
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


if __name__ == "__main__":
    sys.exit(main())
