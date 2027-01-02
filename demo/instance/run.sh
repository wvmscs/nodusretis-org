#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
#
# The first process (PID 1) of an instance of the public demo. It starts the chain
# timeout -> jhsingle-native-proxy -> start.sh, and waits for its end: TERM from
# `docker stop` (passed on to the chain), or the end of DEMO_LIFETIME_SECONDS. Then,
# before the node is destroyed, it releases what the node holds:
#   1. the inventory: servers, channels, favourites, private conversations;
#   2. each server: leave (or delete, for its last admin); each channel: leave; the
#      private messages not delivered: abandoned; each favourite: removed; each private
#      conversation: refused, so that the correspondent knows;
#   3. a wait of DEMO_LEAVE_SECONDS, for the leaves to reach the relays;
#   4. `b2 panic`: the lists of private relays (kind 10050) are withdrawn, the node is
#      wiped and stops.
# All of it within DEMO_END_SECONDS; Docker waits 10 s more before it kills the
# container (the hub sets the container's stop timeout). The messages already sent stay:
# a retract would erase them at the other nodes.
# Settings come from the environment the hub gives (demo/demo.env.example).
set -uo pipefail

end_seconds="${DEMO_END_SECONDS:-120}"
leave_seconds="${DEMO_LEAVE_SECONDS:-90}"
export NODE_PID_FILE="${NODE_PID_FILE:-/data/node.pid}"
rm -f "$NODE_PID_FILE"

log() { echo "demo end: $*" >&2; }

# The node's output goes to the container's log through a file, not through
# jhsingle-native-proxy. The proxy reads the output of start.sh through a pipe, and it
# stops first at the end of a visit. After that, each line that the node writes to this
# pipe fails, and the task of the node that writes it stops (Rust panics when a print
# fails). When the loop of the node stops so, `b2 panic` cannot wipe the node. tail is a
# child of this script: it writes to the output of PID 1, which Docker reads until the
# container stops. The node's log holds no data of the user (specification of the panic).
export NODE_LOG="${NODE_LOG:-/data/node.log}"
: >"$NODE_LOG"
tail -n +1 -F "$NODE_LOG" >&2 2>/dev/null &
copy=$!
# shellcheck disable=SC2329 # called by the trap below
stop_copy() {
  sleep 1 # the node's last lines
  kill "$copy" 2>/dev/null || true
}
trap stop_copy EXIT

# The chain, as the image's command was before (see demo/Dockerfile).
timeout "${DEMO_LIFETIME_SECONDS:?given by the hub}" jhsingle-native-proxy \
  --ip "${DEMO_PROXY_IP:-}" --port 8888 --destport 0 --no-force-alive \
  --last-activity-interval 60 --progressive --ready-check-path / --ready-timeout 300 \
  "${DEMO_START:-/opt/b2/start.sh}" '{port}' & # DEMO_START: for the tests only
chain=$!

started_end=""
# shellcheck disable=SC2329 # called by the trap below
on_term() {
  [[ -n "$started_end" ]] || started_end=$SECONDS
  kill -TERM "$chain" 2>/dev/null || true
}
trap on_term TERM INT
# `wait` returns when a signal comes: wait again until the chain is gone.
while kill -0 "$chain" 2>/dev/null; do
  wait "$chain" 2>/dev/null || true
done
# From now on, a second TERM changes nothing: the end goes on.
trap '' TERM INT
[[ -n "$started_end" ]] || started_end=$SECONDS
deadline=$((started_end + end_seconds - 5))

node="$(cat "$NODE_PID_FILE" 2>/dev/null || true)"
alive() { [[ -n "$node" ]] && kill -0 "$node" 2>/dev/null; }
left() { echo $((deadline - SECONDS)); }

finish() {
  if alive; then
    log "node still running at the limit: stopped"
    kill -TERM "$node" 2>/dev/null || true
    sleep 2
    kill -KILL "$node" 2>/dev/null || true
  fi
  exit 0
}

