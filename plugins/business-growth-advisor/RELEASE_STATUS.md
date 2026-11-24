# Release candidate status — 0.8.0

The repository manifests identify the Strategic Business Planning Edition as 0.8.0. GitHub validation runs and the release PR carry the current technical results. Earlier release validation and live-evaluation files are historical.

GitHub Actions reported that the required `bga-staging` runner group was unavailable when the existing read-only workflow was dispatched on main. The new release requires the reviewed staging migration, dependency setup, a private deploy and fresh authenticated acceptance on Hostinger. Account activation and production routing require separate authorization and verification.

See [strategic report deployment and recovery](server/STRATEGIC_REPORTS.md) and [the failed staging diagnostic](https://github.com/Smartwebadvisors-com/swa-plugin-marketplace/actions/runs/45381363713).
