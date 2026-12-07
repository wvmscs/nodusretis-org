# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
"""The hub's health, for Docker's health check (demo/compose.yaml).

Healthy when the hub answers /hub/health, its three services run (the idle culler, which
removes the instances, the demand culler and the session page), and the texts files still
have every text: the operator may change them while the demo runs. A service that stops
is started again by the hub; the check fails while it is missing, and `docker compose ps`
shows the hub « unhealthy », which the supervision reports. Exit 0 = healthy, 1 = not,
with the reason on stderr.
"""
import os
import sys
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import demo_lib  # noqa: E402 (beside this file)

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


def texts_problem(directory):
    """What is wrong with the texts files now, or None."""
    try:
        demo_lib.check_texts(directory)
    except demo_lib.StartRefused as e:
        return str(e.code).removeprefix(demo_lib.REFUSED_PREFIX)
    return None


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
    problem = texts_problem(os.environ.get("DEMO_TEXTS_DIR") or "/srv/jupyterhub/texts")
    if problem:
        sys.exit(f"hub: {problem}")


if __name__ == "__main__":
    main()
