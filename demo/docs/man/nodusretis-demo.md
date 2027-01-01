<!--
SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
SPDX-License-Identifier: GPL-3.0-or-later
-->

# nodusretis-demo - private web demo of NodusRetis

## SYNOPSIS

`docker compose --env-file` *demo.env* *command*

## DESCRIPTION

The demo gives each visitor their own NodusRetis for a few minutes, in a web browser.
It runs with the rootless Docker of one account, from four images: the entrance (`caddy`),
the reception (`hub`, JupyterHub), the shared Tor client (`tor`) and the instance of each
visitor, which the hub starts and removes. Each instance is a B2 node of the published
release. It reaches the relays through Tor only.

The visitor sees a warning 30 seconds before the end, then a thank-you message with the
installation links. Only then is the instance removed. When every place is taken, a new
visitor sees a « demo full » page.

The site is private. Only the entrance page, `/assets/*` and `/legal-notice` are open.
A person enters with an invitation of the administrator (`demo-admin`), a sign-in provider
(Google, GitHub, Apple) and an authorised browser.

Each container checks its conditions at its start. When one is missing, it stops and
names it in its log. The hub and the entrance also have a Docker health check.

## COMMANDS

- `up -d`: Start the demo, or apply a change of `demo.env` or `compose.yaml`.
- `pull`: Get the images of `DEMO_VERSION`, the instances' image too.
- `ps`: Show the containers. `unhealthy`: see `docker inspect` for the reason.
- `logs` *service*: Show the log of `hub`, `caddy` or `tor`. A refused start is there.
- `down`: Stop the demo and remove the running instances.
- `exec hub demo-admin` *command*: Invitations and accounts: `invite`, `link`,
  `invitations`, `accounts`, `revoke invitation` *n*, `revoke browser` *n*, `remove`
  *account*, `remove --invitation` *n*. Without a command: the list.

## ENVIRONMENT

All the settings are in `demo.env`. Its comments give each one. The main ones:

- `DEMO_HOST`: Public name of the demo.
- `DEMO_SCHEME`: `https` (certificate of the demo) or `http` (behind a proxy).
- `DEMO_HTTP_PORT`, `DEMO_HTTPS_PORT`: Ports of the entrance on this computer.
- `DEMO_TRUSTED_PROXIES`: Addresses of the proxy, so that the logs keep the visitor's address.
- `DEMO_REPORT_CONTACT`: Where a visitor reports a message.
- `DEMO_VERSION`: Version of the images: a release's tag, or `latest`.
- `DEMO_ENV_FILE`: This file itself, given to the hub.
- `DOCKER_SOCK`: Socket of the account's rootless Docker.
- `DEMO_TEXTS`: Folder of the texts. Default: `texts` beside `compose.yaml`.
- `DEMO_MAX_INSTANCES`, `DEMO_MEM_LIMIT`: Places and memory of one instance. Their product must fit in the server's memory, else the hub does not start.
- `DEMO_MAX_AGE_SECONDS`: Time of one visit.
- `DEMO_IDLE_SECONDS`, `DEMO_CULL_EVERY_SECONDS`: Idle time before a removal, and how often it is checked.
- `DEMO_METRICS_TOKEN`: Sending key of the supervision's agent. Empty: no metrics sent.
- `DEMO_B2_METRICS_LISTEN`, `DEMO_HUB_METRICS_TOKEN`: Metrics of the instances and of the hub. Empty: `:9100` and a token made by the hub when `DEMO_METRICS_TOKEN` is set, else none.
- `B2_NOSTR_RELAYS`, `B2_CHANNELS`: Relays and first channels of each instance (a server: its invitation link, `nodusretis://server?…`).
- `DEMO_COOKIE_SECRET`: Key that signs the cookies, 64 hexadecimal digits. Required.
- `DEMO_OAUTH_GOOGLE_*`, `DEMO_OAUTH_GITHUB_*`, `DEMO_OAUTH_APPLE_*`: Sign-in providers. One at least.
- `DEMO_INVITE_DAYS`, `DEMO_LINK_DAYS`, `DEMO_LINK_USES`: Invitations.
- `DEMO_BROWSER_IDLE_DAYS`, `DEMO_BROWSER_MAX_DAYS`, `DEMO_BROWSERS_PER_ACCOUNT`, `DEMO_NEW_BROWSER_NEEDS_INVITATION`: Authorised browsers.

## FILES

- `compose.yaml`: The services. At each update, take the one of the new hub image: `docker run --rm ghcr.io/wvmscs/nodusretis-demo-hub:latest cat /srv/demo/compose.yaml`.
- `demo.env`: The settings, mode 600. Model: `/srv/demo/demo.env.example` in the hub image.
- `texts/legal.html` or `texts/legal.txt`: Your legal notice, shown at `/legal-notice`. Required: without it, the entrance does not start.
- `texts/fr.txt`, `texts/en.txt`: Texts shown to the visitors, one line `name = text` each, read at each page. Without them, the texts of the image.
- Volumes `hub-state`, `caddy-data`, `caddy-config`: State of the hub (with `demo-auth.sqlite`: invitations, accounts, browsers) and certificate of the entrance.

The logs keep the visitors' addresses. The demo sets no limit: their rotation is yours.
A visitor's data stays in the memory of their instance and goes with it.

## EXAMPLES

- `docker compose --env-file demo.env up -d`: Start or update the demo.
- `docker compose --env-file demo.env logs caddy`: Read why the entrance does not start.
- `docker compose --env-file demo.env ps`: Check that the hub and the entrance are healthy.

## SEE ALSO

`demo/README.md` of nodusretis-org (installation, update, proxy, operating),
`demo.env.example`.
