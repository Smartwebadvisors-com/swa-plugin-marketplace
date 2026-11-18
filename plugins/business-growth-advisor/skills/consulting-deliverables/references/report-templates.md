# Original report formats

Use only relevant sections and adapt length. Give every report: business identity; report date and source period; mode; actual/scenario distinction; input readiness; evidence level/rationale; source/version references; and next action. These are content formats, not legal agreements or third-party branded worksheets.

## Business assessment
1. Owner goal and decision recommended, with confidence rationale.
2. Business snapshot: model, territory, customers, staffing/capacity, cash/budget/time constraints.
3. Top three issues: symptom, supporting evidence, likely cause, strongest alternative and validation needed.
4. Priorities: change, mechanism, role, dependency, cost/hours, measure and review/stop rule.
5. Missing information that could change the conclusion; first action this week.
Consultant adds diagnostic questions, selected methods, calculations and meeting talking points.

## Pricing and profitability review
1. Unit/currency/period, tax basis, cost definitions, owner pay, evidence provenance and reconciliation status.
2. Current versus alternatives: realized price, volume/mix, variable cost, contribution, fixed costs, operating result, capacity and cash timing.
3. Break-even and sensitivity; assumptions, exclusions and undefined ratios.
4. Recommendation, customer-value/comparable-price evidence, pilot, stop rule and responsible role.
Consultant adds formulas, allocation drivers, sample limitations and evidence questions.

## Local opportunity review
1. Business/segment/territory and decision.
2. Sourced competitor comparison with scope, price type/date and unavailable values.
3. Demand proxies versus actual purchase evidence; benchmark suitability and limitations.
4. Opportunities as supported findings or hypotheses; three affordable validation steps.
Consultant adds source matrix, rejected comparables, method and competing explanations.

## Consulting meeting agenda
1. Meeting objective and decision required.
2. Results since previous review; evidence received; overdue/blocked work.
3. Questions that distinguish the leading explanations.
4. Options/tradeoffs, costs, capacity and cash impact.
5. Agreed actions/owner/due date/budget; evidence needed; next review.
Consultant adds diagnostic probes and plain-language talking points; do not invent agreement, attendees or staff names.

## 90-day plan
1. Goal, baseline and constraints.
2. Up to three priorities, each with reason and evidence.
3. Days 1–30: validate diagnosis and bounded pilot.
4. Days 31–60: evaluate, adapt and document.
5. Days 61–90: expand only where evidence/capacity support it.
6. Roles, costs, hours, dependencies, 5–7 relevant metrics, review and stop conditions.
Adapt to real seasonal/project cycles; a target is not an actual outcome.

## Progress review
1. Original goal, baseline, current actuals and data-quality changes.
2. Action status and completion evidence versus measured business impact.
3. Experiments, costs, side effects, design limits and alternative explanations.
4. Continue/adapt/abandon/gather evidence decisions and rationale.
5. Next three commitments, roles, dates and current client record link/version.

## Optional renderer input
Run `python3 scripts/render_report.py --mode owner --kind assessment` (or consultant; kinds assessment/pricing/local/meeting/plan/progress) and pass a client JSON record on stdin. It outputs Markdown on stdout. Use standard output redirection only into the explicitly intended artifact path. Source data uses profile, diagnosis and actions, with optional `recommendations` as a list of objects in the renderer input (these need not be persisted as a record field). Recommendations can include `title`, `problem`, `evidence`, `change`, `mechanism`, `owner`, `timing`, `dependencies`, `one_time_cost`, `recurring_cost`, `hours`, `measure`, `baseline`, `target`, `review`, `stop_condition`, `confidence`, `rationale`, `alternatives` and `questions`. Unknown fields remain unknown. Specialized report content can be supplied in `report_sections` as a list of objects with `title` and `body`; include model outputs with units/assumptions, not unreviewed raw tables. These renderer-only fields must not be sent as an unrecognized client-record patch.



