<!--
SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
SPDX-License-Identifier: GPL-3.0-or-later
-->

# Démo web de NodusRetis

Version anglaise : [`README.md`](README.md).

Essayez NodusRetis dans votre navigateur, sans rien installer. Chaque visiteur reçoit son
propre NodusRetis pour quelques minutes.

Le site est privé : l'accès se fait uniquement sur invitation (voir « Accès sur
invitation »).

## Ce que la démo montre

NodusRetis est une messagerie sans serveur central, entièrement distribuée :

- **Pas de compte dans NodusRetis.** NodusRetis ne demande ni nom, ni numéro de téléphone,
  ni adresse e-mail. En entrant, votre NodusRetis reçoit une identité nouvelle, rien qu'à
  vous. (Le site privé de la démo demande lui-même aux personnes invitées de se connecter :
  voir « Accès sur invitation ».)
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

- **Une page d'entrée** dit que le site est privé, présente la démo, ses conditions
  d'utilisation et l'adresse où signaler un message. La page d'entrée, `/assets/*` (les
  fichiers de la page publiée) et `/legal-notice` sont ouverts à tous ; toute autre page
  demande une connexion.
- **L'accès sur invitation** : une personne invitée ouvre son lien d'invitation, se
  connecte avec un fournisseur de connexion, et son navigateur est autorisé. Les fois
  suivantes, « Entrer » ouvre directement la démo dans ce navigateur.
- **Un accueil** donne à chaque visiteur sa propre instance NodusRetis, contrôle le nombre
  de visiteurs simultanés afin de garantir une bonne expérience, puis arrête et efface
  l'instance après quelques minutes. Quand toutes les places sont prises, un nouveau
  visiteur voit une page « démo pleine ».
- **Pendant le démarrage de l'instance**, une ligne au-dessus du jingle demande au visiteur
  de patienter (`starting_text` des textes). La page joue le jingle de NodusRetis une fois en
  entier, puis en boucle jusqu'à ce que l'instance soit prête. Une erreur l'arrête tout de
  suite (« démo pleine », démarrage en échec). Sous le jingle, un lien ouvre la page de la
  release, pour installer NodusRetis (`end_install_label`, `end_install_url` des textes).
  Quand le navigateur refuse un son que le visiteur n'a pas demandé (Safari par défaut), le
  jingle est joué sans son, avec un bouton pour activer le son.
- **La fin de la visite** : 30 secondes avant la fin, la page prévient le visiteur. À la
  fin, elle le remercie et l'invite à installer NodusRetis sur son propre appareil ou
  serveur. Ensuite seulement, l'instance est effacée. Le compte reste : une nouvelle visite
  part seulement de « Entrer » sur la page d'entrée ; recharger la page après la fin montre
  la fin.
- **Le NodusRetis de chaque visiteur** est celui de la version publiée. Certains réglages
  sont toutefois restreints.

## Exploitation

### Entrées

- Les navigateurs des visiteurs, à travers le frontal HTTPS (Caddy). Le frontal journalise
  chaque requête avec l'adresse du visiteur (derrière un proxy : `DEMO_TRUSTED_PROXIES`) ;
  Caddy écrit les valeurs des cookies et des autorisations `REDACTED`.
- L'instance de chaque visiteur est un nœud B2 de la version publiée : elle lit les
  relais et les listes d'un nœud B2, seulement à travers le conteneur Tor de la démo.
- Les réglages de `demo.env`, et les textes montrés aux visiteurs (`texts/fr.txt`,
  `texts/en.txt` : une ligne par texte, `nom = texte`), lus à chaque page.

### Données gardées et mises à jour

- Le nœud d'un visiteur (identité, messages, fichiers) : dans le système de fichiers en
  mémoire de l'instance (`DEMO_DATA_SIZE`, 64 Mo), jusqu'à son retrait : au plus
  2 × `DEMO_CULL_EVERY_SECONDS` (1 minute) après `DEMO_MAX_AGE_SECONDS` (15 minutes).
