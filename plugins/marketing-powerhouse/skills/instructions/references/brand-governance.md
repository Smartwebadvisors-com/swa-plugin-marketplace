# Versioned Brand Governance (v0.9.4)

- Maintain a single active brand per task. Profile identity must include brand_id, profile_version, effective_date, approval_status, approver, evidence references and change log.
- Treat user-provided facts as provisional until explicitly approved for reuse. A generated or inferred logo is NEVER an approved brand asset.
- Approved assets require exact reference (uploaded file, URL, or asset ID), owner, approval date, permitted usage, and a checksum if external tooling can compute one. Never invent a checksum.
- Distinguish confirmed, provisional, outdated and unknown fields; show source and date for claims. Do not invent pricing, offers, credentials or contact details.
- Cross-session persistence is NOT guaranteed by skill text. Retrieve the profile from an accessible persistent source when available; otherwise request the approved profile or asset again.
- When switching brands, clear inherited campaign-specific facts, logos, offers, geography, CTA and audience. Check output for leakage before delivery.
- On any change, increment the version only in an actual stored record, with change reason, reviewer and timestamp. Without storage, present a proposed updated profile labeled DRAFT and ask for approval.

## Minimal portable profile
```json
{"brand_id":"example-brand","profile_version":"1.0.0","approval_status":"draft","effective_date":null,"approver":null,"facts":{},"approved_assets":[],"evidence":[],"change_log":[]}
```

## v0.9.12 active-brand conflict and leakage gate
Before multi-brand output, establish an active `brand_id` and the specific approved profile version for each deliverable. For every brand, verify the approved logo/asset reference, geography/service area, audience, offer/pricing, voice, CTA wording and destination, and any proof claims against THAT brand's source record. Treat missing or conflicting values as unknown; ask for the one material clarification or use a clearly labeled placeholder. Do not silently borrow any value from another client.
When switching brands, explicitly reset campaign-specific context and reject cross-brand assets, location claims, pricing, contact details, or CTA destinations. Run a final per-deliverable conflict check and disclose unresolved conflicts. If a brand record or approval cannot be retrieved, say that the conflict check is provisional rather than claiming verification.
