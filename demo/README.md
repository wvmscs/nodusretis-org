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
  the instance after a few minutes. When every place is taken, a new visitor sees a
  « demo full » page.
- **While the instance starts**, a line above the jingle asks the visitor to wait
  (`starting_text` of the texts). The page plays the NodusRetis jingle once in full, then
  in a loop until the instance is there. An error stops it at once (« demo full », a failed
  start). Under the jingle, a link opens the release page, to install NodusRetis
  (`end_install_label`, `end_install_url` of the texts). When the
  browser refuses a sound the visitor has not asked for (Safari by default), the jingle
  plays without sound, with a button to turn the sound on.
- **The end of the visit**: 30 seconds before the end, the page warns the visitor. At the
  end, it thanks them and invites them to install NodusRetis on their own device or
  server. Only then is the instance deleted.
- **Each visitor's NodusRetis** is the one of the published release. Some settings are
  restricted, however.

## Operating

### Inputs

- The visitors' browsers, through the HTTPS front (Caddy). The front logs each request
  with the visitor's address (behind a proxy: `DEMO_TRUSTED_PROXIES`); Caddy writes the
  values of cookies and authorisations as `REDACTED`.
- Each visitor's instance is a B2 node of the published release: it reads the relays and
  lists of a B2 node, through the demo's Tor container only.
- The settings of `demo.env`, and the texts shown to the visitors (`texts/fr.txt`,
  `texts/en.txt`: one line per text, `name = text`), read at each page.

### Data kept and updates

