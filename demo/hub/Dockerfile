# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
#
# The demo's JupyterHub: accounts by invitation (demo_auth.py), one container per visitor
# (DockerSpawner on the account's rootless Docker), the idle culler, and the
# demand culler of this folder. It runs in a container so that it reaches the instances
# on the demo's internal network. Built from the repository's root:
#   docker build -f demo/hub/Dockerfile .
# For another architecture, no program of that architecture runs (no QEMU): the RUN
# steps run on the build machine and fetch the target's files, which are only copied.

# Every third-party piece is at a fixed version: the base images by digest, the Python
# packages in demo/hub/requirements.txt, configurable-http-proxy below.

# --- Python packages for the target: wheels fetched by the build machine's pip. The hub
# checks these versions at its start (jupyterhub_config.py): options change between
# versions.
FROM --platform=$BUILDPLATFORM docker.io/library/python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 AS hub-py
ARG TARGETARCH
COPY demo/pip-target.sh /usr/local/bin/pip-target
COPY demo/hub/requirements.txt /tmp/requirements.txt
RUN pip-target "$TARGETARCH" /py -r /tmp/requirements.txt

# --- configurable-http-proxy, written in JavaScript only: installed by the build
# machine's npm, the same files for every architecture.
FROM --platform=$BUILDPLATFORM docker.io/library/node:22-trixie-slim@sha256:f0960f8dc047f358e3fb428f36ccba21732194fa5f0cac849f401e63e62fb9e6 AS hub-proxy
RUN npm install --global --prefix /chp configurable-http-proxy@5.4.0 && rm -rf /root/.npm

# --- The hub: the target's Python image, Node (the target's binary, from the official
# image), and the files above.
FROM docker.io/library/node:22-trixie-slim@sha256:f0960f8dc047f358e3fb428f36ccba21732194fa5f0cac849f401e63e62fb9e6 AS hub-node
FROM docker.io/library/python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7
COPY --from=hub-node /usr/local/bin/node /usr/local/bin/node
COPY --from=hub-proxy /chp/ /usr/local/
COPY --from=hub-py /py/lib/ /usr/local/lib/python3.13/site-packages/
COPY --from=hub-py /py/bin/ /usr/local/bin/
COPY demo/hub/jupyterhub_config.py demo/hub/demo_lib.py demo/hub/demand_culler.py \
    demo/hub/session.py demo/hub/session.html demo/hub/session.js demo/hub/health.py \
    demo/hub/demo_auth.py demo/hub/demo_store.py demo/hub/demo_admin.py demo/hub/login.html \
    demo/hub/jingle.mp4 \
    /srv/jupyterhub/
COPY demo/hub/templates /srv/jupyterhub/templates
WORKDIR /srv/jupyterhub
# The administrator's command: docker compose exec hub demo-admin <command>
COPY --chmod=755 demo/hub/demo-admin /usr/local/bin/demo-admin
# The shipped texts, for a language the server's own folder (/srv/demo-texts,
# compose.yaml) has no file for.
COPY demo/texts /srv/jupyterhub/texts
# The demo's own files, of this same version, for the administrator (demo/README.md):
# docker run --rm <this image> cat /srv/demo/compose.yaml
COPY demo/compose.yaml demo/demo.env.example demo/stop-instance.sh /srv/demo/
COPY demo/texts /srv/demo/texts
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s \
    CMD ["python3", "/srv/jupyterhub/health.py"]
CMD ["jupyterhub", "-f", "/srv/jupyterhub/jupyterhub_config.py"]
