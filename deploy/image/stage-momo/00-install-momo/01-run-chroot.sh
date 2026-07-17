#!/bin/bash -e
# ==============================================================================
# MoMo Installation Script (runs in chroot)
# ==============================================================================

echo "╔══════════════════════════════════════════════════════════════╗"
echo "║            🔥 Installing MoMo...                             ║"
echo "╚══════════════════════════════════════════════════════════════╝"

# ==============================================================================
# Ensure Raspberry Pi Repository is configured
# ==============================================================================
echo "[momo] Checking Raspberry Pi repository..."

# Remove any duplicate raspi.list to avoid conflicts
rm -f /etc/apt/sources.list.d/raspi.list 2>/dev/null || true

# Check if raspberrypi repo is already in sources
if ! grep -rq "archive.raspberrypi.com" /etc/apt/sources.list.d/ 2>/dev/null; then
    echo "[momo] Adding Raspberry Pi repository..."
    
    apt-get update
    apt-get install -y curl gnupg
    
    # Add Raspberry Pi GPG key (only if not exists)
    if [ ! -f /usr/share/keyrings/raspberrypi-archive-keyring.gpg ]; then
        curl -fsSL https://archive.raspberrypi.com/debian/raspberrypi.gpg.key | \
            gpg --dearmor -o /usr/share/keyrings/raspberrypi-archive-keyring.gpg
    fi
    
    # Add repository
    echo "deb [signed-by=/usr/share/keyrings/raspberrypi-archive-keyring.gpg] http://archive.raspberrypi.com/debian/ bookworm main" \
        > /etc/apt/sources.list.d/raspi.list
    
    apt-get update
else
    echo "[momo] Raspberry Pi repository already configured"
    apt-get update
fi

echo "[momo] Repository check complete"

# ==============================================================================
# Optional packages - install if available (not in all repos)
# ==============================================================================
echo "[momo] Installing optional packages..."
apt-get install -y --no-install-recommends aircrack-ng || echo "aircrack-ng not available"
apt-get install -y --no-install-recommends hcxdumptool || echo "hcxdumptool not available"
apt-get install -y --no-install-recommends hcxtools || echo "hcxtools not available"

# ==============================================================================
# Enable I2C and SPI
# ==============================================================================
echo "[momo] Enabling I2C and SPI..."

# Create boot config if not exists
mkdir -p /boot/firmware
touch /boot/firmware/config.txt

# I2C
if [ -f /boot/firmware/config.txt ]; then
    grep -q "^dtparam=i2c_arm=on" /boot/firmware/config.txt || echo "dtparam=i2c_arm=on" >> /boot/firmware/config.txt
elif [ -f /boot/config.txt ]; then
    grep -q "^dtparam=i2c_arm=on" /boot/config.txt || echo "dtparam=i2c_arm=on" >> /boot/config.txt
fi

if ! grep -q "^i2c-dev" /etc/modules 2>/dev/null; then
    echo "i2c-dev" >> /etc/modules
fi

# SPI
if [ -f /boot/firmware/config.txt ]; then
    grep -q "^dtparam=spi=on" /boot/firmware/config.txt || echo "dtparam=spi=on" >> /boot/firmware/config.txt
elif [ -f /boot/config.txt ]; then
    grep -q "^dtparam=spi=on" /boot/config.txt || echo "dtparam=spi=on" >> /boot/config.txt
fi

# ==============================================================================
# Clone MoMo
# ==============================================================================
echo "[momo] Cloning MoMo repository..."

rm -rf /opt/momo
git clone --depth 1 https://github.com/M0M0Sec/MoMo.git /opt/momo

# ==============================================================================
# Python Virtual Environment
# ==============================================================================
echo "[momo] Setting up Python environment..."

python3 -m venv /opt/momo/.venv
/opt/momo/.venv/bin/pip install --upgrade pip setuptools wheel

# Install MoMo with all optional dependencies
/opt/momo/.venv/bin/pip install -e "/opt/momo[recommended,wardriving,ble,eviltwin,firstboot]"

# ==============================================================================
# Login user hardware access
# ==============================================================================
# 'momo' is the bootstrap LOGIN user created by pi-gen (FIRST_USER_NAME); it is
# replaced by the operator's own account via the OOBE on first login. MoMo
# services all run as root, so /opt/momo and MoMo state are root-owned and do not
# depend on the momo account surviving.
echo "[momo] Configuring hardware access groups..."

for grp in gpio i2c spi dialout netdev; do
    getent group $grp >/dev/null || groupadd -r $grp 2>/dev/null || true
done
usermod -aG gpio,i2c,spi,dialout,netdev momo 2>/dev/null || true

# Set ownership (services run as root; firstboot also re-chowns to root)
chown -R root:root /opt/momo

