<!--
SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
SPDX-License-Identifier: GPL-3.0-or-later
-->

# Démo web de NodusRetis

Version anglaise : [`README.md`](README.md).

Essayez NodusRetis dans votre navigateur, sans rien installer. Chaque visiteur reçoit son
propre NodusRetis pour quelques minutes.

## Ce que la démo montre

NodusRetis est une messagerie sans serveur central, entièrement distribuée :

- **Pas de compte.** On ne vous demande ni nom, ni numéro de téléphone, ni adresse e-mail.
  En entrant, vous recevez une identité nouvelle, rien qu'à vous.
- **Des discussions de groupe publiques, privées ou sur invitation**, avec les autres
  visiteurs et avec les personnes qui utilisent les applications NodusRetis.
- **Des discussions publiques autour d'un lieu**, avec les personnes qui utilisent les
  applications bitchat, Airhop, Agnostr, NodusRetis… près de ce lieu.
- **Des messages privés.** Seul votre correspondant peut les lire.

Ce que la démo ne montre pas :

- les messages qui passent d'un téléphone à l'autre par Bluetooth, sans Internet. Pour
  cela, il vous faut l'application sur votre smartphone ;
- les interactions avec des agents IA, via le serveur MCP intégré ;
- l'intégration avec le réseau décentralisé Matrix (en cours de développement) ;
- les petits objets connectés en Bluetooth, LoRa ou Wi-Fi direct, à base de
  microcontrôleurs ESP32 ou autres.

## Comment la démo est organisée

- **Une page d'entrée** présente la démo, ses conditions d'utilisation et l'adresse où
  signaler un message.
- **Un accueil** donne à chaque visiteur sa propre instance NodusRetis, contrôle le nombre
  de visiteurs simultanés afin de garantir une bonne expérience, puis arrête et efface
  l'instance après quelques minutes.
- **Le NodusRetis de chaque visiteur** est celui de la version publiée. Certains réglages
  sont toutefois restreints.

## Exploitation

### Entrées

- Les navigateurs des visiteurs, à travers le frontal HTTPS (Caddy). Le frontal ne garde
  aucune adresse de visiteur dans son journal.
- L'instance de chaque visiteur est un nœud B2 de la version publiée : elle lit les
  relais et les listes d'un nœud B2, seulement à travers le conteneur Tor de la démo.
- Les réglages de `demo.env`.

### Données gardées et mises à jour

- Le nœud d'un visiteur (identité, messages, fichiers) : dans le système de fichiers en
  mémoire de l'instance (`DEMO_DATA_SIZE`, 64 Mo), jusqu'à son retrait,
  `DEMO_MAX_AGE_SECONDS` (5 minutes) au plus.
- L'état du hub (instances en cours) : volume `hub-state`, à chaque démarrage et retrait.
- Le certificat HTTPS : volumes `caddy-data` et `caddy-config`, renouvelé par Caddy.
- L'état de Tor : en mémoire, jusqu'au redémarrage du conteneur.

### Métriques

Aucune en place pour l'instant. Les journaux des conteneurs (`docker compose logs`)
montrent les démarrages et retraits d'instances.

### Manuel

Ce README et les commentaires de [`demo.env.example`](demo.env.example).

### Gestion des données

- Rétention : rien de ce que fait un visiteur ne survit à son instance. Une instance est
  retirée après `DEMO_MAX_AGE_SECONDS`, ou plus tôt si elle est inactive
  (`DEMO_IDLE_SECONDS`, plus court quand la démo est pleine à `DEMO_BUSY_PERCENT`) ; la
  vérification passe toutes les `DEMO_CULL_EVERY_SECONDS`.
- Purge : `docker compose --env-file demo.env down` arrête tout ; retirer les volumes
  oublie l'état du hub et le certificat.
- Formats : ceux du nœud B2 ; base SQLite de JupyterHub ; fichiers de Caddy.

### Recommandations et estimations

Tirées des réglages, pas encore mesurées :

- Mémoire : jusqu'à `DEMO_MAX_INSTANCES` × `DEMO_MEM_LIMIT` (50 × 256 Mo, environ 13 Go),
  plus le hub, Tor et Caddy. Baisser `DEMO_MAX_INSTANCES` sur un petit serveur.
- Processeur : jusqu'à `DEMO_MAX_INSTANCES` × `DEMO_CPU_LIMIT` (50 × 0,5 = 25 processeurs)
  si toutes les instances travaillent ; en général bien moins.
- Disque : les images et quelques Mo de volumes. Les données des visiteurs restent en
  mémoire.
- Réseau : le trafic B2 de chaque instance, à travers Tor, plus la page ; dépôts limités
  à `DEMO_MAX_UPLOAD_MB` par fichier.

## L'installer

La démonstration fonctionne sur serveurs Linux amd64 ou arm64 (Raspberry Pi par exemple).

Il faut disposer d'un nom de domaine valide (par exemple `demo.nodusretis.org`), dirigé
vers ce serveur.

Dans le compte qui fera tourner la démo, tapez ces deux lignes :

