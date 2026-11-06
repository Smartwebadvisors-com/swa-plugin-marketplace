# Smart Web Advisors Plugin Collection

13 Larry Christman-authored ChatGPT/Codex plugins, exported to this private repository with individual installation ZIPs.

## Install a plugin — simplest option

1. Get read access to this private GitHub repository from the owner.
2. Choose **Download ZIP** below. On the GitHub file page, use **Download raw file** to save that ZIP. Keep the plugin ZIP compressed.
3. In ChatGPT, open **Customize → Plugins → Add → Upload plugin archive**.
4. Select ONE plugin ZIP, follow the prompts, and install/enable the plugin if prompted.
5. Start a new conversation, select the plugin with `@`, and try a small task.

Account and workspace permissions determine whether archive upload is available. Do not upload GitHub's **Code → Download ZIP** archive through that menu: it contains the whole collection, rather than one plugin.

| Plugin | Individual installation archive |
| --- | --- |
| Authority Architect | [Download ZIP](downloads/authority-architect.zip) |
| Batch Image Generator | [Download ZIP](downloads/batch-image-generator.zip) |
| Digital Product Architect | [Download ZIP](downloads/digital-product-architect.zip) |
| Email Conversion Architect | [Download ZIP](downloads/email-conversion-architect.zip) |
| Inbox Ready Email Architect | [Download ZIP](downloads/inbox-ready-email-architect.zip) |
| Marketing 2026 Strategist | [Download ZIP](downloads/marketing-2026-strategist.zip) |
| Marketing Powerhouse | [Download ZIP](downloads/marketing-powerhouse.zip) |
| Marketing Strategy Operator | [Download ZIP](downloads/marketing-strategy-operator.zip) |
| Nexus Marketing Engine | [Download ZIP](downloads/nexus-marketing-engine.zip) |
| Smart Web Advisors — Brand Builder | [Download ZIP](downloads/smart-web-advisors-brand-builder.zip) |
| Social Content Architect | [Download ZIP](downloads/social-content-architect.zip) |
| Titan Growth Engine | [Download ZIP](downloads/titan-growth-engine.zip) |
| Video Prompt Architect | [Download ZIP](downloads/video-prompt-architect.zip) |

## What transfers

Each ZIP contains one plugin, its instructions and supporting files, and its existing assets where present. Plugin names, versions, workflow instructions and component files are preserved. Installed ChatGPT plugins are not changed by this export.

These packages do not transfer conversations, private Library files, client brand records, credentials, paid subscriptions or account connections. Research, image generation, file creation and external actions use tools available to the recipient's ChatGPT/Codex environment. Video Prompt Architect writes prompts; rendering videos requires a separate production service. Marketing Powerhouse includes GHL CSV preparation tools; direct scheduling requires a separately authorized integration.

## GitHub marketplace option

The catalog is `.agents/plugins/marketplace.json` and the plugin folders are under `plugins/`.

For workspaces offering marketplace imports, a workspace admin uses **Admin → Plugins → Add → Import marketplace**, enters `https://github.com/Smartwebadvisors-com/swa-plugin-marketplace`, and leaves Path blank. This option is separate from the ordinary Plugins Add menu and may not be available in every account. Use the individual ZIP route above if it is absent.

For a supported Codex client:

```bash
codex plugin marketplace add Smartwebadvisors-com/swa-plugin-marketplace
```

Use the client's plugin browser to install and enable a plugin. Private-repository authentication is required. Sharing repository access does not automatically install plugins or connect accounts. Updating the repository does not automatically update manually uploaded ZIP installations.

## Verification and limitations

- All 13 packages pass manifest, skill metadata, category, icon-reference and archive layout checks.
- All 25 skills and original supporting components are included; workflow files are compared byte for byte with the installed source packages.
- Individual ZIP contents are compared byte for byte against their exported plugin folders.
- `downloads/SHA256SUMS.txt` records a checksum for every installation ZIP.
- Marketing Powerhouse's 24 campaign tests and 17 offline reporting tests pass. No paid API calls or live CRM actions are part of these checks.
- Installation in another account has not been tested. Recipients should install one plugin first and try a small task before relying on the collection.

Try Marketing Powerhouse with a fictional business and ask for three posts. Try Video Prompt Architect with a 25-second Reel brief and confirm the output is a prompt/script. Check that supplied facts are used correctly and missing information is labeled.

## Source and packaging records

`inventory.json` records the installed versions available in this ChatGPT session and original component hashes. This covers the 13 created plugins visible in the user's installed collection; it is not an account-wide enumeration API.

`provenance/original-manifests/` preserves complete original compatibility manifests, including all starter prompts. Packaging adds a portable schema manifest and shortens listing subtitles to the required length. Marketing Powerhouse's four original starter prompts are preserved in provenance; its installation manifests expose the first three to meet the packaging limit. Its self-audit skill remains included.

Third-party tools such as GitHub, Windsor.ai and Plugin Creator are not Larry-created plugins and are not exported here. No open-source license or redistribution permission is granted by this private export; contact the owner for reuse terms.

## Rebuild installation archives

With Python 3 and PyYAML installed, run:

```bash
python scripts/build_packages.py
```

The script validates all packages and recreates the individual ZIPs, checksums and `VALIDATION.json` without network calls. It does not fetch newer ChatGPT plugin releases; source must be refreshed before rebuilding updates.
