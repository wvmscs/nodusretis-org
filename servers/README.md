<!--
SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
SPDX-License-Identifier: GPL-3.0-or-later
-->

# NodusRetis servers: Nostr relay and Blossom server

French version: [`README.fr.md`](README.fr.md).

Two images on ghcr.io:

| Image | Service |
| --- | --- |
| `ghcr.io/wvmscs/nodusretis-relay` | Nostr relay (nostr-rs-relay with the additions of NodusRetis) |
| `ghcr.io/wvmscs/nodusretis-blossom` | Blossom server (blossom2-rs): the files of the NodusRetis nodes, encrypted |

The server only pulls the images. Nothing is cloned or compiled there.

## Install

In an empty folder of the server:

```sh
curl -fsSLO https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/servers/compose.yaml
mkdir -p nostr-relay/data blossom2/data
curl -fsSL -o nostr-relay/config.toml https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/servers/relay-config.example.toml
curl -fsSL -o blossom2/config.env https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/servers/blossom2-config.example.env
```

Result:

```
<root>/
├── compose.yaml
├── nostr-relay/
│   ├── config.toml
│   └── data/
└── blossom2/
    ├── config.env
    └── data/
```

| File | Contents |
| --- | --- |
| `nostr-relay/config.toml` | configuration of the relay |
| `nostr-relay/data/` | database of the relay |
| `blossom2/config.env` | configuration of the Blossom server |
| `blossom2/data/` | files and register of the Blossom server |

Each example gives every setting, its default value and its meaning. In
`nostr-relay/config.toml`, `[info]` names the relay. In `blossom2/config.env`,
`BLOSSOM2_PUBLIC_URL` and `BLOSSOM2_TRUSTED_PROXY` give the public address and the proxy.

Start:

```sh
docker compose up -d
```

Result: `docker compose ps` shows `nostr_relay` and `blossom2` with the status `Up`.

The machine publishes the relay on port 40001 and Blossom on port 40002. The users reach
them through `wss://` and `https://`: put an HTTPS proxy in front of these ports, and give
its addresses in `trusted_proxy` (relay) and `BLOSSOM2_TRUSTED_PROXY` (Blossom).

Update: `docker compose pull && docker compose up -d`.

IPv6: `compose.yaml` declares IPv6 on the network of the containers (`enable_ipv6`).
The first update after this change recreates that network: run `docker compose down`,
then `docker compose up -d`.

