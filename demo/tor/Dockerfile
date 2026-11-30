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
FROM docker.io/library/debian:trixie-slim AS tor-base

FROM --platform=$BUILDPLATFORM docker.io/library/debian:trixie-slim AS tor-debs
ARG TARGETARCH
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
