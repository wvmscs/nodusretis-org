# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
#
# The demo's JupyterHub: temporary accounts (tmpauthenticator), one container per visitor
# (DockerSpawner on the account's rootless Docker), the idle culler, and the
# demand culler of this folder. It runs in a container so that it reaches the instances
# on the demo's internal network.
FROM docker.io/library/python:3.13-slim-trixie
ARG JUPYTERHUB_VERSION=5.3.0
RUN apt-get update && apt-get install -y --no-install-recommends nodejs npm \
    && npm install -g configurable-http-proxy \
    && rm -rf /var/lib/apt/lists/* /root/.npm \
    && pip install --no-cache-dir "jupyterhub==${JUPYTERHUB_VERSION}" dockerspawner \
       jupyterhub-idle-culler jupyterhub-tmpauthenticator
COPY jupyterhub_config.py demand_culler.py /srv/jupyterhub/
COPY templates /srv/jupyterhub/templates
WORKDIR /srv/jupyterhub
CMD ["jupyterhub", "-f", "/srv/jupyterhub/jupyterhub_config.py"]
