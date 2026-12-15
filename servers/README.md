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

## Settings of compose.yaml (optional `.env`)

| Variable | Default | Meaning |
| --- | --- | --- |
| `RELAY_PORTS`, `BLOSSOM2_PORTS` | `40001:8080`, `40002:8000` | Where the machine publishes each service (Docker `ports`) |
| `RELAY_LISTEN` | empty (`[network]` of `nostr-relay/config.toml`) | Where the relay listens in its container |
| `NIP29_RELAY_SECRET` | empty: made at the first start, kept in `nostr-relay/data/nip29.key` | Key of the relay for NIP-29 groups (nsec or 64 hex characters) |
| `RELAY_VERSION`, `BLOSSOM_VERSION` | `latest` | The tag of the image: `latest`, or a commit of the source to stay on that version |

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

## Supervision agent (optional)

For an operator who agreed with NodusRetis to share the state of their servers. The agent
sends only the metrics of a closed list: no address, no key, no user. It opens no port.
You receive a token and an address from NodusRetis.

Next to `compose.yaml`:

```sh
curl -fsSLO https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/servers/compose.agent.yaml
mkdir -p metrics-agent
curl -fsSL -o metrics-agent/agent.toml https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/servers/agent.example.toml
cat >> .env <<'END'
COMPOSE_FILE=compose.yaml:compose.agent.yaml
NODUS_METRICS_TOKEN=<the token you received>
END
```

In `metrics-agent/agent.toml`: `instance` (the name of the server) and `[send] url` (the
address you received). Then:

```sh
docker compose run --rm metrics_agent nodus-metrics-agent show --config /etc/nm/agent.toml
docker compose up -d
docker compose logs metrics_agent
```

Result: `show` prints exactly what leaves the server; the log says `started`, with no `not read` and no `sending failed`.
With `compose.metrics.yaml` too: `COMPOSE_FILE=compose.yaml:compose.metrics.yaml:compose.agent.yaml`.
Stop: remove `compose.agent.yaml` from `COMPOSE_FILE`, then `docker compose up -d --remove-orphans`.

| Variable (`.env`) | Default | Meaning |
| --- | --- | --- |
| `NODUS_METRICS_TOKEN` | none (required) | The token you received |
| `METRICS_AGENT_VERSION` | `latest` | An image tag |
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
