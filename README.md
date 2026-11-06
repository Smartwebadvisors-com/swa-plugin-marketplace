# Smart Web Advisors Plugin Marketplace — Private Pilot

Two reusable ChatGPT/Codex workflow plugins, prepared for Larry Christman.

| Plugin | Version | Included capabilities |
| --- | --- | --- |
| Marketing Powerhouse | 0.9.19 | Brand profiles, strategy, source research, prospecting, content, campaigns, GHL CSV tools, creative direction, quality review and audit references |
| Video Prompt Architect | 0.2.1+bundle.14734b64080b98194352ee979c13e6e6 | Cinematic video concepts and scene-by-scene generation prompts |

These are instruction and helper-script packages. They rely on the receiving host's available tools for browsing, image generation and file creation. They do not include an AI model, a hosted API, GHL credentials, client brand records, or a rendered-video service. Video Prompt Architect writes prompts; a connected production tool is needed to render videos. GHL direct scheduling requires a separately authorized connection; CSV preparation is included.

## Repository

Private pilot source: https://github.com/Smartwebadvisors-com/swa-plugin-marketplace

The catalog is `.agents/plugins/marketplace.json`. Each plugin has its own directory under `plugins/`. Keep hidden folders when copying or cloning this repository. Original ChatGPT workspace plugins are unchanged.

## Install in another ChatGPT workspace

A workspace admin who can read the repository opens Admin → Plugins → Add → Import marketplace. Use the repository URL, leave Path empty (the catalog is at `.agents/plugins/marketplace.json`), and optionally select `main`. Import, then install the desired plugin and test it in a new conversation. Receiving workspace policies and supported features apply. Importing does not connect external service accounts.

Do not add source workspace `pluginId` values to this distribution catalog: this is a separate pilot installation, not a migration of the existing workspace plugins.

## Use in local Codex

```bash
codex plugin marketplace add Smartwebadvisors-com/swa-plugin-marketplace
```

Use the supported plugin browser to install and enable a plugin. Private-repository access is required. Verify availability on the recipient's client before relying on it.

## Suggested acceptance checks

- Marketing Powerhouse: supply a fictional business profile and request three social posts. Confirm it uses supplied facts and labels missing information.
- Campaign export: run the bundled offline tests, then prepare a CSV from a fictional campaign. No live scheduling is part of this pilot.
- Video Prompt Architect: request a 25-second Reel with voiceover, music direction and timed scenes. Confirm the result is a script/prompt rather than a claim that a video was rendered.
- Confirm both names, icons and skills appear after importing. A second-account installation has NOT yet been tested.

## Distribution notes

Source plugin names and versions are preserved. Added the portable manifest schema; added a portable manifest to Video Prompt Architect; shortened listing subtitles. No workflow text or source workspace installation was changed. Marketing Powerhouse retains its first three starter prompts in their original order to meet the three-prompt packaging limit. Its fourth starter prompt remains available here for manual use: `RUN FULL SELF-AUDIT: test and score Marketing Powerhouse capabilities with evidence and an improvement plan`.

The existing Marketing-powerhouse GitHub repository is a separate web application. This pilot does not change it.

## Ownership and reuse

Prepared for Larry Christman / Smart Web Advisors. No open-source license is granted by this private pilot. Recipients need the owner's permission to redistribute. Choose an explicit license before any public release.

Official installation references:
- https://learn.chatgpt.com/docs/enterprise/plugin-management
- https://developers.openai.com/plugins/build/plugins
