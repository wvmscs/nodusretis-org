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

IPv6 : `compose.yaml` déclare l'IPv6 sur le réseau des conteneurs (`enable_ipv6`). La
première mise à jour après ce changement recrée ce réseau : lancez `docker compose down`,
puis `docker compose up -d`.

Docker sans root (rootless) seulement : les conteneurs joignent les adresses IPv6
seulement si RootlessKit achemine l'IPv6, avec le pilote réseau `slirp4netns` (version
0.4.0 ou plus, installé par l'administrateur de la machine). RootlessKit dit que cette
option est expérimentale
([RootlessKit, réseau](https://github.com/rootless-containers/rootlesskit/blob/master/docs/network.md)).

1. Créez `~/.config/systemd/user/docker.service.d/override.conf`, les réglages du service
   `docker` de l'utilisateur :

   ```ini
   [Service]
   Environment="DOCKERD_ROOTLESS_ROOTLESSKIT_NET=slirp4netns"
   Environment="DOCKERD_ROOTLESS_ROOTLESSKIT_FLAGS=--ipv6"
   ```

2. Redémarrez Docker. Les conteneurs s'arrêtent ; relancez-les :

   ```sh
   systemctl --user daemon-reload && systemctl --user restart docker
   docker compose up -d
   ```

Résultat : `pgrep -a rootlesskit` montre `--net=slirp4netns` et `--ipv6`.

Deux points de plus pour Docker sans root :

- Avec le pilote réseau `pasta` et le pilote de ports `implicit` (le choix par défaut
  quand `slirp4netns` n'est pas installé), Docker ne garde pas l'adresse d'une ligne
  `ports` : un port publié sur `[::1]` ou `127.0.0.1` est écouté sur toutes les interfaces
  IPv4 ([RootlessKit, pilotes de ports](https://github.com/rootless-containers/rootlesskit/blob/master/docs/port.md) :
  « This may expose ports that were not intended to be reachable from the host »).
  Avant de publier un port sur la seule boucle locale, passez à `slirp4netns` comme
  ci-dessus. Puis vérifiez avec `ss -ltn` que la machine écoute ce port seulement sur
  `127.0.0.1` ou `[::1]`.
- Le relais et le serveur Blossom lisent l'adresse du proxy HTTPS (`trusted_proxy`,
  `BLOSSOM2_TRUSTED_PROXY`). Avec `slirp4netns`, ils voient cette adresse seulement si le
  relais en espace utilisateur de Docker est coupé (RootlessKit 3.0 ou plus) : mettez
  `{"userland-proxy": false}` dans `~/.config/docker/daemon.json`, puis
  `systemctl --user restart docker` et `docker compose up -d`. Le module du noyau
  `br_netfilter` peut aussi être nécessaire ; le charger est une tâche de l'administrateur
  de la machine ([Docker, mode sans root, dépannage](https://docs.docker.com/engine/security/rootless/troubleshoot/)).
  Résultat attendu : le journal du relais montre l'adresse du proxy, pas celle de la
  passerelle de Docker.

## Réglages de compose.yaml (`.env` facultatif)

`<racine>/.env` est un fichier texte dans le dossier de `compose.yaml`, une ligne
`NOM=valeur` par réglage. Docker Compose le lit tout seul à chaque commande
`docker compose` lancée dans `<racine>`. Son nom commence par un point : `ls -a` le montre.
Sans lui, les valeurs par défaut ci-dessous s'appliquent ; `cat >> .env` ou
`echo … >> .env` le crée.

| Variable | Défaut | Sens |
| --- | --- | --- |
| `RELAY_PORTS`, `BLOSSOM2_PORTS` | `40001:8080`, `40002:8000` | Où la machine publie chaque service (`ports` de Docker) |
| `RELAY_LISTEN` | vide (`[network]` de `nostr-relay/config.toml`) | Où le relais écoute dans son conteneur |
| `NIP29_RELAY_SECRET` | vide : créée au premier démarrage, gardée dans `nostr-relay/data/nip29.key` | Clé du relais pour les groupes NIP-29 (nsec ou 64 caractères hexadécimaux) |
| `RELAY_VERSION`, `BLOSSOM_VERSION` | `latest` | L'étiquette de l'image : `latest`, ou un commit de la source pour rester sur cette version |
| `LOG_MAX_SIZE`, `LOG_MAX_FILES` | `10m`, `5` | Journaux de chaque service gardés par Docker : taille d'un fichier, nombre de fichiers (50 Mo par service par défaut). Appliqué par `docker compose up -d` |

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

## Serveur d'appel des appels de groupe (facultatif)

L'image `ghcr.io/wvmscs/nodusretis-call-auth` n'est pas encore publiée. Jusqu'à sa
publication, `docker compose up -d` avec `compose.call.yaml` s'arrête sur une erreur :
l'image ne peut pas être téléchargée.

Le serveur d'appel copie la voix de chaque participant d'un appel de groupe vers les autres
participants. Dans un canal fermé, les applis chiffrent la voix : le serveur ne peut pas
l'entendre. Il a quatre services :

- `call_router` : le routeur MoQ (image `moqdev/moq-relay`). Les applis s'y connectent sur
  le port 4443 : UDP (QUIC) et TCP (WebSocket). Il tient son propre certificat TLS.
- `call_checker` : le vérificateur de jetons (image `moqdev/moq`). Le routeur l'interroge
  pour chaque session, par un socket Unix. Il ne publie aucun port.
- `call_auth` : le service d'accès (image `ghcr.io/wvmscs/nodusretis-call-auth`). Une appli
  lui envoie un événement NIP-98 ; il répond par un jeton pour le routeur, valable 600 s.
- `call_tls` : copie le certificat pour le compte du routeur, puis s'arrête.

Le routeur et le vérificateur de jetons tournent sans root.

À côté de `compose.yaml` :

```sh
curl -fsSLO https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/servers/compose.call.yaml
mkdir -p call/tls
printf 'CALL_AUTH_PRIVATE_KEY=%s\n' "$(docker run --rm moqdev/moq:0.22.4 auth generate \
  --algorithm ES256 --out /dev/stdout --public /dev/stderr 2>call/public.jwk)" >> .env
chmod 600 .env
```

- `call/public.jwk` est la clé publique des jetons. Le vérificateur de jetons la lit.
  Contrôle : `cat call/public.jwk` montre une seule ligne de lettres, chiffres, `-` et `_`.
- `CALL_AUTH_PRIVATE_KEY` dans `.env` est la clé privée des jetons : un secret. Le service
  d'accès la lit. `chmod 600 .env` : vous seul le lisez.
- Mettez le certificat du nom du serveur d'appel dans `call/tls/fullchain.pem`, et sa clé
  privée dans `call/tls/privkey.pem`. Après un renouvellement du certificat :
  `docker compose up -d --force-recreate call_tls call_router`.

Dans `.env`, ajoutez `compose.call.yaml` à `COMPOSE_FILE` (par exemple
`COMPOSE_FILE=compose.yaml:compose.call.yaml`).

Ouvrez dans le pare-feu de la machine : le port 4443, UDP et TCP. Mettez le proxy HTTPS
devant le port 40005 (le service d'accès), par exemple à `https://call.example.org/auth`.
Le proxy garde l'en-tête `Host` de la demande : le service d'accès le compare à l'adresse
signée dans l'événement NIP-98. Dans `.env`, donnez l'adresse du proxy telle que le
service d'accès la voit, dans `CALL_AUTH_TRUSTED_PROXY` : le service lit alors l'adresse
de chaque client dans `X-Forwarded-For`, et limite chaque client à 20 demandes par minute.
`docker compose logs call_auth` montre cette adresse (`"ip"`) pour chaque demande.

Démarrage : `docker compose up -d`. Résultat : `docker compose ps` montre `call_router`,
`call_checker` et `call_auth` avec l'état `Up`, et
`curl -s http://127.0.0.1:40005/health` répond `{"status":"ok"}`.

Les utilisateurs donnent les deux adresses à leur nœud, sous cette forme : routeur, puis
service d'accès.

```sh
b2 set group-call-servers https://call.example.org:4443,https://call.example.org/auth
```

| Fichier ou variable | Contenu |
| --- | --- |
| `call/public.jwk` | la clé publique des jetons |
| `call/tls/fullchain.pem`, `call/tls/privkey.pem` | le certificat du serveur d'appel et sa clé privée |
| `CALL_AUTH_PRIVATE_KEY` (`.env`) | la clé privée des jetons ; obligatoire |
| `CALL_PORTS_UDP`, `CALL_PORTS_TCP` (`.env`) | où la machine publie le routeur ; par défaut `4443:4443/udp`, `4443:4443/tcp` |
| `CALL_LISTEN` (`.env`) | où le routeur écoute dans son conteneur ; par défaut `0.0.0.0:4443` |
| `CALL_AUTH_PORTS` (`.env`) | où la machine publie le service d'accès ; par défaut `40005:8080` |
| `CALL_AUTH_HOST`, `CALL_AUTH_PORT` (`.env`) | où le service d'accès écoute dans son conteneur (une adresse ou un nom) ; par défaut `0.0.0.0` et `8080` |
| `CALL_AUTH_TRUSTED_PROXY` (`.env`) | l'adresse du proxy HTTPS, telle que le service d'accès la voit ; plusieurs séparées par des virgules ; vide (par défaut) : le service d'accès compte les demandes par adresse de la connexion |
| `CALL_AUTH_ORIGINS` (`.env`) | les origines web qui peuvent demander un jeton, séparées par des virgules ; par défaut : aucune |
| `CALL_AUTH_VERSION` (`.env`) | l'étiquette de l'image du service d'accès : `latest` (par défaut), ou un commit de la source pour rester sur cette version |

## Agent de supervision (facultatif)

Pour un exploitant qui a convenu avec NodusRetis de partager l'état de ses serveurs.
L'agent n'envoie que les métriques d'une liste fermée : aucune adresse, aucune clé, aucun
utilisateur. Il n'ouvre aucun port. Vous recevez un jeton et une adresse de NodusRetis.

### Installer

Dans `<racine>`, le dossier de `compose.yaml` :

```sh
cd <racine>
curl -fsSLO https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/servers/compose.agent.yaml
mkdir -p metrics-agent
curl -fsSL -o metrics-agent/agent.toml https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/servers/agent.example.toml
touch .env && chmod 600 .env
sed -i '/^COMPOSE_FILE=/d; /^NODUS_METRICS_TOKEN=/d' .env
cat >> .env <<'END'
COMPOSE_FILE=compose.yaml:compose.agent.yaml
NODUS_METRICS_TOKEN=<le jeton reçu>
END
```

- `chmod 600` : `<racine>/.env` contient maintenant le jeton ; seul le propriétaire du
  fichier peut le lire.
- `sed` retire une ligne `COMPOSE_FILE` ou `NODUS_METRICS_TOKEN` déjà présente : chaque
  réglage n'a qu'une ligne.
- Si vous utilisez aussi « Métriques » plus haut (ports de la machine), la ligne
  `COMPOSE_FILE` est `COMPOSE_FILE=compose.yaml:compose.metrics.yaml:compose.agent.yaml`.
  Sinon : `COMPOSE_FILE=compose.yaml:compose.agent.yaml`. L'agent n'a besoin que de
  `compose.agent.yaml` : il lit les services à l'intérieur de Docker.

Résultat : `<racine>/compose.agent.yaml`, `<racine>/metrics-agent/agent.toml`, et
`<racine>/.env` avec ces deux lignes.

Dans `<racine>/metrics-agent/agent.toml` : `instance` (le nom du serveur) et `[send] url`
(l'adresse reçue). Chaque `[[target]]` lit un service de `<racine>/compose.yaml` par son
nom (`nostr_relay`, `blossom2`) : retirez celui que vous ne faites pas tourner. Puis, dans
`<racine>` :

```sh
docker compose up -d
docker compose run --rm metrics_agent nodus-metrics-agent show --config /etc/nm/agent.toml
docker compose logs metrics_agent
```

`up -d` relance le relais et Blossom avec leurs métriques, et démarre l'agent.
`/etc/nm/agent.toml` est `<racine>/metrics-agent/agent.toml` vu de l'intérieur du conteneur.

Résultat : `show` affiche exactement ce qui quitte le serveur, avec `up{…} 1` pour chaque
service ; le journal dit `started`, sans `not read` ni `sending failed`.

### Version

`compose.agent.yaml` désigne l'image de l'agent par une version fixe
(`METRICS_AGENT_VERSION`, par défaut : la version pour laquelle `agent.example.toml` de ce
dépôt est écrit). Une mise à jour de ce dépôt change les deux ensemble : reprenez les deux
fichiers, puis `docker compose pull && docker compose up -d`. Gardez votre
`<racine>/metrics-agent/agent.toml` ; comparez-le au nouveau `agent.example.toml`.

### Arrêter

```sh
cd <racine>
sed -i 's/^COMPOSE_FILE=.*/COMPOSE_FILE=compose.yaml/; /^NODUS_METRICS_TOKEN=/d' .env
docker compose up -d --remove-orphans
rm -rf metrics-agent compose.agent.yaml
```

Avec « Métriques » plus haut, la ligne est `COMPOSE_FILE=compose.yaml:compose.metrics.yaml`.
Prévenez ensuite NodusRetis : votre jeton est retiré de la supervision.

| Variable (`<racine>/.env`) | Défaut | Sens |
| --- | --- | --- |
| `NODUS_METRICS_TOKEN` | aucun (obligatoire) | Le jeton reçu |
| `METRICS_AGENT_VERSION` | la version de `compose.agent.yaml` | Une étiquette d'image de `ghcr.io/wvmscs/nodus-metrics` |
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
