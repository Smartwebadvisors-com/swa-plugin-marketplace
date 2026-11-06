---
name: campaign-workspace
description: Build or resume a client campaign record, check content freshness, prepare validated GoHighLevel Social Planner CSV packages with matching media and UTMs, and review campaign conversion and results. Use for campaign handoffs, client workspaces, GHL export, and campaign continuity.
---
# Client campaigns and delivery
Read ../instructions/references/shared-rules.md. Load the accessible current approved brand profile and campaign record before asking repeat questions. Use references/campaign-record.md for the portable record and continuity rules. Use the existing audience-discovery and editorial workflows when needed. Never fabricate an approved profile, account connection, or stored campaign.

## Workflow
1. Establish one active client, brand profile version, objective, working audience and requested channels. For an existing campaign, retrieve its actual stored record. For a new one use assets/campaign-record.template.json; scripts/campaign_tools.py init creates a blank record, not an approved brand.
2. Apply references/conversion-and-learning.md before a substantial campaign: check offer, CTA, destination, handling capacity and measurement. For simple posts keep this lightweight; do not demand an audit.
3. Write content through ../content/SKILL.md. Give every concept a stable post_id and each platform variant its own item_id. Add sources, editorial state and media associations. Generate images only when requested; use one separate image per post where appropriate.
4. Compare accessible prior items with the new campaign using scripts/campaign_tools.py freshness plus a semantic review of angle, hook and examples. The script only detects exact normalized text duplicates; it does not certify novelty or plagiarism clearance. Cross-platform variants may deliberately share a concept; record that intent. Never claim checking history you could not retrieve.
5. For GHL delivery use references/ghl-export.md and the bundled exporter. It writes one CSV per platform in batches of at most 90 rows, plus a media checklist and validation report. Alignable items remain in the manual checklist; no GHL integration is assumed.
6. Review outputs through ../quality-review/SKILL.md. Check counts, post/image pairing, destination and UTM fields, factual readiness and client isolation. Do not call structural validation a successful GHL import or media fetch.
7. Save requested client records and handoffs with an available persistent file tool and return the resulting file link. Reopen the saved record when possible. No save tool success means persistence is unverified; disclose that plainly. Never store customer data inside the plugin package itself. Do not overwrite an existing record without checking its version and preserving history.

## Tools
Use Python 3 with standard library only. Resolve scripts relative to this skill.
- python scripts/campaign_tools.py init --client CLIENT --campaign CAMPAIGN --out /absolute/path/record.json
- python scripts/campaign_tools.py validate /absolute/path/record.json
- python scripts/campaign_tools.py export /absolute/path/record.json --out /absolute/path/new-output-directory
- python scripts/campaign_tools.py freshness /absolute/path/record.json --history /absolute/path/previous-record.json
Export defaults to blank dates for draft import. Add --scheduled only when approved dates and a confirmed destination-account timezone exist. Read the report; nonzero exit means no usable package. Do not bypass validation to produce an apparently valid handoff.

## Boundaries
This is a file-based campaign workflow, not a database, portal, new API connection or automatic publisher. A record can be reused only when actually saved and retrieved. Direct upload/scheduling needs an existing supported integration, exact client location/account verification and applicable explicit authorization. Never request tokens in public copy or package credentials. Never publish merely because copy was approved or an export was requested.
