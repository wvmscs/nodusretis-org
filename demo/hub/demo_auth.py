# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
"""The demo's access by invitation: an authenticator of the hub.

Pages of the hub (the design « Démo privée : accès sur invitation », tables A and R):
- /hub/invite/<code>: an active invitation sets the demo-invitation cookie (10 minutes),
  then the sign-in page;
- /hub/login: an authorised browser (demo-browser cookie) signs in without a provider;
  otherwise the page lists the sign-in providers of demo.env;
- /hub/oauth_login/<provider>: to the provider, with a state kept in a cookie;
- /hub/oauth_callback: the provider's return (GET; Apple: POST, then 303 to a GET), then
  table R (demo_store.Store.sign_in);
- /hub/enter: « Enter » of the entrance page: asks for a new visit, then the session page.

At every request of the hub, refresh_user checks the demo-browser cookie: a browser that
is not authorised any more must sign in again. The administrator's command
(demo_admin.py) writes its actions in the store; the hub carries them out within
ACTIONS_EVERY seconds: stop the account's instance, remove its tokens and its hub
cookies, or remove the account.

Providers: Google and Apple (OpenID Connect), GitHub (OAuth 2 and its API). Only the
providers whose settings are in demo.env are offered. The tokens of a provider are used
once, to read the identity, and never kept.
"""
import base64
import hashlib
import hmac
import html
import json
import os
import re
import time
import urllib.parse

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import jupyterhub.log
from jupyterhub.auth import Authenticator
from jupyterhub.handlers import BaseHandler
from jupyterhub.utils import new_token
from tornado import web
from tornado.httpclient import AsyncHTTPClient, HTTPRequest
from tornado.ioloop import PeriodicCallback
from traitlets import Dict, Instance, Unicode

import demo_lib
import demo_store

INVITATION_COOKIE = "demo-invitation"
BROWSER_COOKIE = "demo-browser"
STATE_COOKIE = "demo-oauth-state"
TEN_MINUTES = 600
ACTIONS_EVERY = 2  # seconds


def b64url(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def jwt_payload(token):
    """The claims of an ID token. It comes from the provider's token endpoint, over HTTPS,
    in answer to this hub's own request: OpenID Connect Core 1.0, 3.1.3.7, point 6."""
    part = token.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))


def apple_client_secret(team, client_id, key_id, key_pem, now=None):
    """Apple's client secret: a JWT signed with ES256 by the account's .p8 key, made at
    each use, valid 5 minutes (Apple accepts 6 months at most)."""
    now = int(now or time.time())
    header = {"alg": "ES256", "kid": key_id}
    claims = {
        "iss": team,
        "iat": now,
        "exp": now + 300,
        "aud": "https://appleid.apple.com",
        "sub": client_id,
    }
    signing = b64url(json.dumps(header).encode()) + "." + b64url(json.dumps(claims).encode())
    key = serialization.load_pem_private_key(key_pem.encode(), password=None)
    r, s = decode_dss_signature(key.sign(signing.encode(), ec.ECDSA(hashes.SHA256())))
    return signing + "." + b64url(r.to_bytes(32, "big") + s.to_bytes(32, "big"))


class Provider:
    """One sign-in provider of demo.env."""

    name = ""
    label = ""
    authorize_url = ""
    token_url = ""
    scope = ""
    form_post = False

    def __init__(self, client_id, secret):
        self.client_id = client_id
        self.secret = secret

    def authorize(self, redirect_uri, state):
        params = {
            "client_id": self.client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": self.scope,
            "state": state,
        }
        if self.form_post:
            params["response_mode"] = "form_post"
        return self.authorize_url + "?" + urllib.parse.urlencode(params)

    def client_secret(self):
        return self.secret

    async def token(self, code, redirect_uri):
        body = urllib.parse.urlencode(
            {
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": redirect_uri,
                "client_id": self.client_id,
                "client_secret": self.client_secret(),
            }
        )
        req = HTTPRequest(
            self.token_url,
            method="POST",
            body=body,
            headers={"Accept": "application/json", "Content-Type": "application/x-www-form-urlencoded"},
        )
        return json.loads((await AsyncHTTPClient().fetch(req)).body)

    async def identity(self, code, redirect_uri, extra):
        """A demo_store.SignIn, from the code of the provider's return."""
        raise NotImplementedError


def _seal_key(secret):
    return hashlib.sha256(b"demo-oauth-return\0" + secret).digest()


