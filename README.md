<!--
SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
SPDX-License-Identifier: GPL-3.0-or-later
-->

# NodusRetis

French version: [`README.fr.md`](README.fr.md).

NodusRetis is a messaging system with no central server, fully distributed: no account,
group discussions, discussions around a place, private messages.

This repository holds what NodusRetis publishes: the installers, the web demo and the
images of the servers.

## Installers

The NodusRetis installers are on the
[latest release](https://github.com/wvmscs/nodusretis-org/releases/latest).
How to check them: [`VERIFY.md`](VERIFY.md).

## Images on ghcr.io

Each image is built for `linux/amd64` and `linux/arm64`.

| Image | What it is | Guide |
| --- | --- | --- |
| [`nodusretis-demo`](https://github.com/wvmscs/nodusretis-org/pkgs/container/nodusretis-demo) | Web demo: one visitor's NodusRetis | [`demo/README.md`](demo/README.md) |
| [`nodusretis-demo-caddy`](https://github.com/wvmscs/nodusretis-org/pkgs/container/nodusretis-demo-caddy) | Web demo: the HTTPS entrance (Caddy) | [`demo/README.md`](demo/README.md) |
| [`nodusretis-demo-hub`](https://github.com/wvmscs/nodusretis-org/pkgs/container/nodusretis-demo-hub) | Web demo: the hub that starts one NodusRetis per visitor (JupyterHub) | [`demo/README.md`](demo/README.md) |
| [`nodusretis-demo-tor`](https://github.com/wvmscs/nodusretis-org/pkgs/container/nodusretis-demo-tor) | Web demo: the Tor client shared by the visitors | [`demo/README.md`](demo/README.md) |
| [`nodusretis-relay`](https://github.com/wvmscs/nodusretis-org/pkgs/container/nodusretis-relay) | Nostr relay (nostr-rs-relay with the additions of NodusRetis) | [`servers/README.md`](servers/README.md) |
| [`nodusretis-blossom`](https://github.com/wvmscs/nodusretis-org/pkgs/container/nodusretis-blossom) | Blossom server (blossom2-rs): the files of the NodusRetis nodes, encrypted | [`servers/README.md`](servers/README.md) |

To fetch an image: `docker pull ghcr.io/wvmscs/<image>:latest`.

## Web demo

Try NodusRetis in your web browser, with nothing to install: what the demo shows, how it
is organised and how to install it are in [`demo/README.md`](demo/README.md).

## Servers

A Nostr relay and a Blossom server for NodusRetis, with Docker Compose:
[`servers/README.md`](servers/README.md).
