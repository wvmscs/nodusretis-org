<!--
SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
SPDX-License-Identifier: GPL-3.0-or-later
-->

# Serveurs NodusRetis : relais Nostr et serveur Blossom

Version anglaise (référence) : [`README.md`](README.md).

Deux images sur ghcr.io, fabriquées sur hiha par le scénario `images-serveurs` de
nodus-retis :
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

Sur hiha : workflow `Qualification` de nodus-retis, scénario `images-serveurs`. Chaque
image est fabriquée pour `linux/amd64` et `linux/arm64`.

- `images-serveurs` : un essai. Il fabrique les deux images et ne pousse rien.
- `images-serveurs,publish` : il fabrique les deux images et les pousse avec deux
  étiquettes : le commit de la source et `latest`. Seulement depuis `main` : seul le code
  fusionné est publié.
