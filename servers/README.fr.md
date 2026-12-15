<!--
SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
SPDX-License-Identifier: GPL-3.0-or-later
-->

# Serveurs NodusRetis : relais Nostr et serveur Blossom

Version anglaise (référence) : [`README.md`](README.md).

Deux images sur ghcr.io :

| Image | Service |
| --- | --- |
| `ghcr.io/wvmscs/nodusretis-relay` | Relais Nostr (nostr-rs-relay avec les ajouts de NodusRetis) |
| `ghcr.io/wvmscs/nodusretis-blossom` | Serveur Blossom (blossom2-rs) : les fichiers des nœuds NodusRetis, chiffrés |

Le serveur télécharge seulement les images. Rien n'y est cloné ni compilé.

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

Résultat : `docker compose ps` montre `nostr_relay` et `blossom2` avec l'état `Up`.

La machine publie le relais sur le port 40001 et Blossom sur le port 40002. Les
utilisateurs les joignent par `wss://` et `https://` : placez un proxy HTTPS devant ces
ports, et donnez ses adresses dans `trusted_proxy` (relais) et `BLOSSOM2_TRUSTED_PROXY`
(Blossom).

Mise à jour : `docker compose pull && docker compose up -d`.

## Réglages de compose.yaml (`.env` facultatif)

| Variable | Défaut | Sens |
| --- | --- | --- |
| `RELAY_PORTS`, `BLOSSOM2_PORTS` | `40001:8080`, `40002:8000` | Où la machine publie chaque service (`ports` de Docker) |
| `RELAY_LISTEN` | vide (`[network]` de `nostr-relay/config.toml`) | Où le relais écoute dans son conteneur |
| `NIP29_RELAY_SECRET` | vide : créée au premier démarrage, gardée dans `nostr-relay/data/nip29.key` | Clé du relais pour les groupes NIP-29 (nsec ou 64 caractères hexadécimaux) |
| `RELAY_VERSION`, `BLOSSOM_VERSION` | `latest` | L'étiquette de l'image : `latest`, ou un commit de la source pour rester sur cette version |

## Où un service écoute

L'administrateur choisit : une adresse IP, un nom, `:port` (toutes les interfaces, IPv6
d'abord), `iface:eth0:port`, `unix:/chemin`, plusieurs séparés par des virgules. Un
changement s'applique sans redémarrage :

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

| Variable (`.env`) | Défaut | Sens |
| --- | --- | --- |
| `RELAY_METRICS_PORTS` | `40003:9100` | Où la machine publie les métriques du relais |
| `BLOSSOM2_METRICS_PORTS` | `40004:9100` | Où la machine publie les métriques de Blossom |

La liste des métriques est dans `relay-config.example.toml` (`metrics_listen`) et dans
`blossom2-config.example.env` (`BLOSSOM2_METRICS_LISTEN`).

## Serveur TURN des appels (facultatif)

Le serveur TURN relaie le son d'un appel entre deux personnes quand elles ne peuvent pas
se joindre directement (NAT, pare-feu), ou quand un utilisateur ne veut pas montrer son
adresse IP à l'autre personne. Le son reste chiffré de bout en bout : le serveur ne peut
pas le lire. Le serveur est coturn, depuis son image officielle.

À côté de `compose.yaml` :

```sh
curl -fsSLO https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/servers/compose.turn.yaml
mkdir -p coturn
curl -fsSL -o coturn/turnserver.conf https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/servers/turnserver.example.conf
```

Dans `.env`, ajouter `compose.turn.yaml` à `COMPOSE_FILE` (par exemple
`COMPOSE_FILE=compose.yaml:compose.turn.yaml`), et donner le nom d'utilisateur et le mot
de passe :

```sh
TURN_USER=nodusretis
TURN_PASSWORD=<un long mot aléatoire>
```

Les applis NodusRetis reçoivent ce nom et ce mot de passe avec l'adresse du serveur : ce
ne sont pas des secrets. Les limites de `coturn/turnserver.conf` (`total-quota`,
`max-bps`, `bps-capacity`) bornent l'usage du serveur.

Ouvrir dans le pare-feu de la machine : le port 3478 (UDP et TCP), et les ports UDP de
`min-port` à `max-port` de `coturn/turnserver.conf`. Quand la machine est derrière un
NAT, donner son adresse publique dans `external-ip`.

Démarrer : `docker compose up -d`. Résultat : `docker compose ps` montre `coturn` avec
l'état `Up`, et `docker compose logs coturn` montre `listener opened on` pour chaque
adresse.

| Fichier ou variable | Contenu |
| --- | --- |
| `coturn/turnserver.conf` | où le serveur écoute (`listening-ip`, `listening-port`), ses ports, ses limites, sa sécurité ; chaque réglage est expliqué dans le fichier |
| `TURN_USER`, `TURN_PASSWORD` (`.env`) | le nom d'utilisateur et le mot de passe des applis ; obligatoires |
| `TURN_VERSION` (`.env`) | l'étiquette de l'image coturn ; par défaut `latest` |

Le serveur utilise le réseau de la machine (`network_mode: host`). Un changement de
`coturn/turnserver.conf` s'applique à `docker compose up -d coturn`.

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

Chaque image est fabriquée pour `linux/amd64` et `linux/arm64`. Elle a deux étiquettes :
`latest`, la version la plus récente, et le commit de sa source, une version fixe. Pour
rester sur une version ou revenir à une version, donnez son commit dans `RELAY_VERSION` ou
`BLOSSOM_VERSION`.