# ==============================================================================
# Configuration Directories
# ==============================================================================
echo "[momo] Creating config directories..."

install -d -m 0755 -o root -g root /etc/momo
install -d -m 0755 -o root -g root /var/log/momo
install -d -m 0755 -o root -g root /var/lib/momo

# DO NOT copy default config - First Boot Wizard will create it!

# ==============================================================================
# Systemd Services
# ==============================================================================
echo "[momo] Installing systemd services..."

# Main MoMo service
install -m 0644 /opt/momo/deploy/systemd/momo.service /etc/systemd/system/
install -m 0644 /opt/momo/deploy/systemd/momo-web.service /etc/systemd/system/ 2>/dev/null || true
install -m 0644 /opt/momo/deploy/systemd/momo-oled.service /etc/systemd/system/ 2>/dev/null || true

# Management AP service
install -m 0644 /opt/momo/deploy/systemd/momo-ap.service /etc/systemd/system/

# First Boot Wizard service
install -m 0644 /opt/momo/deploy/firstboot/momo-firstboot.service /etc/systemd/system/

# Install AP management script
install -m 0755 /opt/momo/scripts/momo-ap.sh /opt/momo/scripts/ 2>/dev/null || true

# Enable firstboot service (runs on first boot)
systemctl enable momo-firstboot.service

# ==============================================================================
# First-login OOBE (replace bootstrap momo/momo with a personal account)
# ==============================================================================
echo "[momo] Installing first-login OOBE..."

# Privileged helpers
install -m 0755 /opt/momo/deploy/firstboot/momo-oobe.sh          /usr/local/sbin/momo-oobe
install -m 0755 /opt/momo/deploy/firstboot/momo-oobe-apply.sh    /usr/local/sbin/momo-oobe-apply
install -m 0755 /opt/momo/deploy/firstboot/momo-oobe-cleanup.sh  /usr/local/sbin/momo-oobe-cleanup

# Login launcher (fires on first interactive login of the momo account)
install -m 0644 /opt/momo/deploy/firstboot/00-momo-oobe.sh       /etc/profile.d/00-momo-oobe.sh

# One-time NOPASSWD sudo rule for the applier (applier deletes it after use)
install -m 0440 /opt/momo/deploy/firstboot/010-momo-oobe.sudoers /etc/sudoers.d/010-momo-oobe
visudo -cf /etc/sudoers.d/010-momo-oobe

# Cleanup service is armed by the applier, not enabled at build time
install -m 0644 /opt/momo/deploy/firstboot/momo-oobe-cleanup.service /etc/systemd/system/

# ==============================================================================
# Network Configuration
# ==============================================================================
echo "[momo] Configuring network..."

# Disable NetworkManager management of wlan1+ (attack interfaces)
mkdir -p /etc/NetworkManager/conf.d
cat > /etc/NetworkManager/conf.d/99-momo.conf <<EOF
[keyfile]
unmanaged-devices=interface-name:wlan1;interface-name:wlan2;interface-name:wlan3
EOF

# hostapd/dnsmasq config directories
install -d -m 0755 /etc/hostapd
install -d -m 0755 /etc/dnsmasq.d

# Disable system hostapd and dnsmasq (MoMo manages its own)
systemctl disable hostapd 2>/dev/null || true
systemctl disable dnsmasq 2>/dev/null || true

# ==============================================================================
# SSH Configuration
# ==============================================================================
echo "[momo] Enabling SSH..."

# For Pi 5 with bookworm, SSH file goes in /boot/firmware
mkdir -p /boot/firmware
touch /boot/firmware/ssh
touch /boot/ssh 2>/dev/null || true

systemctl enable ssh 2>/dev/null || systemctl enable sshd 2>/dev/null || true

# ==============================================================================
# Welcome Message
# ==============================================================================
echo "[momo] Setting up welcome message..."

cat > /etc/motd <<'MOTD'

  🔥 MoMo - Modular Offensive Mobile Operations
  ═══════════════════════════════════════════════

  First Login:
    User: momo   Password: momo
    You will be prompted to create your own username and
    password. The temporary 'momo' account is then removed.

  First Boot (MoMo setup):
    Connect to WiFi: MoMo-Setup (password shown on the OLED / QR code)
    Open browser: http://192.168.4.1

  After Setup:
    Dashboard: http://<IP>:8082
    CLI: momo --help

  Documentation: https://github.com/M0M0Sec/MoMo

MOTD

# ==============================================================================
# Cleanup
# ==============================================================================
echo "[momo] Cleaning up..."

apt-get clean
rm -rf /var/lib/apt/lists/*
rm -rf /tmp/*
rm -rf /var/tmp/*

echo "╔══════════════════════════════════════════════════════════════╗"
echo "║            ✅ MoMo installation complete!                    ║"
echo "╚══════════════════════════════════════════════════════════════╝"