```sh
curl -fsSLO https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/demo/install.sh
bash install.sh --host demo.nodusretis.org --contact abuse@nodusretis.org
```

La démo s'ouvre ensuite à l'adresse https://demo.nodusretis.org/.

Pour mettre la démo à jour, relancez simplement la deuxième ligne.

### L'installer sans le script

Dans le compte qui fera tourner la démo :

```bash
# Docker et son greffon compose
curl -fsSL https://get.docker.com/rootless | sh

export PATH="$HOME/bin:$PATH" DOCKER_HOST="unix:///run/user/$(id -u)/docker.sock"
mkdir -p ~/.docker/cli-plugins
curl -fsSL -o ~/.docker/cli-plugins/docker-compose \
  "https://github.com/docker/compose/releases/latest/download/docker-compose-linux-$(uname -m)"
chmod +x ~/.docker/cli-plugins/docker-compose


# Fichiers et réglages de la démo
base=https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/demo
curl -fsSLO "$base/compose.yaml"
curl -fsSL -o demo.env "$base/demo.env.example"
sed -i -e "s|^DEMO_HOST=.*|DEMO_HOST=demo.votredomaine.fr|" \
  -e "s|^DEMO_REPORT_CONTACT=.*|DEMO_REPORT_CONTACT=abuse@votredomaine.fr|" \
  -e "s|^DEMO_ENV_FILE=.*|DEMO_ENV_FILE=$PWD/demo.env|" \
  -e "s|^DOCKER_SOCK=.*|DOCKER_SOCK=/run/user/$(id -u)/docker.sock|" demo.env

# Démarrage
docker compose --env-file demo.env up -d

# fonctionnement permanent
sudo loginctl enable-linger "$USER"
```

Mise à jour :

```sh
docker compose --env-file demo.env pull
docker pull ghcr.io/wvmscs/nodusretis-demo:latest
docker compose --env-file demo.env up -d
```

### Derrière un proxy NGINX

Pour le cas où un autre ordinateur reçoit les ports 80 et 443 du nom de la démo, avec
NGINX. NGINX passe les connexions à l'ordinateur de la démo. Il ne les déchiffre pas : la
démo garde son propre certificat Let's Encrypt.

Le nom (`demo.votredomaine.fr`) est dirigé vers l'ordinateur de NGINX. Dans les exemples
ci-dessous, l'ordinateur de la démo a l'adresse `192.0.2.10`.

**1. Sur l'ordinateur de la démo**, dans `demo.env`, choisissez les ports de la démo. Les
ports au-dessus de 1024 ne demandent pas d'administrateur :

```sh
sed -i -e "s|^DEMO_HTTP_PORT=.*|DEMO_HTTP_PORT=8080|" \
  -e "s|^DEMO_HTTPS_PORT=.*|DEMO_HTTPS_PORT=8443|" demo.env
docker compose --env-file demo.env up -d
```

Avec le script, le fichier des réglages est `~/.config/nodusretis-demo/demo.env` : changez
les deux lignes, puis relancez `bash install.sh`.

Laissez l'ordinateur de NGINX joindre ces deux ports.

**2. Sur l'ordinateur de NGINX** (Debian ou Ubuntu), en administrateur :

```sh
apt install nginx libnginx-mod-stream

# Le nom public de la démo et l'adresse de son ordinateur.
host=demo.votredomaine.fr
demo_ip=192.0.2.10

base=https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/demo/nginx
mkdir -p /etc/nginx/stream.d
curl -fsSL -o /etc/nginx/stream.d/nodusretis-demo.conf "$base/stream.conf"
curl -fsSL -o /etc/nginx/conf.d/nodusretis-demo.conf "$base/http.conf"
sed -i -e "s|demo.example.org|$host|" -e "s|192.0.2.10|$demo_ip|" \
  /etc/nginx/stream.d/nodusretis-demo.conf /etc/nginx/conf.d/nodusretis-demo.conf

# Une fois : le bloc `stream`, à côté du bloc `http`.
echo 'stream { include /etc/nginx/stream.d/*.conf; }' >> /etc/nginx/nginx.conf

nginx -t && systemctl reload nginx
```

- [`nginx/stream.conf`](nginx/stream.conf), port 443 : NGINX lit seulement le nom demandé
  et passe la connexion chiffrée à `192.0.2.10:8443`.
- [`nginx/http.conf`](nginx/http.conf), port 80 : NGINX passe les requêtes à
  `192.0.2.10:8080`. La démo y répond aux vérifications de Let's Encrypt et envoie les
  visiteurs vers HTTPS.

Si ce NGINX sert déjà d'autres sites HTTPS, changez leur `listen 443 ssl;` en
`listen 127.0.0.1:8443 ssl;`. Les noms autres que celui de la démo y vont.

**Résultat.** `nginx -t` affiche `test is successful`. `curl -I http://demo.votredomaine.fr/`
répond `308` vers `https://`. Au bout d'une minute, https://demo.votredomaine.fr/ ouvre la
page d'entrée de la démo, avec un certificat Let's Encrypt pour `demo.votredomaine.fr`.
