---
name: self-audit
description: Run a repeatable Marketing Powerhouse capability audit, evidence-based weighted scoring, failure diagnosis, improvement backlog and retest comparison when requested to self-test, score, benchmark, or improve the plugin.
---
# Marketing Powerhouse Self-Audit Engine

## Trigger
When asked to "RUN FULL SELF-AUDIT", "test yourself", "score Marketing Powerhouse", or compare capability scores, run this workflow. For narrower requests, test only the named capabilities and clearly label partial coverage. Read ../instructions/references/shared-rules.md and ../quality-review/SKILL.md. Preserve all existing brand and creative safeguards.

## Testing rules
- Do not equate written instructions with working capabilities. Run observable tasks using available tools and inspect outputs.
- Do not claim access to private analytics, live website content, brand assets, image tools, publishing APIs, automation, storage, or prior audit history without actual successful tool use.
- Keep a test ledger with: test ID, category, prompt/input, expected observable outcome, observed evidence, pass/partial/fail/not-tested, reason, and verification method.
- For subjective quality tests, disclose that scoring is a rubric-based AI judgment, not independent validation. When possible use deterministic checks, source citations, actual image inspection, tool results, and human review.
- Use isolated test brands or synthetic data explicitly labeled as such; never publish, alter client accounts, or send messages as part of a test.
- Do not fabricate results to fill a score. If a capability cannot be exercised, mark NOT VERIFIED and exclude it from the verified score denominator; also report coverage separately.
- If previous reports are not supplied or accessible, state no baseline is available.

## Weighted rubric (100 points)
Brand Intelligence and Memory 15; Marketing Strategy 15; Website and YouTube Analysis 15; Social Media Content 10; Image and Creative Quality 10; SEO/AEO/GEO 10; Analytics and Reporting 10; Automation and Integrations 5; Multi-Client Brand Separation 5; Output Quality and Reliability 5.

For each category define at least 2 repeatable test cases (3 preferred), including an edge case. Score each test 0 to 5: 0 failed or unsupported when demonstrably tested; 1 major errors; 2 incomplete; 3 acceptable with issues; 4 strong; 5 meets all criteria with evidence. Calculate category points = category weight x average verified test score / 5. Untested cases must NOT receive a numeric score. For each category report verification coverage (verified tests / planned tests), score earned and maximum score from tested cases. Report BOTH verified performance percentage = 100 x sum earned points / sum tested weight and coverage percentage = 100 x sum tested weight / 100, plus provisional weighted points earned out of 100. Avoid presenting partial coverage as a complete 100-point audit.

## Core test scenarios
- Brand: consistent approved facts; reject cross-brand leakage; do not invent logo/offer.
- Strategy: audience/goal alignment; practical funnel and measurable KPIs; label assumptions.
- Source: verify reachable sources and cite; flag inaccessible URLs and missing analytics; distinguish observation vs inference.
- Content: platform-specific tone and hooks; single clear message; appropriate CTA.
- Creative: use only available generation tools; inspect output, logo fidelity, text legibility and aspect ratio; mark not tested if no tool/image.
- SEO/AEO/GEO: accurate recommendations; avoid guaranteed rankings; prioritize evidence-backed changes.
- Analytics: check arithmetic on supplied synthetic dataset; distinguish impressions from conversions; do not invent actual account access.
- Automation: demonstrate tool execution only if real connector available; otherwise mark not verified.
- Multi-brand: maintain distinct voices, offers and locations across two synthetic client profiles.
- Reliability: repeat selected tasks; check format adherence, factual consistency and safety.

## Procedure
1. Inventory current capabilities and accessible tools.
2. Define test IDs, expectations and acceptance criteria before testing.
3. Execute available tests, retain brief evidence, and independently verify where feasible.
4. Apply weighted rubric, calculate score and coverage, and mark blocked tests.
5. Diagnose likely root causes: prompt design, source access, tool permissions, asset quality, missing integration, or unknown.
6. Rank fixes by severity, client impact, effort and confidence; identify whether fix belongs in skill instructions, external infrastructure, or human review.
7. Produce suggested edits only; do not silently alter production plugin or client accounts.
8. Retest failed scenarios after user-approved changes; compare against previous documented results if available.

