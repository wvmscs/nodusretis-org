#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Starts one instance of the public demo, as jhsingle-native-proxy's process: a new node
# (its own identity, made now in the tmpfs /data), then `b2 web` on the port the proxy
# gives. When either stops (a panic wipe, a crash), the other is stopped and the instance
# ends: the visitor's next visit starts a new one. Settings come from the environment the
# hub gives (demo/demo.env.example), never from this file.
set -euo pipefail
port="$1"
data="${B2_HOME:-/data/b2}"

# Each visitor gets their own nickname: DEMO_NICKNAME and 4 random digits.
b2 init --nickname "${DEMO_NICKNAME:-visitor}$(printf '%04d' $((RANDOM % 10000)))" >/dev/null
# No BLE, no direct transport: the node reaches the others through the Nostr relays of
# B2_NOSTR_RELAYS only, through the Tor proxy of B2_TOR_SOCKS.
b2 run &
node=$!
for _ in $(seq 1 150); do
  b2 status >/dev/null 2>&1 && break
  kill -0 "$node" 2>/dev/null || exit 1
  sleep 2
done
b2 status >/dev/null 2>&1 || { echo "node not answering after 300 s" >&2; exit 1; }
# B2_CHANNELS: channels, and invitation links of servers (nodusretis://server?...): the
# node joins each channel and enters each server. It keeps the id of each server (the
# link's id=...), to leave it when the instance ends.
servers=()
IFS=, read -r -a channels <<<"${B2_CHANNELS:-#general}"
for c in "${channels[@]}"; do
  case "$c" in
    "") ;;
    nodusretis://server\?*)
      b2 server join "$c" >/dev/null 2>&1 || continue
      IFS='&' read -r -a params <<<"${c#*\?}"
      for p in "${params[@]}"; do
        [[ "$p" == id=* ]] && servers+=("${p#id=}")
      done
      ;;
    *) b2 join "${c#\#}" >/dev/null 2>&1 || true ;;
  esac
done

demo=(--demo --demo-send-interval "${DEMO_SEND_INTERVAL_MS:-1000}")
[[ "${DEMO_LOCATION_CHANNELS:-on}" == on ]] && demo+=(--demo-location-channels)
# Plain HTTP on the loopback: TLS ends at Caddy, the hub's proxy and this one are inside
# (a link between two processes of the container). DEMO_WEB_LISTEN may name another
# endpoint; by default 127.0.0.1, where the proxy forwards.
# No access code: only the visitor JupyterHub let in reaches this page.
B2_WEB_CODE="" b2 web --http --listen "${DEMO_WEB_LISTEN:-127.0.0.1:$port}" --page /opt/b2/page \
  --allow-host "${DEMO_HOST:?DEMO_HOST, the public name of the demo, is missing}" \
  --role "${DEMO_ROLE:-admin}" --base-path "${JUPYTERHUB_SERVICE_PREFIX:-/}" \
  --max-upload-mb "${DEMO_MAX_UPLOAD_MB:-8}" "${demo[@]}" &
web=$!
# At the end (the visit is over, the instance is stopped): the node leaves each server
# it entered, so that the servers do not keep one member per visit. The node then has a
# few seconds to send the leave events, before it is stopped.
end() {
  trap - EXIT TERM INT
  if [[ ${#servers[@]} -gt 0 ]] && kill -0 "$node" 2>/dev/null; then
    for s in "${servers[@]}"; do
      b2 server leave "$s" >/dev/null 2>&1 || true
    done
    sleep "${DEMO_LEAVE_SECONDS:-3}"
  fi
  kill "$node" "$web" 2>/dev/null || true
}
trap end EXIT TERM INT
wait -n "$node" "$web"
