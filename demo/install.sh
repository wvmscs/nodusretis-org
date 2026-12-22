#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Installer of the NodusRetis public web demo (this folder), never as root: run it as the
# account of the demo, in its own login (ssh), not with su. The same script installs and
# updates. Everything runs in rootless Docker, never in a Docker running as root.
#
#   curl -fsSLO https://raw.githubusercontent.com/wvmscs/nodusretis-org/main/demo/install.sh
#   bash install.sh --host demo.example.org --contact abuse@example.org
#
# Nothing is built here: the images are on ghcr.io, made from each published release,
# and docker compose pulls them. The demo's files (compose.yaml, demo.env.example, texts)
# come from the hub image of DEMO_VERSION, so that the files and the images go together.
# Without Docker, it installs rootless Docker DOCKER_VERSION in the account from Docker's
# static files, and the compose plugin COMPOSE_VERSION from Docker's release, each file
# checked against its published SHA-256.

if [ -z "${BASH_VERSION:-}" ]; then
    exec bash "$0" "$@"
fi

set -euo pipefail

PRODUCT="NodusRetis demo"
# The versions installed when the account has no Docker (demo/README.md gives the same).
DOCKER_VERSION=29.10.1
COMPOSE_VERSION=5.8.1

# The account's own folders: settings and texts (kept), the demo's files (replaced at
# each update), the command to stop a reported instance.
CONFIG_DIR="${XDG_CONFIG_HOME:-${HOME}/.config}/nodusretis-demo"
ENV_FILE="${CONFIG_DIR}/demo.env"
DATA="${XDG_DATA_HOME:-${HOME}/.local/share}/nodusretis-demo"
BIN="${HOME}/.local/bin"
# Downloads, removed at the end.
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

HOST=""
CONTACT=""
NO_START=0
UNINSTALL=0

usage() {
    cat <<EOF
${PRODUCT} - installer for Linux (amd64, arm64)

As the account of the demo, never as root (installs or updates the demo, and rootless
Docker in the account if it is not there):
  bash $0 [options]

  --host NAME        public name of the demo (DEMO_HOST), needed at the first install
  --contact ADDRESS  report address shown to visitors (DEMO_REPORT_CONTACT), same
  --no-start         install, but do not start the demo now
  --uninstall        stop the demo and remove its files (demo.env is kept)
  -h, --help         show this help

Settings: ~/.config/nodusretis-demo/demo.env of the account (kept at each update; new
settings of a later version are added with their default value). Texts shown to the
visitors: ~/.config/nodusretis-demo/texts/fr.txt and en.txt (added when missing, then
kept: yours to change).
Stop a reported instance: nodusretis-demo-stop-instance <fingerprint>
EOF
}

info() { printf '==> %s\n' "$*"; }
warn() { printf 'warning: %s\n' "$*" >&2; }
die() {
    printf 'error: %s\n' "$*" >&2
    exit 1
}

parse_args() {
    while [ $# -gt 0 ]; do
        case "$1" in
            --host | --contact)
                [ $# -ge 2 ] || die "$1 needs a value"
                case "$1" in
                    --host) HOST="$2" ;;
                    --contact) CONTACT="$2" ;;
                esac
                shift 2
                ;;
            --no-start) NO_START=1 && shift ;;
            --uninstall) UNINSTALL=1 && shift ;;
            -h | --help) usage && exit 0 ;;
            *) die "unknown option: $1 (see --help)" ;;
        esac
    done
}

user_session() {
    export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
    export DBUS_SESSION_BUS_ADDRESS="${DBUS_SESSION_BUS_ADDRESS:-unix:path=${XDG_RUNTIME_DIR}/bus}"
    [ -d "$XDG_RUNTIME_DIR" ] ||
        die "no user session (${XDG_RUNTIME_DIR}): log in to this account itself (ssh), not with su"
    export DOCKER_HOST="unix://${XDG_RUNTIME_DIR}/docker.sock"
    # Where Docker's static files are put (~/bin) and this demo's command (~/.local/bin).
    export PATH="${HOME}/bin:${HOME}/.local/bin:${PATH}"
}

