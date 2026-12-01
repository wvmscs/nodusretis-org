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

Dans un dossier du serveur, avec [`compose.yaml`](compose.yaml) :

```sh
mkdir -p docker_data/db docker_data/blossom2
curl -fsSL -o docker_data/config.toml https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/servers/relay-config.example.toml
echo 'BLOSSOM2_PUBLIC_URL=https://blossom.example.org' > .env
docker compose run --rm --no-deps --user 0 --entrypoint chown blossom2 10001:10001 /data
docker compose up -d
```

`docker_data/config.toml` : la configuration du relais. L'exemple
[`relay-config.example.toml`](relay-config.example.toml) donne chaque réglage, sa valeur par
défaut et son sens ; `[info]` nomme le relais.

Mise à jour : `docker compose pull && docker compose up -d`.

Les réglages (`.env`) et les écoutes sont décrits dans [`README.md`](README.md).
Changer une écoute sans redémarrer :

- relais : modifier `[network] listen` dans `docker_data/config.toml`, puis
  `docker compose kill -s HUP nostr_relay` ;
- Blossom : `docker compose exec blossom2 blossom2-rs listen <écoutes>`.

## Les images

Chaque image est fabriquée pour `linux/amd64` et `linux/arm64`, seulement à partir du code
fusionné, et publiée avec deux étiquettes : le commit de la source et `latest`.
