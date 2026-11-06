# Portable Marketing Powerhouse audit verifier (v0.9.8)

Uses Python 3 standard library; no network, API keys or additional packages.

Run `python verify_bundle.py /path/to/Audit_Results.zip` or pass an extracted folder. The script reads its bundled frozen manifest and verifies the ledger hash, test IDs, distinct context IDs, scoring fields, evidence file presence, and reviewer provenance declarations. It reports self, deterministic and independently reviewed tiers separately. A reviewer declaration is not proof of reviewer independence.

**Historical fixture:** `historical-ledger.json` and `historical-fixtures.json` are from v0.9.7 for comparison only, not proof of a new test. Do not include these in a newly scored audit.

**Fresh audit export:** ZIP must contain `ledger.json` and `evidence/` files named by each scored record. The `ledger.json` manifest hash must equal the SHA-256 of the frozen manifest included here. Add original outputs, real tool receipts and review receipts to evidence. Do not place secrets or personal data in exports.

**Limitations:** The verifier does not run a model, connect to APIs, independently grade creative, or authenticate reviewer identities. Deterministic numerical outputs require separate task-specific value checks; numeric score fields alone are not mathematical proof.
