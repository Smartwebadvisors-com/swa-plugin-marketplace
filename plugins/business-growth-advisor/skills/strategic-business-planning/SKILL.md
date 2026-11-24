---
name: strategic-business-planning
description: Develop evidence-linked Business Model and Value Proposition Canvases, score customer pains and qualification, design validation tests, and prepare strategic reports and approved marketing briefs.
---

# Strategic Business Planning

Resume the active schema-v2 client using [Client Workspace](../client-workspace/SKILL.md). Confirm the decision, business model, market, operating constraints and available evidence. Use [Framework Selection](../framework-selection/SKILL.md) to keep the work proportional and [Industry Intake](../industry-intake/SKILL.md) for the client's industry. This workflow accepts any industry supported by the workspace.

1. Use the Business Model Canvas to cover segments, propositions, channels, relationships, revenue, resources, activities, partners and costs.
2. For each segment, map customer jobs, pains and gains. Pair that profile with a Value Map of products or services, pain relievers and gain creators. Explain which customer need each value feature addresses and what evidence supports the match.
3. Score each pain on severity, frequency and urgency. Assess a prospect or prospect type separately on fit, need, ability to buy and access to a decision-maker. Apply the [rubric](references/scoring.md) and retain the supporting evidence and missing inputs.
4. Classify each observation as verified fact, customer-reported, hypothesis or unknown. Cite the actual source and relevant date or period. Use the existing record's evidence and source IDs as citation locators where available. Snapshot the minimum necessary citation detail so report revisions remain interpretable. Treat a public claim as evidence of published positioning. Verify any outcome separately. Keep unvalidated scores provisional.
5. Reuse [Financial Modeling](../financial-modeling/SKILL.md) for economics, cash and capacity. Use [Growth Action Plan](../growth-action-plan/SKILL.md) and [Improvement Experiments](../improvement-experiments/SKILL.md) to define bounded validation tests, alternatives, owner, due date, metric, review date and stop condition. Leave unknown values open.
6. Use [Consulting Deliverables](../consulting-deliverables/SKILL.md) and [Advisory Quality Review](../advisory-quality-review/SKILL.md) to preserve material caveats in leadership and consultant editions. Run the shared [strategic_report operation](../client-workspace/scripts/bga_runtime/README.md) with the active record and report JSON. Review the resulting document and PDF pagination.
7. Use the [authenticated storage API](../../server/STRATEGIC_REPORTS.md) when configured. Keep the client ID, plan ID and observed version. A draft can be edited or restored. Approval is a distinct recorded action. If the API is unavailable, return the portable JSON and report.
8. Export the Marketing Powerhouse brief from a specifically approved version. Ask the recipient to match the client/brand before using it. Review evidence, constraints, targets and marketing priorities with [Marketing Powerhouse Strategy](../../../marketing-powerhouse/skills/strategy/SKILL.md) if available, then route to the relevant campaign workflow. Supply the brief to the recipient manually.

See [the Smart Web Advisors reference](references/smart-web-advisors.json) for a real-business example with proposed validation and unknown ratings.
