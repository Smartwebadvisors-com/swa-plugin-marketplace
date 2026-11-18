# BGA VPS runner — one-time setup and safety gates

This is a **safe first stage** of GitHub-to-Hostinger automation. A dedicated
GitHub Actions self-hosted runner can run tests on the VPS on demand. It does
**not** receive root privileges, database credentials, Auth0 secrets, or
permission to modify the deployed repository. The workflow deliberately does
not pull code into /opt/bga or stage/activate systemd.

## One-time human setup (VPS administrator)

1. In GitHub, open repository **Settings > Actions > Runners > New self-hosted runner**.
   Choose Linux x64. If repository settings are unavailable, ask an org admin.
2. Create a dedicated unprivileged Linux account `bga_runner` with a home
   directory; do not add it to sudo, docker, postgres, or bga_service groups.
3. Install the official GitHub Actions runner **as bga_runner**, under a
   separate directory such as `/home/bga_runner/actions-runner`, following
   the current instructions shown in GitHub. Do not paste registration tokens
   into chat or commit them to GitHub.
4. Register the runner with the extra label `bga-staging` and this repository
   only. Install its service using GitHub's documented service instructions,
   after checking the account it will run as.
5. Verify `bga_runner` cannot read `/etc/bga/bga.env`, write to
   `/opt/bga/repository`, or use sudo.
6. In GitHub Actions, manually launch **BGA VPS staging validation (manual)**.
   Inspect the run summary and test results.

**Important security note:** Self-hosted runners execute repository-controlled
code. Restrict who can push to this branch and who can trigger workflows.
Do not execute pull requests from forks on this runner. A compromised runner
could still attack the VPS using whatever permissions its account has. A
separate isolated VM is safer than co-locating a runner with production apps.

## Why no automatic privileged deployment yet?

The current `deploy_preflight.py` reads a database password and optionally
writes a systemd unit as root. Giving an Actions runner sudo permission to
execute that repository-controlled Python file would create a serious
privilege-escalation path. The workflow therefore runs only unprivileged tests.

Before enabling GitHub-triggered deployment, create a **root-owned,
non-writable, narrowly allowlisted deployment helper**, independently reviewed,
that validates a pinned approved commit and runs only fixed operations. A
separate production environment approval must be required. Do not reuse
GitHub's runner account as the API service account.

## Current status

- Existing `bga_service` app and PostgreSQL remain unchanged.
- The existing non-activating `deploy_preflight.py` can still be run by an
  administrator for preflight, backup inspection and inactive systemd staging.
- Production activation is **not** automated or authorized.
