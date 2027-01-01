# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
"""JupyterHub of the NodusRetis demo, a private site: access by invitation.

Every value comes from the environment (the server's demo.env, see
demo/demo.env.example): limits, delays, relays, names. Nothing is written here.

At its start, the hub checks the demo's conditions (demo_lib.py): its packages, its pages,
the texts files, the instances' image, the server's memory. When one is missing, it stops
with a message that names it (docker compose logs hub).
"""
import importlib.metadata
import os
import sys

import docker

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import demo_admin  # noqa: E402 (beside this file)
import demo_auth  # noqa: E402
import demo_lib  # noqa: E402

c = get_config()  # noqa: F821 (given by JupyterHub)


def env(name, default=None):
    value = os.environ.get(name, default)
    if value is None:
        raise SystemExit(f"demo.env: {name} is missing")
    return value


# A private site: an account only by invitation, with a sign-in provider (demo_auth.py).
# Every account the authenticator makes may use the hub: the invitation is the check.
c.JupyterHub.authenticator_class = demo_auth.DemoAuthenticator
c.Authenticator.allow_all = True
c.Authenticator.enable_auth_state = False
# The browser of each request is checked (refresh_user): at most 1 s between two checks
# of an account, and before each start of an instance.
c.Authenticator.auth_refresh_age = 1
c.Authenticator.refresh_pre_spawn = True
# The key that signs the hub's cookies and the demo's (demo-invitation, demo-browser):
# from demo.env only. Changing it ends every cookie: each browser signs in again.
cookie_secret = env("DEMO_COOKIE_SECRET", "")
try:
    c.JupyterHub.cookie_secret = bytes.fromhex(cookie_secret)
except ValueError:
    raise demo_lib.StartRefused("DEMO_COOKIE_SECRET is not hexadecimal") from None
if len(c.JupyterHub.cookie_secret) < 32:
    raise demo_lib.StartRefused(
        "DEMO_COOKIE_SECRET is missing or too short: 64 hexadecimal digits (openssl rand -hex 32)"
    )
demo_auth.hide_codes_in_logs()
providers = demo_auth.providers_from_env()
if not providers:
    raise demo_lib.StartRefused(
        "no sign-in provider in demo.env (DEMO_OAUTH_GOOGLE_*, DEMO_OAUTH_GITHUB_*, DEMO_OAUTH_APPLE_*)"
    )
c.DemoAuthenticator.providers = providers
c.DemoAuthenticator.public_url = demo_admin.public_url()
# Where the hub listens: the administrator's choice (DEMO_HUB_BIND_URL, DEMO_HUB_IP);
# by default every interface of the container, IPv6 first when the network has it
# (an empty host). B2 never imposes one address.
c.JupyterHub.bind_url = env("DEMO_HUB_BIND_URL", "http://:8000")
c.JupyterHub.hub_ip = env("DEMO_HUB_IP", "")
c.JupyterHub.hub_connect_ip = env("DEMO_HUB_NAME", "hub")
templates = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")
c.JupyterHub.template_paths = [templates]
demo_lib.check_template([templates], "429.html")
# The texts shown to the visitor, one file per language, read at each page: the server's
# folder (compose.yaml mounts it here, read only); for a language it has no file for, the
# texts shipped in this image.
texts_dir = env("DEMO_TEXTS_DIR", "/srv/demo-texts")
demo_lib.check_texts(texts_dir)
c.DemoAuthenticator.texts_dir = texts_dir
auth_db = env("DEMO_AUTH_DB", "/srv/jupyterhub/state/demo-auth.sqlite")
# A restart of the hub keeps the visits: the hub does not stop the instances when it
# stops. Its database (users, running instances, tokens) is in the state volume, so the
# new hub finds them again, also after a new image. The path is written here: it is the
# file that the working folder of compose.yaml already gave.
c.JupyterHub.cleanup_servers = False
c.JupyterHub.db_url = "sqlite:///" + env("DEMO_HUB_DB", "/srv/jupyterhub/state/jupyterhub.sqlite")
try:
    c.DemoAuthenticator.store = demo_auth.demo_store.Store(auth_db, demo_admin.limits_from_env())