def seal(secret, data, now=None, within=120):
    """The data of a provider's POST, encrypted and authenticated (AES-GCM) with a key made
    from DEMO_COOKIE_SECRET, with an end `within` seconds later: the reference given to the
    GET. Nothing is kept on the server (P24)."""
    end = (time.time() if now is None else now) + within
    nonce = os.urandom(12)
    body = json.dumps(dict(data, end=end)).encode()
    return b64url(nonce + AESGCM(_seal_key(secret)).encrypt(nonce, body, None))


def unseal(secret, ref, now=None):
    """The data of a reference made by seal(), before its end; else None."""
    try:
        raw = base64.urlsafe_b64decode(ref + "=" * (-len(ref) % 4))
        data = json.loads(AESGCM(_seal_key(secret)).decrypt(raw[:12], raw[12:], None))
    except Exception:
        return None
    if not isinstance(data, dict) or data.get("end", 0) < (time.time() if now is None else now):
        return None
    return data


def check_claims(claims, issuers, client_id):
    """OpenID Connect Core 3.1.3.7: the ID token comes from the expected issuer (point 2)
    and is for this site (point 3). The token comes straight from the provider's token
    address, over TLS (point 6): its signature is not checked."""
    if claims.get("iss") not in issuers:
        raise web.HTTPError(403, "the ID token is not from the expected provider")
    if claims.get("aud") not in (client_id, [client_id]):
        raise web.HTTPError(403, "the ID token is not for this site")


class OpenIDProvider(Provider):
    issuers = ()

    async def identity(self, code, redirect_uri, extra):
        claims = jwt_payload((await self.token(code, redirect_uri))["id_token"])
        check_claims(claims, self.issuers, self.client_id)
        verified = claims.get("email_verified") in (True, "true")
        return demo_store.SignIn(
            self.name,
            str(claims["sub"]),
            claims.get("name") or extra.get("name") or "",
            claims.get("email") or "",
            verified,
        )


class Google(OpenIDProvider):
    name, label = "google", "Google"
    authorize_url = "https://accounts.google.com/o/oauth2/v2/auth"
    token_url = "https://oauth2.googleapis.com/token"
    # Google gives either form.
    issuers = ("https://accounts.google.com", "accounts.google.com")
    scope = "openid email profile"


class Apple(OpenIDProvider):
    """Sign in with Apple: the return is a POST (form_post, required for the name and the
    address); the name comes only at the first authorisation."""

    name, label = "apple", "Apple"
    authorize_url = "https://appleid.apple.com/auth/authorize"
    token_url = "https://appleid.apple.com/auth/token"
    issuers = ("https://appleid.apple.com",)
    scope = "name email"
    form_post = True

    def __init__(self, client_id, team, key_id, key_pem):
        super().__init__(client_id, None)
        self.team, self.key_id, self.key_pem = team, key_id, key_pem

    def client_secret(self):
        return apple_client_secret(self.team, self.client_id, self.key_id, self.key_pem)


class GitHub(Provider):
    name, label = "github", "GitHub"
    authorize_url = "https://github.com/login/oauth/authorize"
    token_url = "https://github.com/login/oauth/access_token"
    scope = "read:user user:email"
    api = "https://api.github.com"

    async def identity(self, code, redirect_uri, extra):
        access = (await self.token(code, redirect_uri))["access_token"]
        headers = {"Authorization": f"Bearer {access}", "Accept": "application/vnd.github+json"}
        client = AsyncHTTPClient()
        user = json.loads((await client.fetch(HTTPRequest(f"{self.api}/user", headers=headers))).body)
        emails = json.loads(
            (await client.fetch(HTTPRequest(f"{self.api}/user/emails", headers=headers))).body
        )
        primary = next((e for e in emails if e.get("primary")), {})
        return demo_store.SignIn(
            self.name,
            str(user["id"]),
            user.get("name") or user.get("login") or "",
            primary.get("email") or "",
            bool(primary.get("verified")),
        )


