# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
"""The visitor's session page: a service of the hub, under /services/session/.

The hub sends each new visitor here (JupyterHub.default_url). The page shows the
visitor's NodusRetis in a frame (/hub/spawn starts it), warns WARNING_SECONDS before the
end of the demo's time, then removes the frame and shows the end message. The idle culler
removes the instance only after that.

The texts come from DEMO_TEXTS_DIR/<language>.txt, read at each request: a change of the
files needs no restart. The time left comes from the hub's API: the start of the visitor's
server (`started`) plus DEMO_MAX_AGE_SECONDS.
"""
import html
import json
import os
import urllib.parse

from jupyterhub.services.auth import HubOAuthCallbackHandler, HubOAuthenticated
from jupyterhub.utils import url_path_join
from tornado.httpclient import AsyncHTTPClient, HTTPClientError, HTTPRequest
from tornado.httpserver import HTTPServer
from tornado.ioloop import IOLoop
from tornado.web import Application, RequestHandler, StaticFileHandler, authenticated

import demo_lib

PREFIX = os.environ["JUPYTERHUB_SERVICE_PREFIX"]
API = os.environ["JUPYTERHUB_API_URL"].rstrip("/")
TOKEN = os.environ["JUPYTERHUB_API_TOKEN"]
TEXTS_DIR = os.environ["DEMO_TEXTS_DIR"]
MAX_AGE = int(os.environ["DEMO_MAX_AGE_SECONDS"])
HERE = os.path.dirname(os.path.abspath(__file__))


def texts_for(handler):
    lang = demo_lib.language(handler.request.headers.get("Accept-Language"))
    return lang, demo_lib.read_texts(demo_lib.texts_file(TEXTS_DIR, lang))


async def hub_user(name):
    """The hub's model of the user, or None when the hub has no such user any more."""
    req = HTTPRequest(
        f"{API}/users/{urllib.parse.quote(name)}",
        headers={"Authorization": f"token {TOKEN}"},
    )
    try:
        return json.loads((await AsyncHTTPClient().fetch(req)).body)
    except HTTPClientError as e:
        if e.code == 404:
            return None
        raise


class PageHandler(HubOAuthenticated, RequestHandler):
    """The page itself, for the visitor of the hub's cookie only."""

    @authenticated
    async def get(self):
        # A reload after the end of a visit: the culler removed the visitor's account, but
        # the page's own cookie still names it. Without that account, the page cannot give
        # the time left of the next visit. So the page forgets it and asks the hub again:
        # the hub gives a new account, as at the first visit.
        if await hub_user(self.get_current_user()["name"]) is None:
            self.hub_auth.clear_cookie(self)
            self.redirect(self.request.uri)
            return
        lang, texts = texts_for(self)
        with open(os.path.join(HERE, "session.html"), encoding="utf-8") as f:
            page = f.read()
        page = page.replace("{{lang}}", lang).replace("{{prefix}}", html.escape(PREFIX))
        page = page.replace("{{texts}}", html.escape(json.dumps(texts), quote=True))
        # The page asks /left with fetch(): JupyterHub accepts the visitor's cookie on a
        # fetch only with this token (X-XSRFToken), since 4.1 (_xsrf_utils.py,
        # _needs_check_xsrf: Sec-Fetch-Mode other than navigate).
        page = page.replace("{{xsrf}}", html.escape(self.xsrf_token.decode("ascii"), quote=True))
        self.set_header("Cache-Control", "no-store")
        self.write(page)


class LeftHandler(HubOAuthenticated, RequestHandler):
    """Seconds left to the visitor's session; null while the instance is not started."""

    @authenticated
    async def get(self):
        user = await hub_user(self.get_current_user()["name"])
        if user is None:
            # The account was removed after the end of the visit: no time left to give.
            self.hub_auth.clear_cookie(self)
            self.set_status(404)
            self.write({"seconds": None, "warning": demo_lib.WARNING_SECONDS})
            return
        server = user.get("servers", {}).get("", {})
        started = server.get("started") if server.get("ready") else None
        left = demo_lib.seconds_left(started, MAX_AGE) if started else None
        self.set_header("Cache-Control", "no-store")
        self.write({"seconds": left, "warning": demo_lib.WARNING_SECONDS})


class FullHandler(RequestHandler):
    """The « demo full » texts, for the hub's 429 page: public texts, no account needed."""

    def get(self):
        _, texts = texts_for(self)
        self.write({"title": texts["full_title"], "text": texts["full_text"]})


class ScriptHandler(RequestHandler):
    def get(self):
        self.set_header("Content-Type", "text/javascript; charset=utf-8")
        with open(os.path.join(HERE, "session.js"), encoding="utf-8") as f:
            self.write(f.read())


def main():
    app = Application(
        [
            (PREFIX, PageHandler),
            (url_path_join(PREFIX, "left"), LeftHandler),
            (url_path_join(PREFIX, "full"), FullHandler),
            (url_path_join(PREFIX, "session.js"), ScriptHandler),
            # The jingle of the « starting » page, public. StaticFileHandler serves byte ranges:
            # Safari plays a video only so.
            (url_path_join(PREFIX, "(jingle\\.mp4)"), StaticFileHandler, {"path": HERE}),
            (url_path_join(PREFIX, "oauth_callback"), HubOAuthCallbackHandler),
        ],
        cookie_secret=os.urandom(32),
    )
    url = urllib.parse.urlparse(os.environ["JUPYTERHUB_SERVICE_URL"])
    HTTPServer(app).listen(url.port, url.hostname or "")
    IOLoop.current().start()


if __name__ == "__main__":
    main()
