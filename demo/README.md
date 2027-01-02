<!--
SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
SPDX-License-Identifier: GPL-3.0-or-later
-->

# NodusRetis web demo

French version: [`README.fr.md`](README.fr.md).

Try NodusRetis in your web browser, with nothing to install. Each visitor gets their own
NodusRetis for a few minutes.

The site is private: access is by invitation only (see "Access by invitation").

## What the demo shows

NodusRetis is a messaging system with no central server, fully distributed:

- **No account in NodusRetis.** NodusRetis asks for no name, phone number or e-mail
  address. When you come in, your NodusRetis gets a new identity, yours alone. (The
  private demo site itself asks invited persons to sign in: see "Access by invitation".)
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

- **An entrance page** says that the site is private, presents the demo, its terms of use
  and the address to report a message. The entrance page, `/assets/*` (the files of the
  published page) and `/legal-notice` are open to everyone; every other page asks for a
  sign-in.
- **Access by invitation**: an invited person opens their invitation link, signs in with a
  sign-in provider, and their browser is authorised. The next times, « Enter » opens the
  demo directly in that browser.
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
  server. Only then is the instance deleted. The account stays: a new visit starts only
  from « Enter » on the entrance page; a reload of the page after the end shows the end.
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
| Invited persons: name, validated e-mail address, provider and its account identifier, invitation used | Volume `hub-state`, `demo-auth.sqlite` | Until the administrator removes the account. |
| Authorised browsers: SHA-256 digest of their identifier, first and last use | Volume `hub-state`, `demo-auth.sqlite` | Until 30 days after the end of their authorisation. |
| Invitations: SHA-256 digest of the code, comment, end, uses | Volume `hub-state`, `demo-auth.sqlite` | Kept (the administrator's history). |
| HTTPS certificate | Volumes `caddy-data`, `caddy-config` | Renewed by Caddy. |
| Tor state | The Tor container's memory file system | Until the container restarts. |

### Metrics

- The supervision's agent: the service `agent` of `compose.yaml`. It reads the two
  sources below, keeps only a closed list, and sends it to the NodusRetis supervision. It
  needs one setting: `DEMO_METRICS_TOKEN` in `demo.env`, the sending key that the
  supervision gives. Without it, the agent sends nothing, and the demo runs as before.
- The hub's own metrics: `/hub/metrics` (JupyterHub), readable with a token only:
  `DEMO_HUB_METRICS_TOKEN`, or else a token that the hub makes, keeps in its state volume
  and gives to the agent (`hub-token` in the volume `demo-targets`).
- Each instance's node: `b2`'s metrics on `DEMO_B2_METRICS_LISTEN`, on the instances'
  network only (`:9100` when `DEMO_METRICS_TOKEN` is set, else off). The hub lists the
  running instances in `/run/demo-targets/instances.json` (Prometheus's file_sd format,
  label `session`: random, never the visitor's name).

### Checks at start and health

Each container checks its conditions at its start, and stops with a message that names
the one missing (`docker compose logs <service>`):

- the hub: its package versions, its pages, every text in each texts file (yours or the image's), the
  instances' image on the server, and `DEMO_MAX_INSTANCES` × `DEMO_MEM_LIMIT` within the
  server's memory;
- the hub, for the private site: `DEMO_COOKIE_SECRET` (64 hexadecimal digits), at least
  one sign-in provider, and the limits of invitations and browsers within their ceilings;
- the entrance (Caddy): the legal notice, `texts/legal.html` or `texts/legal.txt`, written.

The hub has a Docker health check: `docker compose ps` shows it `unhealthy` when it does
not answer, when the idle culler, the demand culler or the session page does not run, or
when a text is missing. The entrance (Caddy) also: `unhealthy` when the legal notice is
missing or empty.

### Manual

The man page [`docs/man/nodusretis-demo.md`](docs/man/nodusretis-demo.md), this README and
the comments of [`demo.env.example`](demo.env.example).

### Data management

- Retention: nothing a visitor does in NodusRetis outlives their instance. An instance is removed after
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

## Access by invitation

The whole site is closed, except the entrance page, `/assets/*` and `/legal-notice`. A
person enters with an invitation, a sign-in provider and an authorised browser.

### Sign-in providers

Set at least one provider in `demo.env`. Each provider asks for an application that you
register with it, with this return address: `https://<DEMO_HOST>/hub/oauth_callback`
(or `<DEMO_PUBLIC_URL>/hub/oauth_callback`).

- **Google**: Google Cloud console, "APIs & Services", "Credentials", an OAuth client ID
  of type "Web application", with the return address above. Settings
  `DEMO_OAUTH_GOOGLE_ID`, `DEMO_OAUTH_GOOGLE_SECRET`. Google gives a validated address.
- **GitHub**: "Settings", "Developer settings", "OAuth Apps", "New OAuth App", with the
  return address above as "Authorization callback URL". Settings `DEMO_OAUTH_GITHUB_ID`,
  `DEMO_OAUTH_GITHUB_SECRET`. The demo takes the primary address of the account, when it
  is verified.
- **Apple**: Apple Developer account, "Certificates, Identifiers & Profiles": a Services
  ID with "Sign in with Apple" and the return address above, and a key with "Sign in with
  Apple". Settings `DEMO_OAUTH_APPLE_ID` (the Services ID), `DEMO_OAUTH_APPLE_TEAM` (the
  team ID), `DEMO_OAUTH_APPLE_KEY_ID`, `DEMO_OAUTH_APPLE_KEY` (the `.p8` file in base64 on
  one line: `base64 -w0 AuthKey_XXX.p8`). Apple gives the name only at the first sign-in,
  and the address may be an Apple relay address.

The secrets of `demo.env` stay in that file (0600). The demo keeps no token of a provider.

### Invitations and accounts

Commands, on the server, in the folder of `compose.yaml`:

```sh
docker compose --env-file ~/.config/nodusretis-demo/demo.env exec hub demo-admin invite "comment" [days]
docker compose --env-file ~/.config/nodusretis-demo/demo.env exec hub demo-admin link "comment" [days] [uses]
docker compose --env-file ~/.config/nodusretis-demo/demo.env exec hub demo-admin invitations
docker compose --env-file ~/.config/nodusretis-demo/demo.env exec hub demo-admin accounts
docker compose --env-file ~/.config/nodusretis-demo/demo.env exec hub demo-admin accounts --name <account> "name"
docker compose --env-file ~/.config/nodusretis-demo/demo.env exec hub demo-admin revoke invitation <n>
docker compose --env-file ~/.config/nodusretis-demo/demo.env exec hub demo-admin revoke browser <n>
docker compose --env-file ~/.config/nodusretis-demo/demo.env exec hub demo-admin remove <account>
docker compose --env-file ~/.config/nodusretis-demo/demo.env exec hub demo-admin remove --invitation <n>
```

- `invite` prints a one-use link (`DEMO_INVITE_DAYS`, 7 days by default, 30 at most).
- `link` prints a link with counted uses (`DEMO_LINK_DAYS`, 30 days, 365 at most;
  `DEMO_LINK_USES`, 10 uses, 100 at most).
- `revoke browser` ends a browser's authorisation and stops the account's instance within
  a few seconds. The account's other browsers stay authorised.
- `remove` removes the account, its browsers and its instance. `remove --invitation`
  removes every account that an invitation or a link made.
- No list shows a code: the demo keeps only its SHA-256 digest.

An authorised browser enters without a new sign-in until `DEMO_BROWSER_IDLE_DAYS` (90)
days without use, `DEMO_BROWSER_MAX_DAYS` (365) days after its authorisation, or a
revocation. An account has `DEMO_BROWSERS_PER_ACCOUNT` (5) browsers at most. A new browser
of a known account needs only the sign-in (`DEMO_NEW_BROWSER_NEEDS_INVITATION=no`) or a
new invitation (`yes`). The cookie of an authorised browser is enough to enter: a copied
cookie enters too, until a revocation.

## Install it

The demo runs on amd64 or arm64 Linux servers (a Raspberry Pi, for example).

You need a valid domain name (for example `demo.nodusretis.org`) pointed to this server.

In the account that will run the demo, type these two lines:

```sh
curl -fsSLO https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/demo/install.sh
bash install.sh --host demo.nodusretis.org --contact abuse@nodusretis.org
```

Before, write your legal notice (`~/.config/nodusretis-demo/texts/legal.html` or
`legal.txt`) and set at least one sign-in provider in
`~/.config/nodusretis-demo/demo.env` (see "Access by invitation"). The script makes
`DEMO_COOKIE_SECRET` once.

The demo then opens at https://demo.nodusretis.org/.

To update the demo, simply run `bash install.sh` again. The texts shown to the visitors
are in `~/.config/nodusretis-demo/texts/`: yours to change, kept at each update.

### What changes at an update

At each update, the demo's `compose.yaml` is replaced by the new version's (in the new
hub image, at `/srv/demo/compose.yaml`); your `demo.env` and your texts are kept. What
else to change, by version:

Seventh update (the end of a visit always wipes the node):

- The node of an instance writes its log to a file of the instance, and the instance
  copies it to the container's log. Before, the node wrote through the program that
  serves the visitor's page. This program stops first at the end of a visit: after it,
  the node could stop its own work, and `b2 panic` did not wipe it. Nothing changes on
  the server: no file, no setting.

Sixth update (a restart of the hub keeps the visits):

- A restart of the hub, or a new hub image, no longer ends the visits in progress. The
  hub stops no instance when it stops. Its database stays in the state volume
  (`hub-state`), so the new hub finds the running instances again. Nothing changes on
  the server: no file, no setting.
- The demo's metrics reach the NodusRetis supervision: new service `agent` in
  `compose.yaml` (section « Metrics »). To send them, add one line to `demo.env`:
  `DEMO_METRICS_TOKEN=<the sending key that the supervision gives>`. Without this line,
  nothing is sent and nothing else changes.

Images of December 2026, fifth update (the end of a visit releases everything):

- The entrance no longer answers « error 500 » when the hub is slow: the hub accepted the
  tokens of the session page only within 1 s of the visitor's last check. A visitor
  can no longer make an API token nor share its instance.
- At its end, each instance releases what its node holds: it leaves its servers (it
  deletes a server of which it is the last admin) and its channels, abandons the private
  messages not delivered, removes its favourites, refuses its private conversations (the
  correspondent is told). Then the node is wiped, and its lists of private relays are
  withdrawn. The messages already sent stay. Before it leaves, it writes a last message
  in each of its channels, except the public geohash channels (`geo:`): `DEMO_LEAVE_TEXT` (new setting, « a quitté la session » by
  default; empty: no message).
- An end takes up to `DEMO_END_SECONDS` (new setting, 120 by default, 140 at most). In
  `compose.yaml`, the hub has `stop_grace_period: 150s`, so that Tor runs until every
  instance has ended.
- Required, if your `demo.env` has the line `DEMO_LEAVE_SECONDS=3`: change it to
  `DEMO_LEAVE_SECONDS=90` (the new default). With 3 s, the wipe cuts the leaves. The hub
  refuses to start if `DEMO_LEAVE_SECONDS` is above `DEMO_END_SECONDS - 20`.

Images of December 2026, fourth update (a server for every instance):

- Optional: `B2_CHANNELS` also takes a server's invitation link
  (`nodusretis://server?…`). Each instance enters the server at its start and leaves it at
  its end.
- New setting, with its default value: `DEMO_LEAVE_SECONDS` (3), the time the instance
  has, at its end, to send its leave of each server.

Images of December 2026, third update (private site, access by invitation):

- Required: `DEMO_COOKIE_SECRET` in `demo.env`, 64 hexadecimal digits
  (`openssl rand -hex 32`). Without it, the hub does not start and says so.
- Required: at least one sign-in provider in `demo.env` (see "Access by invitation").
  Without it, the hub does not start and says so.
- Required, if you have your own texts: the lines `login_title`, `login_text`,
  `login_with`, `home_label`, `refused_title`, `invite_invalid`, `refused_invitation`,
  `refused_mail`, `refused_browsers`, `refused_generic` in each of your files (`fr.txt`,
  `en.txt`). Copy them from the files of the image (`/srv/jupyterhub/texts/`).
- Optional: the legal notice as a web page, `legal.html` beside `legal.txt` (it is used
  first). The entrance page is in the image: it says that the site is private.
- New settings, with their default values: `DEMO_PUBLIC_URL`, `DEMO_INVITE_DAYS`,
  `DEMO_LINK_DAYS`, `DEMO_LINK_USES`, `DEMO_BROWSER_IDLE_DAYS`, `DEMO_BROWSER_MAX_DAYS`,
  `DEMO_BROWSERS_PER_ACCOUNT`, `DEMO_NEW_BROWSER_NEEDS_INVITATION`.
- The accounts of earlier visitors stay in the hub's base. They cannot sign in: no
  provider identity is attached to them.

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
nano texts/legal.html  # your legal notice (or legal.txt), shown at /legal-notice
chmod 600 demo.env
sed -i -e "s|^DEMO_VERSION=.*|DEMO_VERSION=$v|" \
  -e "s|^DEMO_HOST=.*|DEMO_HOST=demo.yourdomain.org|" \
  -e "s|^DEMO_REPORT_CONTACT=.*|DEMO_REPORT_CONTACT=abuse@yourdomain.org|" \
  -e "s|^DEMO_ENV_FILE=.*|DEMO_ENV_FILE=$PWD/demo.env|" \
  -e "s|^DOCKER_SOCK=.*|DOCKER_SOCK=/run/user/$(id -u)/docker.sock|" demo.env
# The key that signs the cookies, made once (64 hexadecimal digits).
sed -i "s|^DEMO_COOKIE_SECRET=.*|DEMO_COOKIE_SECRET=$(od -An -N32 -tx1 /dev/urandom | tr -d ' \n')|" demo.env
nano demo.env   # at least one sign-in provider: see "Access by invitation"

# Start
docker compose --env-file demo.env up -d

# Keep it running after logout
sudo loginctl enable-linger "$USER"
```

The texts shown to the visitors are in `texts/fr.txt` and `texts/en.txt`: change them
as you wish, without a restart. A text removed while the demo runs: `docker compose ps`
shows the hub `unhealthy`, and `docker inspect` gives the reason.

Update, with the version in `DEMO_VERSION` (`latest`, the new release's tag, or `main-<commit>` for NodusRetis built from the main branch):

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
