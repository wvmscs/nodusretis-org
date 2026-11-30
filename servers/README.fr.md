<!--
SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
SPDX-License-Identifier: GPL-3.0-or-later
-->

# Serveurs NodusRetis : relais Nostr et serveur Blossom

Version anglaise (référence) : [`README.md`](README.md).

Deux images sur ghcr.io, faites par le workflow `Server images` de ce dépôt :
`ghcr.io/wvmscs/nodusretis-relay` (relais Nostr) et `ghcr.io/wvmscs/nodusretis-blossom`
(serveur Blossom blossom2-rs). Le serveur télécharge seulement les images. Rien n'y est
cloné ni compilé.

## Installer

Dans un dossier du serveur, avec [`compose.yaml`](compose.yaml) :

```sh
mkdir -p docker_data/db docker_data/blossom2
sudo chown 10001 docker_data/blossom2          # l'image Blossom tourne en uid 10001
cp /chemin/de/votre/config.toml docker_data/config.toml
echo 'BLOSSOM2_PUBLIC_URL=https://blossom.example.org' > .env
docker compose up -d
```

Mise à jour : `docker compose pull && docker compose up -d`.

Les réglages (`.env`) et les écoutes sont décrits dans [`README.md`](README.md).
Changer une écoute sans redémarrer :

- relais : modifier `[network] listen` dans `docker_data/config.toml`, puis
  `docker compose kill -s HUP nostr_relay` ;
- Blossom : `docker compose exec blossom2 blossom2-rs listen <écoutes>`.

## Faire les images

Actions, `Server images`, `Run workflow`. La source est privée : le workflow la lit avec le
secret `NODUS_CHALLENGES_TOKEN` (jeton à grain fin, Contents en lecture seule sur
`wvmscs/nodus-challenges`).
