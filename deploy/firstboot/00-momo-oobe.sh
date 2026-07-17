# MoMo first-login OOBE launcher (installed to /etc/profile.d/00-momo-oobe.sh)
# Prompts the bootstrap 'momo' account to create a personal account on first
# interactive login. Removed by momo-oobe-apply once setup completes.
if [ "$(id -un)" = "momo" ] && [ -t 0 ] && [ -t 1 ] && [ ! -e /var/lib/momo/.oobe_done ]; then
    /usr/local/sbin/momo-oobe || true
fi
