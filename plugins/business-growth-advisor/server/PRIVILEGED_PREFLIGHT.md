# Privileged preflight: proposed design, NOT installed

The `privileged_audit_template.py` file is a **review-only source template**.
Do not execute it with sudo from a GitHub Actions checkout, and do not
grant the runner sudo access to any file under a Git checkout.

## Security boundary

- GitHub runner `bga_runner` remains unprivileged and cannot read
  `/etc/bga/bga.env`, alter `/opt/bga/repository`, or start services.
- A VPS administrator must independently review the helper, then install a
  pinned reviewed copy outside the repository as a root-owned, non-writable
  file. The source in the GitHub checkout is not a trusted executable.
- A separate, administrator-owned systemd timer (not an Actions workflow)
  could periodically run the fixed helper and produce only a sanitized
  summary at `/var/lib/bga-preflight/status.json`.
- The runner may **read** the sanitized summary but cannot trigger privileged
  execution, install units, or read secrets. The report must contain no
  tokens, connection strings, client records, raw logs, or SQL output.
- A distinct manual security review and explicit production approval are
  required before adding any staging or activation capability.

## What the draft helper checks

- Configuration presence/permissions and required key names (values hidden)
- Auth0 discovery/JWKS consistency
- Temporary `pg_dump` and `pg_restore -l` archive inspection
- Service identity and inactive API status

The helper does **not** verify a database restore, encrypted off-host backup,
signed-user authorization, tenant isolation, or production readiness.
Its database dump is ephemeral and deleted. It has not been run on the VPS.

## Administrator review checklist

1. Review fixed executable path, ownership, permissions and dependencies.
2. Verify the report directory is root-owned, not writable by the runner,
   and its contents contain no sensitive information.
3. Evaluate network access, temporary file handling, failure cases, and
   possible information leaks before installing.
4. Install and schedule only after explicit approval; avoid granting
   repository-controlled workflows elevated privileges.
5. Confirm existing Nginx, ports 3000/3002/3003, `trendsignal` and other
   services remain untouched.

**Current status:** GitHub code prepared only. No privileged automation,
systemd timer, sudoers rule, production deployment or API activation created.
