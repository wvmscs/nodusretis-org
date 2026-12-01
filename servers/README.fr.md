<!--
SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
SPDX-License-Identifier: GPL-3.0-or-later
-->

# Serveurs NodusRetis : relais Nostr et serveur Blossom

Version anglaise (référence) : [`README.md`](README.md).

Deux images sur ghcr.io :
`ghcr.io/wvmscs/nodusretis-relay` (relais Nostr) et `ghcr.io/wvmscs/nodusretis-blossom`
(serveur Blossom blossom2-rs). Le serveur télécharge seulement les images. Rien n'y est
cloné ni compilé.

## Installer

Dans un dossier vide du serveur :

```sh
curl -fsSLO https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/servers/compose.yaml
mkdir -p nostr-relay/data blossom2/data
curl -fsSL -o nostr-relay/config.toml https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/servers/relay-config.example.toml
curl -fsSL -o blossom2/config.env https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/servers/blossom2-config.example.env
```

Résultat :

```
<racine>/
├── compose.yaml
├── nostr-relay/
│   ├── config.toml
│   └── data/
└── blossom2/
    ├── config.env
    └── data/
```

| Fichier | Contenu |
| --- | --- |
| `nostr-relay/config.toml` | configuration du relais |
| `nostr-relay/data/` | base de données du relais |
| `blossom2/config.env` | configuration du serveur Blossom |
| `blossom2/data/` | fichiers et registre du serveur Blossom |

Chaque exemple donne tous les réglages, leur valeur par défaut et leur sens. Dans
`nostr-relay/config.toml`, `[info]` nomme le relais. Dans `blossom2/config.env`,
`BLOSSOM2_PUBLIC_URL` et `BLOSSOM2_TRUSTED_PROXY` donnent l'adresse publique et le proxy.

Démarrage (les deux premières lignes donnent `nostr-relay/data` à l'uid 1000 de l'image du
relais et `blossom2/data` à l'uid 10001 de l'image Blossom, une seule fois, sans sudo) :

```sh
docker compose run --rm --no-deps --user 0 --entrypoint chown nostr_relay 1000:1000 /usr/src/app/db
docker compose run --rm --no-deps --user 0 --entrypoint chown blossom2 10001:10001 /data
docker compose up -d
```

Mise à jour : `docker compose pull && docker compose up -d`.

Les réglages du compose (`.env` facultatif) et les écoutes sont décrits dans
[`README.md`](README.md). Changer une écoute sans redémarrer :

- relais : modifier `[network] listen` dans `nostr-relay/config.toml`, puis
  `docker compose kill -s HUP nostr_relay` ;
- Blossom : `docker compose exec blossom2 blossom2-rs listen <écoutes>`.

## Métriques

Désactivées par défaut. Pour les donner, à côté de `compose.yaml` :

```sh
curl -fsSLO https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/servers/compose.metrics.yaml
echo 'COMPOSE_FILE=compose.yaml:compose.metrics.yaml' >> .env
docker compose up -d
curl -s http://127.0.0.1:40003/metrics | head -3
curl -s http://127.0.0.1:40004/metrics | head -3
```

Ports publiés : `RELAY_METRICS_PORTS` (défaut `40003:9100`) et `BLOSSOM2_METRICS_PORTS`
(défaut `40004:9100`), dans `.env`. La liste des mesures est dans
`relay-config.example.toml` (`metrics_listen`) et `blossom2-config.example.env`
(`BLOSSOM2_METRICS_LISTEN`).

## Remerciements

- Le relais est fondé sur [nostr-rs-relay](https://git.sr.ht/~gheartsfield/nostr-rs-relay),
  de Greg Heartsfield (licence MIT). `relay-config.example.toml` vient de son
  `config.toml` (licence : [`LICENSE.nostr-rs-relay`](LICENSE.nostr-rs-relay)).
- Le serveur Blossom (blossom2-rs) utilise
  [blossom-rs](https://github.com/MonumentalSystems/blossom-rs) (licence MIT).

## Les images

Chaque image est fabriquée pour `linux/amd64` et `linux/arm64`, seulement à partir du code
fusionné, et publiée avec deux étiquettes : le commit de la source et `latest`.
