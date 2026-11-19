# BGA restricted staging runner: one-time administrator setup

This deployment path is **not active** until the administrator installs the helper, sudoers policy, and GitHub Environment protection. It never changes Nginx, DNS, SSL, firewall, or any other app. It does not start the API in the prepare operation.

## One-time setup (after code review and merge)

In Hostinger root console, run this block **once** after the new files exist on the VPS. The script is installed outside the Git checkout so the runner cannot edit the privileged code.

```bash
set -euo pipefail
test "$(id -un)" = root
test -f /opt/bga/repository/plugins/business-growth-advisor/deploy/bga-staging-deploy.sh
install -o root -g root -m 0755 /opt/bga/repository/plugins/business-growth-advisor/deploy/bga-staging-deploy.sh /usr/local/sbin/bga-staging-deploy
cat >/etc/sudoers.d/bga-staging-deploy <<'SUDO'
bga_runner ALL=(root) NOPASSWD: /usr/local/sbin/bga-staging-deploy prepare, /usr/local/sbin/bga-staging-deploy start, /usr/local/sbin/bga-staging-deploy stop
SUDO
chmod 0440 /etc/sudoers.d/bga-staging-deploy
visudo -cf /etc/sudoers.d/bga-staging-deploy
sudo -u bga_runner sudo -n -l /usr/local/sbin/bga-staging-deploy prepare
```

**Important:** If the VPS checkout is still on an old commit, first update it as `bga_service` with `git fetch origin main` and `git switch -C main origin/main` after confirming `git status --short` is empty. Do not copy the privileged script from an unreviewed branch. Verify the installed file remains root-owned and not writable by `bga_runner` or `bga_service`.

## GitHub protection

In repository Settings > Environments create `bga-staging` with required reviewers and restrict deployment branches to `main`. Confirm self-hosted runner `bga-staging` is dedicated to this private repository, and that untrusted pull-request jobs cannot run on it.

Run Actions > BGA restricted staging deployment > Run workflow on `main` with `prepare`. Review output. Separately approve `start` for loopback-only API testing; this does not make the website public. `stop` stops only that API. All operations require environment approval.

Do not enable automatic production deployment. Before public routing, verify live Auth0-issued JWTs and workspace isolation, protected CRUD with synthetic clients, off-host encrypted backup and restore, TLS proxy, and rollback.

## Known limitation

The existing VPS runner cannot install its own root-owned helper. The one-time root console step is unavoidable without a previously provisioned deployment credential. Do not give `bga_runner` general sudo or root SSH credentials. A successful CI run does not imply Hostinger setup has been performed.
