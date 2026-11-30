<!--
SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
SPDX-License-Identifier: GPL-3.0-or-later
-->

# Public web demo of NodusRetis

Every visitor gets an instance of their own: a B2 node (`b2 run`) and its page
(`b2 web`), in a container, with an identity made when it starts. JupyterHub receives the
visitors, keeps the total limit and removes the instances nobody uses. Everything runs in
**rootless Docker** (the `demo` account's own Docker daemon; never a Docker running as
root), with docker compose. The demo shows the latest published release: its `b2` and its web page, taken from
the release's `NodusRetis-linux.sh`, nothing compiled.

## How it fits together

```
visitor ──HTTPS──▶ caddy (Let's Encrypt) ──▶ hub (JupyterHub)
                                                │ starts / removes, through the
                                                │ account's rootless docker.sock
                                                ▼
                         demo-internal (no route to the Internet)
                         ├─ instance: jhsingle-native-proxy → b2 web + b2 run
                         ├─ instance: …
                         └─ tor (DEMO_TOR_IP:9050) ──▶ Tor ──▶ our relays
```

| Part | Where | What it does |
| --- | --- | --- |
| `compose.yaml` | `docker compose` | the three lasting services (`tor`, `hub`, `caddy`) and the two networks |
| `Dockerfile` | images `nodusretis-demo` and `nodusretis-demo-caddy` | takes `b2` and the page from a release's `NodusRetis-linux.sh` (SHA-256 in `SHA256SUMS.asc`, its signature by [`signer.pub.asc`](../signer.pub.asc), and each file's own signature), for amd64 and arm64 |
| `Caddyfile` | service `caddy` | HTTPS, its own certificate; the entrance page, the page's files (`/assets/…`, the same for all instances), the hub; visitors' addresses left out of the log |
| `hub/` | service `hub` | JupyterHub: temporary account at the first visit (cookie), `DEMO_MAX_INSTANCES` instances at most, one container per visitor (DockerSpawner), each removed `DEMO_MAX_AGE_SECONDS` after it started (5 minutes by default, used or not) or earlier when idle (idle culler), and `demand_culler.py` (shorter delay when the demo fills up) |
| `instance/` | one container per visitor | `start.sh`: `b2 init` (a new identity), `b2 run` (no BLE, no direct transport: our relays through Tor only), `b2 web --demo --base-path <prefix>`; jhsingle-native-proxy lets in only the visitor the hub gave the instance to |
| `tor/` | service `tor` | the one Tor client of all instances (`B2_TOR_SOCKS`), one circuit set per instance |
| `entrance/` | service `caddy`, at `/` | the entrance page: what the demo is, terms of use, report address, « Enter » |
| `stop-instance.sh` | the `demo` account | stops the instance of a reported fingerprint |
| `demo.env.example` | `~/.config/nodusretis-demo/demo.env` | every setting: name, image, limits, delays, relays, networks; no secret |
| `install.sh` | the demo's account | the installer, never as root: rootless Docker if missing, then the images from ghcr.io; installs and updates |
| [`../.github/workflows/demo-images.yml`](../.github/workflows/demo-images.yml) | GitHub Actions of this repository | at each published release, builds the four images for amd64 and arm64 and pushes them to ghcr.io (`<tag>` and `latest`) |

