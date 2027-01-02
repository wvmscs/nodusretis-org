#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Starts one instance of the public demo, as jhsingle-native-proxy's process: a new node
# (its own identity, made now in the tmpfs /data), then `b2 web` on the port the proxy
# gives. When the page stops, or the node (a panic wipe, a crash), this script ends: the
# chain of demo/instance/run.sh ends, and run.sh releases what the node holds, then wipes
# it. The node is in its own process group: the TERM that ends the chain does not reach
# it. Settings come from the environment the hub gives (demo/demo.env.example), never
# from this file.
set -euo pipefail
port="$1"
data="${B2_HOME:-/data/b2}"

# Each visitor gets their own nickname: DEMO_NICKNAME and 4 random digits.
b2 init --nickname "${DEMO_NICKNAME:-visitor}$(printf '%04d' $((RANDOM % 10000)))" >/dev/null
# No BLE, no direct transport: the node reaches the others through the Nostr relays of
# B2_NOSTR_RELAYS only, through the Tor proxy of B2_TOR_SOCKS.
# set -m: `b2 run` in its own process group (bash job control). Its number goes to
# NODE_PID_FILE, for run.sh.
# Its output: the file that run.sh copies to the container's log (NODE_LOG).
set -m
b2 run >>"${NODE_LOG:-/dev/null}" 2>&1 &
node=$!
set +m
echo "$node" >"${NODE_PID_FILE:-/data/node.pid}"
for _ in $(seq 1 150); do
  b2 status >/dev/null 2>&1 && break
  kill -0 "$node" 2>/dev/null || exit 1
  sleep 2
done
b2 status >/dev/null 2>&1 || { echo "node not answering after 300 s" >&2; exit 1; }
# B2_CHANNELS: channels, and invitation links of servers (nodusretis://server?...): the
# node joins each channel and enters each server.
IFS=, read -r -a channels <<<"${B2_CHANNELS:-#general}"
for c in "${channels[@]}"; do
  case "$c" in
    "") ;;
    nodusretis://server\?*)
      b2 server join "$c" >/dev/null 2>&1 || true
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
# At the end, only the page stops here. The node stays: run.sh releases what it holds.
trap 'kill "$web" 2>/dev/null || true' EXIT TERM INT
wait -n "$node" "$web"
