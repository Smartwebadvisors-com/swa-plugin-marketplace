# Optional unit-economics calculator

Use only when a host Python runtime exists. No network, credentials, packages or integrations required. Otherwise show formulas and use available calculation tools. It checks arithmetic, not cost completeness, appropriate pricing, demand, tax treatment or accounting compliance. Read the actual file path in the current installed package; do not assume a fixed workspace location.

Run `python3 scripts/unit_economics.py` relative to this skill directory and provide a JSON object on stdin. Rates are decimal fractions, not percentages. All dollar amounts must share currency; units and fixed costs must share a period. Fee rate is the percentage of realized sales price; fixed transaction fees belong in fixed dollar variable cost on the correct unit basis. Do not double count them.

Example unit input:
```json
{"mode":"unit","price":20,"fixed_dollar_variable_cost":12,"fee_rate":0,"units":300,"period_fixed_costs":2000}
```
Expected contribution/unit 8, total contribution 2400, operating result 400, break-even 250. This is before costs omitted by the user. Gross margin and markup are not returned because the variable-cost definition may differ from cost of goods sold.

Example target-price input:
```json
{"mode":"target_price","fixed_dollar_variable_cost":60,"fee_rate":0.03,"target_contribution_margin":0.4}
```
Expected minimum price rounded upward to cents 105.27. This is a contribution-margin target, not a claim of 40% operating profit. It does not include fixed overhead unless separately modeled.

Outputs use decimal strings for monetary/ratio precision. A null break-even means no finite positive-volume break-even at the supplied nonpositive contribution and positive fixed costs. Zero fixed costs returns zero units needed to cover fixed costs; selling units with negative contribution still creates losses. Errors exit with status 2 and an error JSON object on stderr. Reject negative inputs, nonfinite numbers, nonpositive price, invalid fee/margin combinations and unsupported modes. Negative operating results are valid. Fractional units are permitted for continuous services; use the rounded-up whole-unit field for indivisible sales. This helper does not model mixed products, capacity, collections or forecasts; use transparent separate calculations for those.




