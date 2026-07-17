#!/usr/bin/env bash
# ==============================================================================
# MoMo first-login OOBE (interactive, runs as the bootstrap 'momo' user)
# ==============================================================================
# Launched from /etc/profile.d/00-momo-oobe.sh the first time the momo account
# logs in interactively (SSH or console). It collects a new username + password,
# then hands them to the privileged applier (via sudo) which creates the personal
# account and disables the momo bootstrap account.
#
# It is intentionally defensive: any failure leaves the marker absent so the
# operator is prompted again on the next login instead of being locked out.
# ==============================================================================
set -uo pipefail

MARKER=/var/lib/momo/.oobe_done
APPLY=/usr/local/sbin/momo-oobe-apply

# Only run for an interactive session on a real terminal.
[ -t 0 ] && [ -t 1 ] || exit 0
[ -e "$MARKER" ] && exit 0

USER_RE='^[a-z_][a-z0-9_-]{2,31}$'

echo
echo "  ==============================================================="
echo "   MoMo ilk kurulum / first-time setup"
echo "  ==============================================================="
echo "   Guvenlik icin gecici 'momo' hesabinin yerine kendi hesabinizi"
echo "   olusturmalisiniz. Bu adim tamamlanmadan devam edemezsiniz."
echo "  ==============================================================="
echo

new_user=""
while :; do
    read -r -p "  Yeni kullanici adi / new username: " new_user
    if [ "$new_user" = "root" ] || [ "$new_user" = "momo" ]; then
        echo "  '$new_user' kullanilamaz, baska bir ad secin."
        continue
    fi
    if ! printf '%s' "$new_user" | grep -Eq "$USER_RE"; then
        echo "  Gecersiz: kucuk harf ile baslamali, 3-32 karakter, [a-z0-9_-]."
        continue
    fi
    if getent passwd "$new_user" >/dev/null; then
        echo "  '$new_user' zaten var, baska bir ad secin."
        continue
    fi
    break
done

new_pass=""
while :; do
    read -r -s -p "  Yeni sifre / new password (min 8): " p1; echo
    if [ "${#p1}" -lt 8 ]; then
        echo "  Sifre en az 8 karakter olmali."
        continue
    fi
    read -r -s -p "  Sifreyi tekrar girin / confirm: " p2; echo
    if [ "$p1" != "$p2" ]; then
        echo "  Sifreler eslesmedi, tekrar deneyin."
        continue
    fi
    new_pass="$p1"
    break
done

echo
echo "  Hesap olusturuluyor: $new_user ..."

# Hand username + password to the privileged applier over stdin (never argv,
# so the password does not appear in the process table).
if printf '%s\n%s\n' "$new_user" "$new_pass" | sudo -n "$APPLY"; then
    echo
    echo "  ==============================================================="
    echo "   Hesap hazir: '$new_user'"
    echo "   Gecici 'momo' hesabi kilitlendi ve sonraki acilista silinecek."
    echo "   Simdi cikis yapip yeni kullanici ile tekrar baglanin:"
    echo "       ssh $new_user@<cihaz-ip>"
    echo "  ==============================================================="
    echo
else
    echo
    echo "  HATA: hesap olusturulamadi. Bir sonraki giriste tekrar denenecek." >&2
    echo
fi
