# Restricted BGA staging on Hostinger

Use this runbook for the one-time Hostinger setup and subsequent staging updates. It supersedes the older BGA deployment and runner setup commands under [server](../server/). In particular, keep the legacy root preflight installer out of the deployment path.

## One-time Hostinger administrator setup

1. Wait for approval to apply the reviewed change. Pause or retire any existing repository-level `bga-staging` runner before changing permissions. In the Hostinger root console, inspect `sudo -l -U bga_runner` if that account exists. Revoke any legacy BGA rule for `/usr/local/sbin/bga-staging-deploy`, check all other sudo and group grants, and validate the resulting configuration with `visudo -c`. If a BGA API unit is already installed, inspect its fragment, drop-ins, and listener. Back up the reviewed BGA configuration in root-private storage and stop and disable any legacy BGA API unit with the operator's approval before replacing it. Leave other services, Nginx, DNS and firewall settings alone.
2. Verify the existing unprivileged `bga_service` account, BGA-only checkout at `/opt/bga/repository`, and BGA virtual environment at `/opt/bga/venv`. Only the service account and administrators should have write access to the checkout and venv. The staging runner must have separate credentials and no write access to either. As `bga_service`, verify the canonical `origin` and a dedicated read-only repository deploy key or HTTPS credential. Fetch with `git fetch --no-tags origin refs/heads/main:refs/remotes/origin/main`. Switch to a clean local `main` with `git switch main` or create it with `git switch --no-track -c main refs/remotes/origin/main`. The explicit refspec also works with a single-branch staging clone. Preserve any local changes or divergent history for review. Remove generated files such as old Python caches after inspecting the checkout. Install the reviewed server requirements into the dedicated venv as the unprivileged account and record the matching requirements blob ID from the approved commit:
   
   ```bash
   sudo -H -u bga_service git -C /opt/bga/repository rev-parse \
     '<approved-full-commit>:plugins/business-growth-advisor/server/requirements.txt'
   ```

3. Provision a dedicated staging database and staging-only least-privilege role. Verify the role is neither a database owner nor a superuser and cannot reach production databases or the other applications' data. Apply the reviewed schema as a staging database administrator. Keep only synthetic client records in staging. Configure the staging Auth0 issuer, audience, JWKS URL, and trusted workspace assignment. Put `DATABASE_URL`, `OIDC_ISSUER`, `OIDC_AUDIENCE` and `OIDC_JWKS_URL` in `/etc/bga/bga.env` with owner `root:root` and mode `0600`. systemd reads the file and passes the values to the API process. Keep secret values out of terminal arguments, logs and Actions. Do not source the file as a root shell script.
4. Using an administrator-controlled download from the approved commit, place the reviewed deploy bundle in a root-only directory such as `/root/bga-staging-reviewed`. Use the GitHub commit view to check the source of each file. Never install a privileged executable directly from the mutable service checkout. Run the block below in a root shell after substituting the recorded requirements blob. This installs inactive units and the helper. It grants no runner sudo. The host needs systemd with seccomp syscall filtering, plus Git, curl and flock.

   ```bash
   set -euo pipefail
   test "$(id -u)" -eq 0
   umask 077
   bundle=/root/bga-staging-reviewed
   state=/etc/bga/staging
   requirements_blob='<approved requirements blob ID>'
   [[ "$requirements_blob" =~ ^[0-9a-f]{40}$ ]]
   test ! -L "$bundle"
   test "$(stat -c '%u:%a' "$bundle")" = 0:700
   test ! -L "$state"
   test ! -L /etc/bga
   case "$(stat -c '%u:%a' /etc/bga)" in
     0:700|0:750|0:755) ;;
     *) exit 1 ;;
   esac
   test -f /etc/bga/bga.env
   test ! -L /etc/bga/bga.env
   test "$(stat -c '%u:%a' /etc/bga/bga.env)" = 0:600
   for unit in bga-api.service bga-api.socket; do
     test "$(systemctl show -p ActiveState --value "$unit")" = inactive
     test -z "$(systemctl show -p DropInPaths --value "$unit")"
   done
   bash -n "$bundle/bga-staging-deploy.sh"
   systemd-analyze verify "$bundle/bga-api.service" "$bundle/bga-api.socket"
   install -d -o root -g root -m 0700 "$state"
   for unit in bga-api.service bga-api.socket; do
     install -o root -g root -m 0644 "$bundle/$unit" "$state/$unit"
     install -o root -g root -m 0644 "$state/$unit" "/etc/systemd/system/$unit"
   done
   install -o root -g root -m 0755 "$bundle/bga-staging-deploy.sh" /usr/local/sbin/bga-staging-control
   marker=$(mktemp "$state/requirements.XXXXXX")
   printf '%s\n' "$requirements_blob" >"$marker"
   mv -fT -- "$marker" "$state/requirements.blob"
   rm -f -- "$state/prepared"
   systemctl daemon-reload
   systemctl show -p ActiveState -p UnitFileState -p FragmentPath -p DropInPaths bga-api.service bga-api.socket
   ss -ltn 'sport = :8765'
   ```

   Confirm both units are inactive and static, there are no drop-ins or old enablement symlinks, and port 8765 is unused. Inspect existing proxy configurations for routes that could forward to port 8765.

