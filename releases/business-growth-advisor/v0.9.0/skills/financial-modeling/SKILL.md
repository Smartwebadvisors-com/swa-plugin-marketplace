---
name: financial-modeling
description: Model mixed-product break-even, job or client profitability, realistic billable capacity, price and volume sensitivity, and rolling 13-week cash flow using reconciled business inputs.
---

# Financial decisions and scenarios

Read ../business-consulting/references/operating-rules.md and references/model-contracts.md. Use ../financial-record-intake/SKILL.md for uploaded inputs. Confirm client, currency, period, cost basis, owner labor, tax treatment and actual versus scenario status. Ask only decision-critical questions. If unknowns remain, use a clearly hypothetical example or conditional recommendation; never call it a forecast or a verified price.

Use scripts/models.py with JSON input when a Python runtime exists. Supported models: mixed-product break-even; separate job/client results; billable capacity/economic cost recovery; price/volume scenarios; and 13-week scheduled cash. Standard-library Decimal arithmetic supports reproducibility. If unavailable, show formulas and use available calculation tools. The script has no accounting/CRM connection, currency conversion or market data. It verifies arithmetic, not the inputs or business appropriateness.

Interpretation requirements:
- Mixed products: confirm unit versus revenue weighting, common period, realistic sales mix and per-product variable costs. Explain changing mix and indivisible-unit limits. An average margin without stated weights is not valid.
- Jobs/clients: separate earned fee revenue, pass-through, direct costs, allocated overhead, owner compensation and actual collections. Specify an allocation basis and ensure overhead is counted once. Report contribution and allocated operating result separately.
- Billable capacity: use role-specific available hours after leave/admin/travel and realistic utilization of that denominator. Economic cost recovery is not automatically the customer price; compare value, market, risk and scope. Do not assume all paid hours are billable.
- Sensitivity: show current and alternative price/volume/cost scenarios and total contribution/operating result. Explicitly flag assumed demand, mix and capacity. No elasticity or causal claim without appropriate evidence.
- Cash: use expected receipt/payment dates and opening cash, not P&L revenue as automatic receipts. Separate operating, financing, investing and owner flows. Include actual expected payroll, supplier payments, debt principal/interest, tax, capital expenditure, deposits and drawings as relevant. Flag unknowns. Roll forward weekly using actual closing balances, then update remaining scheduled events without double counting. A negative projected balance or reserve breach needs an owner decision, not an automatic financing recommendation.

For late invoices, working capital and cash recovery decisions, use ../cash-flow-and-collections/SKILL.md to build the action plan around dated scenarios. For an expansion commitment, use ../growth-investment-decisions/SKILL.md to compare the options and decision gates.

Return inputs and provenance, formulas, results, sensitivity, key omissions, capacity/cash constraints and a supported/provisional/insufficient-evidence conclusion. Compare feasible options and assign the next validation step. Route uncertain changes to ../improvement-experiments/SKILL.md, reports to ../consulting-deliverables/SKILL.md and final review to ../advisory-quality-review/SKILL.md.


## Deeper service economics
Read references/service-models.md before using scripts/service_models.py. It adds service_quote (trade visits/jobs or scoped professional projects with role labor, explicit burden, other direct cost, revenue fees, overhead and clear margin basis), job_variance (planned/actual cost/hour and result bridge) and retainer_capacity (expected/stress account economics and funded workload). Use the established capacity and dated cash models alongside them. Missing inputs remain unknown; explicit zeros need confirmation. A mathematical price does not prove customer demand or local competitiveness.


## Food economics
Read references/food-models.md before scripts/food_models.py. Six models cover recipe usable yield and sell-through, menu mix/contribution, event/catering/mobile economics, production/roasting packages, producer channel margins and inventory usage variance. Confirm unit conversions, produced versus sold quantities, actual fee bases, direct versus allocated costs, labor/waste included once and source/period. These models do not establish demand, food safety, regulatory permission or shelf life.


## Canonical execution and evidence
Use ../client-workspace/scripts/bga_runtime/README.md for shared-schema intake/validation, import, calculation, report and local save/resume operations. Retain inputs, outputs, source IDs, periods/units, actual/scenario status, metrics and material assumptions in one record. A successful script call does not establish business truth or durable storage. For actual-input financial calculations, linked sources must be explicitly reviewed; technical parsing alone is not source approval. Actual model-response evaluations require captured responses and criterion-level review with release/conversation/time trace.
