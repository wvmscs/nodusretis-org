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

In a folder of the server, with [`compose.yaml`](compose.yaml):

```sh
mkdir -p docker_data/db docker_data/blossom2
curl -fsSL -o docker_data/config.toml https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/servers/relay-config.example.toml
echo 'BLOSSOM2_PUBLIC_URL=https://blossom.example.org' > .env
docker compose run --rm --no-deps --user 0 --entrypoint chown blossom2 10001:10001 /data
docker compose up -d
```

`docker_data/config.toml`: the configuration of the relay. The example
[`relay-config.example.toml`](relay-config.example.toml) gives every setting, its default
value and its meaning; `[info]` names the relay.

Update: `docker compose pull && docker compose up -d`.

## Settings (`.env`)

| Variable | Default | Meaning |
| --- | --- | --- |
| `BLOSSOM2_PUBLIC_URL` | none (required) | Public address of the Blossom server, behind the HTTPS front |
| `RELAY_PORTS`, `BLOSSOM2_PORTS` | `40001:8080`, `40002:8000` | Where the machine publishes each service (Docker `ports`) |
| `RELAY_LISTEN`, `BLOSSOM2_LISTEN` | empty (`[network]` of `config.toml`, port 8080), `:8000` | Where each service listens in its container |
| `NIP29_RELAY_SECRET` | empty | Key of the relay for NIP-29 groups (64 hex characters) |
| `BLOSSOM2_TRUSTED_PROXY` | `*` | Addresses of the HTTPS front whose `X-Forwarded-For` is read |
| `RELAY_VERSION`, `BLOSSOM_VERSION` | `latest` | An image tag (a commit of the source) |

## Where a service listens

The administrator chooses: an IP address, a name, `:port` (every interface, IPv6 first),
`iface:eth0:port`, `unix:/path`, several separated by commas. A change applies without a
restart:

- relay: edit `[network] listen` in `docker_data/config.toml`, then
  `docker compose kill -s HUP nostr_relay`;
- Blossom: `docker compose exec blossom2 blossom2-rs listen <endpoints>`.

## The images

Each image is built for `linux/amd64` and `linux/arm64`, only from merged code, and
published with two tags: the source commit and `latest`.
