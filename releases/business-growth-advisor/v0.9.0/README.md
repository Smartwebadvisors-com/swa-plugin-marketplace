# Business Growth Advisor — v0.9.0

Private consulting plugin for Larry Christman. Twenty-three skills support service and food-industry consulting with one shared client record and repeatable operation interface. This release repairs the report and data-flow gaps identified in the product audit; it retains the service playbooks, seven food specialties and existing calculators.

## Start a request
Select the plugin and state the business/model, territory, goal and main challenge. Give known facts or use the optional local intake form at skills/industry-intake/assets/intake.html. Unknown values are allowed. The advisor asks only decision-changing follow-up questions; plugin-product questions are handled as plugin questions, without redirecting to SWA business intake.

## Annual strategic planning

Provide the fiscal year, current Business Model Canvas or business model summary, prior-year results and annual goals. The advisor links strategy to quarterly priorities, budget and capacity, a detailed next-quarter plan and a monthly review using the same client record.

## Decisions and implementation
- Cash flow and collections turns dated receipts and payments into a prioritized working-capital plan.
- Growth investment decisions compares expansion options against demand, contribution, capacity and downside cash.
- Implementation and adoption turns an approved change into a staffed rollout, with workflow instructions, training, fallback and acceptance criteria.

## Workflow and report capabilities
- Six genuinely distinct report bodies: assessment, pricing, local market, meeting, action plan and progress.
- Progress reports display the saved metric definitions, units, baseline/target/actual, source/period and observed change. Reports preserve assumptions, material alternatives and calculation caveats in both modes.
- Canonical schema v2 carries intake, sources, recommendations, model inputs/outputs, metrics, assumptions, actions and decisions through save/resume/report. Legacy v1 reads migrate without discarding content/history.
- One JSON runtime handles capability checks, intake, validation, file import, executed calculations, local saving/resuming and reports. Identity, period/currency exceptions, source references, duplicate IDs and version conflicts are checked.
- A five-part local intake form provides portable JSON export/import without automatic upload or storage. Preserve its download securely and supply it to the advisor.
- Focused entry instructions distinguish plugin work from consulting and load only the relevant workflow. Historical version additions were consolidated in the entry, shared rules, intake, records and reporting instructions.
- Scenario reviews require criterion-level evidence and actual release/conversation/time trace. A failed requirement cannot be hidden by high overall ratings. The response collector requires an explicitly configured, authorized runner and never fabricates fallback responses.

## Consistent execution
Read skills/client-workspace/scripts/bga_runtime/README.md. With Python available, run `python3 skills/client-workspace/scripts/bga_runtime/workflow.py` from the package root with a JSON request on stdin. Supported operations: capabilities, intake, validate, ingest, calculate, report, save, resume. Model contracts remain under financial-modeling references. The optional local scripts remain compatible.

This runtime is not a hosted MCP server or an accounting/CRM connection. ChatGPT must expose the required runtime, research and durable file tools. The capabilities operation identifies gaps explicitly. Do not describe any unavailable feature as connected. A planned action, generated report, local save and durable host save are distinct outcomes.

Actual-input financial calculations require linked reviewed sources; CSV/XLSX parsing alone does not approve cost definitions. Unverified inputs remain explicit scenarios/estimates. Arithmetic does not validate demand, accounting judgment, food safety, shelf life, permission or regulatory compliance.

## Reports
Supply the current canonical record to the report operation and select kind/mode. Owner mode leads with decisions and practical steps; consultant mode adds trace and diagnostic detail. Both retain material caveats. Pricing reports include executed inputs/results; local reports include observations/scope/source dates; meetings distinguish requested decisions from agreements; plans show phases/actions; progress reports include actual metric and decision history.

The runtime generates Markdown. For Word/PDF/spreadsheet deliverables use available host artifact tools with their required rendering/verification. Do not rename text files to imply another format.

## Records and persistence
Local create/update is guarded and atomic. Keep real client records outside plugin source. Resume the latest authoritative record, preserve client identity and append decision history. A local counter is not a provider version. For durable continuity use actual host storage with known file ID/version and successful save; restore via supported materialization before local resume. Never recreate a historical record as new version 1. If durable storage is unavailable, return the portable record and state that limitation.

## Verification
Run `python3 -m unittest discover -s tests -v`. Tests include original arithmetic/import/isolation checks plus regressions for report distinctions, metrics, assumptions, source dates, action details, schema migration, form serialization and the complete synthetic workflow. The form test uses a DOM stub and is not a visual browser test.

VALIDATION.md and WORKFLOW_TEST_RESULTS.json record actual technical results. LIVE_EVALUATION_STATUS.json separately records conversational access/coverage. The prior service/food/repair test documents are historical release evidence. Their counts do not prove current conversational correctness or client outcomes.

Actual plugin-response evaluation uses the three scenario packs under advisory-quality-review, each with three intended runs. Capture fresh target-host conversations and review each required behavior. The optional collector accepts a trusted runner command array; no paid inference service or credentials are bundled or automatically used. No response is synthesized when access fails.

## Release and installation
The package includes the original twenty skills plus three specialist workflows. Update the existing plugin through its supported update workflow, then verify the current release and source. The downloadable ZIP is complete source; only successful account metadata/read-back establishes activation. RELEASE_STATUS.md describes the evidence categories and does not substitute for that check.
