<!--
SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
SPDX-License-Identifier: GPL-3.0-or-later
-->

# B2 — textes de présentation

Textes de présentation (marketing), version du 04/11/2026. Version de référence en anglais : [`presentation.md`](presentation.md).

## Constellation B2 (nom provisoire)

**Le réseau qui passe là où Internet ne passe pas.**

Constellation B2 est une messagerie libre, chiffrée et sans compte, qui fonctionne de téléphone à téléphone en Bluetooth, sans Internet ni opérateur. Chaque appareil relaie les messages des autres : le réseau est maillé (*mesh*) et grandit avec chaque participant.

Constellation B2 parle la même langue radio que bitchat. L'appli bitchat de l'App Store, sans aucune modification, échange déjà messages publics et photos avec Constellation B2 ; les essais avec bitchat Android et Airhop sont prévus.

Messages privés chiffrés de bout en bout, messages publics signés contre l'usurpation d'identité, identifiants radio renouvelés pour empêcher le pistage, et un bouton panique provoquant l'oubli.

De petits relais à microcontrôleur (ESP32), mis à jour à distance par des ordres signés, ou un Raspberry Pi étendent la portée. Des passerelles relient les îlots par Internet (Nostr, Tor) ou, bientôt, en Wi-Fi direct (ad hoc) et, sur invitation, à des salons privés Discord ou Matrix.

Un seul cœur en Rust, scellé par signature numérique, pour tous les appareils. Des applications certifiées Constellation B2 sont prévues pour iOS, Android, macOS, Windows et Linux, ainsi que des services IA optionnels (traduction, aide à la modération) et une interface pour les agents IA.

Logiciel libre (GPL-3.0), prototype en cours de qualification. — @wvmscs

### English version

**The network that gets through where the Internet does not.**

Constellation B2 is free, encrypted, account-free messaging that works phone to phone over Bluetooth, with no Internet and no operator. Every device relays the messages of the others: the network is a *mesh*, and it grows with every participant.

Constellation B2 speaks the same radio language as bitchat. The bitchat app from the App Store, unmodified, already exchanges public messages and photos with Constellation B2; tests with bitchat Android and Airhop are planned.

Private messages encrypted end to end, public messages signed against impersonation, radio identifiers renewed to prevent tracking, and a panic button that makes the device forget.

Small microcontroller relays (ESP32), updated remotely by signed orders, or a Raspberry Pi extend the range. Gateways link islands over the Internet (Nostr, Tor) or, soon, direct Wi-Fi (ad hoc) and, by invitation, to private Discord or Matrix rooms.

One core written in Rust, sealed by a digital signature, for every device. Certified Constellation B2 apps are planned for iOS, Android, macOS, Windows and Linux, along with optional AI services (translation, moderation help) and an interface for AI agents.

Free software (GPL-3.0), prototype in qualification. — @wvmscs

## Texte long

**[NOM] : communiquer librement, même quand le réseau tombe.**

Un concert, une manifestation, des road trips à moto, une coupure d'Internet : il suffit de quelques téléphones pour que [NOM] (projet B2) fonctionne. Pas de compte, pas de numéro de téléphone, pas de serveur central. Les messages voyagent d'appareil en appareil, en Bluetooth basse consommation.

### Un réseau maillé, qui grandit avec ses membres

Dans un réseau classique, tout passe par un serveur. Dans un réseau maillé (*mesh*), chaque appareil reçoit les messages de ses voisins et les retransmet aux siens. Un message saute ainsi de proche en proche, bien au-delà de la portée d'un seul téléphone. Plus il y a de participants, plus le réseau est étendu et solide. Les doublons sont écartés et chaque message a une durée de vie limitée, pour ne pas saturer les ondes.

Il suffit qu'une seule borne de la constellation [NOM] soit reliée à l'extérieur pour que tout le voisinage en profite : ses passerelles apportent la connexion avec le reste du monde et l'accès à des services.

Et si le destinataire est hors de portée, son message l'attend : les nœuds [NOM] le gardent et le lui remettent dès qu'il revient. Ce mécanisme est ouvert, d'autres applications pourront s'en servir.

### Compatible avec bitchat

[NOM] parle le format radio de bitchat. L'appli bitchat de l'App Store, sans aucune modification, découvre un appareil [NOM] et échange avec lui texte public et photos, dans les deux sens. Les essais avec bitchat Android et Airhop sont prévus. Toute application qui respecte ces mêmes fondamentaux doit pouvoir en faire autant. Ce que [NOM] ajoute circule dans des paquets que bitchat relaie sans les toucher, et réciproquement : les deux mondes cohabitent sur les mêmes ondes.

### Sécurité et discrétion

