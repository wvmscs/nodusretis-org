# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
#
# The demo's one Tor client, shared by every instance (B2_TOR_SOCKS, its fixed address DEMO_TOR_IP): one
# client instead of one embedded Tor per visitor. It is the only container that reaches
# the Internet besides the hub.
FROM docker.io/library/debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends tor \
    && rm -rf /var/lib/apt/lists/*
COPY torrc /etc/tor/torrc
USER debian-tor
CMD ["tor", "-f", "/etc/tor/torrc"]
