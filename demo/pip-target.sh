#!/bin/sh
# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
#
# pip-target <amd64|arm64> <dir> <requirement>…: installs Python packages for the target
# architecture into <dir>/lib (packages) and <dir>/bin (commands), with the pip of the
# build machine: it takes the target's wheels (--platform) and runs none of their code.
# The packages named here are first made into wheels by the build machine (some, such as
# jhsingle-native-proxy, are published without a wheel); being pure Python, the same
# wheel serves every architecture. A dependency without a wheel for the target stops the
# build. The commands start with the
# build machine's interpreter path, /usr/local/bin/python3.13, the same in the target's
# python image.
set -eu
case "$1" in
  amd64) arch=x86_64 ;;
  arm64) arch=aarch64 ;;
  *) echo "pip-target: no wheels for $1" >&2; exit 1 ;;
esac
dir="$2"
shift 2
wheels="$(mktemp -d)"
pip wheel --no-cache-dir --no-deps --quiet --wheel-dir "$wheels" "$@"
pip install --no-cache-dir --no-compile --target "$dir/lib" --only-binary=:all: \
  --implementation cp --python-version 3.13 \
  --platform "manylinux_2_39_$arch" --platform "manylinux_2_34_$arch" \
  --platform "manylinux_2_28_$arch" --platform "manylinux_2_17_$arch" \
  --platform "manylinux2014_$arch" --find-links "$wheels" "$@"
rm -rf "$wheels"
mkdir -p "$dir/bin"
if [ -d "$dir/lib/bin" ]; then
  mv "$dir/lib/bin/"* "$dir/bin/"
  rmdir "$dir/lib/bin"
fi
