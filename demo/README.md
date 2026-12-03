<!--
SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
SPDX-License-Identifier: GPL-3.0-or-later
-->

# NodusRetis web demo

French version: [`README.fr.md`](README.fr.md).

Try NodusRetis in your web browser, with nothing to install. Each visitor gets their own
NodusRetis for a few minutes.

## What the demo shows

NodusRetis is a messaging system with no central server, fully distributed:

- **No account.** You are not asked for a name, a phone number or an e-mail address. When
  you come in, you get a new identity, yours alone.
- **Group discussions, public, private or by invitation**, with the other visitors and
  with the people who use the NodusRetis apps.
- **Public discussions around a place**, with the people who use the bitchat, Airhop,
  Agnostr, NodusRetis… apps near that place.
- **Private messages.** Only your correspondent can read them.

What the demo does not show:

- messages that go from one phone to another by Bluetooth, without the Internet. For
  that, you need the app on your smartphone;
- interactions with AI agents, through the built-in MCP server;
- the integration with the decentralised Matrix network (in development);
- small connected devices on Bluetooth, LoRa or Wi-Fi Direct, based on ESP32 or other
  microcontrollers.

## How the demo is organised

- **An entrance page** presents the demo, its terms of use and the address to report a
  message.
- **A reception** gives each visitor their own NodusRetis instance, limits the number of
  visitors at the same time so that each one has a good experience, then stops and deletes
  the instance after a few minutes.
- **Each visitor's NodusRetis** is the one of the published release. Some settings are
  restricted, however.

## Operating

### Inputs

- The visitors' browsers, through the HTTPS front (Caddy). The front keeps no visitor
  address in its log.
- Each visitor's instance is a B2 node of the published release: it reads the relays and
  lists of a B2 node, through the demo's Tor container only.
- The settings of `demo.env`.

### Data kept and updates

