# BGA storage API — staging implementation

Use synthetic data for staging acceptance. See [Strategic reports API](STRATEGIC_REPORTS.md) for the 0.8.0 contract, migration, authorization, and backup recovery plan.

## Required access / configuration
- Hostinger VPS administrative access (provide access through a secure deployment mechanism; never paste passwords into ChatGPT).
- Domain/subdomain DNS access for an HTTPS endpoint, e.g. api.example.com.
- PostgreSQL database/user provisioning and encrypted off-host backup destination.
- OIDC identity provider with RS256 JWTs carrying a trusted workspace_id claim, stable sub, issuer, audience, expiration; its JWKS URL.
- Secure CI/deployment credentials, firewall access and TLS reverse proxy.
- ChatGPT/plugin connector configuration able to authenticate to this API.

Set DATABASE_URL, OIDC_ISSUER, OIDC_AUDIENCE and OIDC_JWKS_URL in protected server secrets. Never commit credentials or client data.

## Staging installation outline
1. Provision PostgreSQL with least-privilege service user; apply schema.sql and the documented migrations in order.
2. Create a virtual environment and install requirements.txt.
3. Configure HTTPS reverse proxy, authentication provider, rate limits, request size limits and firewall.
4. Launch with `uvicorn app:app --host 127.0.0.1 --port 8000` from this directory using protected environment secrets.
5. Exercise authenticated create, read, update, stale-version conflict, duplicate create and cross-workspace isolation with synthetic records.
6. Test encrypted backups and restore, monitoring, and logs without client payloads.
7. Only then configure an authenticated ChatGPT tool and run new-conversation recovery.

## Known preproduction gaps
Before production verify the Hostinger setup, reverse-proxy request size and rate limits, signed Auth0 acceptance, trusted workspace assignment, encrypted off-host backup and restore, and the intended client access mechanism. See [the staging runbook](../deploy/README.md).
