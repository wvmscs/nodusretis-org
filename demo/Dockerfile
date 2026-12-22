# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
#
# The demo's images made from a published release, with nothing compiled: the `b2` binary
# and the web page are taken from that release's NodusRetis-linux.sh, after checking its
# SHA-256 in SHA256SUMS.asc and the signature of SHA256SUMS.asc (signer.pub.asc, at the
# root of this repository). Built from the repository's root:
#   docker build -f demo/Dockerfile --target instance --build-arg RELEASE_TAG=<tag> .
#   docker build -f demo/Dockerfile --target caddy    --build-arg RELEASE_TAG=<tag> .
# For another architecture (--platform linux/arm64 on an amd64 machine), no program of
# that architecture runs: every RUN step runs on the build machine ($BUILDPLATFORM) and
# fetches the target's files (b2, Python wheels), which are only copied into the image.
# So no QEMU is needed.
#
# B2_SOURCE=built: `b2` and the web page come instead from a folder built beforehand from
# NodusRetis's sources (not a release, not signed), given as the build context `b2build`:
#   docker buildx build -f demo/Dockerfile --target instance --build-arg B2_SOURCE=built \
#     --build-context b2build=<folder> .
# The folder holds b2-linux-amd64, b2-linux-arm64 (as needed) and page/ (with index.html).
ARG B2_SOURCE=release

# --- The release, checked and unpacked.
FROM --platform=$BUILDPLATFORM docker.io/library/debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0 AS release
ARG RELEASE_TAG
ARG RELEASE_REPO=wvmscs/nodusretis-org
ARG SIGNER_FINGERPRINT=9934918FAC077C3D02BFFF1D405354B48708C96F
ARG TARGETARCH
# Debian's packages as they were on DEBIAN_SNAPSHOT (snapshot.debian.org): the same
# versions at every build.
ARG DEBIAN_SNAPSHOT=20261206T000000Z
RUN printf 'Types: deb\nURIs: http://snapshot.debian.org/archive/debian/%s\nSuites: trixie trixie-updates\nComponents: main\nSigned-By: /usr/share/keyrings/debian-archive-keyring.gpg\nCheck-Valid-Until: no\n\nTypes: deb\nURIs: http://snapshot.debian.org/archive/debian-security/%s\nSuites: trixie-security\nComponents: main\nSigned-By: /usr/share/keyrings/debian-archive-keyring.gpg\nCheck-Valid-Until: no\n' \
    "$DEBIAN_SNAPSHOT" "$DEBIAN_SNAPSHOT" >/etc/apt/sources.list.d/debian.sources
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

# --- Or `b2` and the page built from the sources (B2_SOURCE=built), for the target.
FROM --platform=$BUILDPLATFORM docker.io/library/debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0 AS built
ARG TARGETARCH
COPY --from=b2build / /in/
RUN set -eu; \
    test -x "/in/b2-linux-${TARGETARCH}" || { echo "no b2-linux-${TARGETARCH} in b2build" >&2; exit 1; }; \
    test -f /in/page/index.html || { echo "no page/index.html in b2build" >&2; exit 1; }; \
    mkdir /release; \
    install -m 0755 "/in/b2-linux-${TARGETARCH}" /release/b2; \
    cp -r /in/page /release/page; \
    rm -rf /in

# --- The b2 and page of the images: the release's, or the built ones.
FROM ${B2_SOURCE} AS b2

# --- Python packages of an instance, for the target architecture: pip of the build
# machine fetches the target's wheels (--platform), nothing of the target runs. Every
# package at a fixed version: demo/instance/requirements.txt (jupyterhub as the hub's).
FROM docker.io/library/python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 AS instance-base
FROM --platform=$BUILDPLATFORM docker.io/library/python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 AS instance-py
ARG TARGETARCH
COPY demo/pip-target.sh /usr/local/bin/pip-target
COPY demo/instance/requirements.txt /tmp/requirements.txt
RUN pip-target "$TARGETARCH" /py -r /tmp/requirements.txt
# The account `visitor` (uid 1000), added to the target image's own files.
COPY --from=instance-base /etc/passwd /etc/group /accounts/etc/
RUN echo 'visitor:x:1000:1000::/home/visitor:/usr/sbin/nologin' >>/accounts/etc/passwd \
    && echo 'visitor:x:1000:' >>/accounts/etc/group \
    && install -d -o 1000 -g 1000 /accounts/home/visitor

# --- One instance per visitor: a B2 node (`b2 run`) and its page (`b2 web`), behind
# jhsingle-native-proxy, which lets in only the JupyterHub user the instance belongs to:
# the hub's single-user side (JupyterHub's OAuth with the hub) and the proxy in front of
# `b2 web`.
FROM instance-base AS instance
COPY --from=instance-py /py/lib/ /usr/local/lib/python3.13/site-packages/
COPY --from=instance-py /py/bin/ /usr/local/bin/
COPY --from=instance-py /accounts/ /
COPY --from=b2 /release/b2 /opt/b2/b2
COPY --from=b2 /release/page /opt/b2/page
COPY demo/instance/start.sh /opt/b2/start.sh
ENV PATH="/opt/b2:${PATH}" \
    B2_HOME=/data/b2
USER 1000
WORKDIR /data
# --no-force-alive: the hub sees the instance's real activity, so that the idle culler can
# remove it; --progressive: the page's event stream goes through as it comes.
# Where the proxy listens: DEMO_PROXY_IP, by default every interface of the container
# (empty: IPv6 and IPv4). B2 never imposes one address.
# timeout (coreutils): the instance stops by itself after DEMO_LIFETIME_SECONDS (the demo's
# time plus two passes of the idle culler, given by the hub), even if the culler is not
# there; the hub then sees it stopped and removes the container.
CMD ["sh", "-c", "exec timeout \"${DEMO_LIFETIME_SECONDS:?given by the hub}\" jhsingle-native-proxy --ip \"${DEMO_PROXY_IP:-}\" --port 8888 --destport 0 --no-force-alive --last-activity-interval 60 --progressive --ready-check-path / --ready-timeout 300 /opt/b2/start.sh '{port}'"]

# --- The HTTPS entrance: the entrance page, the hub, and the page's files (/assets/...,
# the same for every instance, asked from the site's root by the published page).
FROM docker.io/library/caddy:2.11.9@sha256:4851e54a46b206517c574821bb5cc67f170d2156041e9fbc4c9193b45e84a75b AS caddy
COPY --from=b2 /release/page /srv/page
COPY demo/Caddyfile /etc/caddy/Caddyfile
COPY demo/entrance /srv/entrance
COPY demo/caddy-start.sh /usr/local/bin/caddy-start
# The legal notice removed or emptied while the demo runs: `docker compose ps` shows the
# entrance « unhealthy », and the supervision reports it.
HEALTHCHECK --interval=30s --timeout=5s CMD test -s /srv/texts/legal.html -o -s /srv/texts/legal.txt
CMD ["/usr/local/bin/caddy-start"]
