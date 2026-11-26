# SWA Creative Studio 1.0.0-rc.2

Prepared November 26, 2026, Eastern time. **Hold for private ChatGPT host acceptance.** The working 0.9.0 release and the previous candidate are preserved.

## Deliverables

- [Candidate ZIP](swa-creative-studio-v1.0.0-rc.2.zip) and [SHA-256 checksum](SHA256SUMS.txt)
- [Updated source](../../../plugins/creative-studio), [operating guide](../../../plugins/creative-studio/skills/creative-director/references/operations.md), and [acceptance manager guide](../../../plugins/creative-studio/evaluation/README.md)
- [Acceptance ledger](acceptance-ledger.json), [regression transcript](offline-tests.txt), and local print runs [1](print-1.json), [2](print-2.json), and [3](print-3.json)
- [Frozen synthetic fixture pack and local smoke results](benchmark-fixtures) and [standalone image smoke and correction report](native-smoke)
- [Desktop preview ZIP](swa-creative-studio-rc2-desktop-preview.zip) and [desktop setup guide](DESKTOP-PREVIEW.md)
- [Host acceptance kit](swa-creative-studio-rc2-host-acceptance.zip) and [run instructions](HOST-ACCEPTANCE.md)
- [Exact live v0.9.0 source snapshot](swa-creative-studio-live-v0.9.0-source.zip) and [live baseline comparison](live-baseline-verification.json)
- [RC.1 report](../v1.0.0-rc.1) for earlier changes and defect history

## Acceptance and defects

| Measure | Result |
| --- | --- |
| Local regressions | 29/29 passed from source and a freshly extracted ZIP |
| Package validation | 31 files passed archive integrity, byte comparison, manifest and skill checks |
| 45-run benchmark | 3 first-pass and final-pass, 0 fail, 0 review, 42 not run |
| Installed private ChatGPT runs | 0 |
| Local print benchmark | Three 36×24-inch landscape calculations. 10,800×7,200 target pixels, 42.67 effective source PPI. Production score 100 each. Artistic scoring was inapplicable. |
| Four fixture-dependent cases | Inputs frozen and hashes bound in the manager. Offline smoke measured zero protected-pixel changes after compositing or dust repair. Masked dust error fell from 1,899 to 27 against the clean reference. All 49,364 opaque logo pixels matched the placement crop. |
| Fine-art enhancement | Standalone native output failed the protected-region check. Hard-mask compositing restored exact protected pixels and left a visible seam. The new inward-feathered shadow lift preserved every protected pixel and improved the shadows on the inspected sample. |

The standalone image runs and fixture smoke checks are supplemental evidence. They are outside the installed-plugin acceptance count. The new regression tests cover the shadow-lift boundary, alpha, and highlight preservation, and rejection of altered frozen fixtures.

## API expenditure

The authorized cumulative limit is USD 10.00. This development effort made zero paid API calls and incurred USD 0.00 in API testing expenditure. Three native ChatGPT image operations produced the fixture portrait, landscape, and native edit. API preflight still reports no secure API credential.

## Release gate and rollback

The [existing private ChatGPT plugin](https://chatgpt.com/plugins/Plugin_1cef00a6d6248191a3936a14f91f7484) was verified through Plugin Creator. Its active v0.9.0 release is `pluginrel_6b07a807663c819180628cb2a76316f9`. All 12 live files were captured for rollback. The candidate retains every live file and changes only the version fields in the manifest pair. The GitHub baseline's compatibility manifest had an older version field than the live release.

RC.2 is packaged for predeployment testing in the ChatGPT desktop app through a local marketplace. Desktop installation and acceptance are pending. The Plugin Creator connector exposes a workspace update and release reads. Workspace host behavior still requires verification. The 42 remaining acceptance cases include native visual tasks and motion planning. The four previously blocked fixture scenarios now have frozen synthetic inputs ready for those runs.

The [v0.9.0 branch](https://github.com/Smartwebadvisors-com/swa-plugin-marketplace/tree/creative-studio/v0.9.0/plugins/creative-studio) remains the source rollback at `ec8889b4d29ab486575710af01addd6813c22962`. The [RC.1 branch](https://github.com/Smartwebadvisors-com/swa-plugin-marketplace/tree/creative-studio/v1.0.0-rc.1/plugins/creative-studio) preserves the prior candidate. Deployment and account state changes were withheld.
