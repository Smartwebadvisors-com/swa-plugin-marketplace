---
name: brand-profile
description: Create, load, or update an isolated brand profile for Marketing Powerhouse; use when brand facts, voice, assets, audiences, or CTA details are needed.
---

# Brand profile workflow
Read ../instructions/references/shared-rules.md.
Use the standard template at ../instructions/references/brand-brain-template.txt. Load an accessible existing profile before interviewing. Do not imply a profile is already saved or verified merely because it is mentioned in prior context.
Track source, last-confirmed date, and status (confirmed, provisional, unknown) for facts. Current user corrections supersede older context. Existing approvals apply only to the facts actually approved; do not require blanket reapproval.
Minimum useful inputs: brand name, audience, offer, goal, platform, CTA destination. Ask only what materially blocks the task, with no more than three questions at once.
Keep unknown hex codes, phone numbers, licenses, guarantees, proof, availability, prices, and URLs as explicit unknowns or placeholders.
Distinguish messaging suggestions from approved taglines or claims. Identify the authoritative asset file for logos.
For multi-brand work, load and process each profile separately. Do not create a database or promise cross-chat memory. Save a profile only when requested or authorized and a storage tool succeeds.



## v0.9.7 versioning and approved asset gate
Follow `references/versioned-brand-record.md`. For a brand update, create a new version, never silently replace an approved prior version. Maintain exact asset IDs, SHA-256 checksums, origin and approval provenance where files are accessible. If original logo bytes cannot be checked, label visual identity UNVERIFIED; never claim exact fidelity based only on appearance. No durable persistence unless a write tool succeeds.

## v0.9.12 multi-client output guard
For each client deliverable, perform the active-brand conflict check from `../instructions/references/brand-governance.md`: approved assets, geography, offer, audience, CTA, and proof. Do not infer approval or borrow values across client profiles. If a source record is unavailable, disclose what cannot be verified and request only blocking details.

## Unknown audiences
If the user cannot name an audience, use ../instructions/references/audience-discovery.md to propose evidence-based candidates and a labeled working audience. Do not require a completed persona as an intake prerequisite. Preserve hypothesis status and source limitations in any proposed profile; do not silently overwrite an approved audience.

## Campaign continuity
For a reusable campaign record use ../campaign-workspace/SKILL.md. Link the actual profile/version; do not copy a different client's assets, contact details, offers or history. An empty initialized record is not an approved Brand Brain. Save/retrieve records with available persistent storage before claiming cross-session continuity.