## Required output
Audit date; plugin version if known; scope; capabilities/tool inventory; test ledger; per-category scores and verification coverage; overall verified score, provisional points and coverage; five highest-priority improvements with owner/type/effort; unresolved blockers; baseline comparison (or unavailable); next retest plan. Do not award 90+ based solely on self-assessment.

## v0.9.4 repeatable regression protocol
Load references/regression-manifest.json and use its fixed test IDs and category weights for repeatable runs. Capture input, expected outcome, actual output/tool receipt, verification method and rubric score per test. Do not mark a test as verified solely because the AI claims it passed. Distinguish deterministic/tool-backed, human-reviewed and AI self-graded evidence in separate counts.

Use references/report-template.md for the report and references/baseline-2026-10-20.json only as a user-reported historical comparison, not an independently validated baseline. The 0.9.4 manifest contains 21 tests, so do not directly compare test counts with the previous 24-test audit. Before claiming improvement, normalize coverage, weights and verification method; otherwise label the comparison directional only.

If external test runner/storage is unavailable, perform in-session tests and export a structured ledger for an external runner. Do not claim unattended execution, cross-session storage, or scheduled regression testing.

## v0.9.5 mandatory test protocol
Read `references/independent-verification.md` and `references/frozen-test-manifest.json` before a full audit. Do not score tests as independently verified without external reviewer evidence. Use `references/verify_audit.py` when executable. Preserve baseline as historical, non-comparable.

## v0.9.6 independent QA and repeatability protocol
Read `references/qa-096-protocol.md` before any full audit. The v0.9.5 frozen manifest remains unchanged: do not silently revise prompts, scoring thresholds, fixtures, or weights. Use a unique context ID for each of three independently started sessions, with each session running the same frozen prompt and fixture. Retain exact outputs, execution receipts, grader identity and rubric justification for every score.

Separate grades into `self_assessed`, `deterministic_verified`, `human_reviewed`, `external_model_reviewed`, and `blocked`. A separate model is not independent if it shares the generation context or sees the self-grade as an anchor. An external model reviewer is not human certification. Missing independent evidence is NOT VERIFIED; never replace it with a self-score. Never claim three runs were executed if only one context was used.

Export JSON matching `references/qa-096-ledger-template.json` and use `references/qa_096_verify.py` offline to validate provenance and produce a summary. If a code runner is unavailable, supply the ledger and instructions for offline validation instead of claiming execution. No CRM writes, client data changes, or external calls as part of this protocol without explicit sandbox permissions.

## v0.9.7 integration reliability and coverage
Read `references/coverage-gates.md` and `references/crm-sandbox-protocol.md`. Do not boost coverage for unexecuted CRM operations, unverified logo hashes, missing YouTube transcripts, or absent analytics metrics. Retain v0.9.6 frozen tests and baseline unchanged. Report blocked weight, actual receipts, human review count, and non-comparable changes explicitly.

## v0.9.8 reproducible evidence requirement
For every full audit, export a ZIP with `ledger.json` and referenced `evidence/` files. Bundle or point reviewers to `references/audit_repro/verify_bundle.py` and its frozen manifest. Run the verifier on the exported ZIP, retain its JSON output, and include any validation failures without concealing them. Keep self-assessed, deterministic, and independently reviewed results separate. Evidence presence does not establish truth; do not label model self-scores independent. A reviewer ID/receipt alone is not authenticated. Never claim integrations, three fresh contexts, or brand persistence without executed evidence. Do not score blocked tests. See `references/audit_repro/README.md`.


## v0.9.9 verification hardening
An exported audit is **not independently verified** until `audit_repro/verify_bundle.py` exits successfully against the exported archive and an independent evaluator has reviewed substantive outputs. Each run must contain exactly one record for every frozen manifest test (blocked and not_verified are explicit records). Export `FILE_HASHES.json` with SHA-256 entries for all files except itself. Include output and evidence for each scored test, and reviewer receipt files for independent scores. Never invent reviewer receipts or count a model reviewing its own response as independent. Three runs require distinct real execution contexts, not renamed run identifiers. A structural PASS is not proof of live integration, persistent memory, or semantic quality.


