#!/usr/bin/env bash
# ==============================================================================
# MoMo OOBE applier (privileged, invoked as root via sudo from momo-oobe.sh)
# ==============================================================================
# Reads two lines from stdin: line 1 = new username, line 2 = new password.
# Creates the personal account (sudo + hardware groups), sets its password,
# then locks the bootstrap 'momo' account and arms momo-oobe-cleanup.service to
# remove it on the next boot. Finally it self-destructs the one-time launch hooks
# so the OOBE never runs again.
# ==============================================================================
set -uo pipefail

MARKER=/var/lib/momo/.oobe_done
PROFILE_HOOK=/etc/profile.d/00-momo-oobe.sh
SUDOERS=/etc/sudoers.d/010-momo-oobe
HW_GROUPS="gpio,i2c,spi,dialout,netdev"

log() { echo "[momo-oobe-apply] $*"; }
fail() { echo "[momo-oobe-apply] ERROR: $*" >&2; exit 1; }

[ "$(id -u)" -eq 0 ] || fail "must run as root"

IFS= read -r new_user || fail "no username on stdin"
IFS= read -r new_pass || fail "no password on stdin"

# Re-validate independently of the caller.
printf '%s' "$new_user" | grep -Eq '^[a-z_][a-z0-9_-]{2,31}$' || fail "invalid username"
[ "$new_user" != root ] && [ "$new_user" != momo ] || fail "reserved username"
[ "${#new_pass}" -ge 8 ] || fail "password too short"
getent passwd "$new_user" >/dev/null && fail "user already exists"

# Ensure hardware groups exist before adding the user to them.
IFS=',' read -r -a _groups <<< "$HW_GROUPS"
for grp in "${_groups[@]}"; do
    getent group "$grp" >/dev/null || groupadd -r "$grp" 2>/dev/null || true
done

log "creating personal account '$new_user'"
useradd -m -s /bin/bash -G "sudo,$HW_GROUPS" "$new_user" \
    || fail "useradd failed"

if ! printf '%s:%s' "$new_user" "$new_pass" | chpasswd; then
    userdel -r "$new_user" 2>/dev/null || true
    fail "setting password failed"
fi

# Confirm the new account can actually sudo before we disable momo, so a failure
# here can never lock the operator out.
id -nG "$new_user" | tr ' ' '\n' | grep -qx sudo || {
    userdel -r "$new_user" 2>/dev/null || true
    fail "new user is not in sudo group"
}

log "locking bootstrap 'momo' account"
usermod -L momo 2>/dev/null || true
usermod -s /usr/sbin/nologin momo 2>/dev/null || true
chage -E 0 momo 2>/dev/null || true

# Arm the boot-time cleanup that removes momo once it is safe to do so.
systemctl enable momo-oobe-cleanup.service 2>/dev/null || true

# One-time hooks: remove so the OOBE never triggers again.
rm -f "$PROFILE_HOOK" "$SUDOERS"

install -d -m 0755 "$(dirname "$MARKER")"
: > "$MARKER"

log "done: '$new_user' is now the primary account"
