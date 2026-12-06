# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
#
# The demo's JupyterHub: temporary accounts (tmpauthenticator), one container per visitor
# (DockerSpawner on the account's rootless Docker), the idle culler, and the
# demand culler of this folder. It runs in a container so that it reaches the instances
# on the demo's internal network. Built from the repository's root:
#   docker build -f demo/hub/Dockerfile .
# For another architecture, no program of that architecture runs (no QEMU): the RUN
# steps run on the build machine and fetch the target's files, which are only copied.

# --- Python packages for the target: wheels fetched by the build machine's pip. The idle
# culler's version is fixed: its options change between versions (jupyterhub_config.py).
FROM --platform=$BUILDPLATFORM docker.io/library/python:3.13-slim-trixie AS hub-py
ARG TARGETARCH
ARG JUPYTERHUB_VERSION=5.3.0
COPY demo/pip-target.sh /usr/local/bin/pip-target
RUN pip-target "$TARGETARCH" /py "jupyterhub==${JUPYTERHUB_VERSION}" dockerspawner \
    jupyterhub-idle-culler==2.0.0 jupyterhub-tmpauthenticator

# --- configurable-http-proxy, written in JavaScript only: installed by the build
# machine's npm, the same files for every architecture.
FROM --platform=$BUILDPLATFORM docker.io/library/node:22-trixie-slim AS hub-proxy
RUN npm install --global --prefix /chp configurable-http-proxy && rm -rf /root/.npm

# --- The hub: the target's Python image, Node (the target's binary, from the official
# image), and the files above.
FROM docker.io/library/node:22-trixie-slim AS hub-node
FROM docker.io/library/python:3.13-slim-trixie
COPY --from=hub-node /usr/local/bin/node /usr/local/bin/node
COPY --from=hub-proxy /chp/ /usr/local/
COPY --from=hub-py /py/lib/ /usr/local/lib/python3.13/site-packages/
COPY --from=hub-py /py/bin/ /usr/local/bin/
COPY demo/hub/jupyterhub_config.py demo/hub/demand_culler.py /srv/jupyterhub/
COPY demo/hub/templates /srv/jupyterhub/templates
WORKDIR /srv/jupyterhub
CMD ["jupyterhub", "-f", "/srv/jupyterhub/jupyterhub_config.py"]