- Les journaux (avec les adresses des visiteurs) : journaux Docker des conteneurs, sans
  limite fixée par la démo ; leur rotation est la vôtre (options de journal de Docker,
  logrotate).
- La liste des instances pour les métriques : volume `demo-targets`, réécrite à chaque
  démarrage et arrêt d'instance.
- L'état du hub (instances en cours) : volume `hub-state`, à chaque démarrage et retrait.
- Les personnes invitées (nom, adresse mail validée, fournisseur et identifiant du compte
  chez lui, invitation utilisée) : volume `hub-state`, `demo-auth.sqlite`, jusqu'à la
  suppression du compte par l'administrateur.
- Les navigateurs autorisés (empreinte SHA-256 de leur identifiant, première et dernière
  utilisation) : même fichier, jusqu'à 30 jours après la fin de leur autorisation.
- Les invitations (empreinte SHA-256 du code, commentaire, échéance, usages) : même
  fichier, gardées (historique de l'administrateur).
- Le certificat HTTPS : volumes `caddy-data` et `caddy-config`, renouvelé par Caddy.
- L'état de Tor : en mémoire, jusqu'au redémarrage du conteneur.

### Métriques

- L'agent de supervision : le service `agent` de `compose.yaml`. Il lit les deux sources
  ci-dessous, garde seulement une liste fermée et l'envoie à la supervision de NodusRetis.
  Il demande un seul réglage : `DEMO_METRICS_TOKEN` dans `demo.env`, la clé d'envoi que
  donne la supervision. Sans elle, l'agent n'envoie rien et la démo marche comme avant.
- Celles du hub : `/hub/metrics` (JupyterHub), lisibles seulement avec un jeton :
  `DEMO_HUB_METRICS_TOKEN`, sinon un jeton que le hub fabrique, garde dans son volume
  d'état et donne à l'agent (`hub-token` dans le volume `demo-targets`).
- Le nœud de chaque instance : les métriques de `b2` sur `DEMO_B2_METRICS_LISTEN`, sur le
  réseau des instances seulement (`:9100` quand `DEMO_METRICS_TOKEN` est réglé, sinon
  arrêtées). Le hub liste les instances en cours dans `/run/demo-targets/instances.json`
  (format file_sd de Prometheus, étiquette `session` : aléatoire, jamais le nom du
  visiteur).

### Contrôles au démarrage et santé

Chaque conteneur vérifie ses conditions à son démarrage, et s'arrête avec un message qui
nomme celle qui manque (`docker compose logs <service>`) :

- le hub : les versions de ses paquets, ses pages, tous les textes dans chaque fichier
  de textes (le vôtre ou celui de l'image), l'image des instances sur le serveur, et `DEMO_MAX_INSTANCES` ×
  `DEMO_MEM_LIMIT` dans la mémoire du serveur ;
- le hub, pour le site privé : `DEMO_COOKIE_SECRET` (64 chiffres hexadécimaux), au moins
  un fournisseur de connexion, et les limites des invitations et des navigateurs sous leurs
  plafonds ;
- l'entrée (Caddy) : les mentions légales, `texts/legal.html` ou `texts/legal.txt`, écrites.

Le hub a un contrôle de santé Docker : `docker compose ps` le montre `unhealthy` quand il
ne répond pas, ou quand le nettoyeur d'inactivité, le nettoyeur à la demande ou la page
de session ne tourne pas, ou quand un texte manque. L'entrée (Caddy) aussi : `unhealthy`
quand les mentions légales manquent ou sont vides.

### Manuel

La page man [`docs/man/nodusretis-demo.fr.md`](docs/man/nodusretis-demo.fr.md), ce README
et les commentaires de [`demo.env.example`](demo.env.example).

### Gestion des données

- Rétention : rien de ce que fait un visiteur dans NodusRetis ne survit à son instance. Une instance est
  retirée après `DEMO_MAX_AGE_SECONDS` et le message de fin, ou plus tôt si elle est
  inactive (`DEMO_IDLE_SECONDS`, plus court quand la démo est pleine à
  `DEMO_BUSY_PERCENT`) ; la vérification passe toutes les `DEMO_CULL_EVERY_SECONDS`. Si
  le nettoyeur ne tourne pas, une instance s'arrête d'elle-même un passage plus tard.
  Aucune instance n'est arrêtée seulement pour faire de la place à un nouveau visiteur.
- Les journaux gardent les adresses des visiteurs sans limite fixée par la démo : leur
  rotation est la vôtre.
- Purge : `docker compose --env-file demo.env down` arrête tout ; retirer les volumes
  oublie l'état du hub et le certificat.
- Formats : ceux du nœud B2 ; base SQLite de JupyterHub ; fichiers de Caddy.

### Recommandations et estimations

Tirées des réglages, pas encore mesurées :

- Mémoire : jusqu'à `DEMO_MAX_INSTANCES` × `DEMO_MEM_LIMIT` (50 × 256 Mo, environ 13 Go),
  plus le hub, Tor et Caddy. Le hub ne démarre pas si c'est plus que la mémoire du
  serveur : baisser `DEMO_MAX_INSTANCES` sur un petit serveur.
- Processeur : jusqu'à `DEMO_MAX_INSTANCES` × `DEMO_CPU_LIMIT` (50 × 0,5 = 25 processeurs)
  si toutes les instances travaillent ; en général bien moins.
- Disque : les images et quelques Mo de volumes. Les données des visiteurs restent en
  mémoire.
- Réseau : le trafic B2 de chaque instance, à travers Tor, plus la page ; dépôts limités
  à `DEMO_MAX_UPLOAD_MB` par fichier.

## Accès sur invitation

Tout le site est fermé, sauf la page d'entrée, `/assets/*` et `/legal-notice`. Une
personne entre avec une invitation, un fournisseur de connexion et un navigateur autorisé.

### Fournisseurs de connexion

Réglez au moins un fournisseur dans `demo.env`. Chaque fournisseur demande une application
que vous enregistrez chez lui, avec cette adresse de retour :
`https://<DEMO_HOST>/hub/oauth_callback` (ou `<DEMO_PUBLIC_URL>/hub/oauth_callback`).

- **Google** : console Google Cloud, « API et services », « Identifiants », un ID client
  OAuth de type « Application Web », avec l'adresse de retour ci-dessus. Réglages
  `DEMO_OAUTH_GOOGLE_ID`, `DEMO_OAUTH_GOOGLE_SECRET`. Google donne une adresse validée.
- **GitHub** : « Settings », « Developer settings », « OAuth Apps », « New OAuth App »,
  avec l'adresse de retour ci-dessus comme « Authorization callback URL ». Réglages
  `DEMO_OAUTH_GITHUB_ID`, `DEMO_OAUTH_GITHUB_SECRET`. La démo prend l'adresse principale du
  compte, si elle est vérifiée.
- **Apple** : compte Apple Developer, « Certificates, Identifiers & Profiles » : un
  Services ID avec « Sign in with Apple » et l'adresse de retour ci-dessus, et une clé avec
  « Sign in with Apple ». Réglages `DEMO_OAUTH_APPLE_ID` (le Services ID),
  `DEMO_OAUTH_APPLE_TEAM` (l'ID d'équipe), `DEMO_OAUTH_APPLE_KEY_ID`, `DEMO_OAUTH_APPLE_KEY`
  (le fichier `.p8` en base64 sur une ligne : `base64 -w0 AuthKey_XXX.p8`). Apple donne le
  nom seulement à la première connexion, et l'adresse peut être une adresse relais
  d'Apple.

Les secrets de `demo.env` restent dans ce fichier (0600). La démo ne garde aucun jeton
d'un fournisseur.

### Invitations et comptes

Commandes, sur le serveur, dans le dossier de `compose.yaml` :

```sh
docker compose --env-file ~/.config/nodusretis-demo/demo.env exec hub demo-admin invite "commentaire" [jours]
docker compose --env-file ~/.config/nodusretis-demo/demo.env exec hub demo-admin link "commentaire" [jours] [usages]
docker compose --env-file ~/.config/nodusretis-demo/demo.env exec hub demo-admin invitations
docker compose --env-file ~/.config/nodusretis-demo/demo.env exec hub demo-admin accounts
docker compose --env-file ~/.config/nodusretis-demo/demo.env exec hub demo-admin accounts --name <compte> "nom"
docker compose --env-file ~/.config/nodusretis-demo/demo.env exec hub demo-admin revoke invitation <n>
docker compose --env-file ~/.config/nodusretis-demo/demo.env exec hub demo-admin revoke browser <n>
docker compose --env-file ~/.config/nodusretis-demo/demo.env exec hub demo-admin remove <compte>
docker compose --env-file ~/.config/nodusretis-demo/demo.env exec hub demo-admin remove --invitation <n>
```

- `invite` donne un lien à usage unique (`DEMO_INVITE_DAYS`, 7 jours par défaut, 30 au
  plus).
- `link` donne un lien à usages comptés (`DEMO_LINK_DAYS`, 30 jours, 365 au plus ;
  `DEMO_LINK_USES`, 10 usages, 100 au plus).
- `revoke browser` met fin à l'autorisation d'un navigateur et arrête l'instance du compte
  en quelques secondes. Les autres navigateurs du compte restent autorisés.
- `remove` supprime le compte, ses navigateurs et son instance. `remove --invitation`
  supprime tous les comptes créés par une invitation ou un lien.
- Aucune liste ne montre un code : la démo n'en garde que l'empreinte SHA-256.

Un navigateur autorisé entre sans nouvelle connexion jusqu'à `DEMO_BROWSER_IDLE_DAYS` (90)
jours sans usage, `DEMO_BROWSER_MAX_DAYS` (365) jours après son autorisation, ou une
révocation. Un compte a au plus `DEMO_BROWSERS_PER_ACCOUNT` (5) navigateurs. Un nouveau
navigateur d'un compte connu demande seulement la connexion
(`DEMO_NEW_BROWSER_NEEDS_INVITATION=no`) ou une nouvelle invitation (`yes`). Le cookie d'un
navigateur autorisé suffit pour entrer : un cookie copié entre aussi, jusqu'à une
révocation.

## L'installer

La démonstration fonctionne sur serveurs Linux amd64 ou arm64 (Raspberry Pi par exemple).

Il faut disposer d'un nom de domaine valide (par exemple `demo.nodusretis.org`), dirigé
vers ce serveur.

Dans le compte qui fera tourner la démo, tapez ces deux lignes :

```sh
curl -fsSLO https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/demo/install.sh
bash install.sh --host demo.nodusretis.org --contact abuse@nodusretis.org
```

Avant, écrivez vos mentions légales (`~/.config/nodusretis-demo/texts/legal.html` ou
`legal.txt`) et réglez au moins un fournisseur de connexion dans
`~/.config/nodusretis-demo/demo.env` (voir « Accès sur invitation »). Le script crée
`DEMO_COOKIE_SECRET` une fois.

La démo s'ouvre ensuite à l'adresse https://demo.nodusretis.org/.

Pour mettre la démo à jour, relancez simplement `bash install.sh`. Les textes montrés
aux visiteurs sont dans `~/.config/nodusretis-demo/texts/` : à vous de les changer, ils
sont gardés à chaque mise à jour.

### Ce qui change à une mise à jour

À chaque mise à jour, le `compose.yaml` de la démo est remplacé par celui de la nouvelle
version (dans la nouvelle image du hub, `/srv/demo/compose.yaml`) ; votre `demo.env` et
vos textes sont gardés. Ce qu'il faut changer en plus, par version :

Septième mise à jour (la fin d'une visite efface toujours le nœud) :

- Le nœud d'une instance écrit son journal dans un fichier de l'instance, et l'instance
  le recopie dans le journal du conteneur. Avant, le nœud écrivait par le programme qui
  sert la page du visiteur. Ce programme s'arrête en premier à la fin d'une visite :
  ensuite, le nœud pouvait arrêter son propre travail, et `b2 panic` ne l'effaçait pas.
  Rien ne change sur le serveur : aucun fichier, aucun réglage.

Sixième mise à jour (un redémarrage du hub garde les visites) :

- Un redémarrage du hub, ou une nouvelle image du hub, ne termine plus les visites en
  cours. Le hub n'arrête aucune instance quand il s'arrête. Sa base reste dans le volume
  d'état (`hub-state`) : le nouveau hub retrouve les instances qui tournent. Rien ne
  change sur le serveur : ni fichier, ni réglage.
- Les métriques de la démo arrivent à la supervision de NodusRetis : nouveau service
  `agent` dans `compose.yaml` (section « Métriques »). Pour les envoyer, ajouter une ligne
  à `demo.env` : `DEMO_METRICS_TOKEN=<la clé d'envoi que donne la supervision>`. Sans cette
  ligne, rien n'est envoyé et rien d'autre ne change.

Images de décembre 2026, cinquième mise à jour (la fin d'une visite libère tout) :

- L'entrée ne répond plus « erreur 500 » quand le hub est lent : le hub n'acceptait les
  jetons de la page de session que dans la seconde après la dernière vérification du
  visiteur. Un visiteur ne peut plus créer de jeton d'API ni partager son instance.
- À sa fin, chaque instance libère ce que son nœud tient : elle quitte ses serveurs (elle
  supprime un serveur dont elle est le dernier administrateur) et ses canaux, abandonne
  les messages privés pas encore remis, retire ses favoris, refuse ses conversations
  privées (le correspondant est prévenu). Puis le nœud est effacé, et ses listes de
  relais privés sont retirées. Les messages déjà envoyés restent. Avant de partir, elle
  écrit un dernier message dans chacun de ses canaux, sauf les canaux géohash publics (`geo:`) : `DEMO_LEAVE_TEXT` (nouveau réglage,
  « a quitté la session » par défaut ; vide : pas de message).
- Une fin dure au plus `DEMO_END_SECONDS` (nouveau réglage, 120 par défaut, 140 au plus).
  Dans `compose.yaml`, le hub a `stop_grace_period: 150s`, pour que Tor tourne jusqu'à
  la fin de chaque instance.
- Obligatoire, si votre `demo.env` a la ligne `DEMO_LEAVE_SECONDS=3` : la changer en
  `DEMO_LEAVE_SECONDS=90` (la nouvelle valeur par défaut). Avec 3 s, l'effacement coupe
  les départs. Le hub refuse de démarrer si `DEMO_LEAVE_SECONDS` dépasse
  `DEMO_END_SECONDS - 20`.

Images de décembre 2026, quatrième mise à jour (un serveur pour chaque instance) :

- Facultatif : `B2_CHANNELS` prend aussi le lien d'invitation d'un serveur
  (`nodusretis://server?…`). Chaque instance entre dans le serveur à son démarrage et le
  quitte à sa fin.
- Nouveau réglage, avec sa valeur par défaut : `DEMO_LEAVE_SECONDS` (3), le temps dont
  l'instance dispose, à sa fin, pour envoyer son départ de chaque serveur.

Images de décembre 2026, troisième mise à jour (site privé, accès sur invitation) :

- Obligatoire : `DEMO_COOKIE_SECRET` dans `demo.env`, 64 chiffres hexadécimaux
  (`openssl rand -hex 32`). Sans lui, le hub ne démarre pas et le dit.
- Obligatoire : au moins un fournisseur de connexion dans `demo.env` (voir « Accès sur
  invitation »). Sans lui, le hub ne démarre pas et le dit.
- Obligatoire si vous avez vos propres textes : les lignes `login_title`, `login_text`,
  `login_with`, `home_label`, `refused_title`, `invite_invalid`, `refused_invitation`,
  `refused_mail`, `refused_browsers`, `refused_generic` dans chacun de vos fichiers
  (`fr.txt`, `en.txt`). Copiez-les des fichiers de l'image (`/srv/jupyterhub/texts/`).
- Facultatif : les mentions légales en page web, `legal.html` à côté de `legal.txt` (elle
  passe en premier). La page d'entrée est dans l'image : elle dit que le site est privé.
- Nouveaux réglages, avec leur valeur par défaut : `DEMO_PUBLIC_URL`, `DEMO_INVITE_DAYS`,
  `DEMO_LINK_DAYS`, `DEMO_LINK_USES`, `DEMO_BROWSER_IDLE_DAYS`, `DEMO_BROWSER_MAX_DAYS`,
  `DEMO_BROWSERS_PER_ACCOUNT`, `DEMO_NEW_BROWSER_NEEDS_INVITATION`.
- Les comptes des visiteurs d'avant restent dans la base du hub. Ils ne peuvent pas se
  connecter : aucune identité de fournisseur ne leur est attachée.

Images de décembre 2026, deuxième mise à jour (jingle, lien d'installation, ligne
« patientez », 15 minutes) :

- Obligatoire si vous avez vos propres textes : la ligne `starting_text` dans chacun de vos
  fichiers (`fr.txt`, `en.txt`). Copiez-la des fichiers de l'image
  (`/srv/jupyterhub/texts/`). Sans elle, le hub ne démarre pas et nomme le texte manquant.
- Une visite dure 15 minutes par défaut. Si votre `demo.env` fixe `DEMO_MAX_AGE_SECONDS`,
  il garde votre valeur.

Images du 7 décembre 2026 (fin de visite, page « démo pleine », contrôles au démarrage,
métriques) :

- Obligatoire : vos mentions légales, écrites dans `legal.txt` du dossier des textes
  (`texts/` à côté de `compose.yaml`, ou `DEMO_TEXTS`), montrées à `/legal-notice` et
  liées depuis l'accueil. Sans elles, l'entrée (caddy) ne démarre pas et le dit.
- `DEMO_LEGAL_NOTICE` n'est plus lu : retirez-le de `demo.env`.
- `demo.env` : `DEMO_MAX_INSTANCES` × `DEMO_MEM_LIMIT` doit tenir dans la mémoire du
  serveur ; sinon le hub ne démarre pas et donne les deux valeurs.
- Derrière NGINX, pour que les journaux gardent l'adresse du visiteur et non celle de
  NGINX : `DEMO_TRUSTED_PROXIES` (l'adresse de NGINX) dans `demo.env`, et
  `proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;` dans le fichier de NGINX.
- Facultatif : vos propres textes (`fr.txt`, `en.txt`, dans `texts/` à côté de
  `compose.yaml` ou dans `DEMO_TEXTS` ; sans eux, les textes de l'image ; Docker crée
  alors un dossier `texts/` vide au premier démarrage, sans effet), et les métriques
  (`DEMO_B2_METRICS_LISTEN`, `DEMO_HUB_METRICS_TOKEN` ; vides : aucune).

### L'installer sans le script

Dans le compte qui fera tourner la démo :

```bash
# Docker 29.10.1, sans root, et son greffon compose 5.8.1 : versions figées, chaque
# fichier vérifié avec son SHA-256 publié.
a="$(uname -m)"
d="https://download.docker.com/linux/static/stable/$a"
c="https://github.com/docker/compose/releases/download/v5.8.1/docker-compose-linux-$a"
tmp="$(mktemp -d)"
for f in "$d/docker-29.10.1.tgz" "$d/docker-rootless-extras-29.10.1.tgz" "$c"; do
  (cd "$tmp" && curl -fsSLO "$f" && curl -fsSL "$f.sha256" | sha256sum -c)
done
mkdir -p ~/bin ~/.docker/cli-plugins
tar -xzf "$tmp/docker-29.10.1.tgz" -C ~/bin --strip-components=1
tar -xzf "$tmp/docker-rootless-extras-29.10.1.tgz" -C ~/bin --strip-components=1
install -m 0755 "$tmp/docker-compose-linux-$a" ~/.docker/cli-plugins/docker-compose
export PATH="$HOME/bin:$PATH"
dockerd-rootless-setuptool.sh install
export DOCKER_HOST="unix:///run/user/$(id -u)/docker.sock"

# Fichiers et réglages de la démo, pris dans l'image du hub de la version installée :
# les fichiers et les images vont toujours ensemble. latest, ou l'étiquette d'une release.
v=latest
hub="ghcr.io/wvmscs/nodusretis-demo-hub:$v"
docker pull "$hub"
docker run --rm "$hub" cat /srv/demo/compose.yaml > compose.yaml
docker run --rm "$hub" cat /srv/demo/demo.env.example > demo.env
mkdir -p texts
docker run --rm "$hub" cat /srv/demo/texts/fr.txt > texts/fr.txt
docker run --rm "$hub" cat /srv/demo/texts/en.txt > texts/en.txt
nano texts/legal.html  # vos mentions légales (ou legal.txt), montrées à /legal-notice
chmod 600 demo.env
sed -i -e "s|^DEMO_VERSION=.*|DEMO_VERSION=$v|" \
  -e "s|^DEMO_HOST=.*|DEMO_HOST=demo.votredomaine.fr|" \
  -e "s|^DEMO_REPORT_CONTACT=.*|DEMO_REPORT_CONTACT=abuse@votredomaine.fr|" \
  -e "s|^DEMO_ENV_FILE=.*|DEMO_ENV_FILE=$PWD/demo.env|" \
  -e "s|^DOCKER_SOCK=.*|DOCKER_SOCK=/run/user/$(id -u)/docker.sock|" demo.env
# La clé qui signe les cookies, faite une fois (64 chiffres hexadécimaux).
sed -i "s|^DEMO_COOKIE_SECRET=.*|DEMO_COOKIE_SECRET=$(od -An -N32 -tx1 /dev/urandom | tr -d ' \n')|" demo.env
nano demo.env   # au moins un fournisseur de connexion : voir « Accès sur invitation »

# Démarrage
docker compose --env-file demo.env up -d

# fonctionnement permanent
sudo loginctl enable-linger "$USER"
```

Les textes montrés aux visiteurs sont dans `texts/fr.txt` et `texts/en.txt` : changez-les
à votre guise, sans redémarrage. Un texte retiré pendant que la démo tourne :
`docker compose ps` montre le hub `unhealthy`, et `docker inspect` donne la raison.

Mise à jour, avec la version dans `DEMO_VERSION` (`latest`, ou l'étiquette de la nouvelle
release) :

```sh
v=latest
sed -i -e "s|^DEMO_VERSION=.*|DEMO_VERSION=$v|" demo.env
hub="ghcr.io/wvmscs/nodusretis-demo-hub:$v"
docker pull "$hub"
docker run --rm "$hub" cat /srv/demo/compose.yaml > compose.yaml
docker compose --env-file demo.env pull
docker compose --env-file demo.env up -d
```

`compose.yaml` vient de l'image du hub que `docker compose pull` utilise ensuite : les
fichiers et les images sont de la même version. Votre `demo.env` et vos textes sont
gardés. Un réglage ou un texte ajouté par la nouvelle version : le conteneur concerné ne
démarre pas et le nomme (`docker compose --env-file demo.env logs hub caddy`) ;
ajoutez-le, depuis `docker run --rm "$hub" cat /srv/demo/demo.env.example` ou
`/srv/demo/texts/`.

### Derrière un proxy NGINX

Pour le cas où NGINX, sur un autre ordinateur, reçoit les ports 80 et 443 du nom de la
démo. NGINX termine HTTPS avec son propre certificat et passe les requêtes à la démo, en
HTTP. La démo n'a alors pas de certificat à elle.

Dans les exemples ci-dessous, le nom est `demo.votredomaine.fr`, il est dirigé vers
l'ordinateur de NGINX, qui a l'adresse `192.0.2.20`, et l'ordinateur de la démo a
l'adresse `192.0.2.10`.

**1. Sur l'ordinateur de la démo**, dans le compte de la démo, dans le dossier de
`demo.env` :

```sh
sed -i -e "/^DEMO_SCHEME=/d" -e "/^DEMO_TRUSTED_PROXIES=/d" \
  -e "s|^DEMO_HTTP_PORT=.*|DEMO_HTTP_PORT=8080|" \
  -e "s|^DEMO_HTTPS_PORT=.*|DEMO_HTTPS_PORT=8443|" demo.env
echo "DEMO_SCHEME=http" >> demo.env
# L'adresse de l'ordinateur de NGINX : la démo journalise alors l'adresse du visiteur, pas celle de NGINX.
echo "DEMO_TRUSTED_PROXIES=192.0.2.20" >> demo.env
docker compose --env-file demo.env up -d
```

Avec le script, le fichier des réglages est `~/.config/nodusretis-demo/demo.env` : lancez
les mêmes `sed` et `echo` sur lui, puis `bash install.sh`.

La démo répond maintenant en HTTP sur le port 8080, et seulement pour son nom. Laissez
seulement l'ordinateur de NGINX joindre ce port.

**2. Sur l'ordinateur de NGINX** (Debian ou Ubuntu), en administrateur :

```sh
apt install nginx certbot python3-certbot-nginx

# Le nom de la démo, et l'ordinateur de la démo avec son port.
host=demo.votredomaine.fr
demo=192.0.2.10:8080

# Le certificat du nom, renouvelé par certbot.
certbot certonly --nginx -d "$host"

curl -fsSL -o /etc/nginx/conf.d/nodusretis-demo.conf \
  https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/demo/nginx/nodusretis-demo.conf
sed -i -e "s|demo.example.org|$host|g" -e "s|192.0.2.10:8080|$demo|" \
  /etc/nginx/conf.d/nodusretis-demo.conf

nginx -t && systemctl reload nginx
```

Le fichier [`nginx/nodusretis-demo.conf`](nginx/nodusretis-demo.conf), commenté :

- port 80 : les vérifications du certificat, et les visiteurs envoyés vers HTTPS ;
- port 443 : HTTPS avec le certificat de `certbot`, puis les requêtes passées à la démo
  avec le nom conservé (la démo n'accepte que son propre nom) ;
- pas de mise en mémoire tampon et un délai d'une heure : la page reçoit ses messages sur
  une connexion gardée ouverte ;
- jusqu'à 10 Mo par requête : les fichiers qu'envoie un visiteur (`DEMO_MAX_UPLOAD_MB`,
  8 Mo par défaut) ;
- l'adresse du visiteur passée dans `X-Forwarded-For`, journalisée par la démo ; pas de
  journal des accès dans NGINX lui-même.

**Résultat.** `nginx -t` affiche `test is successful`. `curl -I http://demo.votredomaine.fr/`
répond `301` vers `https://`. https://demo.votredomaine.fr/ ouvre la page d'entrée de la
démo, avec le certificat de l'ordinateur de NGINX.
