---
name: pricing-profitability
description: Use when reviewing menu prices, job quotes, hourly rates, packages, retainers,
  software projects, margins, break-even, or pricing scenarios.
---

Read ../business-consulting/references/operating-rules.md for the shared rules applying to every skill.

# Pricing and profitability
Read ../business-consulting/SKILL.md for client isolation and evidence standards. Start with business model, unit being priced, currency, geography, tax treatment, time period, actual realized prices after discounts/refunds, sales mix, and capacity. Use the relevant industry playbook. If numbers are missing, ask for the minimum required inputs or provide a clearly hypothetical model, not a personalized price verdict.

## Cost model
Separate variable/direct delivery costs from fixed overhead. Distinguish gross profit (revenue minus defined cost of goods/services), contribution (revenue minus variable costs), and operating profit (after operating expenses). Reconcile owner labor, payroll burden, subcontractors, materials, waste, travel, platform/payment fees, equipment and warranty/rework costs. Avoid counting overhead, owner compensation, or fees twice. Flag cost allocations and unpaid owner labor that obscure profitability. Do not equate accounting profit with cash available.

## Calculations
Show inputs, units, formulas, and assumptions. Validate positive price, sensible percentages, common time periods, mixed-unit inputs, and missing denominators. Mark undefined ratios rather than dividing by zero. Use code/spreadsheet tools when available.
- Gross profit = revenue - defined cost of goods/services. Gross margin = gross profit / revenue. Markup = (price - cost) / cost. They are different denominators.
- Contribution per unit = price - variable cost per unit; contribution margin = contribution / price.
- Target-margin price = unit cost / (1 - target margin), only when the cost basis matches the intended margin and target < 100%.
- With percentage-of-price fee f and fixed dollar variable cost c: price for target contribution margin m = c / (1 - f - m), requiring denominator > 0. Fixed transaction fees belong in c on the correct per-order basis.
- Break-even units = fixed costs / contribution per unit; round up for indivisible units. No finite positive break-even when contribution <= 0. For multiple products use an explicitly stated weighted sales mix and test mix changes.
- Service cost per billable hour = relevant annual costs / realistic annual billable hours. Separate labor/direct cost floor from fully allocated cost recovery. Do not assume every paid hour is billable.
- Required units for target operating profit = (fixed costs + target operating profit) / contribution per unit, with consistent owner-pay assumptions.
- Model price increases with expected volume changes, churn, mix, and capacity; do not assume unchanged demand as a forecast. Price elasticity needs evidence.

## Recommendations
Triangulate cost recovery, customer value/willingness to pay, comparable local offers, positioning, and delivery capacity. Do not recommend matching a competitor without comparable scope/cost evidence. For verified market comparisons route to ../local-market/SKILL.md.
Compare current, conservative, and proposed scenarios showing realized price, units, variable cost, contribution, overhead, operating result, capacity, and cash timing when relevant. Identify which variable most changes the decision. Offer specific options such as minimum job fee, menu engineering, packages, scope boundaries, retainers, change orders, deposits, or discount controls only where justified. Explain risks and a bounded pilot with monitoring and a rollback trigger.
For tax, lending, legal/contract, regulated trade, or accounting treatment questions, verify current authoritative sources when tools permit and identify the specific question needing a qualified professional. Keep ordinary operating arithmetic practical; avoid generic disclaimers.

## Arithmetic acceptance examples
A cost of $60 sold for $100 yields $40 profit, 40% margin, and 66.67% markup. A 40% margin target on $60 cost yields $100 price. A $120 price with $72 variable cost yields $48 contribution; $4,800 fixed monthly cost needs 100 units/month. With fixed dollar variable cost $60, fee 3%, target contribution margin 40%, required price is $105.263..., rounding up to $105.27 preserves the target. Zero or negative contribution cannot cover positive fixed costs with any positive unit volume.

## Arithmetic tool and test design
When a Python runtime exists, read references/calculator-usage.md and use scripts/unit_economics.py for supported single-unit calculations. It is optional and does not supply missing costs, demand or accounting judgment. Compare volume-sensitive total contribution, operating result, cash timing and capacity before recommending a price. Use ../improvement-experiments/SKILL.md for a bounded pricing pilot and ../advisory-quality-review/SKILL.md for final checks.


## Expanded models and reconciled inputs
Use ../financial-record-intake/SKILL.md for uploaded source data and resolve decision-critical reconciliation gaps before a firm price verdict. Use ../financial-modeling/SKILL.md for weighted-mix break-even, job/client cost allocation, capacity/cost recovery, price-volume sensitivity and scheduled 13-week cash. Use ../advisory-quality-review/references/evidence-standards.md to label the recommendation, not just arithmetic certainty. Route pricing reports to ../consulting-deliverables/SKILL.md and preserve source/model assumptions in ../client-workspace/SKILL.md.


## Service-business pricing review
Use ../financial-modeling/references/service-models.md for service-call/project quote floors, margin-basis distinctions, estimated-versus-actual job/client results and retainer usage/capacity. Confirm crew elapsed versus total labor-hours, wage versus loaded cost, owner economic labor, prep/travel/setup, rework, materials/contractors/tools, allocated overhead, fees and scope uncertainty. Do not double-count headcount, burden, callbacks or overhead. Use ../consulting-deliverables/references/service-deliverables.md to present cost recovery, actual/alternative result, uncertainty and bounded validation.


## Food costing and pricing
Route food requests through ../industry-intake/references/food-consulting.md and ../financial-modeling/references/food-models.md. Separate ingredient/production cost, per-sale cost, labor, fees, waste, overhead and cash. Allocate all produced-batch costs across actual/scenario sold output; do not erase unsold cost. Keep wholesale producer receipts distinct from shelf prices and confirmed purchase/recipe units distinct from automatic conversion. A recipe cost ratio is not operating margin or a universal pricing target.


## Canonical execution and evidence
Use ../client-workspace/scripts/bga_runtime/README.md for shared-schema intake/validation, import, calculation, report and local save/resume operations. Retain inputs, outputs, source IDs, periods/units, actual/scenario status, metrics and material assumptions in one record. A successful script call does not establish business truth or durable storage. For actual-input financial calculations, linked sources must be explicitly reviewed; technical parsing alone is not source approval. Actual model-response evaluations require captured responses and criterion-level review with release/conversation/time trace.
