# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
"""JupyterHub of the NodusRetis public demo.

Every value comes from the environment (the server's demo.env, see
demo/demo.env.example): limits, delays, relays, names. Nothing is written here.
"""
import os
import sys

c = get_config()  # noqa: F821 (given by JupyterHub)


def env(name, default=None):
    value = os.environ.get(name, default)
    if value is None:
        raise SystemExit(f"demo.env: {name} is missing")
    return value


# Visitors: a temporary account at the first visit, kept by the hub's cookie.
c.JupyterHub.authenticator_class = "tmp"
# Every visitor may use the hub: since JupyterHub 5, an authenticator lets no one in
# unless it is told so, and tmpauthenticator does not say it.
c.Authenticator.allow_all = True
# Where the hub listens: the administrator's choice (DEMO_HUB_BIND_URL, DEMO_HUB_IP);
# by default every interface of the container, IPv6 first when the network has it
# (an empty host). B2 never imposes one address.
c.JupyterHub.bind_url = env("DEMO_HUB_BIND_URL", "http://:8000")
c.JupyterHub.hub_ip = env("DEMO_HUB_IP", "")
c.JupyterHub.hub_connect_ip = env("DEMO_HUB_NAME", "hub")
c.JupyterHub.template_paths = ["/srv/jupyterhub/templates"]
c.JupyterHub.cookie_max_age_days = float(env("DEMO_COOKIE_DAYS", "1"))

# The total limit, and how many instances may start at the same time.
c.JupyterHub.active_server_limit = int(env("DEMO_MAX_INSTANCES"))
c.JupyterHub.concurrent_spawn_limit = int(env("DEMO_CONCURRENT_STARTS", "10"))

# One container per visitor, on the internal network only (it reaches the Tor client and
# the hub, nothing else).
c.JupyterHub.spawner_class = "docker"
# The instance image of DEMO_VERSION, unless DEMO_IMAGE names another one.
c.DockerSpawner.image = os.environ.get("DEMO_IMAGE") or (
    f"ghcr.io/wvmscs/nodusretis-demo:{env('DEMO_VERSION', 'latest')}"
)
c.DockerSpawner.network_name = env("DEMO_NETWORK", "demo-internal")
c.DockerSpawner.use_internal_ip = True
c.DockerSpawner.remove = True
c.DockerSpawner.cmd = None  # the image's own command
c.DockerSpawner.port = 8888
c.Spawner.start_timeout = int(env("DEMO_START_TIMEOUT", "300"))
c.Spawner.http_timeout = int(env("DEMO_START_TIMEOUT", "300"))
c.DockerSpawner.mem_limit = env("DEMO_MEM_LIMIT", "256M")
# Empty: no CPU limit (an account whose cgroup has no cpu controller).
cpu_limit = env("DEMO_CPU_LIMIT", "0.5")
c.DockerSpawner.cpu_limit = float(cpu_limit) if cpu_limit else None
c.DockerSpawner.extra_host_config = {
    "read_only": True,
    "pids_limit": int(env("DEMO_PIDS_LIMIT", "256")),
    "cap_drop": ["ALL"],
    "security_opt": ["no-new-privileges"],
    # The node's folder: in memory, of a fixed size, gone with the container.
    "tmpfs": {"/data": f"size={env('DEMO_DATA_SIZE', '64m')},mode=1777"},
}
# What the instance's node and page are given (relays, Tor proxy, demo settings).
passed = [
    "B2_NOSTR_RELAYS",
    "B2_DM_RELAYS",
    "B2_TOR_SOCKS",
    "B2_GEO_LISTS",
    "B2_CHANNELS",
    "B2_LOG",
    "DEMO_HOST",
    "DEMO_ROLE",
    "DEMO_LOCATION_CHANNELS",
    "DEMO_SEND_INTERVAL_MS",
    "DEMO_MAX_UPLOAD_MB",
    "DEMO_NICKNAME",
    "DEMO_PROXY_IP",
    "DEMO_WEB_LISTEN",
]
c.DockerSpawner.environment = {k: os.environ[k] for k in passed if k in os.environ}
# The demo's one Tor client (compose.yaml), unless demo.env names another proxy.
c.DockerSpawner.environment.setdefault("B2_TOR_SOCKS", f"{env('DEMO_TOR_IP')}:9050")

# Lifetime: removed DEMO_MAX_AGE_SECONDS after it started, used or not (the demo's time
# limit, 5 minutes by default), or earlier after DEMO_IDLE_SECONDS without use; shorter
# when the demo fills up (demand_culler.py).
roles_scopes = [
    "list:users",
    "read:users:activity",
    "read:servers",
    "delete:servers",
    "admin:users",
]
c.JupyterHub.load_roles = [
    {"name": "culler", "scopes": roles_scopes, "services": ["idle-culler", "demand-culler"]},
]
c.JupyterHub.services = [
    {
        "name": "idle-culler",
        "command": [
            sys.executable,
            "-m",
            "jupyterhub_idle_culler",
            f"--timeout={env('DEMO_IDLE_SECONDS', '7200')}",
            f"--max-age={env('DEMO_MAX_AGE_SECONDS', '300')}",
            f"--cull-every={env('DEMO_CULL_EVERY_SECONDS', '30')}",
            "--cull-users=True",
        ],
    },
    {
        "name": "demand-culler",
        "command": [sys.executable, "/srv/jupyterhub/demand_culler.py"],
        "environment": {
            "DEMO_MAX_INSTANCES": env("DEMO_MAX_INSTANCES"),
            "DEMO_BUSY_PERCENT": env("DEMO_BUSY_PERCENT", "80"),
            "DEMO_BUSY_IDLE_SECONDS": env("DEMO_BUSY_IDLE_SECONDS", "1200"),
        },
    },
]
