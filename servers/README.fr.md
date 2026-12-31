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

Le serveur d'appel prend IPv6 et IPv4. Il exige Docker Engine 27.0 ou plus récent : cette
version donne un sous-réseau IPv6 au réseau du serveur d'appel. Sur une machine dont le
système n'a pas du tout d'IPv6, réglez dans `.env` : `CALL_IPV6=false` et
`CALL_LISTEN=0.0.0.0:4443`.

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
`COMPOSE_FILE=compose.yaml:compose.call.yaml`). Sans relais sur la machine : `COMPOSE_FILE=compose.call.yaml`.

Donnez au nom du serveur d'appel un enregistrement `AAAA` (IPv6) et, si la machine en a
une, un enregistrement `A` (IPv4). Ouvrez dans le pare-feu de la machine : le port 4443,
UDP et TCP, en IPv6 et en IPv4. Mettez le proxy HTTPS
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
| `CALL_LISTEN` (`.env`) | où le routeur écoute dans son conteneur ; par défaut `[::]:4443` (IPv6 et IPv4) |
| `CALL_IPV6` (`.env`) | `false` : le réseau du serveur d'appel n'a pas d'IPv6, pour un système sans IPv6 ; par défaut `true` |
| `CALL_AUTH_PORTS` (`.env`) | où la machine publie le service d'accès ; par défaut `40005:8080` |
| `CALL_AUTH_HOST`, `CALL_AUTH_PORT` (`.env`) | où le service d'accès écoute dans son conteneur (une adresse ou un nom, ou plusieurs séparés par des virgules) ; par défaut : IPv6 et IPv4 (`::`), ou IPv4 seul (`0.0.0.0`) quand le conteneur n'a pas d'IPv6, et `8080` |
| `CALL_AUTH_TRUSTED_PROXY` (`.env`) | l'adresse du proxy HTTPS, telle que le service d'accès la voit ; plusieurs séparées par des virgules ; vide (par défaut) : le service d'accès compte les demandes par adresse de la connexion |
| `CALL_AUTH_ORIGINS` (`.env`) | les origines web qui peuvent demander un jeton, séparées par des virgules ; par défaut : aucune |
| `CALL_AUTH_VERSION` (`.env`) | l'étiquette de l'image du service d'accès : `latest` (par défaut), ou un commit de la source pour rester sur cette version |

## Serveur d'appel sans Docker (facultatif)

Le paquet n'est pas encore publié : jusqu'à sa publication, NodusRetis le remet à
l'exploitant.

Le même serveur d'appel, pour un serveur Linux x86_64 sans Docker. Il tourne dans un
compte ordinaire (par exemple `call`), en trois services de l'utilisateur
(`systemd --user`). Rien n'est installé ni lancé en root. Le système exige la glibc 2.28
ou plus récente : `ldd --version` l'affiche.

| Fichier | Contenu |
| --- | --- |
| `nodusretis-call-<version>-linux-x86_64.tar.gz` | le paquet : le routeur (`moq-relay`), le vérificateur de jetons (`moq`), le service d'accès (`nodusretis-call-auth`, Node.js inclus), les services de l'utilisateur et le modèle des réglages |
| `SHA256SUMS` | la somme du paquet |
| `~/.config/b2/call.env` | les réglages des trois services |
| `~/.config/b2/call/private.env` | la clé privée des jetons : un secret, lisible par le compte seul ; seul le service d'accès la lit |
| `~/.config/b2/call/public.jwk` | la clé publique des jetons ; le vérificateur de jetons la lit |
| `~/.config/b2/call/tls/fullchain.pem`, `~/.config/b2/call/tls/privkey.pem` | le certificat du nom du routeur, et sa clé privée |

Toutes les étapes se font dans le compte. Connectez-vous directement au compte (`ssh`),
pas avec `su` : les services de l'utilisateur ont besoin de la session du compte.

