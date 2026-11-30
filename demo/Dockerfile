# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
#
# The demo's images made from a published release, with nothing compiled: the `b2` binary
# and the web page are taken from that release's NodusRetis-linux.sh, after checking its
# SHA-256 in SHA256SUMS.asc and the signature of SHA256SUMS.asc (signer.pub.asc, at the
# root of this repository). Built from the repository's root:
#   docker build -f demo/Dockerfile --target instance --build-arg RELEASE_TAG=<tag> .
#   docker build -f demo/Dockerfile --target caddy    --build-arg RELEASE_TAG=<tag> .

# --- The release, checked and unpacked.
FROM docker.io/library/debian:trixie-slim AS release
ARG RELEASE_TAG
ARG RELEASE_REPO=wvmscs/nodusretis-org
ARG SIGNER_FINGERPRINT=9934918FAC077C3D02BFFF1D405354B48708C96F
ARG TARGETARCH
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl gnupg xz-utils \
    && rm -rf /var/lib/apt/lists/*
COPY signer.pub.asc /release/signer.pub.asc
WORKDIR /release
RUN set -eu; \
    test -n "${RELEASE_TAG}" || { echo "RELEASE_TAG is needed" >&2; exit 1; }; \
    base="https://github.com/${RELEASE_REPO}/releases/download/${RELEASE_TAG}"; \
    curl -fsSL -o NodusRetis-linux.sh "${base}/NodusRetis-linux.sh"; \
    curl -fsSL -o SHA256SUMS.asc "${base}/SHA256SUMS.asc"; \
    export GNUPGHOME="$(mktemp -d)"; \
    gpg --batch --quiet --import signer.pub.asc; \
    signer="$(gpg --batch --status-fd 1 --verify SHA256SUMS.asc 2>/dev/null | awk '$2 == "VALIDSIG" { print $NF }')"; \
    test "${signer}" = "${SIGNER_FINGERPRINT}" || { echo "SHA256SUMS.asc: bad signature" >&2; exit 1; }; \
    gpg --batch --quiet --decrypt SHA256SUMS.asc 2>/dev/null | grep ' NodusRetis-linux.sh$' | sha256sum -c -; \
    line="$(grep -a -n -m 1 '^__B2_PAYLOAD__$' NodusRetis-linux.sh | cut -d: -f1)"; \
    mkdir payload; \
    tail -n +"$((line + 1))" NodusRetis-linux.sh | xz -dc | tar -xf - -C payload; \
    case "${TARGETARCH}" in amd64) arch=x86_64 ;; arm64) arch=aarch64 ;; *) echo "no b2 for ${TARGETARCH}" >&2; exit 1 ;; esac; \
    for f in "b2-${arch}" page.tar.gz; do gpg --batch --quiet --verify "payload/${f}.sig.asc" "payload/${f}"; done; \
    install -m 0755 "payload/b2-${arch}" /release/b2; \
    mkdir /release/page; \
    tar -xzf payload/page.tar.gz -C /release/page; \
    test -f /release/page/index.html; \
    rm -rf payload NodusRetis-linux.sh

# --- One instance per visitor: a B2 node (`b2 run`) and its page (`b2 web`), behind
# jhsingle-native-proxy, which lets in only the JupyterHub user the instance belongs to.
FROM docker.io/library/python:3.13-slim-trixie AS instance
# The hub's single-user side (JupyterHub's OAuth with the hub) and the proxy in front of
# `b2 web`; the version of jupyterhub follows the hub's.
ARG JUPYTERHUB_VERSION=5.3.0
RUN pip install --no-cache-dir "jupyterhub==${JUPYTERHUB_VERSION}" jhsingle-native-proxy==0.8.3 \
    && useradd --uid 1000 --create-home --shell /usr/sbin/nologin visitor
COPY --from=release /release/b2 /opt/b2/b2
COPY --from=release /release/page /opt/b2/page
COPY demo/instance/start.sh /opt/b2/start.sh
ENV PATH="/opt/b2:${PATH}" \
    B2_HOME=/data/b2
USER 1000
WORKDIR /data
# --no-force-alive: the hub sees the instance's real activity, so that the idle culler can
# remove it; --progressive: the page's event stream goes through as it comes.
# Where the proxy listens: DEMO_PROXY_IP, by default every interface of the container
# (empty: IPv6 and IPv4). B2 never imposes one address (owner's rule, 2026-11-30).
CMD ["sh", "-c", "exec jhsingle-native-proxy --ip \"${DEMO_PROXY_IP:-}\" --port 8888 --destport 0 --no-force-alive --last-activity-interval 60 --progressive --ready-check-path / --ready-timeout 300 /opt/b2/start.sh '{port}'"]

# --- The HTTPS entrance: the entrance page, the hub, and the page's files (/assets/...,
# the same for every instance, asked from the site's root by the published page).
FROM docker.io/library/caddy:2 AS caddy
COPY --from=release /release/page /srv/page
COPY demo/Caddyfile /etc/caddy/Caddyfile
COPY demo/entrance /srv/entrance
