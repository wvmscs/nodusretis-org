# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
"""What the demo's hub checks at its start, and what its session page needs.

Pure functions, without the hub: the tests (test_demo_lib.py) run them anywhere with
`python3 -m unittest`, without Docker and without a lab. Each check raises
StartRefused with the message the administrator reads in `docker compose logs hub`.
"""
import datetime
import json
import os
import re
import secrets
import tempfile

# The names every texts file must have (demo/texts/<language>.txt).
TEXT_NAMES = (
    "starting_text",
    "warning",
    "end_title",
    "end_text",
    "end_install_label",
    "end_install_url",
    "full_title",
    "full_text",
    "login_title",
    "login_text",
    "login_with",
    "home_label",
    "refused_title",
    "invite_invalid",
    "refused_invitation",
    "refused_mail",
    "refused_browsers",
    "refused_generic",
)
# The languages of the texts: French when the browser prefers it, else English, as the
# entrance page.
LANGUAGES = ("fr", "en")
# Seconds before the end at which the visitor is warned.
WARNING_SECONDS = 30


REFUSED_PREFIX = "demo: the hub does not start: "


class StartRefused(SystemExit):
    """A condition of the demo is missing: the hub stops with this message."""

    def __init__(self, message):
        super().__init__(REFUSED_PREFIX + message)


def read_texts(path):
    """The texts of one file: {name: text}. Lines `name = text`; `#` starts a comment."""
    texts = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            name, sep, text = line.partition("=")
            if sep:
                texts[name.strip()] = text.strip()
    return texts


def language(accept_language):
    """The texts' language for a browser's Accept-Language header."""
    return "fr" if (accept_language or "").strip().lower().startswith("fr") else "en"


# The texts shipped in the hub image, used for a language the administrator's folder has
# no file for.
SHIPPED_TEXTS = "/srv/jupyterhub/texts"


def texts_file(directory, lang, shipped=SHIPPED_TEXTS):
    """The administrator's file for a language when there is one, else the shipped one."""
    own = os.path.join(directory, f"{lang}.txt")
    return own if os.path.isfile(own) else os.path.join(shipped, f"{lang}.txt")


def check_texts(directory, shipped=SHIPPED_TEXTS):
    """Every language has its file (the administrator's or the shipped one), and every
    file has every text."""
    for lang in LANGUAGES:
        path = texts_file(directory, lang, shipped)
        if not os.path.isfile(path):
            raise StartRefused(f"the texts file {path} is missing (DEMO_TEXTS_DIR)")
        missing = [n for n in TEXT_NAMES if not read_texts(path).get(n)]
        if missing:
            raise StartRefused(f"{path} has no text for: {', '.join(missing)}")


def check_template(directories, name):
    """A page of the hub that the demo needs is in one of its template folders."""
    if not any(os.path.isfile(os.path.join(d, name)) for d in directories):
        raise StartRefused(f"the hub's page {name} is missing from {', '.join(directories)}")


def check_package(name, wanted, version_of):
    """A Python package is installed at the version the demo was written for."""
    try:
        found = version_of(name)
    except Exception:
        raise StartRefused(f"the package {name} is not installed") from None
    if found != wanted:
        raise StartRefused(f"the package {name} is {found}, the demo needs {wanted}")


def size_bytes(text):
    """Bytes of a Docker memory size such as 256M, 1g or 1048576."""
    m = re.fullmatch(r"\s*(\d+)\s*([kmgt]?)b?\s*", text.lower())
    if not m:
        raise StartRefused(f"the size {text!r} is not understood (DEMO_MEM_LIMIT)")
    return int(m.group(1)) * 1024 ** " kmgt".index(m.group(2) or " ")


def check_image(api, image):
    """The instances' image is on the server (`docker compose pull` fetches it).

    api: a docker.APIClient; inspect_image is GET /images/{name}/json of the Docker
    Engine API, an error when the image is absent."""
    try:
        api.inspect_image(image)
    except Exception:
        raise StartRefused(
            f"the instances' image {image} is not on this server: docker compose pull"
        ) from None


def check_memory(api, places, mem_limit):
    """All the places together fit in the server's memory.

    MemTotal of the Docker daemon (GET /info of the Docker Engine API): the memory of
    the machine that runs the instances, which /proc/meminfo of a container may not give."""
    total = int(api.info()["MemTotal"])
    need = places * size_bytes(mem_limit)
    if need > total:
        raise StartRefused(
            f"DEMO_MAX_INSTANCES ({places}) x DEMO_MEM_LIMIT ({mem_limit}) = "
            f"{need // 2**20} MiB, more than the server's {total // 2**20} MiB"
        )


