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

Démarrage :

```sh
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

## Agent de supervision (facultatif)

Pour un exploitant qui a convenu avec NodusRetis de partager l'état de ses serveurs.
L'agent n'envoie que les métriques d'une liste fermée : aucune adresse, aucune clé, aucun
utilisateur. Il n'ouvre aucun port. Vous recevez un jeton et une adresse de NodusRetis.

À côté de `compose.yaml` :

```sh
curl -fsSLO https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/servers/compose.agent.yaml
mkdir -p metrics-agent
curl -fsSL -o metrics-agent/agent.toml https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/servers/agent.example.toml
cat >> .env <<'END'
COMPOSE_FILE=compose.yaml:compose.agent.yaml
NODUS_METRICS_TOKEN=<le jeton reçu>
END
```

Dans `metrics-agent/agent.toml` : `instance` (le nom du serveur) et `[send] url`
(l'adresse reçue). Puis :

```sh
docker compose run --rm metrics_agent nodus-metrics-agent show --config /etc/nm/agent.toml
docker compose up -d
docker compose logs metrics_agent
```

Résultat : `show` affiche exactement ce qui quitte le serveur ; le journal dit `started`, sans `not read` ni `sending failed`.
Avec aussi `compose.metrics.yaml` : `COMPOSE_FILE=compose.yaml:compose.metrics.yaml:compose.agent.yaml`.
Arrêt : retirer `compose.agent.yaml` de `COMPOSE_FILE`, puis `docker compose up -d --remove-orphans`.

| Variable (`.env`) | Défaut | Sens |
| --- | --- | --- |
| `NODUS_METRICS_TOKEN` | aucun (obligatoire) | Le jeton reçu |
| `METRICS_AGENT_VERSION` | `latest` | Une étiquette d'image |
| `RELAY_METRICS_LISTEN`, `BLOSSOM2_METRICS_LISTEN` | `:9100` | Où les services donnent leurs métriques dans leur conteneur |

## Remerciements

- Le relais est fondé sur [nostr-rs-relay](https://git.sr.ht/~gheartsfield/nostr-rs-relay),
  de Greg Heartsfield (licence MIT). `relay-config.example.toml` vient de son
  `config.toml` (licence : [`LICENSE.nostr-rs-relay`](LICENSE.nostr-rs-relay)).
- Le serveur Blossom (blossom2-rs) utilise
  [blossom-rs](https://github.com/MonumentalSystems/blossom-rs) (licence MIT).

## Les images

Chaque image est fabriquée pour `linux/amd64` et `linux/arm64`, seulement à partir du code
fusionné, et publiée avec deux étiquettes : le commit de la source et `latest`.
