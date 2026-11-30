<!--
SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
SPDX-License-Identifier: GPL-3.0-or-later
-->

# NodusRetis servers: Nostr relay and Blossom server

French version: [`README.fr.md`](README.fr.md).

Two images on ghcr.io, made by the workflow `Server images` of this repository:

| Image | Service |
| --- | --- |
| `ghcr.io/wvmscs/nodusretis-relay` | Nostr relay (nostr-rs-relay with the additions of B2) |
| `ghcr.io/wvmscs/nodusretis-blossom` | Blossom server (blossom2-rs): the files of the B2 nodes, encrypted |

The server only pulls the images. Nothing is cloned or compiled there.

## Install

In a folder of the server, with [`compose.yaml`](compose.yaml):

```sh
mkdir -p docker_data/db docker_data/blossom2
sudo chown 10001 docker_data/blossom2          # the Blossom image runs as uid 10001
cp /path/to/your/config.toml docker_data/config.toml
echo 'BLOSSOM2_PUBLIC_URL=https://blossom.example.org' > .env
docker compose up -d
```

Update: `docker compose pull && docker compose up -d`.

## Settings (`.env`)

| Variable | Default | Meaning |
| --- | --- | --- |
| `BLOSSOM2_PUBLIC_URL` | none (required) | Public address of the Blossom server, behind the HTTPS front |
| `RELAY_PORTS`, `BLOSSOM2_PORTS` | `40001:8080`, `40002:8000` | Where the machine publishes each service (Docker `ports`) |
| `RELAY_LISTEN`, `BLOSSOM2_LISTEN` | `:8080`, `:8000` | Where each service listens in its container |
| `BLOSSOM2_TRUSTED_PROXY` | `*` | Addresses of the HTTPS front whose `X-Forwarded-For` is read |
| `RELAY_VERSION`, `BLOSSOM_VERSION` | `latest` | An image tag (a commit of the source) |

## Where a service listens

The administrator chooses: an IP address, a name, `:port` (every interface, IPv6 first),
`iface:eth0:port`, `unix:/path`, several separated by commas. A change applies without a
restart:

- relay: edit `[network] listen` in `docker_data/config.toml`, then
  `docker compose kill -s HUP nostr_relay`;
- Blossom: `docker compose exec blossom2 blossom2-rs listen <endpoints>`.

## Make the images

Actions, `Server images`, `Run workflow` (a commit or branch of the source). The source is
private: the workflow reads it with the secret `NODUS_CHALLENGES_TOKEN` (a fine-grained
token, Contents read-only on `wvmscs/nodus-challenges`).
