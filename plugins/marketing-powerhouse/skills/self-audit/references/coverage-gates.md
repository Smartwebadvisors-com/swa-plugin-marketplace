# v0.9.7 evidence and coverage gates
Preserve frozen 21-case regression manifest and baseline. For each test log test_id, manifest weight, expected evidence, tool receipt ID, actual result, evaluator identity/type, run context, score and status.
Verification tiers: deterministic (reproducible script), external reviewer (different model/person with recorded provenance), self-graded, and blocked/unverified. Do not combine tiers into one 'independent' label.
Required operational gates: brand approved-logo hash and final visual inspection; CRM sandbox CRUD + cleanup; YouTube actual transcript retrieval; live analytics read with metric/date reconciliation. None pass on instructions alone.
Compute weighted coverage from cases with qualifying evidence; report blocked weight separately. If test manifests differ, do not claim a version-over-version quality delta. For any claimed improvement, include exact shared test IDs and unchanged rubric.
Report an improvement backlog by impact, confidence, effort, risk and prerequisite.