def hide_codes_in_logs():
    """The hub's request log hides the codes of the demo: the invitation code in
    /hub/invite/<code>, and the reference of a sign-in's return (?ref=). JupyterHub already
    hides code and state. The log is kept for months (legal notice): a code there must not
    be usable."""
    if "ref" not in jupyterhub.log.SCRUB_PARAM_KEYS:
        jupyterhub.log.SCRUB_PARAM_KEYS = (*jupyterhub.log.SCRUB_PARAM_KEYS, "ref")
    scrub = jupyterhub.log._scrub_uri
    if getattr(scrub, "demo", False):
        return

    def scrub_invitation(uri):
        return re.sub(r"(/invite/)[^/?]+", r"\1[secret]", scrub(uri))

    scrub_invitation.demo = True
    jupyterhub.log._scrub_uri = scrub_invitation


def providers_from_env(env=os.environ):
    """The providers whose settings are all in demo.env."""
    found = {}
    if env.get("DEMO_OAUTH_GOOGLE_ID") and env.get("DEMO_OAUTH_GOOGLE_SECRET"):
        found["google"] = Google(env["DEMO_OAUTH_GOOGLE_ID"], env["DEMO_OAUTH_GOOGLE_SECRET"])
    if env.get("DEMO_OAUTH_GITHUB_ID") and env.get("DEMO_OAUTH_GITHUB_SECRET"):
        found["github"] = GitHub(env["DEMO_OAUTH_GITHUB_ID"], env["DEMO_OAUTH_GITHUB_SECRET"])
    apple = [env.get(f"DEMO_OAUTH_APPLE_{k}") for k in ("ID", "TEAM", "KEY_ID", "KEY")]
    if all(apple):
        # The .p8 key, in base64 on one line (an env file has no multi-line value).
        pem = base64.b64decode(apple[3]).decode("ascii")
        found["apple"] = Apple(apple[0], apple[1], apple[2], pem)
    return found


class DemoHandler(BaseHandler):
    """The demo's pages of the hub, with the texts of the visitor's language."""

    @property
    def store(self):
        return self.authenticator.store

    def texts(self):
        lang = demo_lib.language(self.request.headers.get("Accept-Language"))
        return lang, demo_lib.read_texts(demo_lib.texts_file(self.authenticator.texts_dir, lang))

    def set_demo_cookie(self, name, value, seconds):
        self.set_secure_cookie(
            name,
            value,
            expires_days=seconds / 86400,
            path=self.hub.base_url,
            httponly=True,
            secure=self.authenticator.public_url.startswith("https://"),
            samesite="Lax",
        )

    def demo_cookie(self, name, seconds):
        value = self.get_secure_cookie(name, max_age_days=seconds / 86400)
        return value.decode("utf-8") if value else None

    def page(self, title, text, links=(), status=200):
        """A page of the demo's look: a title, a text, links (label, address)."""
        lang, _ = self.texts()
        self.set_status(status)
        self.set_header("Cache-Control", "no-store")
        items = "".join(
            f'<p><a class="enter" href="{html.escape(href, quote=True)}">{html.escape(label)}</a></p>'
            for label, href in links
        )
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "login.html"), encoding="utf-8") as f:
            body = f.read()
        self.finish(
            body.replace("{{lang}}", lang)
            .replace("{{title}}", html.escape(title))
            .replace("{{text}}", html.escape(text))
            .replace("{{links}}", items)
        )

    def refuse(self, text_name, status=403):
        _, t = self.texts()
        self.page(t["refused_title"], t[text_name], [(t["home_label"], "/")], status)

    async def sign_in_account(self, account):
        """Logs the account in the hub (the hub's cookie), then to the asked page."""
        user = await self.auth_to_user({"name": demo_store.username(account)})
        self.set_login_cookie(user)
        return user


class InviteHandler(DemoHandler):
    async def get(self, code):
        user = self.current_user
        n = self.store.invitation_for_code(code)
        if n is None:
            self.refuse("invite_invalid", 404)
            return
        if user is not None:
            # V2: already in, the code is not used.
            self.redirect(self.hub.base_url)
            return
        browser = self.demo_cookie(BROWSER_COOKIE, self.authenticator.browser_max_days * 86400)
        if self.store.browser_account(browser, touch=False) is not None:
            # V3: an authorised browser signs in without the code.
            self.redirect(self.authenticator.login_url(self.hub.base_url))
            return
        self.set_demo_cookie(INVITATION_COOKIE, str(n), TEN_MINUTES)
        self.redirect(self.authenticator.login_url(self.hub.base_url))


