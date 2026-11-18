# Food-industry test results — v0.6.0

## Executed technical checks
- 79 automated tests passed, 0 skipped: 59 retained service/general tests plus 20 food tests with additional parameterized cases.
- Food checks cover usable recipe yield, explicit unit matching, produced-versus-sold batch costs, zero sell-through, fee/margin validation, menu weighted totals, zero ratios, event costs/fees, duplicate cost categories, production/roasting/partial packages, channel margins, inventory transfers/waste, input errors and six CLI modes.
- All six hypothetical food models executed through the actual CLI. Inputs and actual outputs are recorded in FOOD_TEST_RESULTS.json; these are not client records or verified business advice.

| Model | Recorded result | Interpretation limit |
|---|---|---|
| Recipe/sell-through | $60 produced-batch cost, 15 expected sold portions, $53.40 contribution, $6.27 target recovery price | Assumed yield/volume/costs and 30% contribution target; shared overhead omitted |
| Menu mix | $250 sales, $150 contribution, $50 operating result after stated fixed costs | Supplied mix/costs only; no demand, basket or bottleneck proof |
| Catering/event | $1,300 contribution before shared overhead; $1,100 allocated result; 48-unit event-cost break-even | Explicit event cost scope, no guest demand or cash forecast |
| Roasting/production | 85% saleable weight yield; 85 one-pound packages; approximately $7.88235/package production cost | Same units and assumed saleable yield; no safety or shelf-life validation |
| Channels | $410 contribution, $310 operating result on $1,300 producer revenue | Actual transfer-price/fee bases must be verified for a client |
| Inventory | $2,200 usage, $400 total variance, $200 residual after logged waste | Waste already included; variance is not causal evidence of theft/waste |

## Pending evidence
Food conversation specifications: 21 cases × 3 intended runs, 0/63 actual responses reviewed. Retained general suite: 0/90; service suite: 0/60. Empty-review execution correctly reports pending. No isolated inference runner is available here. No real-client pilot, food process/shelf-life validation, regulator approval, outreach, account action or business-outcome verification was performed. Current official-source research rules and pilot/evaluation workflows are included.

## Reproduce
From the package root: `python3 -m unittest discover -s tests -v`. Use the food model contracts and evaluation README for CLI inputs and actual host-response review. Historical service test records retain their v0.5.0 context.

