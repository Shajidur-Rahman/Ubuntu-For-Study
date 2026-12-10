#!/usr/bin/env bash
# ==============================================================================
# Ubuntu-For-Study v2.0: Guarded Uninstaller & Cross-Distro Default Restorer
# Protected by Exam Commitment Lock + Guardian Passphrase + 24h Cooling-Off Gate
# ==============================================================================
set -e

if [ "$EUID" -ne 0 ]; then
    echo "Please run as root: sudo bash $0"
    exit 1
fi

# ------------------------------------------------------------------------------
# MANDATORY ANTI-IMPULSIVE UNINSTALL GATE
# Refuses to run while Exam Lock is active (without Guardian Passphrase) or
# before the 24-hour cooling-off window + oath + 3 HSC math problems pass.
# ------------------------------------------------------------------------------
if [ -x /usr/local/bin/study-timer-daemon ]; then
    /usr/local/bin/study-timer-daemon verify-uninstall
fi

if [ -n "$SUDO_USER" ] && [ "$SUDO_USER" != "root" ]; then
    TARGET_USER="$SUDO_USER"
else
    TARGET_USER=$(id -un 1000 2>/dev/null || who | awk 'NR==1{print $1}')
fi
TARGET_HOME=$(getent passwd "$TARGET_USER" | cut -d: -f6)

echo "Restoring system to clean defaults..."

# 1. Stop and disable self-healing guardian
systemctl disable --now study-guardian.service 2>/dev/null || true
rm -f /etc/systemd/system/study-guardian.service
systemctl daemon-reload

# 2. Remove nftables DoH/DoT guard table
nft delete table inet study_guard 2>/dev/null || true

# 3. Restore /etc/hosts & remove immutable flags
chattr -i /etc/hosts /etc/hosts.master /etc/resolv.conf /etc/study-timer/commitment.json /etc/study-timer/integrity.json 2>/dev/null || true
rm -f /etc/hosts.master
if [ -f /etc/study-mode-backup/hosts.bak ]; then
    cp /etc/study-mode-backup/hosts.bak /etc/hosts
else
    cat << 'EOF' > /etc/hosts
127.0.0.1 localhost.localdomain localhost
::1 localhost ip6-localhost ip6-loopback
EOF
fi

# 4. Restore DNS (Ubuntu systemd-resolved + Arch NetworkManager)
rm -f /etc/systemd/resolved.conf.d/strict-study-dns.conf
rm -f /etc/NetworkManager/conf.d/99-study-dns.conf
if [ -f /etc/study-mode-backup/resolv.conf.bak ]; then
    cp /etc/study-mode-backup/resolv.conf.bak /etc/resolv.conf
fi
systemctl restart systemd-resolved 2>/dev/null || true
systemctl reload NetworkManager 2>/dev/null || true
resolvectl flush-caches 2>/dev/null || true

# 5. Remove immutable flags & browser enterprise policies
for pol in \
    /etc/opt/chrome/policies/managed/study-restrictions.json \
    /etc/brave/policies/managed/study-restrictions.json \
    /etc/chromium/policies/managed/study-restrictions.json \
    /etc/firefox/policies/policies.json \
    /var/snap/firefox/current/policies/policies.json; do
    chattr -i "$pol" 2>/dev/null || true
    rm -f "$pol"
done

