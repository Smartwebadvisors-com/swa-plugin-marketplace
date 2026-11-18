# BGA storage API — staging implementation

This code is committed for review only. **It has not been deployed or tested against Hostinger.** Run only with synthetic data until security, backup, and tenant isolation tests pass.

## Required access / configuration
- Hostinger VPS administrative access (provide access through a secure deployment mechanism; never paste passwords into ChatGPT).
- Domain/subdomain DNS access for an HTTPS endpoint, e.g. api.example.com.
- PostgreSQL database/user provisioning and encrypted off-host backup destination.
- OIDC identity provider with RS256 JWTs carrying a trusted workspace_id claim, stable sub, issuer, audience, expiration; its JWKS URL.
- Secure CI/deployment credentials, firewall access and TLS reverse proxy.
- ChatGPT/plugin connector configuration able to authenticate to this API.

Set DATABASE_URL, OIDC_ISSUER, OIDC_AUDIENCE and OIDC_JWKS_URL in protected server secrets. Never commit credentials or client data.

## Staging installation outline
1. Provision PostgreSQL with least-privilege service user; apply schema.sql.
2. Create a virtual environment and install requirements.txt.
3. Configure HTTPS reverse proxy, authentication provider, rate limits, request size limits and firewall.
4. Launch with `uvicorn app:app --host 127.0.0.1 --port 8000` from this directory using protected environment secrets.
5. Exercise authenticated create, read, update, stale-version conflict, duplicate create and cross-workspace isolation with synthetic records.
6. Test encrypted backups and restore, monitoring, and logs without client payloads.
7. Only then configure an authenticated ChatGPT tool and run new-conversation recovery.

## Known preproduction gaps
No deployment, host configuration, end-to-end tests, plugin connector or operational backup is included. Authentication assumes an external trusted OIDC provider. Before production, add request size/rate limits, tenant isolation tests, migration strategy, and full canonical runtime validation beyond JSON Schema.
