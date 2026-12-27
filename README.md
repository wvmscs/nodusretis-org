<!--
SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
SPDX-License-Identifier: GPL-3.0-or-later
-->

# NodusRetis

French version: [`README.fr.md`](README.fr.md).

NodusRetis is a messaging system with no central server, fully distributed: no account,
group discussions, discussions around a place, private messages.

This repository holds what NodusRetis publishes: the installers, the web demo, the
images of the servers and the server lists.

## Applications installers

The NodusRetis installers are on the
[latest release](https://github.com/wvmscs/nodusretis-org/releases/latest).
How to check them: [`VERIFY.md`](VERIFY.md).

## Web demo

Try NodusRetis in your web browser, with nothing to install: what the demo shows, how it
is organised and how to install it are in [`demo/README.md`](demo/README.md). Behind an
NGINX proxy that ends HTTPS: [`demo/README.md`, "Behind an NGINX proxy"](demo/README.md#behind-an-nginx-proxy).

The demo is made of four images on ghcr.io:

| Image | What it is |
| --- | --- |
| [`nodusretis-demo`](https://github.com/wvmscs/nodusretis-org/pkgs/container/nodusretis-demo) | One visitor's NodusRetis |
| [`nodusretis-demo-caddy`](https://github.com/wvmscs/nodusretis-org/pkgs/container/nodusretis-demo-caddy) | The HTTPS entrance (Caddy) |
| [`nodusretis-demo-hub`](https://github.com/wvmscs/nodusretis-org/pkgs/container/nodusretis-demo-hub) | The hub that starts one NodusRetis per visitor (JupyterHub) |
| [`nodusretis-demo-tor`](https://github.com/wvmscs/nodusretis-org/pkgs/container/nodusretis-demo-tor) | The Tor client shared by the visitors |

Each image is built for `linux/amd64` and `linux/arm64`. To fetch one:
`docker pull ghcr.io/wvmscs/<image>:latest`.

## Servers (Nostr & Blossom)

A Nostr relay and a Blossom server for NodusRetis, with Docker Compose:
[`servers/README.md`](servers/README.md).

The two servers are images on ghcr.io:

| Image | What it is |
| --- | --- |
| [`nodusretis-relay`](https://github.com/wvmscs/nodusretis-org/pkgs/container/nodusretis-relay) | Nostr relay (nostr-rs-relay with the additions of NodusRetis) |
| [`nodusretis-blossom`](https://github.com/wvmscs/nodusretis-org/pkgs/container/nodusretis-blossom) | Blossom server (blossom2-rs): the files of the NodusRetis nodes, encrypted |

Each image is built for `linux/amd64` and `linux/arm64`. To fetch one:
`docker pull ghcr.io/wvmscs/<image>:latest`.

## Update lists

The NodusRetis nodes read these lists once a day.

They are made each day by [geo-lists](https://github.com/wvmscs/nodus-geo-lists), the NodusRetis tool that tests the relays and sorts the lists.
A node keeps its last valid copy and uses it when it cannot read the lists.

### `geohash/`: relays of the location channels

| File | Contents |
| --- | --- |
| `ios.csv`, `android.csv` | The relay lists of the bitchat apps (iOS and Android), without the relays that refuse NodusRetis |
| `manifest.json` | The lists: source, SHA-256, date of the last change, relays published and left out |

The relays are tested each day, a seventh of the list at a time. A relay that refuses
NodusRetis is left out of the published lists.

### `lists/`: recommended lists, signed

Each file holds one Nostr event, written in JSON: the same object that a relay stores.
The list is in the tags of the event: for example, one `relay` tag for each relay. The
`sig` field is the signature of the whole event by the key of the lists. Thus a copy
read from GitHub and a copy read from a relay are checked the same way, and nobody can
change a list without the key.

A node uses a list only if the signature is valid and the list is newer than its copy. An administrator can
keep their own list instead (except for the location channels).

| File | Event | Contents |
| --- | --- | --- |
| `b2-relays.json` | NIP-51 relay set (kind 30002) | Relays of the links between NodusRetis nodes |
| `dm-relays.json` | NIP-51 relay set (kind 30002) | Relays of the private messages with the bitchat apps |
| `server-relays.json` | NIP-51 relay set (kind 30002) | Relays of a new permanent group (NIP-29): primary, then backup |
| `blossom-servers.json` | BUD-03 server list (kind 10063) | Blossom servers for the files too large for the links |
| `geohash.json` | NIP-94 file metadata (kind 1063) | SHA-256 of `geohash/manifest.json`: signs the relays of the location channels |

Public key of the lists (`B2_LISTS_KEY` of the nodes):
`032b1ce9aa4d29dfa9f05339d740ed076a14ae57167666cff7525e05a86d9ec8`.
The signed lists, except `geohash.json`, are also published on the project's relays
(relay001 and relay002.nodusretis.org).
