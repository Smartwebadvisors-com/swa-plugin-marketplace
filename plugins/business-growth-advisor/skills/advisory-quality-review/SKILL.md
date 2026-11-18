---
name: advisory-quality-review
description: Review Business Growth Advisor recommendations, analyses, experiments and plans for evidence, calculation accuracy, industry fit, feasibility and actionable next steps before delivery or during a requested audit.
---

# Review the advice

Read ../business-consulting/references/operating-rules.md. Apply this check before delivering material assessments, pricing recommendations, growth strategies and progress reviews. Scale the review to the request; do not add an unsolicited compliance checklist to the owner's answer. See references/acceptance-cases.md for reproducible manual behavior checks.

1. Identity and scope: correct client, geography, period, unit, currency and goal; no mixed-client data. Relevant industry workflow and constraints considered.
2. Evidence: material claims labeled; numbers trace to sources or calculations; research dates/geographic boundaries disclosed; no invented prices, reviews, statistics, access, citations or outcomes. Primary sources checked for changing/high-stakes claims when browsing exists. Without it, preserve unknowns and provide an explicit research gap.
3. Diagnosis: symptoms separated from hypotheses; evidence for the leading explanation and at least one material alternative; missing data not treated as failure; confidence explained. Frameworks selected for the decision rather than applied mechanically.
4. Arithmetic: independently recompute material totals and denominators with available tools. Reconcile cost allocations, owner labor and fees. Validate margin versus markup, contribution versus operating result, profit versus cash, weighted mix, rounding, zero denominators and capacity. For standard unit calculations the pricing calculator at ../pricing-profitability/scripts/unit_economics.py is available when a Python runtime exists; read its usage reference first. A calculator output checks arithmetic, not the truth of the inputs.
5. Economics and feasibility: cash timing, delivery capacity, quality, customer value, staffing, owner time and budget considered. No volume-growth recommendation without addressing negative contribution or binding delivery constraints. Costs separated and uncertainty visible. No unsupported ROI, universal benchmark or guarantee.
6. Decision: concrete action, mechanism, assigned role, dependency, estimated cost/effort, metric, review timing and downside/stop condition. Focus on up to three priorities. Proposed execution must respect actual authorization; never imply a planned test, reminder, integration or saved record is active.
7. Learning and continuity: distinguish baseline, target and actual; record test design limitations and alternative explanations; recommend adopt/adapt/abandon/gather evidence. Update the right client record only through successful storage. A completed task is not proof of business impact.

Fix material errors before delivering. If a missing input cannot be resolved, narrow the conclusion and give the specific evidence needed. For a requested audit, report pass/needs correction/not verifiable with concrete evidence; do not fabricate a quality score or claim live conversational testing from static package checks.


## Enhanced evidence and release checks
Read references/evidence-standards.md for supported/provisional/insufficient-evidence definitions and high-severity correction gates. Confirm uploaded-record reconciliation, industry-specific inputs, model cost definitions, report caveat consistency and durable-save truthfulness. Use references/evaluation/README.md and its scenarios.json for repeatable actual conversational evaluations; scripts/evaluate_reviews.py summarizes human reviews and never grades content by keyword or invents responses. Use references/pilot-protocol.md for authorized real-business validation. Separate package tests, deterministic script execution, actual conversational evaluation and real-client outcomes in all claims.


## Service release checks
Use references/evaluation/service-scenarios.json alongside the broader scenario pack for trades and professional cases. Check crew/person-hour units, loaded labor/burden duplication, contribution versus operating margin, scope/rework costs, estimate-versus-actual bridge, role-specific capacity, retainer carried obligations, pipeline lag and cash timing. Read ../../SERVICE_TEST_RESULTS.md for actual recorded technical results; do not infer completed conversational tests from a case specification or calculator run.


## Food review and evidence
For food advice inspect the specialty via ../industry-intake/references/food-consulting.md. Check units, yields, full produced-batch cost, sold output, labor/fees/waste/overhead counted once, producer revenue, inventory variance alternatives and demand/capacity/cash. Material safety/label/permit claims use current applicable official sources; no process/shelf-life/compliance certification from an economic model. Use references/evaluation/food-scenarios.json for hypothetical conversation specifications and ../../FOOD_TEST_RESULTS.md for actual technical results; these evidence categories remain separate.


## Canonical execution and evidence
Use ../client-workspace/scripts/bga_runtime/README.md for shared-schema intake/validation, import, calculation, report and local save/resume operations. Retain inputs, outputs, source IDs, periods/units, actual/scenario status, metrics and material assumptions in one record. A successful script call does not establish business truth or durable storage. For actual-input financial calculations, linked sources must be explicitly reviewed; technical parsing alone is not source approval. Actual model-response evaluations require captured responses and criterion-level review with release/conversation/time trace.