# Rootless Docker in this account, without root (Docker's static files of DOCKER_VERSION
# and its rootless setup tool); then the compose plugin, also in this account.
rootless_docker() {
    local tool
    for tool in curl sha256sum tar; do
        command -v "$tool" >/dev/null 2>&1 || die "missing command: ${tool}"
    done
    if ! docker info --format '{{json .SecurityOptions}}' 2>/dev/null | grep -q rootless; then
        command -v newuidmap >/dev/null 2>&1 ||
            die "rootless Docker needs newuidmap (Debian package uidmap), missing on this computer"
        grep -q "^$(id -un):" /etc/subuid ||
            die "rootless Docker needs subordinate ids for $(id -un) in /etc/subuid, missing on this computer"
        if ! command -v dockerd-rootless-setuptool.sh >/dev/null 2>&1; then
            info "rootless Docker ${DOCKER_VERSION} for $(id -un) (Docker's static files)"
            local d="https://download.docker.com/linux/static/stable/$(uname -m)" f
            mkdir -p "${HOME}/bin"
            for f in "docker-${DOCKER_VERSION}.tgz" "docker-rootless-extras-${DOCKER_VERSION}.tgz"; do
                checked_download "${d}/${f}"
                tar -xzf "${TMP}/${f}" -C "${HOME}/bin" --strip-components=1
            done
            export PATH="${HOME}/bin:${PATH}"
        fi
        # Docker's rootless tools set up this account (Docker's own packages, or the files
        # above).
        info "rootless Docker for $(id -un) (dockerd-rootless-setuptool.sh)"
        dockerd-rootless-setuptool.sh install
    fi
    systemctl --user enable --now docker.service >/dev/null 2>&1 || true
    # The account's services run without a login and after a reboot.
    if [ "$(loginctl show-user "$(id -un)" -p Linger --value 2>/dev/null)" != yes ]; then
        loginctl enable-linger 2>/dev/null ||
            warn "the demo stops at logout: lingering refused for $(id -un) (loginctl enable-linger)"
    fi
    for _ in $(seq 1 30); do
        docker info >/dev/null 2>&1 && break
        sleep 1
    done
    docker info --format '{{json .SecurityOptions}}' 2>/dev/null | grep -q rootless ||
        die "the Docker on ${DOCKER_HOST} is not rootless: nothing was installed"
    if ! docker compose version >/dev/null 2>&1; then
        info "docker compose ${COMPOSE_VERSION} for $(id -un) (Docker's release on GitHub)"
        local dir="${DOCKER_CONFIG:-${HOME}/.docker}/cli-plugins" name
        name="docker-compose-linux-$(uname -m)"
        checked_download "https://github.com/docker/compose/releases/download/v${COMPOSE_VERSION}/${name}"
        mkdir -p "$dir"
        install -m 0755 "${TMP}/${name}" "${dir}/docker-compose"
    fi
}

# A file of a fixed version into TMP, checked against the SHA-256 published beside it.
checked_download() {
    local url="$1"
    (cd "$TMP" && curl -fsSLO "$url" && curl -fsSL "${url}.sha256" | sha256sum -c --quiet) ||
        die "cannot get or check ${url}"
}

# What the account may not have, read from the settings: the ports of the entrance, and
# the CPU limit of the instances.
computer_limits() {
    local http https low cg uid
    http="$(setting DEMO_HTTP_PORT)"
    https="$(setting DEMO_HTTPS_PORT)"
    low="$(sysctl -n net.ipv4.ip_unprivileged_port_start)"
    if [ "${http:-80}" -lt "$low" ] || [ "${https:-443}" -lt "$low" ]; then
        die "ports below ${low} are closed to accounts on this computer: set DEMO_HTTP_PORT and DEMO_HTTPS_PORT (e.g. 8080, 8443) in ${ENV_FILE}, or open them (sysctl net.ipv4.ip_unprivileged_port_start=80)"
    fi
    uid="$(id -u)"
    cg="/sys/fs/cgroup/user.slice/user-${uid}.slice/user@${uid}.service/cgroup.controllers"
    if [ -n "$(setting DEMO_CPU_LIMIT)" ] && [ -r "$cg" ] && ! grep -qw cpu "$cg"; then
        set_setting DEMO_CPU_LIMIT ""
        info "no CPU limit for this account's containers on this computer: DEMO_CPU_LIMIT emptied, instances limited by memory and processes"
    fi
}

