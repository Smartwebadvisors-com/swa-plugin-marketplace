# BGA controlled deployment on Hostinger

Use the [restricted staging runbook](../deploy/README.md) for one-time host setup, approval, repeatable updates, recovery, and loopback testing. It installs the reviewed helper and systemd units outside the service checkout.

The legacy `deploy_preflight.py --stage-systemd` command is superseded by the restricted staging setup. Keep repository Python code out of privileged deployment. See [Phase 2 release gates](PHASE2_RELEASE_GATES.md) for the remaining verification before external routing.