What the demo changes in `b2 web` (`--demo`): the settings that would make the server
reach other relays, or reach them without Tor, are refused; location channels (`geo:`,
shared with the bitchat apps' users) are refused unless `DEMO_LOCATION_CHANNELS=on`;
sending is paced (`DEMO_SEND_INTERVAL_MS`); files are limited (`DEMO_MAX_UPLOAD_MB`). The
visitor is admin of their own instance: a panic wipes it, and the next visit starts a new
one.

## The images

At each published release, the workflow `Demo images` of this public repository (a
GitHub-hosted runner, free for a public repository) builds and pushes to ghcr.io, for
amd64 and arm64:

| Image | From |
| --- | --- |
| `ghcr.io/wvmscs/nodusretis-demo` | the release's `b2` and page, JupyterHub's single-user side, `instance/start.sh` |
| `ghcr.io/wvmscs/nodusretis-demo-caddy` | Caddy, the `Caddyfile`, `entrance/` and the release's page files |
| `ghcr.io/wvmscs/nodusretis-demo-hub` | `hub/` |
| `ghcr.io/wvmscs/nodusretis-demo-tor` | `tor/` |

Each is tagged with the release's tag (`snapshot_0.32`…) and `latest`. To make them again
for a release: Actions, `Demo images`, Run workflow, with its tag (empty: the latest).

## Installing and updating

One script, never as root, in the account that runs the demo, in its own login (ssh,
not `su`, which gives no user session):

```sh
curl -fsSLO https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/demo/install.sh
bash install.sh --host demo.example.org --contact abuse@example.org
```

Without rootless Docker in the account, it installs it with Docker's own rootless
installer (`curl -fsSL https://get.docker.com/rootless | sh`; with Docker's packages
already there, their `dockerd-rootless-setuptool.sh`), then the compose plugin from
Docker's release (SHA-256 checked) in `~/.docker/cli-plugins`, and lingering
(`loginctl enable-linger`) so that the demo runs without a login and after a reboot. Then
it puts `compose.yaml` and `stop-instance.sh` in `~/.local/share/nodusretis-demo/current/`
and the settings in `~/.config/nodusretis-demo/demo.env`, pulls the images from ghcr.io,
runs `docker compose up -d` and waits for the hub to answer.

What the computer may lack, and how the installer handles it:

| Lacking | Then |
| --- | --- |
| `newuidmap` (package `uidmap`), the account's line in `/etc/subuid` | rootless Docker cannot start: the installer stops and says which |
| ports below 1024 for accounts (`net.ipv4.ip_unprivileged_port_start`) | the installer stops; either set `DEMO_HTTP_PORT` and `DEMO_HTTPS_PORT` in `demo.env` (e.g. 8080 and 8443, with 80 and 443 forwarded to them, since Let's Encrypt reaches the name on 80 and 443), or open the ports |
| the cpu controller in the account's cgroup | the instances run without a CPU limit (`DEMO_CPU_LIMIT` emptied), with their memory and process limits |

An update is the same command: it pulls the images of `DEMO_VERSION` (`latest` by
default, or a release's tag) and replaces the containers; `demo.env` is kept, a later
version's new settings are added with their default value, unused images are removed.
`--no-start` installs without starting, `--uninstall` stops the demo and removes its
files (keeping `demo.env`).

`restart: unless-stopped` and the lingering user service bring everything back after a
reboot. On a report: `nodusretis-demo-stop-instance <fingerprint>`, as `demo`.

## To check at the first installation

These points come from the tools' documentation and have not been tried yet on the
server: name resolution of `hub` on the internal network for the instances; the
delegation of the memory and CPU limits to the `demo` account (cgroups v2, systemd of
Debian 13); the hub's view of activity while a tab keeps the event stream open
(`DEMO_MAX_AGE_SECONDS` covers it in any case); the memory of one instance, which sets
`DEMO_MAX_INSTANCES`.

All instances share one Tor client, but not its circuits: Tor never lets two client
addresses share a circuit (`IsolateClientAddr`), and each instance has its own address on
`demo-internal`. Tor hides from the relays the server's address, not the visitor's, which
only Caddy sees (and does not log).

## Location channels, terms and reports

Location channels (`geo:`) are open by default (`DEMO_LOCATION_CHANNELS=on`), as in the
bitchat apps: a visitor reads and writes there like anyone who installs bitchat. What the
demo adds is handled, not forbidden:

- one instance cannot flood: sending is paced (`DEMO_SEND_INTERVAL_MS`) and the proof of
  work of location messages, which the bitchat apps expect, is locked;
- one instance does not take the others with it: separate Tor circuits (above);
- the operator's duty: the entrance page (`entrance/index.html`, served by Caddy at `/`)
  shows the terms of use and the report address `DEMO_REPORT_CONTACT` before the visitor
  enters; on a report, `stop-instance.sh <fingerprint>` stops the instance whose node
  has that fingerprint (the hub then sees its server gone), and nothing of its messages
  is kept. The terms are a draft, to be reviewed by someone competent.
