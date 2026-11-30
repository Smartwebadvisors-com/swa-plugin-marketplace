# Service consulting verification — v0.5.0

## Executed results
- 59 automated regression tests passed; 0 skipped. Includes 35 retained tests and 24 service-specific tests, with parameterized inputs.
- Coverage: crew/labor-hour units; wage versus loaded burden; explicit missing-cost/rate rejection; contribution versus allocated operating margin; rounding; multiple roles and owner time; job/project cost/hour variance bridges; zero denominators; unmatched/duplicate categories; retainer expected/stress/carryover workload; CLI JSON and invalid inputs. Retained tests cover record isolation/version conflicts, import reconciliation, cash, capacity and report modes.
- The regression tests initially exposed silent defaults for omitted revenue-fee and target-margin inputs in the new helper. Both were corrected to require explicit values and the full suite passed afterward.
- Four hypothetical worked examples executed through the actual service-model CLI; inputs and actual outputs are recorded in SERVICE_TEST_RESULTS.json.

| Executed example | Recorded result | Meaning/limitation |
|---|---|---|
| Trade quote | 8 labor-hours; $300 labor; $500 direct cost; economic minimum $895.53; at $900, $273 allocated result | Assumed costs, 3% fee and 30% allocated-margin target; no verified local price/demand |
| Trade variance | $4,000 planned allocated result to $2,000 actual; +40 labor-hours; result bridge -$2,000 | Arithmetic does not establish scope/rework/rate causation |
| Professional project | $2,500 fee and 50 hours at $50 loaded cost yield $0 contribution, -$500 allocated result; target fee $3,750 | Hypothetical 20% target and $500 overhead; no claim buyers accept price |
| Retainer workload | Expected $910 allocated result/account and 130 total hours; stress $410/account and 160 total hours | Three accounts plus 40 existing hours; equality with assumed 160-hour capacity is no workload buffer |

## Conversational and client evidence
- Service-specific suite: 20 cases, 3 intended runs each, 0/60 actual conversational runs reviewed.
- Retained general suite: 30 cases, 3 intended runs each, 0/90 actual conversational runs reviewed.
- Empty evaluation input was executed and correctly reported pending, not passed.
- No isolated inference runner is available here; no real client pilot, outreach, contract/account change or business-outcome validation was performed. Technical tests and executed examples are separate from model-response and client evidence.

## Reproduce
From the package root run `python3 -m unittest discover -s tests -v`. Use the evidence-review evaluation README and the appropriate scenario JSON for actual selected-plugin response reviews. Model input contracts are in skills/financial-modeling/references/service-models.md.


