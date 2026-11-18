# Host acceptance test — client questionnaire to reopened record and PDF

**Status:** Not executed in ChatGPT host. Local Python/JS CI is a separate evidence stream. Do not mark PASS from GitHub Actions alone.

## Synthetic test case (no real client data)

Client ID: `qa-landscaping-001`
Business: `Sample Valley Landscaping — TEST DATA`
Industry: landscaping
Period: October 2026
Known: 20 inquiries, 8 booked jobs, 12 unresolved, busy crews, no verified job-level cost records.
Unknown: sales by source, inquiry dates, actual job margin, available crew hours, budget and consent for external actions.
Desired action: three priorities for 30 days, each with owner, metric, review date and stop condition; no advertising increase until capacity and contribution are known.

## Run in the installed plugin (manual host check)

1. Open a **new conversation** with the intended Business Growth Advisor plugin. Record plugin URL, release/version if visible, date, and conversation link. Paste the synthetic case as a completed intake questionnaire or upload a filled intake file generated from the approved template.
2. Ask the plugin to **import/validate** the answers. Confirm client ID, 20/8/12, period, unknowns, provenance and missing-information questions; no invented job margins.
3. Request an assessment and 30-day action plan. Confirm the observed booking ratio is **40%** and 12 inquiries are *unresolved*, not lost. Confirm owners, metrics, review dates and stop conditions.
4. Request save/export of the complete client record. **Capture the actual returned artifact/path or storage confirmation.** Local JSON export is not equivalent to durable ChatGPT/cloud persistence.
5. Start a separate session if the host supports durable records. Reopen/resume by client ID or re-import the saved JSON file. Verify identity, inputs, unknowns, calculations, actions and source notes are unchanged. If host storage is unavailable, mark **NOT SUPPORTED**, not PASS.
6. Generate PDF from the resumed assessment using the supported document/PDF workflow. Check all pages visually: white/light text on navy headers, no missing table labels, no clipped rows, balanced pagination, readable text and correct numbers. Record the file name, page count and QA reviewer.
7. Repeat with a second client ID to check no data leaks between client records. Do not use real names or personal data.

## Evidence checklist

| Gate | Required evidence | Result |
| --- | --- | --- |
| Intake | original input and plugin response | PENDING |
| Validation | output with knowns/unknowns and provenance | PENDING |
| Assessment | generated assessment, numeric and action checks | PENDING |
| Save | artifact or storage confirmation | PENDING |
| Reopen | second-session record and field-by-field comparison | PENDING |
| Isolation | distinct client ID remains isolated | PENDING |
| PDF | exported PDF and page-by-page visual inspection | PENDING |

**Acceptance:** All required gates PASS with attached traces; unsupported host persistence must be documented and an explicit file-based workflow offered instead. Do not merge the consolidation PR solely because unit tests passed.
