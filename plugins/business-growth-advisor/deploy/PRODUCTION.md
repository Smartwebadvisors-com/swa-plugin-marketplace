# Business Growth Advisor production release on Hostinger

Use the existing Advisor HTTPS virtual host and the production PostgreSQL database. Get approval for the reviewed commit and private host test before installing or starting anything. Public routing and boot enablement have their own approval step.

## Prepare one immutable release

1. Verify the approved full commit from the canonical repository. Export `plugins/business-growth-advisor` from that commit into a new `/opt/bga-production/releases/<full-commit>` directory, preserving the repository paths. Use a dedicated unprivileged build account and a separate virtual environment at `<release>/venv`. Install the reviewed `server/requirements.txt` in that environment. Record the resolved dependency versions in the release manifest for repeat updates and rollback. Install from the reviewed dependency set on subsequent builds.
2. From the approved release, run `python -B plugins/business-growth-advisor/dashboard/build_production.py dashboard`. The destination must be new. Verify that `dashboard` contains only `index.html` and `app.js`, that the HTML identifies the production environment, and that the record workflow still passes the dashboard smoke test. Keep the source dashboard and the generated static files in their separate paths.
3. Make the completed release root-owned and readable to the production service and the Advisor virtual host. Keep all files and parent directories non-writable by the service, Nginx and staging runner. Verify the destination is under the intended release root and update `/opt/bga-production/current` by atomically renaming a temporary symlink in the same directory. Keep the prior target for rollback. Change the pointer only with the production service and socket stopped.

## Configure the production service

1. Verify the separate Linux account `bga_production_service` has no login shell, runner permissions or staging credentials. Prepare `/etc/bga/bga-production.env` with owner `root:root` and mode `0600`. Use the existing restricted production database credential for `DATABASE_URL`. Read the Auth0 owner subject in the Auth0 user record and enter it as `OIDC_OWNER_SUBJECT` directly in the protected file. Keep credentials out of shell history, source control, CI and logs. Let systemd read the environment file.

   | Setting | Expected value |
   | --- | --- |
   | `DATABASE_URL` | Local PostgreSQL connection to `bga_production` using the restricted production role |
   | `BGA_ACCESS_MODE` | `owner-only` |
   | `OIDC_AUDIENCE` | `https://advisor.smartwebadvisors.com/api` |
   | `OIDC_ISSUER` | `https://dev-qh3bxdit2ii2d1r0.us.auth0.com/` |
   | `OIDC_JWKS_URL` | `https://dev-qh3bxdit2ii2d1r0.us.auth0.com/.well-known/jwks.json` |
   | `OIDC_CLIENT_ID` | Client ID of `Business Growth Advisor Production` |
   | `OIDC_OWNER_SUBJECT` | Verified Auth0 subject from `bga-production-google` |
   | `BGA_OWNER_WORKSPACE` | `bga-production-owner` |

2. Verify the production DB role is neither an owner nor a superuser and connects only to `bga_production` over local PostgreSQL. Check that the staging and unrelated DBs reject the production role. Check that the staging role cannot connect to production. Confirm that the existing encrypted export still uses its dedicated read-only role. The startup check rejects a mismatched database name or incomplete owner configuration.
3. From the verified release, validate the production units with `systemd-analyze verify`. Confirm that neither has an unexpected fragment, drop-in, prior enablement symlink or existing listener on port 8766. With administrator approval, install the two units as `root:root` mode `0644`, run `systemctl daemon-reload` and confirm both remain inactive. Keep the staging helper and runner permissions out of this installation.
4. With private test approval, run `systemctl start bga-production-api.socket`. Check with `ss -ltn 'sport = :8766'` that the only listener for the port is `127.0.0.1:8766`. Use `curl --fail --silent http://127.0.0.1:8766/health` and confirm the startup configuration loads. Confirm an unauthenticated request receives `401`. Use synthetic data and an ephemeral owner token over an authorized local session to verify list, intake, save, reopen and conflict handling. Check rejected staging, wrong-client, wrong-subject and wrong-workspace tokens without printing any token. Verify test-record cleanup and recheck the row counts. Stop with `systemctl stop bga-production-api.socket bga-production-api.service` after the private test.

## Review HTTPS routing and cutover

1. Review the production Auth0 application and its Google connection. Set the exact allowed callback `https://advisor.smartwebadvisors.com/callback`, logout URL and web origin `https://advisor.smartwebadvisors.com`. Remove temporary loopback callbacks after the approved private tests. Keep the production Auth0 API grant limited to the production application with user-delegated `read:clients` and `write:clients`. The published owner Action must still follow the staging Action in Post Login.
2. Save a root-private copy of the current Advisor virtual host and collect its redacted diff. Review `advisor-production.locations.conf` against the existing Advisor HTTPS server before including it. Replace overlapping Advisor locations in the candidate configuration. Keep the existing TLS and response security headers. Declare `limit_req_zone $binary_remote_addr zone=bga_production_api:1m rate=10r/s;` once in the Nginx `http` context without attaching it to any other application. Verify the current upstream/client-IP policy, rate and body limit during acceptance. Serve `/`, `/callback`, and `/app.js` from the immutable dashboard and proxy only `/api/v1/` to loopback.
3. Run `nginx -t` on the reviewed candidate configuration before any reload. Confirm that no inherited access log, upstream log, monitoring integration or error handler records callback query strings, bearer headers, client URLs or payloads. Use synthetic markers rather than real authorization codes for this check.
4. Verify the first automatic encrypted Windows backup on D: and record the recent successful disposable restore. Confirm no real client data is present during acceptance. After separate public activation approval, start the production socket and apply the reviewed Advisor-only Nginx change. Verify external TLS, authenticated and unauthenticated access, owner sign-in and logout, synthetic record intake and reopen, version conflict, restart recovery, backup and synthetic data cleanup. Enable the socket at boot only as part of the approved cutover. Check that staging remains localhost-only and that other sites retain their existing configuration.

## Rollback

Restore the saved Advisor virtual host and validate with `nginx -t` before reloading. Stop `bga-production-api.socket` and `bga-production-api.service`. Disable the production socket if the cutover enabled it. After confirming the listener is closed, restore the previous reviewed release pointer if an update changed it. Preserve the production database, encryption keys and backups. The staging workflow and its own release remain separate.
