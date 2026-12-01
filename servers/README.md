<!--
SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
SPDX-License-Identifier: GPL-3.0-or-later
-->

# NodusRetis servers: Nostr relay and Blossom server

French version: [`README.fr.md`](README.fr.md).

Two images on ghcr.io:

| Image | Service |
| --- | --- |
| `ghcr.io/wvmscs/nodusretis-relay` | Nostr relay (nostr-rs-relay with the additions of B2) |
| `ghcr.io/wvmscs/nodusretis-blossom` | Blossom server (blossom2-rs): the files of the B2 nodes, encrypted |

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

Start (the first two lines give `nostr-relay/data` to the uid 1000 of the relay image and
`blossom2/data` to the uid 10001 of the Blossom image, once, without sudo):

```sh
docker compose run --rm --no-deps --user 0 --entrypoint chown nostr_relay 1000:1000 /usr/src/app/db
docker compose run --rm --no-deps --user 0 --entrypoint chown blossom2 10001:10001 /data
docker compose up -d
```

Update: `docker compose pull && docker compose up -d`.

## Settings of compose.yaml (optional `.env`)

| Variable | Default | Meaning |
| --- | --- | --- |
| `RELAY_PORTS`, `BLOSSOM2_PORTS` | `40001:8080`, `40002:8000` | Where the machine publishes each service (Docker `ports`) |
| `RELAY_LISTEN` | empty (`[network]` of `nostr-relay/config.toml`) | Where the relay listens in its container |
| `NIP29_RELAY_SECRET` | empty: made at the first start, kept in `nostr-relay/data/nip29.key` | Key of the relay for NIP-29 groups (nsec or 64 hex characters) |
| `RELAY_VERSION`, `BLOSSOM_VERSION` | `latest` | An image tag (a commit of the source) |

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

## Where a service listens

The administrator chooses: an IP address, a name, `:port` (every interface, IPv6 first),
`iface:eth0:port`, `unix:/path`, several separated by commas. A change applies without a
restart:

- relay: edit `[network] listen` in `nostr-relay/config.toml`, then
  `docker compose kill -s HUP nostr_relay`;
- Blossom: `docker compose exec blossom2 blossom2-rs listen <endpoints>`.

## Credits

- The relay is based on [nostr-rs-relay](https://git.sr.ht/~gheartsfield/nostr-rs-relay),
  by Greg Heartsfield (MIT licence). `relay-config.example.toml` comes from its
  `config.toml` (licence: [`LICENSE.nostr-rs-relay`](LICENSE.nostr-rs-relay)).
- The Blossom server (blossom2-rs) uses
  [blossom-rs](https://github.com/MonumentalSystems/blossom-rs) (MIT licence).

## The images

Each image is built for `linux/amd64` and `linux/arm64`, only from merged code, and
published with two tags: the source commit and `latest`.