if ! alive; then
  log "no node running: nothing to release"
  exit 0
fi

# The node answers? (A visit that ends while the node starts.)
for _ in $(seq 1 10); do
  b2 status >/dev/null 2>&1 && break
  sleep 1
done
if ! b2 status >/dev/null 2>&1; then
  log "node not answering: nothing released"
  finish
fi

# 1. Inventory. Python reads b2's JSON (python3 is in the image).
list() { # list <servers|said|channels|favourites|private> <b2 arguments...>: one per line
  local what="$1"
  shift
  b2 --json "$@" 2>/dev/null | python3 -c '
import json, sys
what = sys.argv[1]
try:
    data = json.load(sys.stdin)
except ValueError:
    sys.exit(0)
for item in data or []:
    if what == "servers":
        print(item["id"])
    elif what == "said":  # the channels of a server where the visitor may write
        for ch in item.get("channels", []):
            if not ch.get("announce") and (
                not ch.get("reserved") or item.get("me") in ch.get("members", [])
            ):
                print(ch["conversation"])
    elif what == "channels" and not item["name"].startswith("srv:"):
        print(item["name"])
    elif what == "favourites" and item.get("favourite"):
        print(item["fingerprint"])
    elif what == "private" and item.get("type") == "private":
        print(item["id"])
' "$what"
}
mapfile -t servers < <(list servers server list)
mapfile -t channels < <(list channels channels)
mapfile -t said < <(list said server list)
mapfile -t favourites < <(list favourites contacts)
mapfile -t privates < <(list private conversations)
log "inventory: ${#servers[@]} server(s), ${#channels[@]} channel(s)," \
  "${#favourites[@]} favourite(s), ${#privates[@]} private conversation(s)"

# 2. Release. First a last message in each channel (DEMO_LEAVE_TEXT, empty: none), so
# that the others see the visitor go. Not in the public geohash channels (geo:): their
# users do not announce an arrival or a departure. A server's last admin cannot leave
# it: it deletes it.
failed=0
text="${DEMO_LEAVE_TEXT-a quitté la session}"
if [[ -n "$text" ]]; then
  for ch in "${channels[@]}" "${said[@]}"; do
    [[ "${ch#\#}" == geo:* ]] && continue
    b2 send "$ch" "$text" >/dev/null 2>&1 || true
  done
fi
for s in "${servers[@]}"; do
  b2 server leave "$s" >/dev/null 2>&1 || b2 server delete "$s" >/dev/null 2>&1 \
    || failed=$((failed + 1))
done
for ch in "${channels[@]}"; do
  b2 leave "$ch" >/dev/null 2>&1 || failed=$((failed + 1))
done
b2 abandon --all >/dev/null 2>&1 || failed=$((failed + 1))
for f in "${favourites[@]}"; do
  b2 favourite "$f" --off >/dev/null 2>&1 || failed=$((failed + 1))
done
for p in "${privates[@]}"; do
  b2 refuse "$p" >/dev/null 2>&1 || failed=$((failed + 1))
done
log "released; ${failed} order(s) refused by the node"

# 3. The leaves, removals and refusals go out one after the other, through Tor: wait for
# them, within the limit (the wipe needs about 5 s). Nothing to send: no wait.
wait_s=$leave_seconds
((${#servers[@]} + ${#channels[@]} + ${#favourites[@]} + ${#privates[@]} > 0)) || wait_s=0
max_wait=$(($(left) - 5))
((wait_s > max_wait)) && wait_s=$max_wait
((wait_s > 0)) && sleep "$wait_s"

# 4. Wipe: the node withdraws its lists of private relays, then stops.
# The node may stop before its answer: b2's message is logged, the node's state decides.
out="$(b2 panic --confirm EFFACER 2>&1 >/dev/null)" || log "b2 panic: ${out##*$'\n'}"
while alive && (($(left) > 0)); do
  sleep 1
done
alive || log "node wiped"
finish