class LoginHandler(DemoHandler):
    async def get(self):
        next_url = self.get_next_url()
        if self.current_user is not None:
            self.redirect(next_url)  # V2
            return
        # V4: the hub's cookie names an account, but this browser is not authorised: the
        # hub's cookie goes.
        self.clear_login_cookie()
        code = self.demo_cookie(BROWSER_COOKIE, self.authenticator.browser_max_days * 86400)
        account = self.store.browser_account(code)
        if account is not None:
            # V3: an authorised browser signs in without a provider.
            user = await self.sign_in_account(account)
            self.log.info("demo: %s signed in by its authorised browser", user.name)
            self.redirect(next_url)
            return
        lang, t = self.texts()
        links = [
            (f"{t['login_with']} {p.label}", f"{self.hub.base_url}oauth_login/{name}?"
             + urllib.parse.urlencode({"next": next_url}))
            for name, p in self.authenticator.providers.items()
        ]
        self.page(t["login_title"], t["login_text"], links)


class OAuthLoginHandler(DemoHandler):
    def get(self, provider):
        p = self.authenticator.providers.get(provider)
        if p is None:
            raise web.HTTPError(404)
        state = demo_store.new_code()
        cookie = json.dumps({"state": state, "provider": provider, "next": self.get_next_url()})
        self.set_demo_cookie(STATE_COOKIE, cookie, TEN_MINUTES)
        self.redirect(p.authorize(self.authenticator.callback_url, state))


class OAuthCallbackHandler(DemoHandler):
    def check_xsrf_cookie(self):
        """The provider's POST (Apple) has no XSRF token of the hub: the state of the
        sign-in protects it, and the POST only passes the data to the GET that follows."""
        if self.request.method != "POST":
            super().check_xsrf_cookie()

    def post(self):
        """Apple's return: it comes from Apple's site, so the browser sends no Lax cookie
        with it. The POST decides nothing: it passes the data for 2 minutes, then sends
        the browser to a GET of this site, which gets the cookies (P22). The data go in the
        address of the GET, encrypted, and nothing is kept on the server (P24)."""
        name = ""
        try:
            given = json.loads(self.get_body_argument("user", "{}")[:2000]).get("name") or {}
            name = " ".join(x for x in (given.get("firstName"), given.get("lastName")) if isinstance(x, str) and x)
        except (ValueError, AttributeError):
            pass
        # Sizes limited: a code and a state of a provider are short.
        ref = seal(
            self.settings["cookie_secret"],
            {
                "code": self.get_body_argument("code", "")[:1000],
                "state": self.get_body_argument("state", "")[:100],
                "name": name[:200],
            },
        )
        self.redirect(f"{self.authenticator.callback_path}?ref={ref}", status=303)

    async def get(self):
        state_cookie = self.demo_cookie(STATE_COOKIE, TEN_MINUTES)
        self.clear_cookie(STATE_COOKIE, path=self.hub.base_url)
        ref = self.get_argument("ref", "")
        if ref:
            data = unseal(self.settings["cookie_secret"], ref) or {}
        else:
            data = {"code": self.get_argument("code", ""), "state": self.get_argument("state", "")}
        # The state of the return must be the one this browser's cookie keeps: a ref alone
        # is not enough.
        try:
            kept = json.loads(state_cookie) if state_cookie else {}
        except ValueError:
            kept = {}
        if not data.get("code") or not kept.get("state") or data.get("state") != kept["state"]:
            self.refuse("refused_generic", 400)
            return
        provider = self.authenticator.providers.get(kept.get("provider"))
        if provider is None:
            self.refuse("refused_generic", 400)
            return
        try:
            who = await provider.identity(data["code"], self.authenticator.callback_url, data)
        except Exception as e:
            self.log.warning("demo: sign-in with %s failed: %s", provider.name, e)
            self.refuse("refused_generic", 502)
            return
        inv = self.demo_cookie(INVITATION_COOKIE, TEN_MINUTES)
        browser = self.demo_cookie(BROWSER_COOKIE, self.authenticator.browser_max_days * 86400)
        result = self.store.sign_in(who, int(inv) if inv and inv.isdigit() else None, browser)
        if result.outcome != demo_store.OK:
            self.log.info("demo: sign-in refused (%s), provider %s", result.outcome, provider.name)
            self.refuse(
                {
                    demo_store.REFUSED_MAIL: "refused_mail",
                    demo_store.REFUSED_INVITATION: "refused_invitation",
                    demo_store.REFUSED_BROWSERS: "refused_browsers",
                }[result.outcome]
            )
            return
        if result.used_invitation:
            self.clear_cookie(INVITATION_COOKIE, path=self.hub.base_url)
        if result.browser_code:
            self.set_demo_cookie(
                BROWSER_COOKIE, result.browser_code, self.authenticator.browser_max_days * 86400
            )
        user = await self.sign_in_account(result.account)
        self.log.info("demo: %s signed in with %s", user.name, provider.name)
        next_url = kept.get("next") or self.hub.base_url
        if result.used_invitation:
            # The first time: straight into a visit.
            self.store.request_visit(user.name)
        self.redirect(next_url if next_url.startswith("/") else self.hub.base_url)


