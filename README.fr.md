<!--
SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
SPDX-License-Identifier: GPL-3.0-or-later
-->

# NodusRetis

Version anglaise : [`README.md`](README.md).

NodusRetis est une messagerie sans serveur central, entièrement distribuée : pas de
compte, discussions de groupe, discussions autour d'un lieu, messages privés.

Ce dépôt contient ce que NodusRetis publie : les installeurs, la démo web, les images
des serveurs et les listes de serveurs.

## Installeurs des applications

Les installeurs de NodusRetis sont dans la
[dernière release](https://github.com/wvmscs/nodusretis-org/releases/latest).
Comment les vérifier : [`VERIFY.md`](VERIFY.md).

## Démo web

Essayez NodusRetis dans votre navigateur, sans rien installer : ce que montre la démo,
son organisation et son installation sont dans [`demo/README.fr.md`](demo/README.fr.md).
Derrière un proxy NGINX qui termine HTTPS : [`demo/README.fr.md`, « Derrière un proxy NGINX »](demo/README.fr.md#derrière-un-proxy-nginx).

La démo est faite de quatre images sur ghcr.io :

| Image | Ce que c'est |
| --- | --- |
| [`nodusretis-demo`](https://github.com/wvmscs/nodusretis-org/pkgs/container/nodusretis-demo) | Le NodusRetis d'un visiteur |
| [`nodusretis-demo-caddy`](https://github.com/wvmscs/nodusretis-org/pkgs/container/nodusretis-demo-caddy) | L'entrée HTTPS (Caddy) |
| [`nodusretis-demo-hub`](https://github.com/wvmscs/nodusretis-org/pkgs/container/nodusretis-demo-hub) | L'accueil qui lance un NodusRetis par visiteur (JupyterHub) |
| [`nodusretis-demo-tor`](https://github.com/wvmscs/nodusretis-org/pkgs/container/nodusretis-demo-tor) | Le client Tor partagé par les visiteurs |

Chaque image est fabriquée pour `linux/amd64` et `linux/arm64`. Pour en récupérer une :
`docker pull ghcr.io/wvmscs/<image>:latest`.

## Serveurs (Nostr et Blossom)

Un relais Nostr et un serveur Blossom pour NodusRetis, avec Docker Compose :
[`servers/README.fr.md`](servers/README.fr.md).

Les deux serveurs sont des images sur ghcr.io :

| Image | Ce que c'est |
| --- | --- |
| [`nodusretis-relay`](https://github.com/wvmscs/nodusretis-org/pkgs/container/nodusretis-relay) | Relais Nostr (nostr-rs-relay avec les ajouts de NodusRetis) |
| [`nodusretis-blossom`](https://github.com/wvmscs/nodusretis-org/pkgs/container/nodusretis-blossom) | Serveur Blossom (blossom2-rs) : les fichiers des nœuds NodusRetis, chiffrés |

Chaque image est fabriquée pour `linux/amd64` et `linux/arm64`. Pour en récupérer une :
`docker pull ghcr.io/wvmscs/<image>:latest`.

## Listes de mise à jour

Les nœuds NodusRetis lisent ces listes une fois par jour.

Elles sont fabriquées chaque jour par [geo-lists](https://github.com/wvmscs/nodus-geo-lists), l'outil de NodusRetis qui essaie les relais et trie les listes.
Un nœud garde sa dernière copie valide et s'en sert quand il ne peut pas lire les listes.

### `geohash/` : relais des canaux de lieu

| Fichier | Contenu |
| --- | --- |
| `ios.csv`, `android.csv` | Les listes de relais des applis bitchat (iOS et Android), sans les relais qui refusent NodusRetis |
| `manifest.json` | Les listes : source, SHA-256, date du dernier changement, relais publiés et retirés |

Les relais sont testés chaque jour, un septième de la liste à la fois. Un relais qui refuse
NodusRetis est retiré des listes publiées.

### `lists/` : listes recommandées, signées

Chaque fichier contient un événement Nostr, écrit en JSON : le même objet que celui
qu'un relais conserve. La liste est dans les étiquettes (tags) de l'événement : par
exemple, une étiquette `relay` par relais. Le champ `sig` est la signature de tout
l'événement par la clé des listes. Ainsi, une copie lue sur GitHub et une copie lue sur
un relais se vérifient de la même façon, et personne ne peut changer une liste sans la clé.

Un nœud n'utilise une liste que si la signature est valide et si la liste est plus récente
que sa copie. Un administrateur peut garder sa propre liste à la place (sauf pour les
canaux de lieu).

| Fichier | Événement | Contenu |
| --- | --- | --- |
| `b2-relays.json` | NIP-51 relay set (kind 30002) | Relais des liens entre nœuds NodusRetis |
| `dm-relays.json` | NIP-51 relay set (kind 30002) | Relais des messages privés avec les applis bitchat |
| `server-relays.json` | NIP-51 relay set (kind 30002) | Relais d'un nouveau groupe permanent (NIP-29) : principal, puis secours |
| `blossom-servers.json` | BUD-03 server list (kind 10063) | Serveurs Blossom pour les fichiers trop grands pour les liens |
| `geohash.json` | NIP-94 file metadata (kind 1063) | SHA-256 de `geohash/manifest.json` : signe les relais des canaux de lieu |

Clé publique des listes (`B2_LISTS_KEY` des nœuds) :
`032b1ce9aa4d29dfa9f05339d740ed076a14ae57167666cff7525e05a86d9ec8`.
Les listes signées, sauf `geohash.json`, sont aussi publiées sur les relais du projet
(relay001 et relay002.nodusretis.org).
