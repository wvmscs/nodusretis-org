#!/bin/sh
# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
#
# debs-target <amd64|arm64> <target dpkg status> <dir> <package>…: unpacks into <dir> the
# Debian packages for the target architecture, with what they need that the target image
# does not have yet (read from its dpkg status file). Runs on the build machine: the
# packages are downloaded and unpacked (dpkg-deb -x), never installed, and none of their
# programs or scripts run.
set -eu
arch="$1"
status="$2"
dir="$3"
shift 3
if [ "$arch" != "$(dpkg --print-architecture)" ]; then
  dpkg --add-architecture "$arch"
fi
apt-get update -qq
installed="$(awk '/^Package:/ { p = $2 } /^Status: install ok installed/ { print p }' "$status")"
wanted=""
for p in "$@"; do wanted="$wanted $p:$arch"; done
# The package names, with every dependency (not the recommended ones); virtual packages
# (<name>) are left out.
needed="$(apt-cache depends --recurse --no-recommends --no-suggests --no-conflicts \
  --no-breaks --no-replaces --no-enhances $wanted | grep -v '^ ' | grep -v '^<' \
  | sed 's/:.*//' | sort -u)"
mkdir -p "$dir" /tmp/debs
cd /tmp/debs
for p in $needed; do
  if printf '%s\n' "$installed" | grep -qx "$p"; then continue; fi
  apt-get download -qq "$p:$arch" 2>/dev/null || apt-get download -qq "$p"
done
for d in /tmp/debs/*.deb; do
  echo "unpacked: $(basename "$d")"
  dpkg-deb -x "$d" "$dir"
done
# The target image has /bin, /sbin and /lib as links to /usr: a package's files under
# them move to /usr, so that copying <dir> keeps those links.
for d in bin sbin lib lib64; do
  if [ -d "$dir/$d" ] && [ ! -L "$dir/$d" ]; then
    mkdir -p "$dir/usr/$d"
    cp -a "$dir/$d/." "$dir/usr/$d/"
    rm -rf "${dir:?}/$d"
  fi
done
rm -rf /tmp/debs /var/lib/apt/lists/*
