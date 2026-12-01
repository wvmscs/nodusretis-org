<!--
SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
SPDX-License-Identifier: GPL-3.0-or-later
-->

# NodusRetis

Version anglaise : [`README.md`](README.md).

NodusRetis est une messagerie sans serveur central, entièrement distribuée : pas de
compte, discussions de groupe, discussions autour d'un lieu, messages privés.

Ce dépôt contient ce que NodusRetis publie : les installeurs, la démo web et les images
des serveurs.

## Installeurs

Les installeurs de NodusRetis sont dans la
[dernière release](https://github.com/wvmscs/nodusretis-org/releases/latest).
Comment les vérifier : [`VERIFY.md`](VERIFY.md).

## Images sur ghcr.io

Chaque image est fabriquée pour `linux/amd64` et `linux/arm64`.

| Image | Ce que c'est | Guide |
| --- | --- | --- |
| [`nodusretis-demo`](https://github.com/wvmscs/nodusretis-org/pkgs/container/nodusretis-demo) | Démo web : le NodusRetis d'un visiteur | [`demo/README.fr.md`](demo/README.fr.md) |
| [`nodusretis-demo-caddy`](https://github.com/wvmscs/nodusretis-org/pkgs/container/nodusretis-demo-caddy) | Démo web : l'entrée HTTPS (Caddy) | [`demo/README.fr.md`](demo/README.fr.md) |
| [`nodusretis-demo-hub`](https://github.com/wvmscs/nodusretis-org/pkgs/container/nodusretis-demo-hub) | Démo web : l'accueil qui lance un NodusRetis par visiteur (JupyterHub) | [`demo/README.fr.md`](demo/README.fr.md) |
| [`nodusretis-demo-tor`](https://github.com/wvmscs/nodusretis-org/pkgs/container/nodusretis-demo-tor) | Démo web : le client Tor partagé par les visiteurs | [`demo/README.fr.md`](demo/README.fr.md) |
| [`nodusretis-relay`](https://github.com/wvmscs/nodusretis-org/pkgs/container/nodusretis-relay) | Relais Nostr (nostr-rs-relay avec les ajouts de NodusRetis) | [`servers/README.fr.md`](servers/README.fr.md) |
| [`nodusretis-blossom`](https://github.com/wvmscs/nodusretis-org/pkgs/container/nodusretis-blossom) | Serveur Blossom (blossom2-rs) : les fichiers des nœuds NodusRetis, chiffrés | [`servers/README.fr.md`](servers/README.fr.md) |

Pour récupérer une image : `docker pull ghcr.io/wvmscs/<image>:latest`.

## Démo web

Essayez NodusRetis dans votre navigateur, sans rien installer : ce que montre la démo,
son organisation et son installation sont dans [`demo/README.fr.md`](demo/README.fr.md).

## Serveurs

Un relais Nostr et un serveur Blossom pour NodusRetis, avec Docker Compose :
[`servers/README.fr.md`](servers/README.fr.md).
