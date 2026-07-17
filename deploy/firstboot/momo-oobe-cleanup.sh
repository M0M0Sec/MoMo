#!/usr/bin/env bash
# ==============================================================================
# MoMo OOBE cleanup (root, oneshot at boot via momo-oobe-cleanup.service)
# ==============================================================================
# Removes the locked bootstrap 'momo' account once the OOBE has produced a real
# replacement. It refuses to act unless another sudo-capable, login-enabled user
# exists, so it can never lock the operator out. It also skips while momo still
# has a live session (e.g. the OOBE ran over SSH and the operator has not
# reconnected yet); the next boot will finish the job.
# ==============================================================================
set -uo pipefail

MARKER=/var/lib/momo/.oobe_done

disarm() { systemctl disable momo-oobe-cleanup.service 2>/dev/null || true; }

# Nothing to do if the OOBE never completed or momo is already gone.
[ -e "$MARKER" ] || { disarm; exit 0; }
getent passwd momo >/dev/null || { disarm; exit 0; }

# Do not remove momo while it still has an active session.
if who 2>/dev/null | awk '{print $1}' | grep -qx momo; then
    exit 0   # leave the service armed; retry next boot
fi

# Require at least one other sudo-capable, login-enabled account before deleting.
replacement=0
while IFS=: read -r name _ uid _ _ _ shell; do
    [ "${uid:-0}" -ge 1000 ] || continue
    [ "$name" = momo ] && continue
    case "$shell" in
        */nologin|*/false|"") continue ;;
    esac
    if id -nG "$name" 2>/dev/null | tr ' ' '\n' | grep -qx sudo; then
        replacement=1
        break
    fi
done < <(getent passwd)

if [ "$replacement" -eq 1 ]; then
    pkill -KILL -u momo 2>/dev/null || true
    userdel -r momo 2>/dev/null || userdel momo 2>/dev/null || true
    echo "[momo-oobe-cleanup] removed bootstrap 'momo' account"
    disarm
else
    echo "[momo-oobe-cleanup] no replacement sudo user yet; keeping 'momo'" >&2
fi
