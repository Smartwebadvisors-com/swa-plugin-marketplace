# BGA controlled deployment — Hostinger staging

This workflow is **non-activating**. It never starts/enables the API, edits Nginx,
changes DNS/firewall, or modifies existing applications. It uses the existing
/opt/bga installation and /etc/bga/bga.env, without printing secrets.

## One-command preflight on VPS

Run as a VPS administrator, after reviewing the development branch:

```bash
sudo bash -c 'set -eu; cd /opt/bga/repository; git fetch origin feature/bga-persistent-storage-v1; git checkout feature/bga-persistent-storage-v1; git pull --ff-only origin feature/bga-persistent-storage-v1; /opt/bga/venv/bin/python plugins/business-growth-advisor/server/deploy_preflight.py --backup-check --stage-systemd'
```

The installer refuses to overwrite an existing systemd unit. It writes a
timestamped JSON report to `/opt/bga/deployment-reports/`. Exit code 0 means
the checks passed; it **does not** mean production readiness.

## Checks and limits

- Service account, venv, API files, protected environment file
- Required database and OIDC keys (never prints values)
- HTTPS issuer, OpenID discovery issuer and JWKS consistency
- Existing Python unit tests
- Read-only PostgreSQL connection to `bga_clients`
- Loopback TCP port 8765 availability
- Optional `pg_dump` custom-format backup + `pg_restore -l` archive
  inspection; temporary archive deleted afterward. **Not** a restore test,
  persistent backup, encryption check, or off-host backup.
- Optional `bga-api.service` unit written but **not started or enabled**

If the preflight fails, inspect the report and fix the issue. Avoid pasting
secret-bearing files or shell traces into chat.

## Production activation is explicitly excluded

The following gates remain before a separately approved activation:

1. Configure a trusted Auth0 workspace claim and test real RS256 access tokens.
2. Verify unauthorized, duplicate, stale-update, and cross-workspace isolation
   with synthetic clients against the real PostgreSQL database.
3. Configure encrypted off-host backup retention and test an actual restore.
4. Review request size/rate limits, logs, migrations, monitoring, TLS, DNS and
   firewall before enabling any external access.
5. Review and approve a separate production deployment change.

**Existing apps**: do not change ports 3000, 3002, 3003, existing Nginx
sites, the `trendsignal` database, or other services.

## GitHub CI

A separate GitHub Actions workflow runs unit tests on pull requests and branch
pushes. It has no SSH credentials and cannot deploy to Hostinger.