# 6. Remove daemon, wrappers, sudoers, state dir & scripts
rm -f /etc/sudoers.d/study-timer
rm -f /usr/local/bin/study-timer-daemon /usr/local/bin/study-fb-daemon
rm -f /usr/local/bin/study-fb /usr/local/bin/study-reddit /usr/local/bin/study-lock
rm -f /usr/local/bin/toggle-bw /usr/local/bin/focus /usr/local/bin/study-browser /usr/local/bin/chronos-sync /usr/local/bin/study-wallpaper
rm -f /usr/local/bin/hsc_math_engine.py /usr/local/bin/study_lockout.py /usr/local/bin/build_crx3.py /usr/local/bin/study-screen-listener
rm -f /usr/local/bin/brave /usr/local/bin/brave-browser /usr/local/bin/brave-browser-stable
rm -f /usr/local/bin/google-chrome /usr/local/bin/google-chrome-stable
rm -rf /etc/study-timer /usr/share/study-browser "$TARGET_HOME/.config/study-browser" "$TARGET_HOME/.cache/study-os"
rm -rf "$TARGET_HOME/.local/share/gnome-shell/extensions/chronos-topbar@ubuntu-for-study"
rm -f /usr/lib/systemd/system-sleep/study-resume-grayscale.sh /lib/systemd/system-sleep/study-resume-grayscale.sh
rm -f "$TARGET_HOME/.config/systemd/user/study-screen-listener.service" \
      "$TARGET_HOME/.config/systemd/user/chronos-sync.service" \
      "$TARGET_HOME/.config/systemd/user/chronos-sync.timer"
rm -f "$TARGET_HOME/.local/bin/study-screen-listener" "$TARGET_HOME/.local/bin/toggle-bw" \
      "$TARGET_HOME/.local/bin/study-browser" "$TARGET_HOME/.local/bin/focus" \
      "$TARGET_HOME/.local/bin/study-fb" "$TARGET_HOME/.local/bin/study-reddit" \
      "$TARGET_HOME/.local/bin/study-lock" "$TARGET_HOME/.local/bin/chronos-sync" "$TARGET_HOME/.local/bin/study-wallpaper"
if [ -f "$TARGET_HOME/.bashrc" ]; then
    sed -i '/# UBUNTU-FOR-STUDY-BANNER/,+1d' "$TARGET_HOME/.bashrc" 2>/dev/null || true
fi
su - "$TARGET_USER" -c "systemctl --user disable --now study-screen-listener.service chronos-sync.timer" 2>/dev/null || true
su - "$TARGET_USER" -c "gnome-extensions disable chronos-topbar@ubuntu-for-study" 2>/dev/null || true
su - "$TARGET_USER" -c "systemctl --user daemon-reload" 2>/dev/null || true

# 7. Restore Native Color & GNOME Desktop Defaults
su - "$TARGET_USER" -c "
gsettings set org.gnome.desktop.a11y.magnifier color-saturation 1.0 2>/dev/null || true
gsettings set org.gnome.desktop.a11y.applications screen-magnifier-enabled false 2>/dev/null || true
SCHEMA_DIR=\"$TARGET_HOME/.local/share/gnome-shell/extensions/gnomebedtime@ionutbortis.gmail.com/schemas/\"
if [ -d \"\$SCHEMA_DIR\" ]; then
    gsettings --schemadir \"\$SCHEMA_DIR\" set org.gnome.shell.extensions.bedtime-mode bedtime-mode-active false 2>/dev/null || true
fi
gsettings set org.gnome.desktop.interface enable-animations true
gsettings set org.gnome.desktop.sound event-sounds true
gsettings reset org.gnome.settings-daemon.plugins.color night-light-enabled
gsettings reset org.gnome.settings-daemon.plugins.color night-light-schedule-automatic
gsettings reset org.gnome.settings-daemon.plugins.color night-light-temperature
gsettings reset org.gnome.settings-daemon.plugins.media-keys custom-keybindings
" 2>/dev/null || true

# 8. Remove desktop icons & launchers
for l in online-class-mode.desktop study-fb.desktop study-reddit.desktop study-browser.desktop; do
    rm -f "$TARGET_HOME/Desktop/$l" "$TARGET_HOME/.local/share/applications/$l"
done
su - "$TARGET_USER" -c "update-desktop-database '$TARGET_HOME/.local/share/applications'" 2>/dev/null || true

echo "[✓] Ubuntu-For-Study v2.0 cleanly uninstalled and defaults restored."
