<!--
SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
SPDX-License-Identifier: GPL-3.0-or-later
-->

# NodusRetis web demo

French version: [`README.fr.md`](README.fr.md).

Try NodusRetis in a web browser, with nothing to install. Each visitor gets their own
NodusRetis for a few minutes, then it is deleted. The demo always runs the latest
published release.

## What the demo shows

The real NodusRetis, the one in the published apps, in a web browser:

- **No account.** No name, phone number or e-mail address: each visitor gets a new
  identity of their own when they come in.
- **Group discussions** in public channels, with the other visitors and with the people
  who use the NodusRetis apps.
- **Location channels**, shared with the people who use the bitchat apps nearby that
  place.
- **Private messages**, encrypted: only the correspondent can read them.
- **Through Tor**: the relays do not see the address the messages come from.
- **The panic button**: it really wipes the identity and the messages.

What the demo does not show: the Bluetooth mesh between nearby phones and computers,
which needs the apps.

## Components

| Component | Role |
| --- | --- |
| Entrance (Caddy) | the web address over HTTPS, the entrance page (terms of use, report address) |
| JupyterHub | receives the visitors, starts one NodusRetis per visitor, limits their number, deletes each one after `DEMO_MAX_AGE_SECONDS` |
| One NodusRetis per visitor | the published `b2` and its web page, with a new identity; only the project's relays, settings locked |
| Tor | one client for all the visitors, each with their own circuits |
| Images | built by GitHub at each published release, from its `NodusRetis-linux.sh` (signature checked), on ghcr.io |

All of it runs in Docker without root.

## Install

On a Linux computer (amd64 or arm64), in the account that will run the demo (not root):

```sh
curl -fsSLO https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/demo/install.sh
bash install.sh --host demo.example.org --contact abuse@example.org
```

- `--host`: the demo's web address. Point this name to the computer.
- `--contact`: the address that visitors use to report a message.

The script installs Docker for this account if it is not there (no root), then starts
the demo. Open `https://demo.example.org/`.

## Update

Run the same command again. Your settings are kept.

## Settings

The settings are in `~/.config/nodusretis-demo/demo.env`. Change them, then run
`bash install.sh` again. The main ones:

| Setting | Default | Meaning |
| --- | --- | --- |
| `DEMO_MAX_INSTANCES` | 50 | how many visitors at the same time |
| `DEMO_MAX_AGE_SECONDS` | 300 | how long a visitor keeps their NodusRetis |
| `DEMO_HTTP_PORT`, `DEMO_HTTPS_PORT` | 80, 443 | the ports, if the computer refuses 80 and 443 to accounts |
| `DEMO_VERSION` | latest | a release to show instead of the latest, e.g. `snapshot_0.32` |

## Report

A visitor reports a message with its sender's fingerprint. To stop that visitor's
NodusRetis:

```sh
nodusretis-demo-stop-instance "9F8B 5275 74E3"
```

## Stop

```sh
bash install.sh --uninstall
```
