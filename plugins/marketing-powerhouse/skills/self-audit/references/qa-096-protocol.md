# Marketing Powerhouse v0.9.6 — independent QA protocol

1. Freeze: use `frozen-test-manifest.json` (v0.9.5) byte-for-byte. Record its SHA-256 before every audit. A new manifest requires a new baseline, not a retroactive comparison.
2. Run: execute each eligible test in three separately initialized contexts, preserving the exact prompt, fixture and full output. A second answer in the same chat does not count as a fresh context. Never invent unavailable tools.
3. Grade: collect a self-score (optional), deterministic assertions and receipts (when applicable), and a blind independent review from a separate reviewer or evaluator. Reviewer must see the fixed rubric and output but not the producer's self-score. Record evaluator identity/type and a verifiable artifact path or receipt.
4. Blocked: mark unavailable integrations blocked, do not score them as zero or pass, and disclose their weight. CRM tests require an isolated non-production sandbox with cleanup evidence.
5. Evidence: each claimed verified result requires a concrete evidence file path, receipt or digest and a documented check. Missing reviewer evidence => self-assessed only. Do not infer logo correctness from a written description; compare against an approved original asset.
6. Report: show tested weighted coverage, self-assessed performance, independently reviewed performance on independently reviewed weight, deterministic-verified checks, provisional points, blocked weight and three-run variability separately. Do not collapse them into one certified percentage.
7. Repeatability: report per-test min/max, mean, sample standard deviation across distinct contexts when >=2 scored runs; three-run status requires three distinct context IDs. A three-run consistency claim requires three actual independent executions.
8. Comparability: historical v0.9.5 scores are not improvement evidence without matched frozen tests, fixtures, and grading method.

The offline verifier checks structure, provenance, duplicate contexts, numeric ranges and aggregation; it cannot independently judge marketing quality or invoke AI evaluators. It does not certify that receipt contents are genuine.
