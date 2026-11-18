#!/usr/bin/env python3
"""Administrator-invoked, one-time BGA Hostinger database test.
Never run from GitHub Actions. No API startup, network listener, or schema changes.
Uses existing bga_service identity and protected local DATABASE_URL.
"""
import json
import re
import os
import stat
import subprocess
import sys
from pathlib import Path

ENV = Path("/etc/bga/bga.env")
PYTHON = Path("/opt/bga/venv/bin/python")
TEST = Path("/opt/bga/repository/plugins/business-growth-advisor/server/integration_postgres_rollback.py")
WORKDIR = TEST.parent
REPORT = Path("/var/lib/bga-preflight/hostinger-integration.json")

def main():
    if os.geteuid() != 0:
        raise SystemExit("Run as root administrator only")
    if not ENV.is_file() or ENV.is_symlink() or ENV.stat().st_mode & 0o007:
        raise SystemExit("FAIL: protected BGA environment missing or unsafe")
    if not PYTHON.is_file() or not TEST.is_file():
        raise SystemExit("FAIL: BGA Python environment or test missing")
    values = {}
    for line in ENV.read_text().splitlines():
        if line.strip() and not line.lstrip().startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            values[k.strip()] = v.strip().strip("'").strip('"')
    dsn = values.get("DATABASE_URL")
    if not dsn:
        raise SystemExit("FAIL: DATABASE_URL missing")
    # Avoid passing secrets in command-line arguments or printing them.
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "DATABASE_URL": dsn,
           "PYTHONDONTWRITEBYTECODE": "1"}
    runuser = next((p for p in ("/usr/sbin/runuser", "/usr/bin/runuser", "/bin/runuser") if Path(p).is_file()), None)
    command = [runuser, "-u", "bga_service", "--", str(PYTHON), str(TEST)] if runuser else None
    diagnostic = "execution_failure"
    try:
        if command is None:
            raise FileNotFoundError("runuser executable unavailable")
        result = subprocess.run(command, cwd=WORKDIR, env=env, capture_output=True,
                                text=True, timeout=90, check=False)
        success = result.returncode == 0 and "PASS: transaction rolled back" in result.stdout
        if not success:
            match = re.search(r"FAIL: integration check \(([A-Za-z_][A-Za-z_0-9]*)\)", result.stderr)
            error = match.group(1) if match else ""
            diagnostic = {
                "OperationalError": "database_connection",
                "InvalidPassword": "database_authentication",
                "InsufficientPrivilege": "database_permissions",
                "UndefinedTable": "database_tables_missing",
                "AssertionError": "test_assertion",
                "ValidationError": "record_validation",
                "HTTPException": "application_http_exception",
                "KeyError": "application_data_shape",
                "TypeError": "application_type_error",
                "ImportError": "python_dependency",
                "ModuleNotFoundError": "python_dependency",
            }.get(error, "other_test_failure")
    except subprocess.TimeoutExpired:
        diagnostic = "execution_timeout"
        success = False
    except FileNotFoundError:
        diagnostic = "executable_missing"
        success = False
    except PermissionError:
        diagnostic = "execution_permission_denied"
        success = False
    except OSError:
        diagnostic = "execution_os_error"
        success = False
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    if REPORT.parent.is_symlink() or REPORT.parent.stat().st_uid != 0 or REPORT.parent.stat().st_mode & (stat.S_IWGRP | stat.S_IWOTH):
        raise SystemExit("FAIL: unsafe report directory")
    payload = {"check": "hostinger PostgreSQL synthetic integration",
               "status": "PASS" if success else "FAIL",
               "data": "synthetic transaction rolled back; no client payload retained" if success else "review locally",
               "diagnostic_category": "none" if success else diagnostic,
               "production_activated": False,
               "not_verified": ["live Auth0-issued user token", "HTTPS", "restore", "off-host backups"]}
    import tempfile
    with tempfile.NamedTemporaryFile(mode="w", dir=REPORT.parent, prefix=".integration-",
                                     delete=False) as handle:
        temp = Path(handle.name)
        json.dump(payload, handle)
        handle.write("\n")
    os.chmod(temp, 0o644)
    os.replace(temp, REPORT)
    print("Hostinger synthetic PostgreSQL integration:", payload["status"])
    print("Sanitized result:", REPORT)
    print("Production API activated: NO")
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())
