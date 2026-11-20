# Auth0 real-token verification

Run this acceptance test against the approved loopback staging API using synthetic accounts and client records.

## Configure the staging tenant after approval

1. Verify the registered Business Growth Advisor Dashboard SPA client ID matches `dashboard/app.js` and that the BGA API audience is `https://api.smartwebadvisors.com/bga`. Verify RS256 and the delegated `read:clients` and `write:clients` scopes.
2. Create two disposable test accounts in a staging database connection and grant the required BGA test scopes according to the API's permissions settings. Set each account's administrator-managed `app_metadata.bga_workspace_id` to a distinct value such as `bga-staging-a` and `bga-staging-b`. Keep credentials in the sign-in flow.
3. Review and deploy [the BGA post-login Action](../deploy/auth0-post-login.js), attach it to the tenant's post-login trigger and apply the binding. It issues the workspace claim only for the registered dashboard client and BGA audience. Verify an account with only user-editable metadata receives no workspace claim.
4. If needed, separately approve a temporary, exact loopback callback URI for the private PKCE test harness. Preserve the existing URI entries. Run the callback listener on loopback and keep the staging API on `127.0.0.1:8765`. Remove the temporary callback when the test is finished.

## Verify signed tokens and workspace isolation

- Obtain short-lived API access tokens for both test identities using Authorization Code with PKCE. Use the approved private harness or the interactive `verify_auth0_token.py` procedure with the protected issuer, audience and JWKS settings. Supply tokens through the private test flow and keep them out of chat, shell arguments, logs and persistent files.
- Verify both signatures and confirm the trusted workspace and subject differ. Verify missing, expired, tampered, wrong-audience, wrong-issuer and missing-workspace tokens are denied.
- Create a synthetic client in workspace A. Confirm workspace B cannot read its record or history, update it, or see it in listings. Create the same client ID under workspace B and verify each workspace sees its own payload and history. Verify optimistic update conflict handling.
- Clean up only the synthetic records, temporary accounts and callback used for the test. Keep a sanitized record of the checks and their results. See [Phase 2 release gates](PHASE2_RELEASE_GATES.md) for backup retention and the approval required for external routing.
