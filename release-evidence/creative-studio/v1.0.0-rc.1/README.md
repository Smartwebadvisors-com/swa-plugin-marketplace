# SWA Creative Studio 1.0.0-rc.1

Prepared November 25, 2026, Eastern time. Status **hold for private host acceptance**. This ZIP is the locally validated candidate for the existing skills-only plugin. Production v0.9.0 remains the working release.

## Deliverables

- [Candidate ZIP](swa-creative-studio-v1.0.0-rc.1.zip) and [SHA-256 checksum](SHA256SUMS.txt)
- [Acceptance ledger](acceptance-ledger.json) and [offline regression transcript](offline-tests.txt)
- [Print run 1](print-1.json), [print run 2](print-2.json) and [print run 3](print-3.json)
- [Source](../../../plugins/creative-studio) and [Acceptance Test Manager guide](../../../plugins/creative-studio/evaluation/README.md)
- [Operating guide](../../../plugins/creative-studio/skills/creative-director/references/operations.md) and [specialized inspectors](../../../plugins/creative-studio/skills/creative-director/references/inspectors.md)

## Acceptance testing report

| Measure | Result |
| --- | --- |
| Offline regression suite | 27/27 passed from source and from a fresh extraction |
| Package validation | 31 files, archive integrity and source byte comparison passed. Portable and compatibility manifest identity, version and interface checked. |
| 45-run plan | All 15 scenarios, three independent runs each |
| First attempt | 3 passed, 0 failed, 0 in review, 42 not run |
| Final attempt | 3 passed, 0 failed, 0 in review, 42 not run |
| Installed private ChatGPT | 0 verified runs |
| Print sizing | Three independent local executions. Landscape 36×24-inch orientation, 10,800×7,200 target pixels at 300 PPI and 42.67 effective source PPI. |
| Artistic quality | Inapplicable to print sizing. Host visual quality remains unscored. |
| Production quality | Print sizing 100/100 on each local run. All other production axes remain unscored. |

The original scenario set and prompts were retained. The manager stores separate ratings and derives the result from mandatory checks, blockers and a 90/100 minimum for each applicable axis. The local print oracle measures sizing only. It provides no evidence of native rendering, preservation on model-generated edits or a vendor-ready export.

## Defect and correction report

| Finding | Correction and evidence |
| --- | --- |
| The 0.9.0 portable manifest had a 0.3.0 compatibility overlay | Synchronized both manifests to 1.0.0-rc.1, preserved identity and starter prompts, and validated the archive. |
| The original scaffold initialized 45 slots with no way to record evidence or corrections | Added SQLite-backed recording, evidence hash checks, duplicate execution rejection and independent first and final reporting. Unit tests exercised corrections, missing inputs, unverified axes, evidence changes and threshold handling. |
| No deterministic check compared protected pixels, including alpha | Added mask- and profile-aware comparison and allowed-region compositing. Regression tests detect changes in protected RGB and alpha values and reject mismatched canvases and invalid masks. |
| Print alpha checks initially included pixels cropped away and allowed a transparent JPEG spec | Restricted checks to the crop and made a transparency/JPEG conflict fail preflight. Both cases pass regression testing. |
| The package validator initially interpreted punctuation after a Markdown reference as part of a filename | Restricted the reference matcher to known file extensions and validated the rebuilt archive and extracted suite. |
| The first CI build included its generated planning ledger in the ZIP | Moved the planning output to runner temporary storage and added a byte comparison against the backed-up candidate. |
| Commercial use records and job path checks were missing | Added source and permission hashes, use scoping, expiry review and confined paths. Tests cover scope mismatch, tampered permission evidence and path traversal. |

The change keeps the previous skill ID, production playbooks, original print helper and budget primitives. It adds local CPU workflows and introduces no service. Native fine-art and reconstructive-restoration quality, approval of real commercial rights, vendor production proofs, and execution inside the intended ChatGPT host remain unverified.

## API expenditure report

| Item | Amount |
| --- | --- |
| Authorized cumulative testing cap | USD 10.00 |
| Paid API requests issued | 0 |
| API testing expenditure during this assignment | USD 0.00 |
| Remaining from this assignment | USD 10.00 |

Live preflight reported the API credential unavailable. A paid adapter was left disabled. Local tests and package validation ran without a paid API.

## Release readiness and rollback

The candidate fails the release gate with 42 outstanding benchmark runs and zero host verifications. Plugin discovery did not identify an editable account plugin ID, and the ChatGPT browser session was signed out. The GitHub v0.9.0 snapshot was the development baseline. Its live account release ID and exact archive were unavailable for comparison. Four source-required scenarios also need frozen licensed or synthetic benchmark inputs and masks before execution. Each benchmark record must preserve its evidence. Capture the account plugin ID and current release ID before any guarded update to the existing plugin. Preserve an export of the installed v0.9.0 release once account access is available.

The [v0.9.0 GitHub branch](https://github.com/Smartwebadvisors-com/swa-plugin-marketplace/tree/creative-studio/v0.9.0/plugins/creative-studio) preserves rollback source at commit `ec8889b4d29ab486575710af01addd6813c22962`. The candidate sits on a separate private branch. Future host rollback should use the previous release on the existing plugin when the platform supports it, with source available for rebuilding if required. No new plugin, deployment or default-branch change was made.