## GitHub approval and runner permissions

The private repository must already support a protected `bga-staging` Environment with required reviewers, self-review prevention, admin bypass disabled and only `main` allowed. Protect `main` against direct unreviewed pushes and force pushes. Use an organization runner group named `bga-staging`, restricted to this private repository and exactly these two workflows at `refs/heads/main`:

- `Smartwebadvisors-com/swa-plugin-marketplace/.github/workflows/bga-restricted-staging-deploy.yml@refs/heads/main`
- `Smartwebadvisors-com/swa-plugin-marketplace/.github/workflows/bga-vps-validation.yml@refs/heads/main`

GitHub runner labels are routing selectors. Restrict access at the runner group. Before any sudo grant, verify a dispatch pauses for independent approval and that the runner can only accept jobs from the two allowed workflows. If the required controls are unavailable, keep the VPS runner disconnected and use the console commands below. No plan change is needed for console operation. [GitHub deployment reviewer availability](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/review-deployments) · [Runner group restrictions](https://docs.github.com/en/actions/how-tos/manage-runners/self-hosted-runners/manage-access)

If the required controls already exist, register the dedicated Linux x64 runner with group and label `bga-staging` and run the service as `bga_runner`. The account must have no general sudo or privileged groups. Check that it cannot read the environment or write into the BGA checkout or venv. Inspect in the root console, validate then install the exact sudoers policy, and verify the complete effective policy:

```bash
visudo -cf /root/bga-staging-reviewed/bga-staging.sudoers
install -o root -g root -m 0440 /root/bga-staging-reviewed/bga-staging.sudoers /etc/sudoers.d/bga-staging-control
visudo -c
sudo -l -U bga_runner
```

Only the three exact BGA helper invocations should be allowed. Run the manual **BGA VPS staging validation (manual)** workflow to inspect existing sanitized reports and service state without accessing secrets.

## Routine updates and recovery

1. Review the protected `main` commit and approve the staging operation. Dispatch **BGA restricted staging deployment** on `main` with `stop` when the staging API is running, then dispatch `prepare`. Repeat `prepare` at the same revision to confirm repeatability. Review the reported SHA and inactive state.
2. Separately approve `start` on the prepared revision for private testing. The helper checks the prepared SHA and local health. The service checks that its kernel syscall filter blocks `bind()` before Uvicorn starts with the systemd-owned socket. Verify with `ss -ltn 'sport = :8765'` that there is only a `127.0.0.1:8765` listener. Use the Hostinger console or an authorized SSH tunnel for testing. Dispatch `stop` when finished. Stop closes both the API and listener.
3. For administrator console operation, use the same installed helper. Copy the full approved commit from GitHub:

   ```bash
   sha='<approved full main commit>'
   sudo /usr/local/sbin/bga-staging-control stop
   printf '%s\n' "$sha" | sudo /usr/local/sbin/bga-staging-control prepare
   # Only after separate approval for private testing:
   printf '%s\n' "$sha" | sudo /usr/local/sbin/bga-staging-control start
   ```

4. If `prepare` blocks, review dirty files or branch divergence, check the checkout credential, or update the dedicated venv and recorded blob after reviewing dependency changes. If `main` advanced while a job was pending, review the new SHA and dispatch again. After a failed update, keep staging stopped and prepare a reviewed corrective commit or revert on `main`. For a reviewed unit or helper update, stop both staging units, back up the installed BGA files in root-private storage, and repeat the bundle installation using the approved revision. Then run `prepare` twice and review the inactive state before starting. If the helper rejects unit drift during an emergency, have the administrator inspect the units and stop them directly. Keep migrations and restores out of the deployment workflow.

## Strategic planning migration

For 0.8.0, follow the [strategic reports migration](../server/STRATEGIC_REPORTS.md#migration-recovery-and-rollback) before preparing the reviewed release. The staging service requires the approved ReportLab dependency and updated requirements blob. A database administrator applies the additive migration and grants read/insert privileges to the service role through the established database access path.

## Release gates

A loopback health response proves startup only. Before any proposal for external routing, record evidence for real Auth0-issued access tokens, rejected unauthorized and invalid tokens, and cross-workspace CRUD isolation with two trusted test identities. Verify database and role isolation, encrypted off-host retention and a test restore into a disposable database, and review host permissions, logs, TLS, request limits and monitoring. Use [the Phase 2 release gates](../server/PHASE2_RELEASE_GATES.md) to record the evidence. Public routing and production activation require separate approval and changes.
