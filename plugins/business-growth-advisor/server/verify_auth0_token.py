#!/usr/bin/env python3
"""One-time local verification of an Auth0-issued access token.

Operator runs locally with protected OIDC configuration and provides token on
standard input. No tokens, claims, or personal data are printed or persisted.
This is NOT an Auth0 login flow or proof of trusted workspace assignment.
"""
import getpass
import os
import sys
from pathlib import Path

def main():
    if not all(os.environ.get(k) for k in ("OIDC_ISSUER", "OIDC_AUDIENCE", "OIDC_JWKS_URL")):
        print("FAIL: OIDC configuration unavailable", file=sys.stderr)
        return 2
    if not os.environ["OIDC_ISSUER"].startswith("https://") or not os.environ["OIDC_JWKS_URL"].startswith("https://"):
        print("FAIL: OIDC HTTPS configuration required", file=sys.stderr)
        return 2
    # Require an interactive terminal so secrets cannot be supplied in CLI args.
    if not sys.stdin.isatty():
        print("FAIL: interactive terminal required", file=sys.stderr)
        return 2
    import app
    from fastapi import HTTPException
    try:
        token = getpass.getpass("Paste short-lived Auth0 ACCESS token (input hidden): ").strip()
        if not token or len(token) > 16384:
            print("FAIL: invalid token input")
            return 1
        workspace, subject = app.identity("Bearer " + token)
        if not workspace or not subject:
            print("FAIL: missing identity")
            return 1
        print("PASS: real signed access token validated; workspace and subject claims present")
        print("NOT VERIFIED: workspace claim trust, cross-workspace HTTP isolation, HTTPS, restore")
        return 0
    except (HTTPException, ValueError, OSError):
        print("FAIL: access token rejected; details withheld")
        return 1

if __name__ == "__main__":
    sys.exit(main())