# Sets KEY=VALUE in demo.env, replacing an earlier line.
set_setting() {
    local key="$1" value="$2" tmp
    tmp="$(mktemp "${ENV_FILE}.XXXXXX")"
    grep -v "^${key}=" "$ENV_FILE" >"$tmp" || true
    printf '%s=%s\n' "$key" "$value" >>"$tmp"
    chmod 600 "$tmp"
    mv "$tmp" "$ENV_FILE"
}

setting() { sed -n "s/^$1=//p" "$ENV_FILE" | tail -n 1; }

settings() {
    local example="$1"
    mkdir -p "$CONFIG_DIR"
    if [ ! -f "$ENV_FILE" ]; then
        install -m 600 "$example" "$ENV_FILE"
        info "settings: ${ENV_FILE} (new)"
    else
        # A later version's new settings, with their default value; the others are kept.
        local key added=0
        while IFS= read -r line; do
            key="${line%%=*}"
            if ! grep -q "^${key}=" "$ENV_FILE"; then
                printf '%s\n' "$line" >>"$ENV_FILE"
                added=1
            fi
        done < <(grep -E '^[A-Z0-9_]+=' "$example")
        [ "$added" -eq 0 ] || info "settings: new settings added to ${ENV_FILE}"
    fi
    [ -z "$HOST" ] || set_setting DEMO_HOST "$HOST"
    [ -z "$CONTACT" ] || set_setting DEMO_REPORT_CONTACT "$CONTACT"
    set_setting DEMO_TEXTS "${CONFIG_DIR}/texts"
    # Computed for this account, whatever was written.
    set_setting DEMO_ENV_FILE "$ENV_FILE"
    set_setting DOCKER_SOCK "${XDG_RUNTIME_DIR}/docker.sock"
    case "$(setting DEMO_HOST)" in
        "" | *example.org) die "no public name yet: $0 --host <name> --contact <address>" ;;
    esac
    case "$(setting DEMO_REPORT_CONTACT)" in
        "" | *example.org) die "no report address yet: $0 --contact <address>" ;;
    esac
    [ -s "${CONFIG_DIR}/texts/legal.html" ] || [ -s "${CONFIG_DIR}/texts/legal.txt" ] ||
        die "no legal notice yet: write it in ${CONFIG_DIR}/texts/legal.html (or legal.txt; shown at /legal-notice), then run this script again"
    # The key that signs the cookies of the private site: made once, here, never shown.
    [ -n "$(setting DEMO_COOKIE_SECRET)" ] ||
        set_setting DEMO_COOKIE_SECRET "$(od -An -N32 -tx1 /dev/urandom | tr -d ' \n')"
    grep -qE '^DEMO_OAUTH_(GOOGLE|GITHUB|APPLE)_ID=.+' "$ENV_FILE" ||
        die "no sign-in provider yet: set DEMO_OAUTH_GOOGLE_*, DEMO_OAUTH_GITHUB_* or DEMO_OAUTH_APPLE_* in ${ENV_FILE} (README.md, \"Access by invitation\"), then run this script again"
}

# The texts shown to the visitors: added when missing, never replaced (the administrator
# may have changed them). A text added by a later version: the hub names it at its start.
texts() {
    local new="$1" lang
    mkdir -p "${CONFIG_DIR}/texts"
    for lang in fr en; do
        if [ ! -f "${CONFIG_DIR}/texts/${lang}.txt" ]; then
            cp "${new}/texts/${lang}.txt" "${CONFIG_DIR}/texts/${lang}.txt"
            info "texts: ${CONFIG_DIR}/texts/${lang}.txt (new)"
        fi
    done
}