| Étape | Commande | Résultat |
| --- | --- | --- |
| 1. Vérifier | Dans le dossier des deux fichiers : `sha256sum -c SHA256SUMS` | `OK` |
| 2. Extraire | `tar -xzf nodusretis-call-<version>-linux-x86_64.tar.gz -C ~/.local` | `~/.local/bin/moq-relay --version` affiche `0.22.3` |
| 3. Réglages et clés | Voir les commandes ci-dessous | `~/.config/b2/call/private.env` a une ligne `CALL_AUTH_PRIVATE_KEY=` avec une valeur |
| 4. Certificat | Voir « Étape 4 » ci-dessous | `~/.config/b2/call/tls/` contient `fullchain.pem` et `privkey.pem` |
| 5. Proxy | Réglez le proxy HTTPS (voir ci-dessous). Laissez `CALL_AUTH_TRUSTED_PROXY` vide pour l'instant | — |
| 6. Démarrer | `systemctl --user daemon-reload` puis `systemctl --user enable --now nodusretis-call-checker nodusretis-call-router nodusretis-call-auth` | `systemctl --user status 'nodusretis-call-*'` : trois services `active (running)` ; avec les réglages par défaut, `curl -s http://[::1]:40005/health` répond `{"status":"ok"}` |
| 7. Sans session ouverte | `loginctl enable-linger call` (par le compte lui-même si le système le permet, sinon par l'administrateur du serveur ; une fois) | `loginctl show-user call -p Linger` affiche `Linger=yes` ; les services tournent après un redémarrage |
| 8. Adresse du proxy | Depuis un autre ordinateur : contrôle 1 ci-dessous. Puis `journalctl --user -u nodusretis-call-auth -n 3` : la ligne `auth_failed` donne dans `"ip"` l'adresse du proxy, telle que le service d'accès la voit. Écrivez-la dans `~/.config/b2/call.env` : `CALL_AUTH_TRUSTED_PROXY=` cette adresse. Puis `systemctl --user restart nodusretis-call-auth` | contrôle 3 ci-dessous |

Étape 3 :

```sh
mkdir -p ~/.config/b2/call/tls
install -m 600 ~/.local/share/doc/nodusretis-call/call.env ~/.config/b2/call.env
(umask 077 && printf 'CALL_AUTH_PRIVATE_KEY=%s\n' "$(~/.local/bin/moq auth generate --algorithm ES256 \
  --out /dev/stdout --public ~/.config/b2/call/public.jwk)" > ~/.config/b2/call/private.env)
```

La clé privée va de `moq auth generate` au fichier par le shell seulement : elle n'est
jamais un argument d'une commande.

Étape 4 : le certificat du nom du routeur. Le routeur lit
`~/.config/b2/call/tls/fullchain.pem` et `~/.config/b2/call/tls/privkey.pem`. Il relit un
certificat renouvelé, sans redémarrage. Choisissez une des deux méthodes.

**Par le défi HTTP (port 80, en root).** Le port 80, TCP, doit joindre cette machine à
l'adresse du nom du routeur (IPv6 pour un enregistrement `AAAA`) et y être libre, à la
première demande et à chaque renouvellement. Remplacez `COMPTE` par le compte du serveur
d'appel et `NOM` par le nom du routeur.

1. Dans le compte : `mkdir -p ~/.config/b2/call/tls && chmod 700 ~/.config/b2/call/tls`
2. En root : `apt install certbot`
3. En root, le script de copie `/usr/local/sbin/call-cert.sh` (mode 755). `D` est dans le dossier personnel du compte : changez `/home/COMPTE` si ce dossier est ailleurs.

```sh
#!/bin/sh
set -e
D=/home/COMPTE/.config/b2/call/tls
install -o COMPTE -g COMPTE -m 644 "$RENEWED_LINEAGE/fullchain.pem" "$D/fullchain.pem"
install -o COMPTE -g COMPTE -m 600 "$RENEWED_LINEAGE/privkey.pem" "$D/privkey.pem"
```

4. En root : `certbot certonly --standalone -d NOM --deploy-hook /usr/local/sbin/call-cert.sh`
5. Résultat : dans le compte, `ls -l ~/.config/b2/call/tls` montre les deux fichiers de `COMPTE` ;
   `certbot renew --dry-run` réussit ; `systemctl list-timers | grep certbot` montre
   `certbot.timer`, qui renouvelle le certificat.

**Par le défi DNS (sans root ni port 80).** L'administrateur installe `certbot` et, s'il
existe, le module certbot de l'hébergeur DNS (par exemple `python3-certbot-dns-ovh`).
Puis, dans le compte :

```sh
mkdir -p ~/.config/letsencrypt ~/.local/state/letsencrypt
certbot certonly --config-dir ~/.config/letsencrypt --work-dir ~/.local/state/letsencrypt \
  --logs-dir ~/.local/state/letsencrypt --preferred-challenges dns --manual -d NOM \
  --deploy-hook 'install -m 644 "$RENEWED_LINEAGE/fullchain.pem" ~/.config/b2/call/tls/fullchain.pem && install -m 600 "$RENEWED_LINEAGE/privkey.pem" ~/.config/b2/call/tls/privkey.pem'
```

`--manual` affiche un enregistrement `TXT` `_acme-challenge.NOM` : créez-le dans le DNS,
puis appuyez sur Entrée. Avec un module de l'hébergeur, remplacez `--manual` par les
options du module. Pour OVH (`python3-certbot-dns-ovh`) :
`--dns-ovh --dns-ovh-credentials ~/.config/letsencrypt/ovh.ini`. Créez les clés sur
`https://eu.api.ovh.com/createToken/` avec ces droits (un domaine) : `GET /domain/zone/`,
puis `GET`, `PUT`, `POST` et `DELETE` sur `/domain/zone/<domaine>/*`.
`~/.config/letsencrypt/ovh.ini` (mode 600) contient `dns_ovh_endpoint = ovh-eu`,
`dns_ovh_application_key`, `dns_ovh_application_secret` et `dns_ovh_consumer_key`. Ces clés
peuvent modifier la zone DNS : gardez-les comme un mot de passe. Le renouvellement est
alors automatique avec cette ligne dans `crontab -e` du compte :

```
17 3,15 * * * certbot renew -q --config-dir ~/.config/letsencrypt --work-dir ~/.local/state/letsencrypt --logs-dir ~/.local/state/letsencrypt
```

Avec `--manual`, chaque renouvellement demande un nouvel enregistrement `TXT`.

Le nom du routeur a un enregistrement `AAAA` (IPv6). Une appli sans IPv6 ne peut pas
joindre le routeur. Ouvrez dans le pare-feu de la machine : le port 4443, UDP et TCP, en
IPv6 (et en IPv4 si le routeur a un enregistrement `A`) ; le port 40005, TCP, pour le
proxy HTTPS seulement.

Le proxy HTTPS envoie `https://<nom>/auth` vers `http://<cette machine>:40005/auth`. Il garde
le chemin `/auth` et l'en-tête `Host` de la demande : le service d'accès les compare avec
l'adresse signée dans l'événement NIP-98. Le nom du service d'accès peut être celui d'un
autre serveur, par exemple celui d'un relais. Un proxy qui arrive en IPv4 est vu avec son
adresse IPv4. L'adresse que voit le service d'accès peut différer de l'adresse publique
du proxy, par exemple derrière un NAT : l'étape 8 la lit.
`journalctl --user -u nodusretis-call-auth` affiche l'adresse du client (`"ip"`) pour chaque
demande.

Contrôles de fin d'installation, depuis un autre ordinateur. Remplacez `ACCES` par le nom
du service d'accès et `ROUTEUR` par le nom du routeur.

| Contrôle | Commande | Résultat |
| --- | --- | --- |
| 1. Service d'accès par le proxy | `curl -si -X POST https://ACCES/auth` | statut `401` et `{"error":"Missing Authorization header"}` |
| 2. Routeur en IPv6, avec son certificat | `curl -6 -s https://ROUTEUR:4443/health` | `ok` |
| 3. Adresse du client | Refaites le contrôle 1, puis `journalctl --user -u nodusretis-call-auth -n 3` sur cette machine | la ligne `auth_failed` donne dans `"ip"` l'adresse de l'ordinateur du contrôle 1, pas celle du proxy |

Les utilisateurs donnent les deux adresses à leur nœud, sous cette forme : routeur, puis
service d'accès.

```sh
b2 set group-call-servers https://call.example.org:4443,https://relay.example.org/auth
```

Les réglages sont dans `~/.config/b2/call.env`. Une ligne qui commence par `#` montre la
valeur par défaut. Après un changement : `systemctl --user restart nodusretis-call-router
nodusretis-call-checker nodusretis-call-auth`.

| Variable | Contenu |
| --- | --- |
| `CALL_AUTH_PRIVATE_KEY` (`~/.config/b2/call/private.env`) | la clé privée des jetons ; obligatoire |
| `CALL_LISTEN` | où le routeur écoute, en UDP et en TCP ; par défaut `[::]:4443` (IPv6 et IPv4) |
| `CALL_TLS_CERT`, `CALL_TLS_KEY` | le certificat et sa clé ; par défaut dans `~/.config/b2/call/tls/` |
| `CALL_PUBLIC_KEY` | la clé publique des jetons ; par défaut `~/.config/b2/call/public.jwk` |
| `CALL_CHECKER_SOCKET` | le socket Unix du vérificateur de jetons ; par défaut `nodusretis-call/checker.sock` dans le dossier du compte sous `/run/user` |
| `CALL_AUTH_HOST`, `CALL_AUTH_PORT` | où le service d'accès écoute (une adresse ou un nom, ou plusieurs séparés par des virgules) ; par défaut IPv6 et IPv4 (`::`), et `40005` |
| `CALL_AUTH_TRUSTED_PROXY` | l'adresse du proxy HTTPS, telle que le service d'accès la voit (étape 8) ; plusieurs séparées par des virgules ; vide (par défaut) : le service d'accès compte les demandes par adresse de la connexion |
| `CALL_AUTH_ORIGINS` | les origines web qui peuvent demander un jeton, séparées par des virgules ; par défaut : aucune |

Messages : `journalctl --user -u nodusretis-call-router` (et `-checker`, `-auth`). Mise à
jour : étapes 1 et 2 avec le nouveau paquet, puis `systemctl --user daemon-reload` et le
redémarrage ci-dessus. Retrait : `systemctl --user disable --now` les trois services, puis
effacez les fichiers du paquet dans `~/.local` (`tar -tzf` du paquet les liste) et
`~/.config/b2/call.env`, `~/.config/b2/call/`.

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
