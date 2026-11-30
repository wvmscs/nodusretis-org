#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Stops the demo instance whose node has this fingerprint (as a report gives it, spaces
# or not, the first characters are enough when they name one instance). Run as the demo
# account, with its rootless Docker. The hub sees the server gone and frees the place;
# nothing of the instance is kept.
#   ./stop-instance.sh "9F8B 5275 74E3"
set -euo pipefail
want="$(tr -d ' ' <<<"${1:?fingerprint expected}" | tr '[:lower:]' '[:upper:]')"
[[ ${#want} -ge 8 ]] || { echo "give at least 8 characters of the fingerprint" >&2; exit 1; }
export DOCKER_HOST="${DOCKER_HOST:-unix:///run/user/$(id -u)/docker.sock}"
env_file="${DEMO_ENV:-$HOME/.config/nodusretis-demo/demo.env}"
image="$(sed -n 's/^DEMO_IMAGE=//p' "$env_file" | tail -n 1)"
version="$(sed -n 's/^DEMO_VERSION=//p' "$env_file" | tail -n 1)"
image="${image:-ghcr.io/wvmscs/nodusretis-demo:${version:-latest}}"
found=()
for c in $(docker ps -q --filter "ancestor=$image"); do
  fp="$(docker exec "$c" b2 status 2>/dev/null | sed -n 's/^empreinte *//p;s/^fingerprint *//p' | tr -d ' ')"
  [[ "$fp" == "$want"* ]] && found+=("$c")
done
case ${#found[@]} in
  0) echo "no running instance with fingerprint $want" >&2; exit 1 ;;
  1) docker stop "${found[0]}" >/dev/null && echo "instance stopped" ;;
  *) echo "${#found[@]} instances match: give more characters" >&2; exit 1 ;;
esac
