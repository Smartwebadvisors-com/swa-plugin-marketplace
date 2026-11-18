# Financial model contracts and assumptions

Invoke `python3 scripts/models.py` relative to this skill directory, passing one JSON object on stdin. Output numeric values are exact decimal strings; undefined results are null plus an explanation. Errors exit 2. Inputs must be finite; rates use decimal fractions. Provide `client_id`, `currency`, `period` (descriptive), and `evidence_status` (`actual`, `owner_estimate`, `scenario`, or `mixed`). Inputs are scenarios unless explicitly described and sourced otherwise. The calculator does not promote their status to verified.

## Mixed-product break-even
```json
{"model":"mixed_break_even","client_id":"demo","currency":"USD","period":"monthly","evidence_status":"scenario","fixed_costs":4000,"mix_basis":"units","products":[{"name":"A","price":100,"variable_cost":60,"weight":0.6},{"name":"B","price":50,"variable_cost":20,"weight":0.4}]}
```
Weights must be nonnegative and sum to one within 0.000001; the sum is normalized within that tolerance and reported. Price is positive; variable cost and fixed costs nonnegative. Unit mix: weighted price $80, weighted unit contribution $36, weighted contribution margin 45%, break-even revenue $8,888.888… and theoretical units 111.111…. Revenue mix uses weighted per-product contribution margins; product break-even revenue allocations are theoretical. If aggregate contribution <= 0 and fixed costs > 0, no positive-volume break-even. Negative-contribution products remain visible. Do not claim rounding the aggregate unit count alone preserves exact per-product sales mix; use feasible bundles separately.

## Job/client profitability
```json
{"model":"profitability","client_id":"demo","currency":"USD","period":"January","evidence_status":"scenario","shared_overhead":1000,"items":[{"name":"Client A","revenue":3000,"direct_cost":1500,"allocation_weight":1},{"name":"Client B","revenue":2000,"direct_cost":1000,"allocation_weight":1}]}
```
Weights define proportional overhead allocation and must total > 0. Direct cost excludes shared overhead. Totals: revenue $5,000, contribution $2,500, allocated overhead $1,000, operating result $1,500. The advisor must explain what direct costs include and whether owner pay is included. Optional `cash_received` is a separate nonnegative field, never substituted for earned revenue. Missing cash stays unknown. Do not count collected sales tax as earned revenue. Loss-making items are valid results.

## Billable capacity and cost recovery
```json
{"model":"billable_capacity","client_id":"demo","currency":"USD","period":"annual","evidence_status":"scenario","staff_count":2,"paid_hours_per_person":2080,"leave_hours_per_person":160,"nonbillable_hours_per_person":480,"billable_utilization":0.75,"labor_cost":160000,"overhead":40000,"target_operating_profit":20000,"required_billable_hours":2000}
```
Available productive capacity = staff × (paid − leave − explicitly excluded nonbillable hours); utilization applies to that remaining denominator. Billable hours = available × utilization; do not remove the same downtime twice. Here available 2880, expected billable 2160, cost-recovery revenue/hour 92.59259…, target-result revenue/hour 101.85185…, required demand/capacity 92.59%. Targets are assumptions, not recommendations. A zero billable denominator returns undefined rates; do not divide by zero. For differing roles model separately. All costs and hours must refer to the same period; staff can represent a positive fractional FTE assumption.

## Price/volume sensitivity
```json
{"model":"sensitivity","client_id":"demo","currency":"USD","period":"monthly","evidence_status":"scenario","fixed_costs":2000,"capacity_units":200,"scenarios":[{"name":"Current","price":100,"units":100,"variable_cost":60},{"name":"Proposed","price":110,"units":90,"variable_cost":60,"fee_rate":0.03}]}
```
Per-unit contribution = price × (1 − fee rate) − fixed-dollar variable cost. Total contribution = units × contribution; operating result subtracts fixed costs once. Scenario fee is optional default zero; a scenario can override fixed costs. Include review/fulfillment costs and realistic demand assumptions. Report capacity exceeded when units exceed declared capacity. Optional baseline economics do not establish demand response or forecast accuracy.

## Rolling 13-week cash schedule
```json
{"model":"cash_13_week","client_id":"demo","currency":"USD","period":"13 weeks","evidence_status":"scenario","start_date":"2026-01-05","opening_cash":1000,"minimum_cash":500,"events":[{"id":"receipt-1","date":"2026-01-05","direction":"in","category":"operating","amount":3000},{"id":"payroll-1","date":"2026-01-11","direction":"out","category":"operating","amount":2000}]}
```
Start date is the first day of week 1; each week covers 7 consecutive days and the horizon 91 days including start date. Events need unique IDs, ISO dates, direction in/out, category operating/financing/investing/owner, and nonnegative amount. Opening cash can be negative. Events outside the horizon are reported separately, not silently discarded. No interpolation of receivables or recurring expenses is inferred. End cash = opening + inflows − outflows. Week-level balances can conceal an intraweek shortfall; also inspect dated daily closing balances (assumes same-day netting, not intraday ordering). Report minimum balance, first negative week, reserve breaches, outside-horizon events and unknown omissions. Roll to a new start with actual opening cash and only remaining/future events. Do not carry already collected receivables forward or infer unused credit availability.

## Primary reference context
SBA discusses managing finances, cash versus accrual recognition and cash-flow projections: https://www.sba.gov/counseling/manage-your-business/ . Break-even planning: https://www.sba.gov/counseling/plan-your-business/ . These sources support general practices; they do not verify client inputs or certify this calculator. This script is an operating-planning aid, not tax or statutory-accounting software.



