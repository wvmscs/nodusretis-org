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