except ValueError as e:
    raise demo_lib.StartRefused(f"demo.env: {e}") from None
for package, version in (
    ("jupyterhub", "5.3.0"),
    ("dockerspawner", "14.0.0"),
    ("jupyterhub-idle-culler", "2.0.0"),
):
    demo_lib.check_package(package, version, importlib.metadata.version)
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
# The account's rootless Docker, as DockerSpawner reaches it: the image is there, and all
# the places fit in the server's memory.
docker_api = docker.APIClient()
demo_lib.check_image(docker_api, c.DockerSpawner.image)
demo_lib.check_memory(
    docker_api, int(env("DEMO_MAX_INSTANCES")), env("DEMO_MEM_LIMIT", "256M")
)
docker_api.close()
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
    "DEMO_LEAVE_TEXT",
    "DEMO_PROXY_IP",
    "DEMO_WEB_LISTEN",
]
c.DockerSpawner.environment = {k: os.environ[k] for k in passed if k in os.environ}
# The end of a visit (demo/instance/run.sh): the node releases what it holds (servers,
# channels, private messages, favourites), waits DEMO_LEAVE_SECONDS for the leaves to go
# out, then is wiped; DEMO_END_SECONDS at most. Docker waits that long, plus 10 s, before
# it kills an instance (docker stop, from the hub or from stop-instance.sh); the hub waits
# for Docker 30 s more than that (docker-py waits 60 s + 10 s by default).
end_seconds, leave_seconds = demo_lib.end_times(
    env("DEMO_END_SECONDS", "120"), env("DEMO_LEAVE_SECONDS", "90")
)
c.DockerSpawner.environment["DEMO_END_SECONDS"] = str(end_seconds)
c.DockerSpawner.environment["DEMO_LEAVE_SECONDS"] = str(leave_seconds)
c.DockerSpawner.extra_create_kwargs = {"stop_timeout": end_seconds + 10}
c.DockerSpawner.client_kwargs = {"timeout": end_seconds + 30}
# The demo's one Tor client (compose.yaml), unless demo.env names another proxy.
c.DockerSpawner.environment.setdefault("B2_TOR_SOCKS", f"{env('DEMO_TOR_IP')}:9050")

# The demo's time. The visitor's session page warns DEMO_MAX_AGE_SECONDS - 30 s after the
# start, and ends the session at DEMO_MAX_AGE_SECONDS. Only then the idle culler removes
# the instance: at its first pass after that time (max_age + one pass). The instance also
# stops by itself one more pass later, if the culler is not there (run.sh).
max_age = int(env("DEMO_MAX_AGE_SECONDS", "900"))
cull_every = int(env("DEMO_CULL_EVERY_SECONDS", "30"))
c.DockerSpawner.environment["DEMO_LIFETIME_SECONDS"] = str(max_age + 2 * cull_every)

# The idle culler stops instances only: an account stays until the administrator
# removes it (demo_admin.py).
# Each visitor first comes to the session page (a service, below), which shows the
# instance and the end of the demo.
c.JupyterHub.default_url = "/services/session/"
# The session page shows /hub/spawn in its frame: the « starting » page (spawn-pending)
# and the « demo full » page (429) are hub pages. JupyterHub forbids every frame of its
# pages by default (frame-ancestors 'none', handlers/base.py line 226 in 5.3.0, « Can be
# overridden by defining Content-Security-Policy in settings['headers'] », line 219):
# here only this site may frame them, as Caddy does for /user/*.
c.JupyterHub.tornado_settings = {
    "headers": {
        "Content-Security-Policy": "frame-ancestors 'self'; report-uri /hub/security/csp-report"
    }
}

