# Service models and worked examples

All examples are hypothetical operating scenarios. No local market prices, target-margin benchmarks or legal terms are implied. Use actual reconciled inputs for a client-specific conclusion. Run `python3 scripts/service_models.py` relative to this skill directory with one JSON object on stdin. Numeric results are Decimal strings, undefined ratios null; errors produce JSON on stderr and exit 2. Python standard library only. No network or accounting/CRM service is used.

All models require `model`, nonblank `client_id`, `currency` and `period`, plus `evidence_status` (actual/owner_estimate/scenario/mixed; default scenario). Numeric inputs must be finite and nonnegative; zero values are not proof of cost absence. Rates are decimal fractions. Cost inputs exclude taxes collected and avoid duplicate labor, burden, contingency and overhead. Dates/collections are separate from earned revenue; use the existing cash model for payment schedules. Missing costs must not be silently treated as confirmed zero.

## Service quote — trades, minimum visit or fixed-scope professional project
```json
{
  "model":"service_quote","client_id":"hypothetical-trade","currency":"USD","period":"one defined job","evidence_status":"scenario",
  "labor":[{"role":"technician","people":2,"hours_per_person":4,"hourly_cost":30,"hourly_cost_basis":"base_wage","burden_rate":0.25}],
  "materials":200,"subcontractors":0,"equipment":0,"permits_disposal":0,"other_variable":0,"explicit_contingency":0,
  "allocated_overhead":100,"revenue_fee_rate":0.03,"target_margin":0.30,"margin_basis":"allocated_operating","realized_price":900
}
```
Eight labor-hours at $37.50 loaded cost produce $300 labor cost. Add $200 materials: direct economic cost $500. With $100 overhead, 3% sales fee and a 30% allocated operating-margin target, minimum economic price = $600 / (1 − .03 − .30), rounded up to $895.53. At a $900 realized price, contribution is $373 and allocated operating result $273 (30.333…% of revenue). These are conditional economics, not a local price recommendation.

Every other-direct-cost category and allocated overhead must be supplied explicitly, including confirmed zeros. Hours are per person and should include the relevant onsite, preparation, travel/setup and anticipated rework time once. Split activities/roles into separate lines when cost rates differ; do not multiply crew count twice. `base_wage` permits a nonnegative explicit burden rate (which can exceed 100% when justified); `fully_loaded` rejects any nonzero burden rate to prevent duplication. Include economic owner delivery labor once and identify its classification. For professional projects, use preparation, delivery, review and support labor lines with the appropriate loaded costs.

`margin_basis` is contribution or allocated_operating. Contribution target excludes shared overhead from the target calculation; the script still shows allocated result. With the same $500 direct cost and 30% contribution target, the rounded price is $746.27 and allocated operating margin remains below 30%. This distinction must be visible. Revenue fees plus target margin must total less than one. Zero-price supplied scenarios return undefined margin rather than zero margin. Discounted realized prices can lose contribution or operating result.

## Planned-versus-actual job or project result
```json
{
  "model":"job_variance","client_id":"hypothetical-roof","currency":"USD","period":"one completed job","evidence_status":"scenario",
  "planned":{"revenue":20000,"direct_costs":{"labor":6000,"materials":8000,"other":1000},"allocated_overhead":1000,"labor_hours":160},
  "actual":{"revenue":20000,"direct_costs":{"labor":7500,"materials":8500,"other":1000},"allocated_overhead":1000,"labor_hours":200}
}
```
Planned direct cost $15,000, contribution $5,000 and allocated operating result $4,000. Actual direct cost $17,000, contribution $3,000 and allocated result $2,000. Labor cost variance +$1,500, material +$500, actual labor-hours +40. Result bridge: $0 revenue change − $2,000 direct-cost increase − $0 overhead change = −$2,000 operating-result change. Investigate scope, estimates, rates, rework, mix and customer dependencies; variance alone does not prove the cause.

Planned and actual cost-category sets must match; add explicit confirmed zero categories rather than drop unmatched costs. Both periods must refer to the same comparable job/scope; approved changes and different cost allocations must be disclosed. Revenue, costs, overhead and labor-hours are required for both stages. Margin denominators are revenue; realized revenue/hour is not profit/hour. If a callback cost is already within labor/materials, never add it again as another expense. Review incomplete work, deposits and billed versus earned amounts before comparing.

## Professional-service retainer economics and capacity
```json
{
  "model":"retainer_capacity","client_id":"hypothetical-agency","currency":"USD","period":"monthly","evidence_status":"scenario",
  "monthly_fee":3000,"fully_loaded_hourly_cost":50,"other_direct_cost_per_account":200,"allocated_overhead_per_account":300,
  "revenue_fee_rate":0.03,"target_allocated_operating_margin":0.20,
  "proposed_accounts":3,"available_capacity_hours":160,"existing_committed_hours":40,
  "scenarios":[
    {"name":"Expected","delivery_hours":25,"account_hours":5,"support_hours":0,"carryover_hours":0},
    {"name":"Stress","delivery_hours":35,"account_hours":5,"support_hours":0,"carryover_hours":0}
  ]
}
```
Expected: 30 hours/account, $1,700 direct cost, $1,210 contribution, $910 allocated operating result (30.333…%); three proposed accounts plus 40 existing committed hours use 130 of the stated 160 productive hours. Stress: 40 hours/account, $2,200 direct cost, $710 contribution, $410 allocated operating result (13.666…%); combined workload 160 hours. Additional support/carryover or a role-specific bottleneck can exceed capacity. Equality with the assumed capacity does not establish a sensible workload buffer.

All hour categories, direct/overhead costs, fees, target, count and capacity/commitments are explicit. `available_capacity_hours` is the total productive same-role/blended capacity for the period before existing commitments; the script adds existing commitments to proposed work. Do not pass remaining capacity and also subtract existing commitments. `proposed_accounts` is a positive integer. Positive target fee uses (direct cost + allocated overhead) / (1 − revenue fee rate − target allocated margin), rounded up. The fee is a conditional economic requirement, not verified willingness to pay. Zero monthly fee or hours yields undefined corresponding ratios and may still show costs/losses.

For distinct role constraints run separate workload/capacity analyses instead of assuming a designer can replace a developer. Customer rollover, backlogged deliverables, revisions, response commitments and upcoming renewals may create work even when invoices recur. Include them explicitly or label them unknown. Additional accounts do not automatically bring funded staff or instant cash. Use the existing role-specific billable-capacity and 13-week cash models alongside this scenario.


