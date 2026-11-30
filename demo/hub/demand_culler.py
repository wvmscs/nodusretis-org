# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
"""The demo's delay that follows demand: a service of the hub, beside the idle culler.

The idle culler removes an instance after a fixed time without use. When the demo fills
up, this service shortens that time: at DEMO_BUSY_PERCENT of DEMO_MAX_INSTANCES, it stops
the instances idle for DEMO_BUSY_IDLE_SECONDS; when every place is taken, it also stops
the one idle for the longest, so that the next visitor finds a place. It uses only the
hub's REST API, with the token the hub gives its services.
"""
import datetime
import json
import os
import time
import urllib.parse
import urllib.request

API = os.environ["JUPYTERHUB_API_URL"].rstrip("/")
TOKEN = os.environ["JUPYTERHUB_API_TOKEN"]
LIMIT = int(os.environ["DEMO_MAX_INSTANCES"])
BUSY = LIMIT * int(os.environ.get("DEMO_BUSY_PERCENT", "80")) / 100
BUSY_IDLE = int(os.environ.get("DEMO_BUSY_IDLE_SECONDS", "1200"))
EVERY = 60


def call(method, path):
    req = urllib.request.Request(
        API + path, method=method, headers={"Authorization": f"token {TOKEN}"}
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read()
    return json.loads(body) if body else None


def idle_seconds(server, now):
    last = server.get("last_activity") or server.get("started")
    if not last:
        return 0
    t = datetime.datetime.fromisoformat(last.replace("Z", "+00:00"))
    return (now - t).total_seconds()


def to_stop(servers, now):
    """The names to stop, from (name, server) pairs of the running instances."""
    if len(servers) < BUSY:
        return []
    idle = sorted(((idle_seconds(s, now), n) for n, s in servers), reverse=True)
    names = [n for secs, n in idle if secs >= BUSY_IDLE]
    if len(servers) >= LIMIT and not names and idle:
        names = [idle[0][1]]
    return names


def once():
    users = call("GET", "/users?state=active&limit=1000") or []
    servers = [
        (u["name"], u["servers"][""])
        for u in users
        if "" in u.get("servers", {}) and u["servers"][""].get("ready")
    ]
    now = datetime.datetime.now(datetime.timezone.utc)
    for name in to_stop(servers, now):
        print(f"demand: {len(servers)}/{LIMIT} instances, stopping one", flush=True)
        call("DELETE", f"/users/{urllib.parse.quote(name)}/server")


if __name__ == "__main__":
    while True:
        try:
            once()
        except Exception as e:  # the next round tries again
            print(f"demand culler: {e}", flush=True)
        time.sleep(EVERY)
