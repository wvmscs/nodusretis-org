#!/bin/sh
# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Starts the demo's entrance (Caddy) only when its conditions are there: the legal
# notice, written by the administrator in legal.html or legal.txt of the texts folder (served at
# /legal-notice, linked from the entrance). The message is in `docker compose logs caddy`.
set -eu
texts="${DEMO_LEGAL_DIR:-/srv/texts}"
if [ ! -s "$texts/legal.html" ] && [ ! -s "$texts/legal.txt" ]; then
  echo "demo: caddy does not start: the legal notice is missing or empty: write it in legal.html (or legal.txt) of the texts folder (texts/ beside compose.yaml, or DEMO_TEXTS in demo.env)" >&2
  exit 1
fi
exec caddy run --config /etc/caddy/Caddyfile --adapter caddyfile
