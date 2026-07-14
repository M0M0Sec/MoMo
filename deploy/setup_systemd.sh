#!/usr/bin/env bash
set -euo pipefail

# ==============================================================================
# MoMo systemd setup
# ------------------------------------------------------------------------------
# Installs the momo.service unit, its env drop-in and the default config, then
# enables the service. This script deliberately does NOT sync/copy the source
# tree into /opt/momo -- repository management is the installer's job
# (deploy/install.sh -> ensure_repo). A previous version had a second installer
# script (rsync -a --delete from the current directory) pasted in below; that
# was a copy-paste bug that could wipe user config/token/venv under /opt/momo,
# and it has been removed.
# ==============================================================================

log(){ echo "[setup_systemd] $*"; }

UNIT_DIR=/etc/systemd/system
CONF_DIR=/etc/momo
DEFAULTS=/etc/default/momo
REPO_DIR=${REPO_DIR:-/opt/momo}
DROPIN_DIR="$UNIT_DIR/momo.service.d"
ENV_CONF="$DROPIN_DIR/env.conf"

mkdir -p "$CONF_DIR"
mkdir -p "$REPO_DIR"

# Ensure the env drop-in exists with restrictive permissions.
# env.conf may contain MOMO_UI_TOKEN, so it must not be world-readable.
mkdir -p "$DROPIN_DIR"
touch "$ENV_CONF"
chmod 600 "$ENV_CONF"

# Ensure config exists once (never overwrite an existing one)
if [ ! -f "$CONF_DIR/momo.yml" ]; then
  if [ -f "$REPO_DIR/configs/momo.yml" ]; then
    cp "$REPO_DIR/configs/momo.yml" "$CONF_DIR/momo.yml"
    log "Installed default config to $CONF_DIR/momo.yml"
  else
    log "WARN: No repo config found at $REPO_DIR/configs/momo.yml"
  fi
fi

# Create defaults env file if missing
if [ ! -f "$DEFAULTS" ]; then
  cat > "$DEFAULTS" <<EOF
# MoMo environment overrides
# MOMO_UI_TOKEN=
# MOMO_UI_PASSWORD=
EOF
  log "Created $DEFAULTS"
fi

# Choose unit source based on venv presence
if [ -x "$REPO_DIR/.venv/bin/momo" ]; then
  install -m 0644 "$REPO_DIR/deploy/systemd/momo.service" "$UNIT_DIR/momo.service"
  USED_UNIT=momo.service
else
  install -m 0644 "$REPO_DIR/deploy/systemd/momo-global.service" "$UNIT_DIR/momo.service"
  USED_UNIT=momo-global.service
fi

systemctl daemon-reload
systemctl enable --now momo.service
log "Enabled momo.service (source unit: $USED_UNIT)"
log "ExecStart: $(systemctl show -p ExecStart momo | cut -d= -f2-)"
log "Config: $CONF_DIR/momo.yml"
