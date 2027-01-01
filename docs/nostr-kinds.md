<!--
SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
SPDX-License-Identifier: GPL-3.0-or-later
-->

# Nostr event kinds of NodusRetis

NodusRetis (B2) is a messaging system for anonymous, encrypted and moderated exchanges.
A node talks to other nodes on a Bluetooth mesh and through Nostr relays. On the
Bluetooth mesh it uses the packet format of the bitchat apps, so that bitchat users and
NodusRetis users can talk together. Through relays it goes through Tor by default.

This document describes every Nostr event kind that NodusRetis uses and that is not
defined in a NIP. For each kind it gives the purpose, who signs, the tags, the content and
how the relays keep it. The aim is that a relay operator or the author of another app can
understand an event of NodusRetis without other documents.

## Summary

| Kind | Name | Class | Defined by | Described in |
| --- | --- | --- | --- | --- |
| 4420 | Rendezvous offer | regular (stored) | NodusRetis | this document |
| 9420 | Usage report rumor | never published alone | NodusRetis | [nodus-metrics](https://github.com/wvmscs/nodus-metrics/blob/main/docs/nostr-kinds.md) |
| 9901 | Group to-device message | regular (stored) | NodusRetis, on top of NIP-29 | this document |
| 9902 | Group device card | regular (stored) | NodusRetis, on top of NIP-29 | this document |
| 9903 | Group admin presence | regular (stored) | NodusRetis, on top of NIP-29 | [nodus-challenges](https://github.com/wvmscs/nodus-challenges/blob/main/docs/nostr-kinds.md) |
| 9904 | Group admin presence call | regular (stored) | NodusRetis, on top of NIP-29 | [nodus-challenges](https://github.com/wvmscs/nodus-challenges/blob/main/docs/nostr-kinds.md) |
| 20000 | Location channel message | ephemeral | bitchat | this document |
| 20001 | Location channel presence | ephemeral | bitchat | this document |
| 20420 | NodusRetis packet | ephemeral | NodusRetis | this document |
| 20421 | Location channel attachment | ephemeral | NodusRetis | this document |

NodusRetis also uses kinds that NIPs define: 5 (NIP-09), 13, 14, 1059 and 21059 (NIP-17,
NIP-59), 1063 (NIP-94), 9000 to 9022 and 39000 to 39003 (NIP-29), 10050 (NIP-17), 10063
(Blossom BUD-03), 22242 (NIP-42), 24242 (Blossom BUD-01), 25050 to 25055 (calls, NIP-AC)
and 30002 (NIP-51). It uses them as the NIPs say.

[geo-lists](https://github.com/wvmscs/nodus-geo-lists), the service that tests relays and
publishes the recommended lists, reads the kinds 10002 (NIP-65) and 30166 (NIP-66). As a
relay monitor, it also publishes the kinds 30166 and 10166 (NIP-66), 0 (NIP-01) and 10002
(NIP-65), signed by its own monitor key. It uses them as the NIPs say.

## 4420: Rendezvous offer

### Purpose

Two NodusRetis contacts want to send a file, or start a voice or video call, directly
between their two devices. The sender opens a one-time Tor onion service. It must give its
address to the recipient, without telling the relays who talks to whom. The rendezvous
offer carries this address, encrypted for the recipient.

### Event

| Field | Value |
| --- | --- |
| `kind` | 4420. Regular: the relay stores it, so that a recipient that is off line gets it later. |
| `pubkey` | A new Nostr key for each offer. It says nothing about the sender. |
| `tags` | `["t", <mailbox tag>]` and `["expiration", <unix time>]` (NIP-40). |
| `content` | Base64 of the sealed offer: 780 characters, the same length for every offer. |

### Mailbox tag

The two contacts share a secret `K_AB`: the X25519 agreement of their permanent exchange
keys. The tag is:

```text
T_AB(d) = HMAC-SHA256(K_AB, "b2-rdv-v1" || fingerprint of sender || fingerprint of recipient || d)[0..16]
d       = day number (unix time / 86 400), 4 bytes, big endian
```

The tag is the hex of `T_AB(d)`. Only the two contacts can compute it. It is different in
each direction, and it changes every day. A recipient subscribes to the tags of all its
contacts for the current day and the day before.

### Sealed offer

The offer (512 bytes after zero padding) holds: version, a random offer ID, the type of
media (recorded media, live voice, live video, live voice and video), the media type, size
and SHA-256 of a recorded media, the onion address and port of the sender, a one-time
access token, the end time of the onion address, the fingerprints of the sender and of the
recipient, and an Ed25519 signature of the sender over all these fields.

```text
e      = new X25519 key pair, for this offer only
shared = X25519(e, permanent exchange key of the recipient)
key    = HKDF-SHA256(salt = e.public, ikm = shared, info = "b2-rdv-v1", 32 bytes)
sealed = e.public (32) || nonce (24) || XChaCha20-Poly1305(key, nonce, offer) || tag (16)
```

### Life of the event

1. The sender publishes the offer on one relay of the pair (two relays if the recipient is
   off line). The next offer goes to another relay.
2. The recipient reads it, opens the onion address through Tor and gets the media on this
   direct link. The media never goes through the relay.
3. After the receipt, the sender asks the relay to delete the offer (NIP-09, kind 5,
   signed by the same one-time key). Otherwise the relay drops it at its expiration.

A relay sees a random key, a random tag, a time and a constant size. It does not see the
sender, the recipient, the onion address or the media.

## 9901: Group to-device message

### Purpose

NodusRetis groups ("servers") are NIP-29 groups. The messages of a channel are encrypted
end to end with Megolm, as in Matrix. A member must give the Megolm keys of a channel to
each device of the other members. It sends them in a to-device message, encrypted with
Olm for one device. Kind 9901 carries this message through the group relay.

### Event

| Field | Value |
| --- | --- |
| `kind` | 9901. Regular: the relay stores it, so that a member that is off line gets its keys later. |
| `pubkey` | The group key of the sender. A node has a different Nostr key in each group. It is derived from its NodusRetis identity and the group ID, so that two groups cannot link their members. |
| `tags` | `["h", <group id>]` (NIP-29) and `["p", <group key of the recipient>]`. |
| `content` | JSON of a Matrix `m.room.encrypted` content of algorithm `m.olm.v1.curve25519-aes-sha2`: `algorithm`, `sender_key` and `ciphertext` for the device of the recipient. |

The relay applies the NIP-29 rules: only a member of the group can write it. Only the
recipient can read the Olm payload. The payload is a Megolm room key, or a NodusRetis
group order (an admin role offer, its answer, or the notice that an admin deleted the
group).

## 9902: Group device card

### Purpose

To open an Olm session with a device, a member needs the device keys of this device.
A new member gives its card in its join request (kind 9021 of NIP-29, in the content). A
member publishes its card again in kind 9902 when it has new one-time keys. The creator of
a group, which never sends a join request, publishes its card this way.

### Event

| Field | Value |
| --- | --- |
| `kind` | 9902. Regular (stored). |
| `pubkey` | The group key of the member. |
| `tags` | `["h", <group id>]`. |
| `content` | JSON of the card. |

The card has these fields: `server` (group ID), `b2_identity` (Ed25519 public key of the
NodusRetis identity, hex), `group_key` (Nostr key in this group, hex), `user_id` (the
Matrix user ID shown for the member), `device_id`, `curve25519` and `ed25519` (Olm
identity keys, base64), `one_time_keys` (unused Olm one-time keys, base64) and
`signature`. The signature is an Ed25519 signature by the NodusRetis identity, hex, of
the text `b2-card-v1|` followed by the other fields, separated by `|`. A reader checks it
against the identity named in the invitation of the member.

## 20000 and 20001: Location channels (bitchat)

The bitchat apps define these two kinds. AirHop and NodusRetis also read and write them,
so that the users of the three apps talk in the same location channel. A location channel
is the area of a geohash cell.

The bitchat apps use the two kinds in two ways:

- **Geohash channel**: the events carry a `g` tag. The apps of a location channel
  subscribe with a `#g` filter.
- **Mesh bridge**: the events carry an `r` tag instead of `g`. An app relays messages
  between the Bluetooth mesh and a "rendezvous" cell. The `r` tag keeps these events out
  of the `#g` subscriptions of the geohash channels. The apps of the bridge subscribe with
  a `#r` filter on their cell and the cells around it.

| Field | 20000: message | 20001: presence |
| --- | --- | --- |
| `pubkey` | A key of the author for this cell only | same |
| `tags`, geohash channel | `["g", <geohash>]`; `["n", <nickname>]` if any; `["t", "teleport"]` when the author is not in the cell; an optional NIP-13 `nonce` tag | `["g", <geohash>]` and an optional NIP-13 `nonce` tag |
| `tags`, mesh bridge | `["r", <geohash>]`; `["n", <nickname>]` if any; `["m", <stable message ID>, <mesh sender ID>, <mesh timestamp in ms>]` if the message comes from the mesh | `["r", <geohash>]` only |
| `content` | The text of the message | Empty |

The relays do not store them (ephemeral range). The NIP-13 `nonce` tag is optional. Some
relays ask for a proof of work; NodusRetis then adds it.

Additions of other apps, that the bitchat apps ignore without harm:

- AirHop adds a tag `["mid", <message ID>]` on a 20000 message. It is the same ID as the
  Bluetooth copy of the message, so that a reader shows the two copies as one message.
- NodusRetis adds a tag `["b2edit", <event id>]` on a 20000 message: this message replaces
  the text of an earlier message of the same author. A bitchat app shows it as a new
  message.
- NodusRetis deletes a message of its author with a NIP-09 request (kind 5).

NodusRetis reads and writes the geohash channel form only. It does not read the mesh
bridge form today.

## 20420: NodusRetis packet

### Purpose

Two NodusRetis nodes that have no Bluetooth contact exchange their mesh packets through
relays. The relay acts as one more link of the mesh, shared by every node on it.

### Event

| Field | Value |
| --- | --- |
| `kind` | 20420. Ephemeral: the relay forwards it and never stores it. |
| `pubkey` | A Nostr key made again at each start of the node. It says nothing about the NodusRetis identity, which is signed inside the packet. A relay with an allow list can receive a fixed key instead (NIP-42). |
| `tags` | `["t", <topic>]`. The topic is `b2-v1` by default. A node reads only the packets of its topic. |
| `content` | Base64 of one mesh packet, at most 16 KiB before base64. |

### Packet

The packet is in the binary format of the bitchat mesh:

```text
v1 header (14 bytes): version | type | ttl | timestamp (8, ms, big endian) | flags | length (2, big endian)
v2 header (16 bytes): the same, with a 4-byte length
then: sender (8) | recipient (8, if a flag says so) | route (v2, if a flag says so)
      | original size (if compressed) | payload | Ed25519 signature (64, if a flag says so)
```

Private payloads are encrypted end to end in a Noise session between the two nodes. The
relay sees the size, the time and the topic only.

A node subscribes with a filter on kind 20420, its topic, and `since` = now.

## 20421: Location channel attachment

### Purpose

A NodusRetis user sends a photo, a file or a live voice or video stream to a location
channel. The bitchat apps cannot read these, so NodusRetis puts them in a separate kind,
next to the 20000 messages of the same channel.

### Event

| Field | Value |
| --- | --- |
| `kind` | 20421. Ephemeral, as the messages of the channel. |
| `pubkey` | The key of the author for this cell, as for 20000. |
| `tags` | `["g", <geohash>]`; `["n", <nickname>]` if any; a NIP-13 `nonce` tag when the relays ask for a proof of work. |
| `content` | Base64 of the attachment, at most 12 KiB of base64. |

The attachment is one type byte and its data (postcard encoding):

- `0x48`, file reference: the URLs of the encrypted file on Blossom servers, the SHA-256
  of the encrypted bytes, their size, and the AES-256-GCM key and nonce of the file.
- `0x08`, one voice frame of a live stream.
- `0x0A`, one video frame of a live stream.

The file itself is on a Blossom server, encrypted. The relay sees only the reference.