# The longest end of a visit: compose.yaml gives the hub 150 s to stop (stop_grace_period),
# and Docker gives each instance DEMO_END_SECONDS + 10 s. Above this, compose would stop
# Tor while the instances still release what they hold.
END_SECONDS_MAX = 140
# The part of the end that is not the wait for the leaves: inventory, release, wipe.
END_MARGIN_SECONDS = 20


def end_times(end, leave):
    """The end of a visit, checked: (DEMO_END_SECONDS, DEMO_LEAVE_SECONDS) as integers.

    At its end, an instance releases what its node holds, waits `leave` seconds for the
    leaves to go out, then wipes the node: all of it within `end` seconds."""
    try:
        end, leave = int(end), int(leave)
    except ValueError:
        raise StartRefused("DEMO_END_SECONDS and DEMO_LEAVE_SECONDS are whole seconds") from None
    if not 30 <= end <= END_SECONDS_MAX:
        raise StartRefused(f"DEMO_END_SECONDS ({end}) must be between 30 and {END_SECONDS_MAX}")
    if not 0 <= leave <= end - END_MARGIN_SECONDS:
        raise StartRefused(
            f"DEMO_LEAVE_SECONDS ({leave}) must be between 0 and "
            f"DEMO_END_SECONDS - {END_MARGIN_SECONDS} ({end - END_MARGIN_SECONDS})"
        )
    return end, leave


def seconds_left(started, max_age, now=None):
    """Seconds left before the end of a session started at `started` (the hub's ISO time)."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    start = datetime.datetime.fromisoformat(started.replace("Z", "+00:00"))
    return max(0, int(max_age - (now - start).total_seconds()))


def write_targets(path, targets):
    """The instances' metrics targets, in Prometheus's file_sd format, replaced at once
    (a temporary file then a rename): the agent never reads half a file."""
    entries = [{"targets": [t], "labels": {"session": s}} for t, s in sorted(targets.items())]
    directory = os.path.dirname(path) or "."
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=".targets-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(entries, f)
    os.chmod(tmp, 0o644)
    os.replace(tmp, path)


def read_targets(path):
    """The targets written before a restart of the hub ({} if none): the instances keep
    running (cleanup_servers is off), so the supervision keeps them."""
    try:
        with open(path, encoding="utf-8") as f:
            return {e["targets"][0]: e["labels"]["session"] for e in json.load(f)}
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        return {}


def hub_metrics_token(given, state_path, shared_path):
    """The token that reads the hub's own metrics (/hub/metrics). `given`: the
    administrator's DEMO_HUB_METRICS_TOKEN, if any. Else the token made at the first start,
    kept in `state_path` (the hub's state volume), so that a restart keeps it. It is also
    written to `shared_path`, in the volume that the supervision's agent reads: the agent
    takes it from there, and the administrator writes no token. The token may read the
    metrics and nothing else."""
    token = given
    if not token:
        try:
            with open(state_path, encoding="utf-8") as f:
                token = f.read().strip()
        except OSError:
            token = ""
    if not token:
        token = secrets.token_hex(32)
        fd = os.open(state_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(token + "\n")
    directory = os.path.dirname(shared_path) or "."
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=".hub-token-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(token + "\n")
    # The agent runs under another account of another container: it must read the file.
    os.chmod(tmp, 0o644)
    os.replace(tmp, shared_path)
    return token


def session_label():
    """A random label for one instance's metrics: never the hub's name of the visitor."""
    return secrets.token_hex(8)


# The rights of a visitor on its own user (filter !user): the list of JupyterHub 5.3.0's
# "self" (jupyterhub/scopes.py), without tokens, read:tokens, users:shares,
# read:users:shares and read:shares. With tokens, a visitor would make a token that
# passes no browser check; with the rights of sharing, it would give its instance to
# another account.
VISITOR_SCOPES = [
    scope + "!user"
    for scope in (
        "read:users",
        "read:users:name",
        "read:users:groups",
        "users:activity",
        "read:users:activity",
        "servers",
        "delete:servers",
        "read:servers",
        "access:servers",
    )
]