Docker without root (rootless) only: the containers reach IPv6 addresses only when
RootlessKit routes IPv6, with the network driver `slirp4netns` (version 0.4.0 or later,
installed by the administrator of the machine). RootlessKit calls this option
experimental
([RootlessKit, network](https://github.com/rootless-containers/rootlesskit/blob/master/docs/network.md)).

1. Create `~/.config/systemd/user/docker.service.d/override.conf`, the settings of the
   user's `docker` service:

   ```ini
   [Service]
   Environment="DOCKERD_ROOTLESS_ROOTLESSKIT_NET=slirp4netns"
   Environment="DOCKERD_ROOTLESS_ROOTLESSKIT_FLAGS=--ipv6"
   ```

2. Restart Docker. The containers stop; start them again:

   ```sh
   systemctl --user daemon-reload && systemctl --user restart docker
   docker compose up -d
   ```

Result: `pgrep -a rootlesskit` shows `--net=slirp4netns` and `--ipv6`.

Two more points for Docker without root:

- With the network driver `pasta` and the port driver `implicit` (the default when
  `slirp4netns` is not installed), Docker does not keep the address of a `ports` line:
  a port published on `[::1]` or `127.0.0.1` is listened on every IPv4 interface
  ([RootlessKit, port drivers](https://github.com/rootless-containers/rootlesskit/blob/master/docs/port.md):
  "This may expose ports that were not intended to be reachable from the host").
  Before you publish a port on the loopback only, use `slirp4netns` as above. Then
  check with `ss -ltn` that the machine listens on `127.0.0.1` or `[::1]` only for this
  port.
- The relay and the Blossom server read the address of the HTTPS proxy
  (`trusted_proxy`, `BLOSSOM2_TRUSTED_PROXY`). With `slirp4netns`, they see this address
  only when Docker's userland proxy is off (RootlessKit 3.0 or later): put
  `{"userland-proxy": false}` in `~/.config/docker/daemon.json`, then
  `systemctl --user restart docker` and `docker compose up -d`. The kernel module
  `br_netfilter` can also be necessary; loading it is a task of the administrator of the
  machine ([Docker, rootless mode, troubleshooting](https://docs.docker.com/engine/security/rootless/troubleshoot/)).
  Expected result: the logs of the relay show the address of the proxy, not the address
  of the Docker gateway.

## Settings of compose.yaml (optional `.env`)

`<root>/.env` is a text file in the folder of `compose.yaml`, one line `NAME=value` per
setting. Docker Compose reads it by itself at each `docker compose` command run in
`<root>`. Its name starts with a dot: `ls -a` shows it. Without it, the defaults below
apply; `cat >> .env` or `echo … >> .env` creates it.

| Variable | Default | Meaning |
| --- | --- | --- |
| `RELAY_PORTS`, `BLOSSOM2_PORTS` | `40001:8080`, `40002:8000` | Where the machine publishes each service (Docker `ports`) |
| `RELAY_LISTEN` | empty (`[network]` of `nostr-relay/config.toml`) | Where the relay listens in its container |
| `NIP29_RELAY_SECRET` | empty: made at the first start, kept in `nostr-relay/data/nip29.key` | Key of the relay for NIP-29 groups (nsec or 64 hex characters) |
| `RELAY_VERSION`, `BLOSSOM_VERSION` | `latest` | The tag of the image: `latest`, or a commit of the source to stay on that version |
| `LOG_MAX_SIZE`, `LOG_MAX_FILES` | `10m`, `5` | Logs of each service kept by Docker: size of one file, number of files (50 MB per service by default). Applied by `docker compose up -d` |

## Where a service listens

The administrator chooses: an IP address, a name, `:port` (every interface, IPv6 first),
`iface:eth0:port`, `unix:/path`, several separated by commas. A change applies without a
restart:

- relay: edit `[network] listen` in `nostr-relay/config.toml`, then
  `docker compose kill -s HUP nostr_relay`;
- Blossom: `docker compose exec blossom2 blossom2-rs listen <endpoints>`.

## Metrics

Off by default. To give them, next to `compose.yaml`:

```sh
curl -fsSLO https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/servers/compose.metrics.yaml
echo 'COMPOSE_FILE=compose.yaml:compose.metrics.yaml' >> .env
docker compose up -d
curl -s http://127.0.0.1:40003/metrics | head -3
curl -s http://127.0.0.1:40004/metrics | head -3
```

| Variable (`.env`) | Default | Meaning |
| --- | --- | --- |
| `RELAY_METRICS_PORTS` | `40003:9100` | Where the machine publishes the metrics of the relay |
| `BLOSSOM2_METRICS_PORTS` | `40004:9100` | Where the machine publishes the metrics of Blossom |

The metrics are listed in `relay-config.example.toml` (`metrics_listen`) and in
`blossom2-config.example.env` (`BLOSSOM2_METRICS_LISTEN`).

## TURN server of the calls (optional)

The TURN server relays the sound of a call between two people when they cannot reach
each other directly (NAT, firewall), or when a user does not want to show their IP
address to the other person. The sound stays encrypted end to end: the server cannot
read it. The server is coturn, from its official image.

Next to `compose.yaml`:

```sh
curl -fsSLO https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/servers/compose.turn.yaml
mkdir -p coturn
curl -fsSL -o coturn/turnserver.conf https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/servers/turnserver.example.conf
```

In `.env`, add `compose.turn.yaml` to `COMPOSE_FILE` (for example
`COMPOSE_FILE=compose.yaml:compose.turn.yaml`), and give the user name and the password:

```sh
TURN_USER=nodusretis
TURN_PASSWORD=<a long random word>
```

The NodusRetis apps receive this user name and this password with the address of the
server: they are not a secret. The limits of `coturn/turnserver.conf` (`total-quota`,
`max-bps`, `bps-capacity`) keep the use of the server in bounds.

Open in the firewall of the machine: port 3478 (UDP and TCP), and the UDP ports from
`min-port` to `max-port` of `coturn/turnserver.conf`. When the machine is behind a NAT,
give its public address in `external-ip`.

Start: `docker compose up -d`. Result: `docker compose ps` shows `coturn` with the status
`Up`, and `docker compose logs coturn` shows `listener opened on` for each address.

| File or variable | Contents |
| --- | --- |
| `coturn/turnserver.conf` | where the server listens (`listening-ip`, `listening-port`), its ports, its limits, its security; each setting is explained in the file |
| `TURN_USER`, `TURN_PASSWORD` (`.env`) | the user name and the password of the apps; required |
| `TURN_VERSION` (`.env`) | the tag of the coturn image; default `latest` |

The server uses the network of the machine (`network_mode: host`). A change of
`coturn/turnserver.conf` applies at `docker compose up -d coturn`.

## Call server of the group calls (optional)

The image `ghcr.io/wvmscs/nodusretis-call-auth` is not published yet. Until it is,
`docker compose up -d` with `compose.call.yaml` stops on an error: the image cannot be
downloaded.

The call server copies the voice of each participant of a group call to the other
participants. In a closed channel, the apps encrypt the voice: the server cannot hear it.
It has four services:

- `call_router`: the MoQ router (image `moqdev/moq-relay`). The apps connect to it on
  port 4443: UDP (QUIC) and TCP (WebSocket). It holds its own TLS certificate.
- `call_checker`: the token checker (image `moqdev/moq`). The router asks it for each
  session, through a Unix socket. It publishes no port.
- `call_auth`: the access service (image `ghcr.io/wvmscs/nodusretis-call-auth`). An app
  sends it a NIP-98 event; it answers with a token for the router, valid 600 s.
- `call_tls`: copies the certificate for the account of the router, then stops.

The router and the token checker run without root.

The call server takes IPv6 and IPv4. It needs Docker Engine 27.0 or later: this version
gives an IPv6 subnet to the network of the call server. On a machine whose system has no
IPv6 at all, set in `.env`: `CALL_IPV6=false` and `CALL_LISTEN=0.0.0.0:4443`.

Next to `compose.yaml`:

```sh
curl -fsSLO https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/servers/compose.call.yaml
mkdir -p call/tls
printf 'CALL_AUTH_PRIVATE_KEY=%s\n' "$(docker run --rm moqdev/moq:0.22.4 auth generate \
  --algorithm ES256 --out /dev/stdout --public /dev/stderr 2>call/public.jwk)" >> .env
chmod 600 .env
```

- `call/public.jwk` is the public key of the tokens. The token checker reads it. Check:
  `cat call/public.jwk` shows one line of letters, digits, `-` and `_` only.
- `CALL_AUTH_PRIVATE_KEY` in `.env` is the private key of the tokens: a secret. The
  access service reads it. `chmod 600 .env`: only you read it.
- Put the certificate of the name of the call server in `call/tls/fullchain.pem`, and its
  private key in `call/tls/privkey.pem`. After a renewal of the certificate:
  `docker compose up -d --force-recreate call_tls call_router`.

In `.env`, add `compose.call.yaml` to `COMPOSE_FILE` (for example
`COMPOSE_FILE=compose.yaml:compose.call.yaml`). Without a relay on the machine:
`COMPOSE_FILE=compose.call.yaml`.

Give the name of the call server an `AAAA` record (IPv6) and, if the machine has one, an
`A` record (IPv4). Open in the firewall of the machine: port 4443, UDP and TCP, in IPv6
and in IPv4. Put the HTTPS proxy in front
of port 40005 (the access service), for example at `https://call.example.org/auth`.
The proxy keeps the `Host` header of the request: the access service compares it with
the address signed in the NIP-98 event. In `.env`, give the address of the proxy as the
access service sees it, in `CALL_AUTH_TRUSTED_PROXY`: the service then reads the address
of each client in `X-Forwarded-For`, and limits each client to 20 requests per minute.
`docker compose logs call_auth` shows this address (`"ip"`) for each request.

Start: `docker compose up -d`. Result: `docker compose ps` shows `call_router`,
`call_checker` and `call_auth` with the status `Up`, and
`curl -s http://127.0.0.1:40005/health` answers `{"status":"ok"}`.

The users give the two addresses to their node, in this form: router, then access service.

```sh
b2 set group-call-servers https://call.example.org:4443,https://call.example.org/auth
```

| File or variable | Contents |
| --- | --- |
| `call/public.jwk` | the public key of the tokens |
| `call/tls/fullchain.pem`, `call/tls/privkey.pem` | the certificate of the call server and its private key |
| `CALL_AUTH_PRIVATE_KEY` (`.env`) | the private key of the tokens; required |
| `CALL_PORTS_UDP`, `CALL_PORTS_TCP` (`.env`) | where the machine publishes the router; default `4443:4443/udp`, `4443:4443/tcp` |
| `CALL_LISTEN` (`.env`) | where the router listens in its container; default `[::]:4443` (IPv6 and IPv4) |
| `CALL_IPV6` (`.env`) | `false`: the network of the call server has no IPv6, for a system without IPv6; default `true` |
| `CALL_AUTH_PORTS` (`.env`) | where the machine publishes the access service; default `40005:8080` |
| `CALL_AUTH_HOST`, `CALL_AUTH_PORT` (`.env`) | where the access service listens in its container (one address or name, or several separated by commas); default: IPv6 and IPv4 (`::`), or IPv4 only (`0.0.0.0`) when the container has no IPv6, and `8080` |
| `CALL_AUTH_TRUSTED_PROXY` (`.env`) | the address of the HTTPS proxy, as the access service sees it; several separated by commas; empty (default): the access service counts the requests per address of the connection |
| `CALL_AUTH_ORIGINS` (`.env`) | the web origins that can ask for a token, separated by commas; default: none |
| `CALL_AUTH_VERSION` (`.env`) | the tag of the image of the access service: `latest` (default), or a commit of the source to stay on that version |

## Call server without Docker (optional)

The package is not published yet: until it is, NodusRetis gives it to the operator.

The same call server, for a Linux x86_64 server without Docker. It runs in an ordinary
account (for example `call`) as three user services (`systemd --user`). Nothing is
installed or run as root. The system needs glibc 2.28 or later: `ldd --version` shows
it.

| File | Contents |
| --- | --- |
| `nodusretis-call-<version>-linux-x86_64.tar.gz` | the package: the router (`moq-relay`), the token checker (`moq`), the access service (`nodusretis-call-auth`, Node.js inside), the user services and the model of the settings |
| `SHA256SUMS` | the sum of the package |
| `~/.config/b2/call.env` | the settings of the three services |
| `~/.config/b2/call/private.env` | the private key of the tokens: a secret, readable by the account only; only the access service reads it |
| `~/.config/b2/call/public.jwk` | the public key of the tokens; the token checker reads it |
| `~/.config/b2/call/tls/fullchain.pem`, `~/.config/b2/call/tls/privkey.pem` | the certificate of the name of the router, and its private key |

All the steps are in the account. Log in to the account directly (`ssh`), not with `su`:
the user services need the session of the account.

| Step | Command | Result |
| --- | --- | --- |
| 1. Check | In the folder of the two files: `sha256sum -c SHA256SUMS` | `OK` |
| 2. Extract | `tar -xzf nodusretis-call-<version>-linux-x86_64.tar.gz -C ~/.local` | `~/.local/bin/moq-relay --version` shows `0.22.3` |
| 3. Settings and keys | See the commands below | `~/.config/b2/call/private.env` has one line `CALL_AUTH_PRIVATE_KEY=` with a value |
| 4. Certificate | See « Step 4 » below | `~/.config/b2/call/tls/` holds `fullchain.pem` and `privkey.pem` |
| 5. Proxy | Set the HTTPS proxy (see below). Leave `CALL_AUTH_TRUSTED_PROXY` empty for now | — |
| 6. Start | `systemctl --user daemon-reload` then `systemctl --user enable --now nodusretis-call-checker nodusretis-call-router nodusretis-call-auth` | `systemctl --user status 'nodusretis-call-*'`: three services `active (running)`; with the default settings, `curl -s http://[::1]:40005/health` answers `{"status":"ok"}` |
| 7. Without an open session | `loginctl enable-linger call` (by the account itself if the system allows it, else by the administrator of the server; once) | `loginctl show-user call -p Linger` shows `Linger=yes`; the services run after a reboot |
| 8. Address of the proxy | From another computer: check 1 below. Then `journalctl --user -u nodusretis-call-auth -n 3`: the line `auth_failed` gives the address of the proxy, as the access service sees it, in `"ip"`. Write it in `~/.config/b2/call.env`: `CALL_AUTH_TRUSTED_PROXY=` that address. Then `systemctl --user restart nodusretis-call-auth` | check 3 below |

Step 3:

```sh
mkdir -p ~/.config/b2/call/tls
install -m 600 ~/.local/share/doc/nodusretis-call/call.env ~/.config/b2/call.env
(umask 077 && printf 'CALL_AUTH_PRIVATE_KEY=%s\n' "$(~/.local/bin/moq auth generate --algorithm ES256 \
  --out /dev/stdout --public ~/.config/b2/call/public.jwk)" > ~/.config/b2/call/private.env)
```

The private key goes from `moq auth generate` to the file through the shell only: it is
never an argument of a command.

Step 4: the certificate of the router's name. The router reads
`~/.config/b2/call/tls/fullchain.pem` and `~/.config/b2/call/tls/privkey.pem`. It reads a
renewed certificate again, without a restart. Choose one of the two ways below.

**With the HTTP challenge (port 80, as root).** Port 80, TCP, must reach this machine at
the address of the router's name (IPv6 for an `AAAA` record) and be free on it, at the
first request and at each renewal. Replace `ACCOUNT` with the account of the call server
and `NAME` with the router's name.

1. In the account: `mkdir -p ~/.config/b2/call/tls && chmod 700 ~/.config/b2/call/tls`
2. As root: `apt install certbot`
3. As root, the copy script `/usr/local/sbin/call-cert.sh` (mode 755). `D` is in the home folder of the account: change `/home/ACCOUNT` if that folder is elsewhere.

```sh
#!/bin/sh
set -e
D=/home/ACCOUNT/.config/b2/call/tls
install -o ACCOUNT -g ACCOUNT -m 644 "$RENEWED_LINEAGE/fullchain.pem" "$D/fullchain.pem"
install -o ACCOUNT -g ACCOUNT -m 600 "$RENEWED_LINEAGE/privkey.pem" "$D/privkey.pem"
```

4. As root: `certbot certonly --standalone -d NAME --deploy-hook /usr/local/sbin/call-cert.sh`
5. Result: in the account, `ls -l ~/.config/b2/call/tls` shows the two files of `ACCOUNT`;
   `certbot renew --dry-run` succeeds; `systemctl list-timers | grep certbot` shows
   `certbot.timer`, which renews the certificate.

**With the DNS challenge (no root, no port 80).** The administrator installs `certbot` and,
when it exists, the certbot module of the DNS host (for example
`python3-certbot-dns-ovh`). Then, in the account:

```sh
mkdir -p ~/.config/letsencrypt ~/.local/state/letsencrypt
certbot certonly --config-dir ~/.config/letsencrypt --work-dir ~/.local/state/letsencrypt \
  --logs-dir ~/.local/state/letsencrypt --preferred-challenges dns --manual -d NAME \
  --deploy-hook 'install -m 644 "$RENEWED_LINEAGE/fullchain.pem" ~/.config/b2/call/tls/fullchain.pem && install -m 600 "$RENEWED_LINEAGE/privkey.pem" ~/.config/b2/call/tls/privkey.pem'
```

`--manual` shows a `TXT` record `_acme-challenge.NAME`: create it in the DNS, then press
Enter. With a module of the DNS host, replace `--manual` with the options of the module.
For OVH (`python3-certbot-dns-ovh`): `--dns-ovh --dns-ovh-credentials ~/.config/letsencrypt/ovh.ini`.
Create the keys at `https://eu.api.ovh.com/createToken/` with these rights (one domain):
`GET /domain/zone/`, then `GET`, `PUT`, `POST` and `DELETE` on `/domain/zone/<domain>/*`.
`~/.config/letsencrypt/ovh.ini` (mode 600) holds `dns_ovh_endpoint = ovh-eu`,
`dns_ovh_application_key`, `dns_ovh_application_secret` and `dns_ovh_consumer_key`. These
keys can change the DNS zone: keep them like a password. Renewal is then automatic with
this line in `crontab -e` of the account:

```
17 3,15 * * * certbot renew -q --config-dir ~/.config/letsencrypt --work-dir ~/.local/state/letsencrypt --logs-dir ~/.local/state/letsencrypt
```

With `--manual`, each renewal asks for a new `TXT` record.

The name of the router has an `AAAA` record (IPv6). An app without IPv6 cannot join the
router. Open in the firewall of the machine: port 4443, UDP and TCP, in IPv6 (and in
IPv4 if the router has an `A` record); port 40005, TCP, for the HTTPS proxy only.

The HTTPS proxy sends `https://<name>/auth` to `http://<this machine>:40005/auth`. It keeps
the path `/auth` and the `Host` header of the request: the access service compares them
with the address signed in the NIP-98 event. The name of the access service can be the
name of another server, for example the one of a relay. A proxy that comes in IPv4 is
seen with its IPv4 address. The address that the access service sees can differ from the
public address of the proxy, for example behind a NAT: step 8 reads it.
`journalctl --user -u nodusretis-call-auth` shows the address of the client (`"ip"`) for
each request.

Checks at the end of the installation, from another computer. Replace `ACCESS` with the
name of the access service and `ROUTER` with the name of the router.

| Check | Command | Result |
| --- | --- | --- |
| 1. Access service through the proxy | `curl -si -X POST https://ACCESS/auth` | status `401` and `{"error":"Missing Authorization header"}` |
| 2. Router in IPv6, with its certificate | `curl -6 -s https://ROUTER:4443/health` | `ok` |
| 3. Address of the client | Check 1 again, then `journalctl --user -u nodusretis-call-auth -n 3` on this machine | the line `auth_failed` gives in `"ip"` the address of the computer of check 1, not the address of the proxy |

The users give the two addresses to their node, in this form: router, then access service.

```sh
b2 set group-call-servers https://call.example.org:4443,https://relay.example.org/auth
```

The settings are in `~/.config/b2/call.env`. A line that starts with `#` shows the default
value. After a change: `systemctl --user restart nodusretis-call-router
nodusretis-call-checker nodusretis-call-auth`.

| Variable | Contents |
| --- | --- |
| `CALL_AUTH_PRIVATE_KEY` (`~/.config/b2/call/private.env`) | the private key of the tokens; required |
| `CALL_LISTEN` | where the router listens, UDP and TCP; default `[::]:4443` (IPv6 and IPv4) |
| `CALL_TLS_CERT`, `CALL_TLS_KEY` | the certificate and its key; default in `~/.config/b2/call/tls/` |
| `CALL_PUBLIC_KEY` | the public key of the tokens; default `~/.config/b2/call/public.jwk` |
| `CALL_CHECKER_SOCKET` | the Unix socket of the token checker; default `nodusretis-call/checker.sock` in the folder of the account under `/run/user` |
| `CALL_AUTH_HOST`, `CALL_AUTH_PORT` | where the access service listens (one address or name, or several separated by commas); default IPv6 and IPv4 (`::`), and `40005` |
| `CALL_AUTH_TRUSTED_PROXY` | the address of the HTTPS proxy, as the access service sees it (step 8); several separated by commas; empty (default): the access service counts the requests per address of the connection |
| `CALL_AUTH_ORIGINS` | the web origins that can ask for a token, separated by commas; default: none |

Messages: `journalctl --user -u nodusretis-call-router` (and `-checker`, `-auth`). Update:
steps 1 and 2 with the new package, then `systemctl --user daemon-reload` and the restart
above. Removal: `systemctl --user disable --now` the three services, then delete the files
of the package in `~/.local` (`tar -tzf` of the package lists them) and `~/.config/b2/call.env`, `~/.config/b2/call/`.

## Supervision agent (optional)

For an operator who agreed with NodusRetis to share the state of their servers. The agent
sends only the metrics of a closed list: no address, no key, no user. It opens no port.
You receive a token and an address from NodusRetis.

### Install

In `<root>`, the folder of `compose.yaml`:

```sh
cd <root>
curl -fsSLO https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/servers/compose.agent.yaml
mkdir -p metrics-agent
curl -fsSL -o metrics-agent/agent.toml https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/servers/agent.example.toml
touch .env && chmod 600 .env
sed -i '/^COMPOSE_FILE=/d; /^NODUS_METRICS_TOKEN=/d' .env
cat >> .env <<'END'
COMPOSE_FILE=compose.yaml:compose.agent.yaml
NODUS_METRICS_TOKEN=<the token you received>
END
```

- `chmod 600`: `<root>/.env` now holds the token; only the owner of the file may read it.
- `sed` removes an earlier `COMPOSE_FILE` or `NODUS_METRICS_TOKEN` line, so that each
  setting has one line only.
- If you also use « Metrics » above (ports of the machine), the `COMPOSE_FILE` line is
  `COMPOSE_FILE=compose.yaml:compose.metrics.yaml:compose.agent.yaml`. Without it:
  `COMPOSE_FILE=compose.yaml:compose.agent.yaml`. The agent needs only
  `compose.agent.yaml`: it reads the services inside Docker.

Result: `<root>/compose.agent.yaml`, `<root>/metrics-agent/agent.toml`, and `<root>/.env`
with these two lines.

In `<root>/metrics-agent/agent.toml`: `instance` (the name of the server) and `[send] url`
(the address you received). Each `[[target]]` reads one service of `<root>/compose.yaml`
by its name (`nostr_relay`, `blossom2`): remove the one you do not run. Then, in `<root>`:

```sh
docker compose up -d
docker compose run --rm metrics_agent nodus-metrics-agent show --config /etc/nm/agent.toml
docker compose logs metrics_agent
```

`up -d` starts the relay and Blossom again with their metrics, and starts the agent.
`/etc/nm/agent.toml` is `<root>/metrics-agent/agent.toml` seen from inside the container.

Result: `show` prints exactly what leaves the server, with `up{…} 1` for each service; the
log says `started`, with no `not read` and no `sending failed`.

### Version

`compose.agent.yaml` names the image of the agent by a fixed version
(`METRICS_AGENT_VERSION`, default: the version that `agent.example.toml` of this
repository is written for). An update of this repository changes both together: take the
two files again, then `docker compose pull && docker compose up -d`. Keep your
`<root>/metrics-agent/agent.toml`; compare it with the new `agent.example.toml`.

### Stop

```sh
cd <root>
sed -i 's/^COMPOSE_FILE=.*/COMPOSE_FILE=compose.yaml/; /^NODUS_METRICS_TOKEN=/d' .env
docker compose up -d --remove-orphans
rm -rf metrics-agent compose.agent.yaml
```

With « Metrics » above, the line is `COMPOSE_FILE=compose.yaml:compose.metrics.yaml`.
Then tell NodusRetis: they remove your token from the supervision.

| Variable (`<root>/.env`) | Default | Meaning |
| --- | --- | --- |
| `NODUS_METRICS_TOKEN` | none (required) | The token you received |
| `METRICS_AGENT_VERSION` | the version in `compose.agent.yaml` | An image tag of `ghcr.io/wvmscs/nodus-metrics` |
| `RELAY_METRICS_LISTEN`, `BLOSSOM2_METRICS_LISTEN` | `:9100` | Where the services give their metrics in their container |

## Credits

- The relay is based on [nostr-rs-relay](https://git.sr.ht/~gheartsfield/nostr-rs-relay),
  by Greg Heartsfield (MIT licence). `relay-config.example.toml` comes from its
  `config.toml` (licence: [`LICENSE.nostr-rs-relay`](LICENSE.nostr-rs-relay)).
- The Blossom server (blossom2-rs) uses
  [blossom-rs](https://github.com/MonumentalSystems/blossom-rs) (MIT licence).

## The images

Each image is built for `linux/amd64` and `linux/arm64`. It has two tags: `latest`, the
newest version, and the commit of its source, a fixed version. To stay on a version or
go back to one, give its commit in `RELAY_VERSION` or `BLOSSOM_VERSION`.
