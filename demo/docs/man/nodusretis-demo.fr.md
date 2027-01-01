<!--
SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
SPDX-License-Identifier: GPL-3.0-or-later
-->
<!-- translation of en: eeab2ae2a5e0 -->

# nodusretis-demo - démo web privée de NodusRetis

## SYNOPSIS

`docker compose --env-file` *demo.env* *commande*

## DESCRIPTION

La démo donne à chaque visiteur son propre NodusRetis pendant quelques minutes, dans un
navigateur web. Elle tourne avec le Docker sans root d'un compte, à partir de quatre
images : l'entrée (`caddy`), l'accueil (`hub`, JupyterHub), le client Tor partagé (`tor`)
et l'instance de chaque visiteur, que le hub démarre et supprime. Chaque instance est un
nœud B2 de la version publiée. Elle joint les relais par Tor seulement.

Le visiteur voit un avertissement 30 secondes avant la fin, puis un message de
remerciement avec les liens d'installation. Ensuite seulement, l'instance est supprimée.
Quand toutes les places sont prises, un nouveau visiteur voit une page « démo pleine ».

Le site est privé. Seuls la page d'entrée, `/assets/*` et `/legal-notice` sont ouverts.
Une personne entre avec une invitation de l'administrateur (`demo-admin`), un fournisseur
de connexion (Google, GitHub, Apple) et un navigateur autorisé.

Chaque conteneur vérifie ses conditions à son démarrage. S'il en manque une, il s'arrête
et la nomme dans son journal. Le hub et l'entrée ont aussi un contrôle de santé Docker.

## COMMANDES

- `up -d`: Démarre la démo, ou applique une modification de `demo.env` ou de `compose.yaml`.
- `pull`: Récupère les images de `DEMO_VERSION`, celle des instances aussi.
- `ps`: Montre les conteneurs. `unhealthy` : la raison est dans `docker inspect`.
- `logs` *service*: Montre le journal de `hub`, `caddy` ou `tor`. Un refus de démarrer y est écrit.
- `down`: Arrête la démo et supprime les instances en cours.
- `exec hub demo-admin` *commande*: Invitations et comptes : `invite`, `link`,
  `invitations`, `accounts`, `revoke invitation` *n*, `revoke browser` *n*, `remove`
  *compte*, `remove --invitation` *n*. Sans commande : la liste.

## ENVIRONNEMENT

Tous les réglages sont dans `demo.env`. Ses commentaires les décrivent un par un. Les
principaux :

- `DEMO_HOST`: Nom public de la démo.
- `DEMO_SCHEME`: `https` (certificat de la démo) ou `http` (derrière un proxy).
- `DEMO_HTTP_PORT`, `DEMO_HTTPS_PORT`: Ports de l'entrée sur cet ordinateur.
- `DEMO_TRUSTED_PROXIES`: Adresses du proxy, pour que les journaux gardent l'adresse du visiteur.
- `DEMO_REPORT_CONTACT`: Où un visiteur signale un message.
- `DEMO_VERSION`: Version des images : l'étiquette d'une release, ou `latest`.
- `DEMO_ENV_FILE`: Ce fichier lui-même, donné au hub.
- `DOCKER_SOCK`: Socket du Docker sans root du compte.
- `DEMO_TEXTS`: Dossier des textes. Par défaut : `texts` à côté de `compose.yaml`.
- `DEMO_MAX_INSTANCES`, `DEMO_MEM_LIMIT`: Places, et mémoire d'une instance. Leur produit doit tenir dans la mémoire du serveur, sinon le hub ne démarre pas.
- `DEMO_MAX_AGE_SECONDS`: Durée d'une visite.
- `DEMO_IDLE_SECONDS`, `DEMO_CULL_EVERY_SECONDS`: Inactivité avant une suppression, et fréquence du contrôle.
- `DEMO_METRICS_TOKEN`: Clé d'envoi de l'agent de supervision. Vide : aucune métrique envoyée.
- `DEMO_B2_METRICS_LISTEN`, `DEMO_HUB_METRICS_TOKEN`: Métriques des instances et du hub. Vide : `:9100` et un jeton fabriqué par le hub quand `DEMO_METRICS_TOKEN` est réglé, sinon aucune.
- `B2_NOSTR_RELAYS`, `B2_CHANNELS`: Relais et premiers canaux de chaque instance (un serveur : son lien d'invitation, `nodusretis://server?…`).
- `DEMO_COOKIE_SECRET`: Clé qui signe les cookies, 64 chiffres hexadécimaux. Obligatoire.
- `DEMO_OAUTH_GOOGLE_*`, `DEMO_OAUTH_GITHUB_*`, `DEMO_OAUTH_APPLE_*`: Fournisseurs de connexion. Un au moins.
- `DEMO_INVITE_DAYS`, `DEMO_LINK_DAYS`, `DEMO_LINK_USES`: Invitations.
- `DEMO_BROWSER_IDLE_DAYS`, `DEMO_BROWSER_MAX_DAYS`, `DEMO_BROWSERS_PER_ACCOUNT`, `DEMO_NEW_BROWSER_NEEDS_INVITATION`: Navigateurs autorisés.

## FICHIERS

- `compose.yaml`: Les services. À chaque mise à jour, prenez celui de la nouvelle image du hub : `docker run --rm ghcr.io/wvmscs/nodusretis-demo-hub:latest cat /srv/demo/compose.yaml`.
- `demo.env`: Les réglages, mode 600. Modèle : `/srv/demo/demo.env.example` dans l'image du hub.
- `texts/legal.html` ou `texts/legal.txt`: Vos mentions légales, affichées à `/legal-notice`. Obligatoire : sans lui, l'entrée ne démarre pas.
- `texts/fr.txt`, `texts/en.txt`: Textes montrés aux visiteurs, une ligne `nom = texte` chacun, lus à chaque page. Sans eux, les textes de l'image.
- Volumes `hub-state`, `caddy-data`, `caddy-config`: État du hub (avec `demo-auth.sqlite` : invitations, comptes, navigateurs) et certificat de l'entrée.

Les journaux gardent les adresses des visiteurs. La démo ne fixe aucune limite : leur
rotation est la vôtre. Les données d'un visiteur restent dans la mémoire de son instance
et disparaissent avec elle.

## EXEMPLES

- `docker compose --env-file demo.env up -d`: Démarre ou met à jour la démo.
- `docker compose --env-file demo.env logs caddy`: Lit pourquoi l'entrée ne démarre pas.
- `docker compose --env-file demo.env ps`: Vérifie que le hub et l'entrée sont en bonne santé.

## VOIR AUSSI

`demo/README.fr.md` de nodusretis-org (installation, mise à jour, proxy, exploitation),
`demo.env.example`.
