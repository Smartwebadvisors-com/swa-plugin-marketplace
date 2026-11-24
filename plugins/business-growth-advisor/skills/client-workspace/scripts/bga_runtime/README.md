# Shared workflow runtime

Use one canonical schema-v2 JSON client record from intake through analysis, reports and review. It preserves recommendations, metrics, assumptions, model inputs/outputs, source references, market observations, actions, decisions and meeting/plan sections. Unknowns remain null/explicit. Old schema-v1 records are normalized in memory without discarding sections/history; writing advances the observed local version under the existing guard. The local counter is distinct from a durable provider's version.

## Execution
When Python is available, run `python3 skills/client-workspace/scripts/bga_runtime/workflow.py` from the package root with one JSON request on stdin. Output is JSON on stdout, errors on stderr with exit 2. This is a local operation interface, not a hosted MCP service, accounting connector or background job. If no runtime exists, use host-supported calculation/file/report tools and describe the unavailable step precisely. Do not claim a local operation succeeded without executing it.

| operation | Required request | Result |
|---|---|---|
| capabilities | operation only | Actual runtime features and explicit host-dependent gaps |
| intake | client_id, answers; optional existing record | Canonical draft, up to five missing core questions, readiness |
| validate | record | Normalized record and explicit missing fields; not business verification |
| ingest | record, path, explicit mapping | Normalized rows, provenance/issues and updated draft sources/evidence |
| calculate | record, input, calculation_id; optional source_refs/label/limitations/context_exception | Executed calculator result plus input, context, sources and assumptions retained in draft |
| report | record; optional kind/mode | One of six distinct Markdown reports and readiness |
| strategic_report | record, report; optional kind, edition and include_pdf=true | Validated portable report JSON, rubric inputs/scores, Markdown and optional base64 PDF |
| save | record, external local root, create=true for new record or expected_version for update; optional decision | Guarded local save and resulting version; not durable host save |
| resume | root, client_id | Current validated local record, ready for further review |

Model registry: five general models, three service models, six food models and the legacy unit-economics helper. Existing model contracts govern required inputs. Set model=unit_economics for the legacy helper and supply its mode (unit/target_price). Numerical model currency/period/client must match the client record. A different scenario period/currency requires an explicit written context_exception for each changed field; this does not perform currency conversion. Use a unique calculation_id; unknown source IDs and duplicate calculation IDs fail instead of silently overwriting. No source refs means inputs remain unverified and a record-level assumption is retained in both report modes.

## Common record sections
- profile: business_name required; industry, territory, business_model, goal, timeframe, challenge, constraints, capacity, period, currency, mode, offers and tools as known.
- intake: user-reported answers, stage and follow-up context.
- evidence/sources: unique IDs when present, observations, status, file/hash/cell/date/period and limitations.
- assumptions: material assumption text and relevant conditions. These appear in owner and consultant reports.
- diagnosis: symptoms, likely causes, alternatives, evidence and tests. recommendations: reviewed changes, evidence level/rationale, owner, timing, costs/hours, dependencies, measures/baseline/target, review and stop conditions. Never synthesize business advice merely to fill a required field.
- calculations: unique id, model, input, output, source_refs, evidence_status and limitations; automatic wrapper retains these.
- metrics: id/name/definition/unit/period/source/baseline/target/actual; zero is valid. Compare only consistent cohorts/units. Progress reports include the supplied metrics.
- actions: action, owner, due_date/phase, status, budget/cost, hours, dependencies, measure, review, stop_condition; all are displayed, with explicit unknowns.
- market_research: actual observations, scope, price/unit, source and reference/access dates, limitations.
- meeting: objective, decisions_required, agenda, questions. plan: horizon_days and phases. experiments and append-only decisions retain actual observed status/evidence.
- report_sections: optional labeled supplemental content. extensions: additional explicitly named context. next_review: date/role details, not an activated reminder.

## Save and resume safely
New records use create=true and must not contain historical decisions or a prior version counter. Restore an existing durable record using the host's supported materialization workflow into an explicit local working directory before resume; never recreate it as version 1 or erase history. Updates require the last observed local version. On conflict read current data and reconcile; do not force overwrite. Provider save/replace operations also require observed provider IDs/versions where supported.

The final handoff records which actions actually ran: import/readiness, calculation IDs, report kind, local file/version, durable provider file ID/version/link if successfully saved, and pending capabilities. Local saving, report generation and scheduling are separate actions. No passwords, unnecessary personal information or actual client data belongs in the plugin package.

## User-facing intake
Open skills/industry-intake/assets/intake.html locally for a five-part quick form and optional industry-specific follow-up. It supports a portable JSON draft and existing record import, sends no network requests and auto-saves nothing. Keep the exported JSON securely and supply it to the advisor for validation. The form's serialization checks use a DOM stub; live visual/browser tests are a separate evidence category.

## Strategic planning reports

`strategic_report` accepts a canonical client record and a matching [strategic report document](strategic-report.schema.json). Install `jsonschema` for validation and `reportlab` for PDF export using the server requirements. For PDF output, decode `pdf_base64` into a .pdf file and inspect it. Select a report kind and leadership or consultant edition using the [API report conventions](../../../../server/STRATEGIC_REPORTS.md). The operation leaves the canonical record unchanged. Use the authenticated storage API to save, approve or restore a version and export an approved marketing brief.
