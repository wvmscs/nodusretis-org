# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
#
# The demo's one Tor client, shared by every instance (B2_TOR_SOCKS, its fixed address DEMO_TOR_IP): one
# client instead of one embedded Tor per visitor. It is the only container that reaches
# the Internet besides the hub. Built from the repository's root:
#   docker build -f demo/tor/Dockerfile .
# For another architecture, no program of that architecture runs (no QEMU): Debian's
# tor package and what it needs are downloaded and unpacked on the build machine, then
# copied.
FROM docker.io/library/debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0 AS tor-base

FROM --platform=$BUILDPLATFORM docker.io/library/debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0 AS tor-debs
ARG TARGETARCH
# Debian's packages as they were on DEBIAN_SNAPSHOT (snapshot.debian.org): the same
# versions at every build.
ARG DEBIAN_SNAPSHOT=20261206T000000Z
RUN printf 'Types: deb\nURIs: http://snapshot.debian.org/archive/debian/%s\nSuites: trixie trixie-updates\nComponents: main\nSigned-By: /usr/share/keyrings/debian-archive-keyring.gpg\nCheck-Valid-Until: no\n\nTypes: deb\nURIs: http://snapshot.debian.org/archive/debian-security/%s\nSuites: trixie-security\nComponents: main\nSigned-By: /usr/share/keyrings/debian-archive-keyring.gpg\nCheck-Valid-Until: no\n' \
    "$DEBIAN_SNAPSHOT" "$DEBIAN_SNAPSHOT" >/etc/apt/sources.list.d/debian.sources
COPY demo/tor/debs-target.sh /usr/local/bin/debs-target
COPY --from=tor-base /var/lib/dpkg/status /target/status
RUN debs-target "$TARGETARCH" /target/status /rootfs tor
# The account `debian-tor`, as the package's own script would add it, in the target
# image's own files.
COPY --from=tor-base /etc/passwd /etc/group /rootfs/etc/
RUN echo 'debian-tor:x:101:101::/var/lib/tor:/bin/false' >>/rootfs/etc/passwd \
    && echo 'debian-tor:x:101:' >>/rootfs/etc/group

FROM tor-base
COPY --from=tor-debs /rootfs/ /
COPY demo/tor/torrc /etc/tor/torrc
USER debian-tor
CMD ["tor", "-f", "/etc/tor/torrc"]
