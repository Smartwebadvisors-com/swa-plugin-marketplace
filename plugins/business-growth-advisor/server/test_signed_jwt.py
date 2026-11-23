"""Cryptographic authentication tests with ephemeral RSA keys; no Auth0 secrets."""
import datetime as dt
import importlib.util
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from fastapi import HTTPException

spec = importlib.util.spec_from_file_location("bga_jwt_app", Path(__file__).with_name("app.py"))
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

ISSUER = "https://issuer.example/"
AUDIENCE = "https://api.example/bga"

class SignedJWTTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cls.public = cls.private.public_key()
        cls.other_private = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    def setUp(self):
        self.config_patch = patch.object(api, "config", return_value={"OIDC_ISSUER": ISSUER, "OIDC_AUDIENCE": AUDIENCE})
        self.jwks_patch = patch.object(api, "jwks")
        self.config_patch.start()
        self.mock_jwks = self.jwks_patch.start()
        self.mock_jwks.return_value.get_signing_key_from_jwt.return_value = SimpleNamespace(key=self.public)
        self.addCleanup(self.config_patch.stop)
        self.addCleanup(self.jwks_patch.stop)

    def token(self, overrides=None, private=None, algorithm="RS256"):
        now = dt.datetime.now(dt.timezone.utc)
        claims = {
            "iss": ISSUER, "aud": AUDIENCE, "sub": "synthetic-user",
            "exp": now + dt.timedelta(minutes=5), "iat": now,
            "workspace_id": "synthetic-tenant",
        }
        claims.update(overrides or {})
        return jwt.encode(claims, private or self.private, algorithm=algorithm, headers={"kid": "synthetic-key"})

    def rejected(self, token, status):
        with self.assertRaises(HTTPException) as raised:
            api.identity("Bearer " + token)
        self.assertEqual(raised.exception.status_code, status)

    def test_valid_signed_token(self):
        self.assertEqual(api.identity("Bearer " + self.token())[:2], ("synthetic-tenant", "synthetic-user"))

    def test_wrong_signing_key(self):
        self.rejected(self.token(private=self.other_private), 401)

    def test_expired_token(self):
        self.rejected(self.token({"exp": dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=1)}), 401)

    def test_wrong_audience(self):
        self.rejected(self.token({"aud": "wrong-audience"}), 401)

    def test_production_requires_exact_owner_client_and_workspace(self):
        settings = {
            "OIDC_ISSUER": ISSUER,
            "OIDC_AUDIENCE": api.PRODUCTION_AUDIENCE,
            "OIDC_CLIENT_ID": "production-client",
            "OIDC_OWNER_SUBJECT": "production-owner",
            "BGA_OWNER_WORKSPACE": "owner-workspace",
        }
        claims = {
            "aud": [api.PRODUCTION_AUDIENCE, ISSUER + "userinfo"],
            "azp": "production-client",
            "sub": "production-owner",
            "workspace_id": "owner-workspace",
        }
        with patch.object(api, "config", return_value=settings):
            self.assertEqual(api.identity("Bearer " + self.token(claims))[:2],
                             ("owner-workspace", "production-owner"))
            for claim in ("azp", "sub", "workspace_id"):
                with self.subTest(claim=claim):
                    self.rejected(self.token({**claims, claim: "wrong"}), 403)
            self.rejected(self.token({**claims, "azp": None}), 403)
            self.rejected(self.token({**claims, "aud": AUDIENCE}), 401)

    def test_wrong_issuer(self):
        self.rejected(self.token({"iss": "https://wrong.example/"}), 401)

    def test_missing_workspace(self):
        self.rejected(self.token({"workspace_id": None}), 403)

    def test_missing_subject(self):
        claims = {
            "iss": ISSUER, "aud": AUDIENCE,
            "exp": dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=5),
            "workspace_id": "synthetic-tenant",
        }
        token = jwt.encode(claims, self.private, algorithm="RS256", headers={"kid": "synthetic-key"})
        self.rejected(token, 401)

    def test_unsigned_token(self):
        claims = {"iss": ISSUER, "aud": AUDIENCE, "sub": "user", "workspace_id": "tenant",
                  "exp": dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=5)}
        self.rejected(jwt.encode(claims, key="", algorithm="none"), 401)


class ProductionConfigTests(unittest.TestCase):
    settings = {
        "DATABASE_URL": "postgresql://example.invalid/bga_production",
        "OIDC_ISSUER": ISSUER,
        "OIDC_AUDIENCE": api.PRODUCTION_AUDIENCE,
        "OIDC_JWKS_URL": ISSUER + "jwks.json",
        "BGA_ACCESS_MODE": "owner-only",
    }

    def setUp(self):
        api.config.cache_clear()
        self.addCleanup(api.config.cache_clear)

    def test_production_audience_cannot_use_default_workspace_mode(self):
        with patch.dict("os.environ", {"OIDC_AUDIENCE": api.PRODUCTION_AUDIENCE}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "requires owner-only"):
                api.config()

    def test_owner_only_mode_rejects_staging_audience(self):
        with patch.dict("os.environ", {"OIDC_AUDIENCE": AUDIENCE, "BGA_ACCESS_MODE": "owner-only"}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "requires owner-only"):
                api.config()

    def test_owner_only_mode_requires_owner_binding(self):
        with patch.dict("os.environ", self.settings, clear=True):
            with self.assertRaisesRegex(RuntimeError, "OIDC_CLIENT_ID, OIDC_OWNER_SUBJECT, BGA_OWNER_WORKSPACE"):
                api.config()

    def test_owner_only_mode_rejects_the_staging_database(self):
        settings = {**self.settings, "DATABASE_URL": "postgresql://example.invalid/bga_clients",
                    "OIDC_CLIENT_ID": "production-client", "OIDC_OWNER_SUBJECT": "production-owner",
                    "BGA_OWNER_WORKSPACE": "owner-workspace"}
        with patch.dict("os.environ", settings, clear=True):
            with self.assertRaisesRegex(RuntimeError, "requires the BGA production database"):
                api.config()


if __name__ == "__main__":
    unittest.main()