# The metrics of each instance's node (b2 metrics), for the supervision's agent: where the
# node serves them (DEMO_B2_METRICS_LISTEN, empty = not served), and the list of the
# instances in Prometheus's file_sd format (DEMO_METRICS_TARGETS). Each instance is
# labelled with a random session, never with the visitor's name in the hub.
# With the agent's sending key (DEMO_METRICS_TOKEN), the metrics are on by default: each
# node serves them on port 9100 of the instances' network (no route to the Internet).
agent_on = bool(os.environ.get("DEMO_METRICS_TOKEN"))
metrics_listen = os.environ.get("DEMO_B2_METRICS_LISTEN", ":9100" if agent_on else "")
metrics_targets = env("DEMO_METRICS_TARGETS", "/run/demo-targets/instances.json")
instance_targets = demo_lib.read_targets(metrics_targets) if metrics_listen else {}


def start_visit(spawner):
    """A new instance only for a visit asked from « Enter » (P20); the request is used."""
    store = c.DemoAuthenticator.store
    if not store.visit_requested(spawner.user.name, take=True):
        raise demo_auth.web.HTTPError(403, "A new visit starts from the home page (Enter).")
    spawner.log.info("demo: visit of %s starts", spawner.user.name)
    if metrics_listen:
        instance_targets[f"{spawner.object_name}:{metrics_port}"] = demo_lib.session_label()
        demo_lib.write_targets(metrics_targets, instance_targets)


c.Spawner.pre_spawn_hook = start_visit
if metrics_listen:
    c.DockerSpawner.environment["B2_METRICS_LISTEN"] = metrics_listen
    metrics_port = metrics_listen.rsplit(":", 1)[-1]
    demo_lib.write_targets(metrics_targets, instance_targets)

    def remove_target(spawner):
        instance_targets.pop(f"{spawner.object_name}:{metrics_port}", None)
        demo_lib.write_targets(metrics_targets, instance_targets)

    c.Spawner.post_stop_hook = remove_target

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
    # The session page reads the start of the visitor's server.
    {"name": "session", "scopes": ["read:users:name", "read:servers"], "services": ["session"]},
    # Every visitor: its own user and instance, and the session page (with JupyterHub's
    # OAuth). The list of JupyterHub's "self" without tokens, read:tokens and the three
    # rights of sharing: a visitor makes no token and shares no instance (demo_lib).
    {"name": "user", "scopes": [*demo_lib.VISITOR_SCOPES, "access:services!service=session"]},
]
c.JupyterHub.services = [
    {
        "name": "idle-culler",
        "command": [
            sys.executable,
            "-m",
            "jupyterhub_idle_culler",
            f"--timeout={env('DEMO_IDLE_SECONDS', '7200')}",
            f"--max-age={max_age + cull_every}",
            f"--cull-every={cull_every}",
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
    {
        "name": "session",
        # Where the session page listens, behind the hub's proxy: the administrator's
        # choice (DEMO_SESSION_URL), by default the hub's own name on the demo's networks.
        "url": env("DEMO_SESSION_URL", "http://hub:10101"),
        # Part of the demo: no OAuth confirmation page for the visitor (JupyterHub 5.3.0,
        # services/service.py line 252, apihandlers/auth.py line 206).
        "oauth_no_confirm": True,
        "command": [sys.executable, os.path.join(os.path.dirname(templates), "session.py")],
        "environment": {
            "DEMO_TEXTS_DIR": texts_dir,
            "DEMO_MAX_AGE_SECONDS": str(max_age),
            "DEMO_AUTH_DB": auth_db,
        },
    },
]

# The hub's own metrics (/hub/metrics), read by the supervision's agent with this token
# only: it may read the metrics and nothing else. DEMO_HUB_METRICS_TOKEN, or, with the
# agent's sending key, a token made by the hub and given to the agent in the volume of the
# instances' list (hub-token beside instances.json).
hub_token = os.environ.get("DEMO_HUB_METRICS_TOKEN", "")
if hub_token or agent_on:
    hub_token = demo_lib.hub_metrics_token(
        hub_token,
        env("DEMO_HUB_METRICS_TOKEN_FILE", "/srv/jupyterhub/state/metrics-token"),
        os.path.join(os.path.dirname(metrics_targets), "hub-token"),
    )
if hub_token:
    c.JupyterHub.services.append({"name": "metrics", "api_token": hub_token})
    c.JupyterHub.load_roles.append(
        {"name": "metrics", "scopes": ["read:metrics"], "services": ["metrics"]}
    )
