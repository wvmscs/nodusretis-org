# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
"""The hub's health, for Docker's health check (demo/compose.yaml).

Healthy when the hub answers /hub/health and its three services run: the idle culler
(it removes the instances), the demand culler and the session page. A service that stops
is started again by the hub; the check fails while it is missing, and `docker compose ps`
shows the hub « unhealthy ». Exit 0 = healthy, 1 = not, with the reason on stderr.
"""
import os
import sys
import urllib.parse
import urllib.request

SERVICES = {
    "idle culler": "jupyterhub_idle_culler",
    "demand culler": "demand_culler.py",
    "session page": "session.py",
}


def running(word):
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                if word.encode() in f.read():
                    return True
        except OSError:
            continue
    return False


def main():
    bind = urllib.parse.urlparse(os.environ.get("DEMO_HUB_BIND_URL") or "http://:8000")
    host = bind.hostname or "localhost"
    host = f"[{host}]" if ":" in host else host
    url = f"{bind.scheme}://{host}:{bind.port or 8000}/hub/health"
    try:
        with urllib.request.urlopen(url, timeout=5) as r:
            if r.status != 200:
                sys.exit(f"hub: {url} answered {r.status}")
    except Exception as e:
        sys.exit(f"hub: {url}: {e}")
    missing = [name for name, word in SERVICES.items() if not running(word)]
    if missing:
        sys.exit(f"hub: not running: {', '.join(missing)}")


if __name__ == "__main__":
    main()
