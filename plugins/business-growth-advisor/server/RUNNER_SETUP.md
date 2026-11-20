# BGA Hostinger runner setup

Use the [restricted staging runbook](../deploy/README.md#github-approval-and-runner-permissions) to verify GitHub approval controls, isolate the runner, and install the exact sudo policy only when the required controls are available. The same runbook covers the administrator console path for repositories without those controls.

**BGA VPS staging validation (manual)** reads sanitized reports on the protected runner. Pull request tests run separately on GitHub-hosted runners. See [privileged preflight](PRIVILEGED_PREFLIGHT.md) for the existing sanitized audit reports.
