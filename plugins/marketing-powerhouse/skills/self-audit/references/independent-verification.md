# v0.9.5 Independent Verification Protocol

This skill contains a frozen 21-case manifest in `references/frozen-test-manifest.json`. Execute exact prompt text with referenced synthetic fixtures; do not silently paraphrase or alter thresholds. Use three fresh contexts per case where feasible. A fresh context is a separate session without previous test outputs, not three continuations in one conversation.

## Separation of roles
1. Generator produces the output and tool receipts. It does not decide its own final pass grade.
2. Deterministic verifier checks numerical, JSON, and evidence fields using `references/verify_audit.py` where code execution is available.
3. Independent reviewer (different model run or qualified human) grades semantic and creative criteria using frozen rubric; store reviewer identity/type and rationale. If independent review is unavailable, report **self-graded only**, not independently verified.
4. Report raw score, weighted coverage, blocked cases, independent-verification coverage, repeat-run variance, and score confidence separately.

## Required evidence
Each run ledger entry: test ID, exact prompt hash, fixture hash, context/run ID, generated output or reference, tool receipt IDs, evidence refs, observed values, score 0-5, status, grading method, reviewer identity, rationale, timestamp, and acceptance criteria. Redact secrets and client data. Missing evidence means NOT VERIFIED, never a pass.

## Brand assets
Approved logos require a real supplied file, explicit brand ID, approval status, file hash, and version. Compare exact asset identity before claiming approved-logo fidelity. For generated visuals, require actual output file and measured dimensions. If assets are missing, mark logo fidelity NOT VERIFIED and block final branded approval. Do not claim pixel-perfect fidelity from a text-only review.

## External execution
CRM tests require a dedicated sandbox with synthetic contacts, scoped credentials, recorded creation and deletion receipts, and cleanup verification. Never test against production client accounts. YouTube tests require a successful source fetch and transcript or a recorded blocked fallback. Live analytics tests require authenticated tool receipts, property identifiers (redacted as needed), date range, and reconciled source metrics. No API access means BLOCKED, not PASS.

## Regression guardrails
Preserve original v0.9.4 report in baseline-evidence for provenance, but DO NOT compute a direct delta against its self-graded scores because prompt and evaluation rules differ. Establish v0.9.5 baseline first. No self-editing, automatic deployment, or client account mutations. Propose changes for human approval.