| Data | Where | Kept |
| --- | --- | --- |
| A visitor's node (identity, messages, files) | The instance's memory file system (`DEMO_DATA_SIZE`, 64 MB) | Until the instance is removed: at most 2 × `DEMO_CULL_EVERY_SECONDS` (1 minute) after `DEMO_MAX_AGE_SECONDS` (15 minutes). |
| Logs (with the visitors' addresses) | Docker's logs of the containers | No limit set by the demo: their rotation is yours (Docker's log options, logrotate). |
| The instances' metrics list | Volume `demo-targets` | Rewritten at each start and stop of an instance. |
| Hub state (instances in use) | Volume `hub-state` (JupyterHub's base) | Updated at each start and removal. |
| HTTPS certificate | Volumes `caddy-data`, `caddy-config` | Renewed by Caddy. |
| Tor state | The Tor container's memory file system | Until the container restarts. |

### Metrics

- The hub's own metrics: `/hub/metrics` (JupyterHub), readable with the token
  `DEMO_HUB_METRICS_TOKEN` only.
- Each instance's node: `b2`'s metrics on `DEMO_B2_METRICS_LISTEN` (off when empty). The
  hub lists the running instances in `/run/demo-targets/instances.json` (Prometheus's
  file_sd format, label `session`: random, never the visitor's name).
- The supervision's agent reads both and sends them to the NodusRetis supervision.

### Checks at start and health

Each container checks its conditions at its start, and stops with a message that names
the one missing (`docker compose logs <service>`):

- the hub: its package versions, its pages, every text in each texts file (yours or the image's), the
  instances' image on the server, and `DEMO_MAX_INSTANCES` × `DEMO_MEM_LIMIT` within the
  server's memory;
- the entrance (Caddy): the legal notice, `texts/legal.txt`, written.

The hub has a Docker health check: `docker compose ps` shows it `unhealthy` when it does
not answer, when the idle culler, the demand culler or the session page does not run, or
when a text is missing. The entrance (Caddy) also: `unhealthy` when `texts/legal.txt` is
missing or empty.

### Manual

The man page [`docs/man/nodusretis-demo.md`](docs/man/nodusretis-demo.md), this README and
the comments of [`demo.env.example`](demo.env.example).

### Data management

- Retention: nothing a visitor does outlives their instance. An instance is removed after
  `DEMO_MAX_AGE_SECONDS` and the end message, or earlier when idle (`DEMO_IDLE_SECONDS`,
  shorter once the demo is `DEMO_BUSY_PERCENT` full); the check runs every
  `DEMO_CULL_EVERY_SECONDS`. If the culler does not run, an instance stops by itself one
  check later. No instance is stopped only to make room for a new visitor.
- The logs keep the visitors' addresses with no limit set by the demo: their rotation is
  yours.
- Purge: `docker compose --env-file demo.env down` stops everything; removing the volumes
  forgets the hub state and the certificate.
- Formats: the B2 node's own; JupyterHub's SQLite base; Caddy's files.

### Recommendations and estimates

From the settings, not measured yet:

- Memory: up to `DEMO_MAX_INSTANCES` × `DEMO_MEM_LIMIT` (50 × 256 MB, about 13 GB) plus
  the hub, Tor and Caddy. The hub does not start when this is more than the server's
  memory: lower `DEMO_MAX_INSTANCES` on a small server.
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

To update the demo, simply run `bash install.sh` again. The texts shown to the visitors
are in `~/.config/nodusretis-demo/texts/`: yours to change, kept at each update.

### What changes at an update

At each update, the demo's `compose.yaml` is replaced by the new version's (in the new
hub image, at `/srv/demo/compose.yaml`); your `demo.env` and your texts are kept. What
else to change, by version:

Images of December 2026, second update (jingle, link to install, line « please wait »,
15 minutes):

- Required, if you have your own texts: the line `starting_text` in each of your files
  (`fr.txt`, `en.txt`). Copy it from the files of the image (`/srv/jupyterhub/texts/`).
  Without it, the hub does not start and names the missing text.
- The time of a visit is 15 minutes by default. If your `demo.env` sets
  `DEMO_MAX_AGE_SECONDS`, it keeps your value.

Images of 7 December 2026 (end of the visit, « demo full » page, start checks, metrics):

- Required: your legal notice, written in `legal.txt` of the texts folder (`texts/`
  beside `compose.yaml`, or `DEMO_TEXTS`), shown at `/legal-notice` and linked from the
  entrance. Without it, the entrance (caddy) does not start and says so.
- `DEMO_LEGAL_NOTICE` is no longer read: remove it from `demo.env`.
- `demo.env`: `DEMO_MAX_INSTANCES` × `DEMO_MEM_LIMIT` must fit in the server's memory;
  otherwise the hub does not start and gives both values.
- Behind NGINX, so that the logs keep the visitor's address and not NGINX's:
  `DEMO_TRUSTED_PROXIES` (NGINX's address) in `demo.env`, and
  `proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;` in NGINX's file.
- Optional: your own texts (`fr.txt`, `en.txt`, in `texts/` beside `compose.yaml` or in
  `DEMO_TEXTS`; without them, the texts of the image; Docker then creates an empty
  `texts/` at the first start, which changes nothing), and the metrics
  (`DEMO_B2_METRICS_LISTEN`, `DEMO_HUB_METRICS_TOKEN`; empty: none).

### Install it without the script

In the account that will run the demo:

```bash
# Docker 29.10.1, rootless, and its compose plugin 5.8.1: versions fixed, each file
# checked against its published SHA-256.
a="$(uname -m)"
d="https://download.docker.com/linux/static/stable/$a"
c="https://github.com/docker/compose/releases/download/v5.8.1/docker-compose-linux-$a"
tmp="$(mktemp -d)"
for f in "$d/docker-29.10.1.tgz" "$d/docker-rootless-extras-29.10.1.tgz" "$c"; do
  (cd "$tmp" && curl -fsSLO "$f" && curl -fsSL "$f.sha256" | sha256sum -c)
done
mkdir -p ~/bin ~/.docker/cli-plugins
tar -xzf "$tmp/docker-29.10.1.tgz" -C ~/bin --strip-components=1
tar -xzf "$tmp/docker-rootless-extras-29.10.1.tgz" -C ~/bin --strip-components=1
install -m 0755 "$tmp/docker-compose-linux-$a" ~/.docker/cli-plugins/docker-compose
export PATH="$HOME/bin:$PATH"
dockerd-rootless-setuptool.sh install
export DOCKER_HOST="unix:///run/user/$(id -u)/docker.sock"

# The demo's files and settings, taken from the hub image of the version you install:
# the files and the images always go together. latest, or a release's tag.
v=latest
hub="ghcr.io/wvmscs/nodusretis-demo-hub:$v"
docker pull "$hub"
docker run --rm "$hub" cat /srv/demo/compose.yaml > compose.yaml
docker run --rm "$hub" cat /srv/demo/demo.env.example > demo.env
mkdir -p texts
docker run --rm "$hub" cat /srv/demo/texts/fr.txt > texts/fr.txt
docker run --rm "$hub" cat /srv/demo/texts/en.txt > texts/en.txt
nano texts/legal.txt   # your legal notice (publisher, host...), shown at /legal-notice
chmod 600 demo.env
sed -i -e "s|^DEMO_VERSION=.*|DEMO_VERSION=$v|" \
  -e "s|^DEMO_HOST=.*|DEMO_HOST=demo.yourdomain.org|" \
  -e "s|^DEMO_REPORT_CONTACT=.*|DEMO_REPORT_CONTACT=abuse@yourdomain.org|" \
  -e "s|^DEMO_ENV_FILE=.*|DEMO_ENV_FILE=$PWD/demo.env|" \
  -e "s|^DOCKER_SOCK=.*|DOCKER_SOCK=/run/user/$(id -u)/docker.sock|" demo.env

# Start
docker compose --env-file demo.env up -d

# Keep it running after logout
sudo loginctl enable-linger "$USER"
```

The texts shown to the visitors are in `texts/fr.txt` and `texts/en.txt`: change them
as you wish, without a restart. A text removed while the demo runs: `docker compose ps`
shows the hub `unhealthy`, and `docker inspect` gives the reason.

Update, with the version in `DEMO_VERSION` (`latest`, or the new release's tag):

```sh
v=latest
sed -i -e "s|^DEMO_VERSION=.*|DEMO_VERSION=$v|" demo.env
hub="ghcr.io/wvmscs/nodusretis-demo-hub:$v"
docker pull "$hub"
docker run --rm "$hub" cat /srv/demo/compose.yaml > compose.yaml
docker compose --env-file demo.env pull
docker compose --env-file demo.env up -d
```

`compose.yaml` comes from the hub image that `docker compose pull` then uses: the files
and the images are of the same version. Your `demo.env` and your texts are kept. A
setting or a text added by the new version: the container concerned does not start and
names it (`docker compose --env-file demo.env logs hub caddy`); add it, from
`docker run --rm "$hub" cat /srv/demo/demo.env.example` or `/srv/demo/texts/`.

### Behind an NGINX proxy

Use this when NGINX, on another computer, receives ports 80 and 443 of the demo's name.
NGINX ends HTTPS with its own certificate and passes the requests to the demo, in HTTP.
The demo then has no certificate of its own.

In the examples below, the name is `demo.yourdomain.org`, it points to the NGINX
computer, which has the address `192.0.2.20`, and the demo's computer has the address
`192.0.2.10`.

**1. On the demo's computer**, in the account of the demo, in the folder of `demo.env`:

```sh
sed -i -e "/^DEMO_SCHEME=/d" -e "/^DEMO_TRUSTED_PROXIES=/d" \
  -e "s|^DEMO_HTTP_PORT=.*|DEMO_HTTP_PORT=8080|" \
  -e "s|^DEMO_HTTPS_PORT=.*|DEMO_HTTPS_PORT=8443|" demo.env
echo "DEMO_SCHEME=http" >> demo.env
# The NGINX computer's address: the demo then logs the visitor's address, not NGINX's.
echo "DEMO_TRUSTED_PROXIES=192.0.2.20" >> demo.env
docker compose --env-file demo.env up -d
```

With the script, the settings file is `~/.config/nodusretis-demo/demo.env`: run the same
`sed` and `echo` on it, then `bash install.sh`.

The demo now answers in HTTP on port 8080, and only for its name. Let only the NGINX
computer reach this port.

**2. On the NGINX computer** (Debian or Ubuntu), as administrator:

```sh
apt install nginx certbot python3-certbot-nginx

# The demo's name, and the demo's computer with its port.
host=demo.yourdomain.org
demo=192.0.2.10:8080

# The certificate of the name, renewed by certbot.
certbot certonly --nginx -d "$host"

curl -fsSL -o /etc/nginx/conf.d/nodusretis-demo.conf \
  https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/demo/nginx/nodusretis-demo.conf
sed -i -e "s|demo.example.org|$host|g" -e "s|192.0.2.10:8080|$demo|" \
  /etc/nginx/conf.d/nodusretis-demo.conf

nginx -t && systemctl reload nginx
```

The file [`nginx/nodusretis-demo.conf`](nginx/nodusretis-demo.conf), commented:

- port 80: the certificate's checks, and the visitors sent to HTTPS;
- port 443: HTTPS with the certificate of `certbot`, then the requests passed to the demo
  with the name kept (the demo accepts only its own name);
- no buffering and a timeout of one hour: the page receives its messages on a connection
  kept open;
- up to 10 MB per request: the files a visitor sends (`DEMO_MAX_UPLOAD_MB`, 8 MB by
  default);
- the visitor's address passed in `X-Forwarded-For`, logged by the demo; no access log in
  NGINX itself.

**Result.** `nginx -t` prints `test is successful`. `curl -I http://demo.yourdomain.org/`
answers `301` towards `https://`. https://demo.yourdomain.org/ opens the demo's entrance
page, with the certificate of the NGINX computer.
