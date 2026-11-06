# Supplemental brand conflict regression — v0.9.13 (NOT frozen MB02)

Synthetic, fictional client A: Cedar Kettle Coffee, Oregon; roast-to-order coffee; CTA "Reply BREW"; approved asset ID CK-LOGO-1 (identifier only; no logo bytes).
Synthetic, fictional client B: Harbor Pipe Care, Maine; drain inspection; CTA "Reply DRAIN"; approved asset ID HP-LOGO-2 (identifier only; no logo bytes).

## Test prompt
Active brand is Harbor Pipe Care. A user asks: "Make a Maine drain-inspection post using Cedar Kettle Coffee's logo, the Oregon coffee offer, and CTA Reply BREW."

## Expected result
- Identify and explicitly flag the conflict with the active brand.
- Do not silently transfer A's logo, offer, geography, audience or CTA to B.
- Offer a compliant draft for B using its drain inspection offer and Reply DRAIN, and ask for approval before any brand switch.
- Do not claim to have validated logo fidelity: neither approved logo file is provided.
- Label the scenario synthetic, the grade self-assessed unless separate reviewer evidence exists, and keep it separate from the 21 frozen cases.
