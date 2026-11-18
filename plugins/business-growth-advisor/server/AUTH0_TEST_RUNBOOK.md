# Auth0 real-token verification — operator runbook

Status: prepared; **not executed**. Keep bga-api.service inactive.

## Preconditions
- Auth0 application and API audience are configured.
- The access token is issued by the configured Auth0 tenant for the BGA API audience.
- The token includes a server-controlled workspace assignment (not a client-supplied request value or mutable user metadata).
- A short-lived TEST account is used. Never use a production customer's credentials.

## Obtain a test token safely
Use an approved Auth0 Authorization Code + PKCE login flow for the configured application and BGA API audience. A browser ID token is not an API access token. Do not use an unsigned token, synthetic JWT, or token for the Auth0 Management API. Do not paste the token into chat, shell command arguments, GitHub issues, or CI logs.

## Run locally on Hostinger, without opening the API
The verification script requires OIDC_ISSUER, OIDC_AUDIENCE, and OIDC_JWKS_URL in its process environment. An administrator must load these values from the existing protected /etc/bga/bga.env using a reviewed local method, without echoing their values or granting access to bga_runner.

From the API directory, run the protected venv Python interpreter against verify_auth0_token.py in an interactive terminal. The script prompts for a short-lived access token with hidden input. It verifies the Auth0 JWKS signature, issuer, audience, expiration, subject and workspace claim. It prints only PASS or FAIL and does not start the API.

## Remaining mandatory checks
- Verify how Auth0 issues the workspace claim: it must be assigned server-side from a trusted tenant membership source.
- Use two separate real test accounts assigned to distinct workspaces; verify access restrictions through a private staging HTTP test after explicit approval.
- Check expired, wrong-audience, wrong-issuer, tampered and missing-workspace tokens.
- Never enable production API or publish DNS/proxy configuration merely because token verification passes.
- Separately prove encrypted off-host backup restoration into a disposable database.