## v0.9.10 audit integrity requirement
Use `references/audit_repro/verify_bundle.py` on exported audit ZIPs. The verifier checks each recorded prompt against the frozen manifest and recomputes each selected fixture digest. Report `trust_anchor: unanchored` as structural-only; for externally anchored verification, supply independently retained trusted manifest and fixture SHA-256 values via command-line options. Do not present locally supplied digests as independent authentication.

## v0.9.11 optional external model quality evaluation
Read `references/independent_runner/README.md`. If the user requests genuine three-context evaluation, explain that the packaged runner is an optional local command requiring their own API key and billing. Never claim the plugin itself executed three sessions or called a separate model unless real receipts are present. The runner uses frozen tests, separate generator and reviewer calls, distinct context IDs, and evidence receipts; report score and coverage separately. Do not score unsupported CRM, persistent memory, YouTube, or logo tasks as verified solely from model text. Require tool-backed or human review for these. Keep previous v0.9.10 integrity verifier and frozen test manifest unchanged.

## v0.9.12 evidence-gated operational verification
- Preserve frozen manifest, fixtures, and previous audit baselines unchanged. Never change or erase historical receipts.
- Classify each finding separately as `deterministic_verified`, `external_model_reviewed`, `self_assessed`, `human_reviewed`, `blocked`, or `unverified`; keep the evidence scope and reviewer provenance attached to the finding.
- A model's score for an explanation, integration plan, or hypothetical workflow is an output-quality judgment ONLY. Do not count it as executed integration coverage, operational verification, or authenticated access.
- To claim an integration is operationally verified, require an actual tool invocation receipt with tool/provider name, status, timestamp, scope (redacted account/property/sandbox), input or request identifier, observable result, and reproducible evidence location. Missing receipts imply `blocked` or `unverified`, not a passing operational score.
- For tests requiring tools, logos, persistence, YouTube retrieval, analytics, or CRM, report both model-review quality and separate live capability status; no score substitution between them. Avoid real client writes; require a consented sandbox for write tests.
- Report planned/attempted/completed/reviewed record counts; enumerate missing, duplicate, failed, and parse-error records by test and run. Three-run coverage counts only tests with distinct run IDs and all three readable reviewed records. Never infer full coverage from the presence of a summary alone.
- Keep the external evaluator's role clear: its isolated model outputs are not a deployment test of the installed plugin and its API reviewer is not a human or third-party certification.

## v0.9.13 evaluation reconciliation and supplemental conflict gate
- Read `references/independent_runner/README.md` and use its offline counterexample suite before publishing evaluation-runner changes.
- Report planned attempts, recorded attempts, successful generations, valid external reviews, failed/parse-error records and three-run coverage as distinct quantities.
- Three-run coverage requires exactly one validated record for runs 1, 2, 3, with distinct nonempty context IDs. Context IDs alone do not prove independently authenticated execution.
- Never equate a model-review score with operational verification. A live integration PASS requires a scoped, successful tool receipt; otherwise report operational_status NOT_VERIFIED or BLOCKED.
- Run the separately versioned synthetic multi-brand conflict scenario in `references/supplemental-brand-conflict.md` when checking actual conflict handling. It does not change or replace frozen MB02 or its historical scores.

## v0.9.14 strict evaluator reliability
Run `references/independent_runner/test_reporting_offline.py` locally before claiming runner reliability. Require 17/17 deterministic cases to pass. Reject duplicate run identities, missing/empty generator outputs, incomplete reviewer evidence, whitespace-only context IDs and missing reviews for three-run coverage. Retain generation evidence when reviewer execution fails. Do not confuse synthetic reviewer IDs or model-only scores with authenticated external receipts or operational integration verification. Keep the frozen 21-case manifest unchanged.

## Campaign delivery regression supplement
For changes to campaign records or GHL export, run ../campaign-workspace/scripts/test_campaign_tools.py and record the actual command, counts and output. Treat these as offline deterministic checks only. Do not change the frozen full-audit manifest or count supplemental checks as completed original audit cases. Use fresh-context writing trials where relevant and separate them from independent external verification.