compose() {
    docker compose --project-directory "${DATA}/current" -f "${DATA}/current/compose.yaml" \
        --env-file "$ENV_FILE" "$@"
}

uninstall() {
    if [ -f "${DATA}/current/compose.yaml" ]; then
        info "stopping the demo"
        compose down --remove-orphans || true
        # The visitors' instances, if the hub left any.
        docker ps -aq --filter "ancestor=$(instance_image)" | xargs -r docker rm -f >/dev/null
    fi
    rm -rf "$DATA" "${BIN}/nodusretis-demo-stop-instance"
    info "removed; settings kept in ${ENV_FILE}"
}

# The instance image: DEMO_IMAGE, or that of DEMO_VERSION (as the hub chooses it).
instance_image() {
    local image version
    image="$(setting DEMO_IMAGE 2>/dev/null || true)"
    version="$(setting DEMO_VERSION 2>/dev/null || true)"
    printf '%s\n' "${image:-ghcr.io/wvmscs/nodusretis-demo:${version:-latest}}"
}

# The demo's files, into dir: beside this script when it runs from a copy of the
# repository, otherwise from the hub image of DEMO_VERSION (the images' version).
fetch_files() {
    local dir="$1" here f version hub
    here="$(cd "$(dirname "$0")" && pwd)"
    version="$(setting DEMO_VERSION 2>/dev/null || true)"
    hub="ghcr.io/wvmscs/nodusretis-demo-hub:${version:-latest}"
    mkdir -p "${dir}/texts"
    if [ ! -f "${here}/Dockerfile" ]; then
        docker pull --quiet "$hub" >/dev/null || die "cannot get ${hub}"
    fi
    for f in compose.yaml demo.env.example stop-instance.sh texts/fr.txt texts/en.txt; do
        if [ -f "${here}/Dockerfile" ]; then
            cp "${here}/${f}" "${dir}/${f}"
        else
            docker run --rm "$hub" cat "/srv/demo/${f}" >"${dir}/${f}" ||
                die "cannot get /srv/demo/${f} from ${hub}"
        fi
    done
}

install_demo() {
    local new="${DATA}/new"
    rm -rf "$new"
    fetch_files "$new"
    settings "${new}/demo.env.example"
    texts "$new"
    computer_limits
    rm -rf "${DATA}/current"
    mv "$new" "${DATA}/current"
    install -D -m 0755 "${DATA}/current/stop-instance.sh" "${BIN}/nodusretis-demo-stop-instance"

    info "images (ghcr.io)"
    compose pull --quiet

    if [ "$NO_START" -eq 1 ]; then
        info "installed, not started: docker compose up -d in ${DATA}/current"
        return
    fi
    info "starting the demo"
    compose up -d --remove-orphans
    local ok=0
    for _ in $(seq 1 60); do
        if compose exec -T hub python3 -c \
            'import urllib.request as u; u.urlopen("http://127.0.0.1:8000/hub/health")' 2>/dev/null; then
            ok=1
            break
        fi
        sleep 2
    done
    compose ps
    [ "$ok" -eq 1 ] || die "the hub does not answer: docker compose logs hub (in ${DATA}/current)"
    docker image prune -f >/dev/null
    info "the demo answers at https://$(setting DEMO_HOST)/ (certificate as soon as the name points to this computer)"
}

main() {
    parse_args "$@"
    info "${PRODUCT}"
    [ "$(uname -s)" = Linux ] || die "this installer is for Linux"
    [ -f "$0" ] || die "run this installer from its file: bash install.sh"
    [ "$(id -u)" -ne 0 ] ||
        die "never as root: run it as the account of the demo"

    user_session
    if [ "$UNINSTALL" -eq 1 ]; then
        uninstall
        return
    fi
    rootless_docker
    install_demo
    info "done"
}

main "$@"
