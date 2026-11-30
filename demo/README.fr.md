<!--
SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
SPDX-License-Identifier: GPL-3.0-or-later
-->

# Démo web de NodusRetis

Version anglaise : [`README.md`](README.md).

Essayer NodusRetis dans un navigateur, sans rien installer. Chaque visiteur reçoit son
propre NodusRetis pour quelques minutes, puis il est effacé. La démo montre toujours la
dernière version publiée.

## Ce que la démo montre

Le vrai NodusRetis, celui des applications publiées, dans un navigateur :

- **Pas de compte.** Ni nom, ni numéro de téléphone, ni adresse e-mail : chaque visiteur
  reçoit en entrant une identité nouvelle, à lui.
- **Des discussions de groupe** dans des canaux publics, avec les autres visiteurs et avec
  les personnes qui utilisent les applications NodusRetis.
- **Des canaux de lieu**, partagés avec les personnes qui utilisent les applications
  bitchat près de ce lieu.
- **Des messages privés**, chiffrés : seul le correspondant peut les lire.
- **Par Tor** : les relais ne voient pas l'adresse d'où partent les messages.
- **Le bouton panique** : il efface vraiment l'identité et les messages.

Ce que la démo ne montre pas : le réseau Bluetooth entre téléphones et ordinateurs
proches, qui demande les applications.

## Installer

Sur un ordinateur Linux (amd64 ou arm64), dans le compte qui fera tourner la démo (pas
root) :

```sh
curl -fsSLO https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/demo/install.sh
bash install.sh --host demo.example.org --contact abuse@example.org
```

- `--host` : l'adresse web de la démo. Faites pointer ce nom vers l'ordinateur.
- `--contact` : l'adresse où les visiteurs signalent un message.

Le script installe Docker pour ce compte s'il n'y est pas (sans root), puis démarre la
démo. Ouvrez `https://demo.example.org/`.

## Mettre à jour

Relancez la même commande. Vos réglages sont gardés.

## Réglages

Les réglages sont dans `~/.config/nodusretis-demo/demo.env`. Modifiez-les, puis relancez
`bash install.sh`. Les principaux :

| Réglage | Par défaut | Rôle |
| --- | --- | --- |
| `DEMO_MAX_INSTANCES` | 50 | combien de visiteurs en même temps |
| `DEMO_MAX_AGE_SECONDS` | 300 | combien de temps un visiteur garde son NodusRetis |
| `DEMO_HTTP_PORT`, `DEMO_HTTPS_PORT` | 80, 443 | les ports, si l'ordinateur refuse 80 et 443 aux comptes |
| `DEMO_VERSION` | latest | une version à montrer au lieu de la dernière, par exemple `snapshot_0.32` |

## Signalement

Un visiteur signale un message avec l'empreinte de son auteur. Pour arrêter le
NodusRetis de ce visiteur :

```sh
nodusretis-demo-stop-instance "9F8B 5275 74E3"
```

## Arrêter

```sh
bash install.sh --uninstall
```

## Fonctionnement

À chaque version publiée, GitHub construit les images de la démo à partir du
`NodusRetis-linux.sh` de cette version (après avoir vérifié sa signature) et les dépose
sur ghcr.io (`ghcr.io/wvmscs/nodusretis-demo`). L'ordinateur ne fait que les télécharger.

Un visiteur voit d'abord la page d'entrée (conditions d'utilisation, adresse de
signalement). Ensuite JupyterHub lui démarre un NodusRetis, avec une nouvelle identité,
et l'efface après `DEMO_MAX_AGE_SECONDS`. Les NodusRetis des visiteurs n'utilisent que
les relais du projet, par Tor, et ne peuvent pas changer ces réglages.
