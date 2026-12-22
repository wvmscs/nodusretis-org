# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of session.py that need no hub running (JupyterHub installed):
python3 -m unittest test_session (in demo/hub)."""
import os
import tempfile
import unittest
from types import SimpleNamespace

_tmp = tempfile.mkdtemp()
for k, v in {
    "JUPYTERHUB_SERVICE_PREFIX": "/services/session/",
    "JUPYTERHUB_API_URL": "http://hub:8081/hub/api",
    "JUPYTERHUB_API_TOKEN": "test",
    "DEMO_TEXTS_DIR": _tmp,
    "DEMO_MAX_AGE_SECONDS": "900",
    "DEMO_AUTH_DB": os.path.join(_tmp, "demo-auth.sqlite"),
}.items():
    os.environ.setdefault(k, v)

from tornado.httputil import HTTPServerRequest  # noqa: E402

import session  # noqa: E402


class Logs(unittest.TestCase):
    def test_sign_in_return_logged_without_code_or_state(self):
        req = HTTPServerRequest(method="GET", uri="/services/session/oauth_callback?code=C1&state=S1")
        req.remote_ip = "192.0.2.1"
        line = session.CallbackHandler._request_summary(SimpleNamespace(request=req))
        self.assertEqual(line, "GET /services/session/oauth_callback (192.0.2.1)")


if __name__ == "__main__":
    unittest.main()