- **Chiffrement de bout en bout** des conversations privées (Noise, le schéma de bitchat), avec des clés renouvelées environ toutes les heures.
- **Protection contre l'usurpation d'identité** : chaque message public est signé, et l'appareil vérifie la signature avant de l'afficher.
- **Pas de pistage** : l'identifiant visible sur les ondes change à chaque démarrage et environ toutes les heures. Un écoutant muet ne peut ni lire les échanges privés, ni suivre un appareil dans la durée. Sur Internet, Tor¹, qui rend difficile la localisation de l'initiateur d'un échange, est actif par défaut. Un administrateur responsable peut le désactiver là où il n'est pas accepté ou pas autorisé ; avec ou sans Tor, les messages privés restent chiffrés de bout en bout.
- **Bouton panique** : un vrai effacement des clés et des données, qui provoque l'oubli. Il se déclenche à la main, par un code de détresse (tapé sous la contrainte, il efface au lieu de déverrouiller) ou sur ordre signé à distance.
- **Stockage chiffré** sur l'appareil, déverrouillé par un code.

### Étendre le réseau

Le Bluetooth porte à quelques dizaines de mètres. [NOM] va plus loin grâce à des nœuds et passerelles :

- **Relais à microcontrôleur** : une constellation de petites cartes ESP32², peu coûteuses et sobres, dont l'unique mission est de relayer. Le socle logiciel les prévoit dès l'origine ; leurs essais sont en cours.
- **Raspberry Pi et ordinateurs Linux** : la même fonction de relais. BSD est prévu.
- **Internet** : des nœuds relient des îlots Bluetooth éloignés par des relais Nostr, une liaison directe chiffrée ou Tor¹.
- **En cours** : Wi-Fi ad hoc entre relais, puis LoRa pour la longue portée.

**Choisir ses relais Nostr.** Comment des appareils sans autorité centrale s'accordent-ils sur la liste des relais Nostr à utiliser, et lesquels choisir ? Un travail est engagé sur ces stratégies et ces algorithmes de choix ; nos réflexions seront soumises à la communauté.

**Des relais qui se gèrent à distance, en sécurité.** Les relais à microcontrôleur se mettent à jour par les ondes (OTA), avec retour arrière. Leurs paramètres, comme la liste des relais Nostr, et l'administration des relais hébergés chez d'autres passent par des ordres signés que seul un administrateur autorisé peut émettre.

### Ouvert aux autres messageries et aux agents IA

Une communauté [NOM] peut être reliée, sur invitation, à un serveur Discord privé ou à Matrix. Les messages privés entre deux personnes ne sont jamais recopiés vers ces services ; une conversation de groupe privée ne l'est que si son administrateur le décide. Chacun peut aussi confier son propre nœud à l'agent IA de son choix, par une interface MCP, avec les seuls droits qu'il lui accorde. Des services optionnels de la constellation, comme la traduction automatique ou l'aide à la modération par IA, sont prévus, certains pouvant être payants. Les règles et les sanctions restent dans la main de l'administrateur de chaque communauté.

### Partout, avec un seul cœur

Un seul cœur logiciel, écrit en Rust, qui contient toutes les fonctions sensibles, tourne dans tous les environnements logiciels de la carte ESP32 aux OS majeurs et dans les téléphones : une implémentation unique, donc un seul code à maintenir et auditer. Chaque version publiée est scellée par une signature numérique contrôlée, pour que chacun puisse vérifier qu'il exécute bien le code d'origine. On peut utiliser les applis bitchat existantes, ou la ligne de commande de [NOM]. Des applications [NOM] dédiées sont prévues pour iOS, Android, Apple TV, Windows, macOS et Linux.

### Où en est le projet

[NOM] est un prototype en cours de qualification, sous licence libre GPL-3.0, publié en open source à sa première version. Il n'est pas encore destiné aux communications sensibles : une revue de sécurité indépendante devra avoir lieu.

¹ *Tor* : un réseau mondial de relais qui fait passer chaque communication par plusieurs étapes chiffrées, pour qu'aucun intermédiaire ne sache à la fois qui parle et avec qui.

² *ESP32* : une puce de quelques euros, grande comme un timbre, avec Bluetooth et Wi-Fi intégrés, qui consomme peu et s'alimente par USB ou une petite batterie.

— @wvmscs

## Pistes de nom

Disponibilité (marques, App Store, domaines) non vérifiée.

| Nom | Idée |
| --- | --- |
| Maillon | Chaque appareil est un maillon du réseau maillé |
| Essaim | Beaucoup de petits appareils qui forment un tout |
| Trame | Le tissu du réseau, et la trame radio |
| Constel | La constellation de relais |
| Nuée | Un nuage d'appareils, sans centre |
| Murmure | La discrétion, des messages qui passent de bouche à oreille |
| Sillage | Le message suit son chemin d'appareil en appareil |
| Relais | Le geste de base du réseau, compris dans toutes les langues latines |
