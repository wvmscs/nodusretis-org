# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of demo_auth.py that need no provider and no hub running (JupyterHub installed):
python3 -m unittest test_demo_auth (in demo/hub)."""
import asyncio
import base64
import json
import unittest
from types import SimpleNamespace

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature

import demo_auth


def unb64(part):
    return base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))


class AppleSecret(unittest.TestCase):
    def test_es256_signature_verifies(self):
        key = ec.generate_private_key(ec.SECP256R1())
        pem = key.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
        ).decode()
        token = demo_auth.apple_client_secret("TEAM", "org.example.demo", "KEY1", pem, now=1000)
        head, claims, sig = token.split(".")
        self.assertEqual(json.loads(unb64(head)), {"alg": "ES256", "kid": "KEY1"})
        c = json.loads(unb64(claims))
        self.assertEqual((c["iss"], c["sub"], c["aud"]), ("TEAM", "org.example.demo", "https://appleid.apple.com"))
        self.assertEqual(c["exp"] - c["iat"], 300)
        raw = unb64(sig)
        der = encode_dss_signature(int.from_bytes(raw[:32], "big"), int.from_bytes(raw[32:], "big"))
        key.public_key().verify(der, f"{head}.{claims}".encode(), ec.ECDSA(hashes.SHA256()))


class Providers(unittest.TestCase):
    def test_only_complete_settings(self):
        self.assertEqual(demo_auth.providers_from_env({}), {})
        env = {"DEMO_OAUTH_GOOGLE_ID": "g", "DEMO_OAUTH_GOOGLE_SECRET": "s", "DEMO_OAUTH_GITHUB_ID": "h"}
        self.assertEqual(list(demo_auth.providers_from_env(env)), ["google"])

    def test_authorize_address(self):
        p = demo_auth.Apple("id", "team", "kid", "pem")
        url = p.authorize("https://demo.example.org/hub/oauth_callback", "st")
        self.assertIn("response_mode=form_post", url)
        self.assertIn("state=st", url)

    def test_id_token_claims(self):
        claims = {"sub": "1", "email": "a@example.org"}
        token = "e30." + base64.urlsafe_b64encode(json.dumps(claims).encode()).rstrip(b"=").decode() + ".x"
        self.assertEqual(demo_auth.jwt_payload(token), claims)


if __name__ == "__main__":
    unittest.main()


class Logs(unittest.TestCase):
    def test_codes_hidden_in_the_request_log(self):
        import jupyterhub.log

        demo_auth.hide_codes_in_logs()
        demo_auth.hide_codes_in_logs()  # a second call changes nothing
        scrub = jupyterhub.log._scrub_uri
        self.assertEqual(scrub("/hub/invite/AbC-123_x?lang=fr"), "/hub/invite/[secret]?lang=fr")
        hidden = scrub("/hub/oauth_callback?code=C1&state=S1&ref=R1")
        for value in ("C1", "S1", "R1"):
            self.assertNotIn(value, hidden)
        self.assertEqual(scrub("/hub/login?next=%2Fhub%2Fenter"), "/hub/login?next=%2Fhub%2Fenter")


class Refresh(unittest.TestCase):
    """One test per line of the truth table of token requests without browser cookie."""

    def user(self, server_token="srv-token"):
        return SimpleNamespace(name="a1", spawners={"": SimpleNamespace(api_token=server_token)})

    def check(self, client, plain, expected, user=None):
        token = SimpleNamespace(oauth_client_id=client)
        handler = SimpleNamespace(_token_authenticated=True, get_token=lambda: token, get_auth_token=lambda: plain)
        ok = asyncio.run(demo_auth.DemoAuthenticator.refresh_user(None, user or self.user(), handler))
        self.assertEqual(ok, expected, (client, plain))

    def test_session_page_token_accepted(self):
        self.check("service-session", "t1", True)

    def test_own_instance_token_accepted(self):
        self.check("jupyterhub-user-a1", "t2", True)

    def test_other_users_instance_token_refused(self):
        self.check("jupyterhub-user-b2", "t3", False)

    def test_running_instance_api_token_accepted(self):
        self.check("jupyterhub", "srv-token", True)

    def test_token_made_through_the_api_refused(self):
        self.check("jupyterhub", "made-by-visitor", False)

    def test_token_without_client_refused(self):
        self.check(None, "t4", False)

    def test_no_running_instance_refuses_api_token(self):
        self.check("jupyterhub", "srv-token", False, user=self.user(server_token=None))

    def test_no_handler_accepted(self):
        self.assertTrue(asyncio.run(demo_auth.DemoAuthenticator.refresh_user(None, self.user(), None)))


class Claims(unittest.TestCase):
    def test_issuer_and_audience_checked(self):
        from tornado.web import HTTPError

        google = demo_auth.Google.issuers
        demo_auth.check_claims({"iss": "https://accounts.google.com", "aud": "id1"}, google, "id1")
        demo_auth.check_claims({"iss": "accounts.google.com", "aud": ["id1"]}, google, "id1")
        for claims in (
            {"iss": "https://evil.example", "aud": "id1"},
            {"aud": "id1"},
            {"iss": "https://appleid.apple.com", "aud": "id1"},
            {"iss": "https://accounts.google.com", "aud": "other"},
        ):
            with self.assertRaises(HTTPError):
                demo_auth.check_claims(claims, google, "id1")


class SealedReturn(unittest.TestCase):
    def test_seal_unseal(self):
        secret = b"k" * 32
        ref = demo_auth.seal(secret, {"code": "c", "state": "s", "name": "Bob"}, now=1000)
        data = demo_auth.unseal(secret, ref, now=1100)
        self.assertEqual((data["code"], data["state"], data["name"]), ("c", "s", "Bob"))
        self.assertNotIn("Bob", ref)
        # Out of date after 2 minutes; another key; a changed reference.
        self.assertIsNone(demo_auth.unseal(secret, ref, now=1121))
        self.assertIsNone(demo_auth.unseal(b"x" * 32, ref, now=1100))
        changed = ref[:-2] + ("A" if ref[-2] != "A" else "B") + ref[-1]
        self.assertIsNone(demo_auth.unseal(secret, changed, now=1100))
        self.assertIsNone(demo_auth.unseal(secret, "not-a-reference", now=1100))