| Data | Where | Kept |
| --- | --- | --- |
| A visitor's node (identity, messages, files) | The instance's memory file system (`DEMO_DATA_SIZE`, 64 MB) | Until the instance is removed: `DEMO_MAX_AGE_SECONDS` (5 minutes) at most. |
| Hub state (instances in use) | Volume `hub-state` (JupyterHub's base) | Updated at each start and removal. |
| HTTPS certificate | Volumes `caddy-data`, `caddy-config` | Renewed by Caddy. |
| Tor state | The Tor container's memory file system | Until the container restarts. |

### Metrics

None set up yet. The logs of the containers (`docker compose logs`) show the starts and
removals of instances.

### Manual

This README and the comments of [`demo.env.example`](demo.env.example).

### Data management

- Retention: nothing a visitor does outlives their instance. An instance is removed after
  `DEMO_MAX_AGE_SECONDS`, or earlier when idle (`DEMO_IDLE_SECONDS`, shorter once the demo
  is `DEMO_BUSY_PERCENT` full); the check runs every `DEMO_CULL_EVERY_SECONDS`.
- Purge: `docker compose --env-file demo.env down` stops everything; removing the volumes
  forgets the hub state and the certificate.
- Formats: the B2 node's own; JupyterHub's SQLite base; Caddy's files.

### Recommendations and estimates

From the settings, not measured yet:

- Memory: up to `DEMO_MAX_INSTANCES` × `DEMO_MEM_LIMIT` (50 × 256 MB, about 13 GB) plus
  the hub, Tor and Caddy. Lower `DEMO_MAX_INSTANCES` on a small server.
- Processor: up to `DEMO_MAX_INSTANCES` × `DEMO_CPU_LIMIT` (50 × 0.5 = 25 processors) when
  every instance is busy; most of the time far less.
- Disk: the images, and some MB of volumes. The visitors' data stays in memory.
- Network: each instance's B2 traffic, through Tor, plus the page; uploads limited to
  `DEMO_MAX_UPLOAD_MB` per file.

## Install it

The demo runs on amd64 or arm64 Linux servers (a Raspberry Pi, for example).

You need a valid domain name (for example `demo.nodusretis.org`) pointed to this server.

In the account that will run the demo, type these two lines:

```sh
curl -fsSLO https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/demo/install.sh
bash install.sh --host demo.nodusretis.org --contact abuse@nodusretis.org
```

The demo then opens at https://demo.nodusretis.org/.

To update the demo, simply run the second line again.

### Install it without the script

In the account that will run the demo:

```bash
# Docker and its compose plugin
curl -fsSL https://get.docker.com/rootless | sh

export PATH="$HOME/bin:$PATH" DOCKER_HOST="unix:///run/user/$(id -u)/docker.sock"
mkdir -p ~/.docker/cli-plugins
curl -fsSL -o ~/.docker/cli-plugins/docker-compose \
  "https://github.com/docker/compose/releases/latest/download/docker-compose-linux-$(uname -m)"
chmod +x ~/.docker/cli-plugins/docker-compose


# The demo's files and settings
base=https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/demo
curl -fsSLO "$base/compose.yaml"
curl -fsSL -o demo.env "$base/demo.env.example"
sed -i -e "s|^DEMO_HOST=.*|DEMO_HOST=demo.yourdomain.org|" \
  -e "s|^DEMO_REPORT_CONTACT=.*|DEMO_REPORT_CONTACT=abuse@yourdomain.org|" \
  -e "s|^DEMO_ENV_FILE=.*|DEMO_ENV_FILE=$PWD/demo.env|" \
  -e "s|^DOCKER_SOCK=.*|DOCKER_SOCK=/run/user/$(id -u)/docker.sock|" demo.env

# Start
docker compose --env-file demo.env up -d

# Keep it running after logout
sudo loginctl enable-linger "$USER"
```

Update:

```sh
docker compose --env-file demo.env pull
docker pull ghcr.io/wvmscs/nodusretis-demo:latest
docker compose --env-file demo.env up -d
```

### Behind an NGINX proxy

Use this when another computer receives ports 80 and 443 of the demo's name, with NGINX.
NGINX passes the connections to the demo's computer. It does not decrypt them: the demo
keeps its own Let's Encrypt certificate.

The name (`demo.yourdomain.org`) points to the NGINX computer. In the examples below, the
demo's computer has the address `192.0.2.10`.

**1. On the demo's computer**, in `demo.env`, choose the ports of the demo. Ports above
1024 need no administrator:

```sh
sed -i -e "s|^DEMO_HTTP_PORT=.*|DEMO_HTTP_PORT=8080|" \
  -e "s|^DEMO_HTTPS_PORT=.*|DEMO_HTTPS_PORT=8443|" demo.env
docker compose --env-file demo.env up -d
```

With the script, the settings file is `~/.config/nodusretis-demo/demo.env`: change the two
lines, then run `bash install.sh` again.

Let the NGINX computer reach these two ports.

**2. On the NGINX computer** (Debian or Ubuntu), as administrator:

```sh
apt install nginx libnginx-mod-stream

# The demo's public name and the address of its computer.
host=demo.yourdomain.org
demo_ip=192.0.2.10

base=https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/demo/nginx
mkdir -p /etc/nginx/stream.d
curl -fsSL -o /etc/nginx/stream.d/nodusretis-demo.conf "$base/stream.conf"
curl -fsSL -o /etc/nginx/conf.d/nodusretis-demo.conf "$base/http.conf"
sed -i -e "s|demo.example.org|$host|" -e "s|192.0.2.10|$demo_ip|" \
  /etc/nginx/stream.d/nodusretis-demo.conf /etc/nginx/conf.d/nodusretis-demo.conf

# Once: the `stream` block, beside the `http` block.
echo 'stream { include /etc/nginx/stream.d/*.conf; }' >> /etc/nginx/nginx.conf

nginx -t && systemctl reload nginx
```

- [`nginx/stream.conf`](nginx/stream.conf), port 443: NGINX reads only the requested name
  and passes the encrypted connection to `192.0.2.10:8443`.
- [`nginx/http.conf`](nginx/http.conf), port 80: NGINX passes the requests to
  `192.0.2.10:8080`. The demo answers Let's Encrypt's checks there and sends visitors to
  HTTPS.

If this NGINX already serves other HTTPS sites, change their `listen 443 ssl;` to
`listen 127.0.0.1:8443 ssl;`. The names that are not the demo's go there.

**Result.** `nginx -t` prints `test is successful`. `curl -I http://demo.yourdomain.org/`
answers `308` towards `https://`. After a minute, https://demo.yourdomain.org/ opens the
demo's entrance page, with a Let's Encrypt certificate for `demo.yourdomain.org`.