class EnterHandler(DemoHandler):
    """« Enter » of the entrance page: the only way to a new visit (P20)."""

    @web.authenticated
    def get(self):
        self.store.request_visit(self.current_user.name)
        self.log.info("demo: %s asks for a visit", self.current_user.name)
        self.redirect("/services/session/")


# The OAuth client of the session page (the hub's service "session").
SESSION_CLIENT = "service-session"


def token_accepted(user, orm_token, plain):
    """A request of `user` with a token, without the browser's cookie.

    Accepted: the token of the session page (OAuth client service-session) and the
    token of the user's own instance (OAuth client jupyterhub-user-<name>): both were
    given through OAuth to a browser that passed the browser check. Accepted too: the
    API token the hub gave to the user's running instance (its activity). Refused:
    every other token, such as one a visitor made through the API (its client is
    jupyterhub, and its note is free): it would let in a browser without the check.
    A revocation removes the account's tokens.
    """
    if orm_token is None:
        return False
    client = orm_token.oauth_client_id
    if client in (SESSION_CLIENT, "jupyterhub-user-" + urllib.parse.quote(user.name)):
        return True
    return bool(plain) and any(
        sp.api_token and hmac.compare_digest(sp.api_token, plain) for sp in user.spawners.values()
    )


class DemoAuthenticator(Authenticator):
    store = Instance(demo_store.Store, allow_none=True).tag(config=True)
    providers = Dict().tag(config=True)
    public_url = Unicode().tag(config=True)
    texts_dir = Unicode().tag(config=True)
    browser_max_days = 365

    @property
    def callback_path(self):
        return self.parent.hub.base_url + "oauth_callback"

    @property
    def callback_url(self):
        return self.public_url.rstrip("/") + self.callback_path

    async def authenticate(self, handler, data):
        return None  # no password form: the providers only

    async def refresh_user(self, user, handler=None):
        """The browser of each request: authorised, and for this account.

        A request with a token carries no browser cookie. See token_accepted.
        """
        if handler is None:
            return True
        if getattr(handler, "_token_authenticated", False):
            return token_accepted(user, handler.get_token(), handler.get_auth_token())
        value = handler.get_secure_cookie(BROWSER_COOKIE, max_age_days=self.browser_max_days)
        account = self.store.browser_account(value.decode() if value else None)
        return account is not None and demo_store.username(account) == user.name

    def get_handlers(self, app):
        PeriodicCallback(lambda: app.io_loop.add_callback(self._carry_out, app), ACTIONS_EVERY * 1000).start()
        PeriodicCallback(self.store.purge, 3600 * 1000).start()
        return [
            (r"/invite/([^/]+)", InviteHandler),
            (r"/login", LoginHandler),
            (r"/oauth_login/([a-z]+)", OAuthLoginHandler),
            (r"/oauth_callback", OAuthCallbackHandler),
            (r"/enter", EnterHandler),
        ]

    async def _carry_out(self, app):
        """The administrator's actions: stop (a revoked browser) or remove (an account)."""
        for kind, name in self.store.take_actions():
            user = app.users.get(name) if name in app.users else None
            orm = app.users.find(name) if user is None else None
            if user is None and orm is not None:
                user = app.users[orm]
            if user is None:
                continue
            try:
                for spawner in list(user.spawners.values()):
                    if spawner.active:
                        await user.stop(spawner.name)
                for token in list(user.orm_user.api_tokens):
                    app.db.delete(token)
                # Every hub cookie of the account ends: its other authorised browsers sign
                # in again by their own cookie, without a provider.
                user.orm_user.cookie_id = new_token()
                app.db.commit()
                if kind == "remove":
                    await user.delete_spawners()
                    app.users.delete(user)
                self.log.info("demo: %s of %s done", kind, name)
            except Exception as e:
                self.log.error("demo: %s of %s failed: %s", kind, name, e)
