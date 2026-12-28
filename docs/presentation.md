<!--
SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
SPDX-License-Identifier: GPL-3.0-or-later
-->

# B2 — presentation texts

Presentation (marketing) texts, version of 2026-11-04. French version:
[`presentation.fr.md`](presentation.fr.md). "Constellation B2" is a provisional name; `[NAME]`
marks where the final marketing name goes.

## Constellation B2 (provisional name): short text

**The network that gets through where the Internet does not.**

Constellation B2 is free, encrypted, account-free messaging that works phone to phone over Bluetooth, with no Internet and no operator. Every device relays the messages of the others: the network is a *mesh*, and it grows with every participant.

Constellation B2 speaks the same radio language as bitchat. The bitchat app from the App Store, unmodified, already exchanges public messages and photos with Constellation B2; tests with bitchat Android and Airhop are planned.

Private messages encrypted end to end, public messages signed against impersonation, radio identifiers renewed to prevent tracking, and a panic button that makes the device forget.

Small microcontroller relays (ESP32), updated remotely by signed orders, or a Raspberry Pi extend the range. Gateways link islands over the Internet (Nostr, Tor) or, soon, direct Wi-Fi (ad hoc) and, by invitation, to private Discord or Matrix rooms.

One core written in Rust, sealed by a digital signature, for every device. Certified Constellation B2 apps are planned for iOS, Android, macOS, Windows and Linux, along with optional AI services (translation, moderation help) and an interface for AI agents.

Free software (GPL-3.0), prototype in qualification. — @wvmscs

## Long text

**[NAME]: communicate freely, even when the network goes down.**

A concert, a demonstration, a motorbike road trip, an Internet outage: a few phones are enough for [NAME] (project B2) to work. No account, no phone number, no central server. Messages travel from device to device over Bluetooth Low Energy.

### A mesh network that grows with its members

In a classic network, everything goes through a server. In a *mesh* network, each device receives the messages of its neighbours and passes them on to its own. A message hops from one device to the next, far beyond the range of a single phone. The more participants, the wider and sturdier the network. Duplicates are dropped and each message has a limited lifetime, so the airwaves do not saturate.

A single [NAME] station linked to the outside is enough for the whole neighbourhood to benefit: its gateways bring the connection to the rest of the world and access to services.

And if the recipient is out of range, the message waits: [NAME] nodes keep it and deliver it as soon as the recipient comes back. This mechanism is open; other applications will be able to use it.

### Compatible with bitchat

[NAME] speaks bitchat's radio format. The bitchat app from the App Store, unmodified, discovers a [NAME] device and exchanges public text and photos with it, both ways. Tests with bitchat Android and Airhop are planned. Any application that respects the same fundamentals should be able to do the same. What [NAME] adds travels in packets that bitchat relays without touching them, and the other way round: both worlds share the same airwaves.

### Security and discretion

- **End-to-end encryption** of private conversations (Noise, bitchat's scheme), with keys renewed about every hour.
- **Protection against impersonation**: every public message is signed, and the device checks the signature before showing it.
- **No tracking**: the identifier visible on the air changes at each start and about every hour. A silent listener can neither read private exchanges nor follow a device over time. On the Internet, Tor¹, which makes it hard to locate whoever starts an exchange, is on by default. A responsible administrator can turn it off where it is not accepted or not allowed; with or without Tor, private messages stay encrypted end to end.
- **Panic button**: a real wipe of keys and data, which makes the device forget. It is triggered by hand, by a duress code (typed under coercion, it wipes instead of unlocking) or by a signed remote order.
- **Encrypted storage** on the device, unlocked by a code.

### Extending the network

Bluetooth reaches a few tens of metres. [NAME] goes further with nodes and gateways:

- **Microcontroller relays**: a constellation of small ESP32² boards, cheap and frugal, whose only job is to relay. The software base provides for them from the start; their tests are in progress.
- **Raspberry Pi and Linux computers**: the same relay function. BSD is planned.
- **Internet**: nodes link distant Bluetooth islands through Nostr relays, an encrypted direct link or Tor¹.
- **In progress**: ad hoc Wi-Fi between relays, then LoRa for long range.

**Choosing Nostr relays.** How do devices with no central authority agree on the list of Nostr relays to use, and which ones to pick? Work has started on these strategies and selection algorithms; our thoughts will be submitted to the community.

**Relays managed remotely, securely.** Microcontroller relays update over the air (OTA), with rollback. Their settings, such as the list of Nostr relays, and the administration of relays hosted by others go through signed orders that only an authorised administrator can issue.

### Open to other messaging services and to AI agents

A [NAME] community can be linked, by invitation, to a private Discord server or to Matrix. Private messages between two people are never copied to these services; a private group conversation is copied only if its administrator decides so. Anyone can also hand their own node to the AI agent of their choice, through an MCP interface, with only the rights they grant it. Optional constellation services, such as automatic translation or AI-assisted moderation, are planned, some of which may be paid. Rules and sanctions stay in the hands of each community's administrator.

### Everywhere, with a single core

A single software core, written in Rust, which holds all the sensitive functions, runs in every software environment from the ESP32 board to the major operating systems and phones: one implementation, so one code base to maintain and audit. Each published version is sealed by a controlled digital signature, so that anyone can check they run the original code. You can use the existing bitchat apps, or the [NAME] command line. Dedicated [NAME] apps are planned for iOS, Android, Apple TV, Windows, macOS and Linux.

### Where the project stands

[NAME] is a prototype in qualification, under the free GPL-3.0 licence, published as open source at its first release. It is not yet meant for sensitive communications: an independent security review will have to take place.

¹ *Tor*: a worldwide network of relays that sends each communication through several encrypted steps, so that no intermediary knows both who is speaking and with whom.

² *ESP32*: a chip costing a few euros, the size of a stamp, with built-in Bluetooth and Wi-Fi, which uses little power and runs from USB or a small battery.

— @wvmscs

## Name ideas

Availability (trademarks, App Store, domains) not checked. The ideas are French words.

| Name | Idea |
| --- | --- |
| Maillon | "Link": each device is a link of the mesh |
| Essaim | "Swarm": many small devices forming a whole |
| Trame | "Weave" and "frame": the fabric of the network, and the radio frame |
| Constel | The constellation of relays |
| Nuée | "Cloud" (of birds): devices with no centre |
| Murmure | "Whisper": discretion, messages passed by word of mouth |
| Sillage | "Wake": the message follows its path from device to device |
| Relais | "Relay": the basic act of the network, understood in every Latin language |
