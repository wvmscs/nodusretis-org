#!/bin/sh
# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Starts the demo's entrance (Caddy) only when its conditions are there. Caddy itself
# replaces a missing {$VARIABLE} by nothing: it would show an empty link. The message
# is in `docker compose logs caddy`.
set -eu
if [ -z "${DEMO_LEGAL_NOTICE:-}" ]; then
  echo "demo: caddy does not start: DEMO_LEGAL_NOTICE, the address of the legal notice page, is empty in demo.env" >&2
  exit 1
fi
exec caddy run --config /etc/caddy/Caddyfile --adapter caddyfile
