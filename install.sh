#!/usr/bin/env bash
# ==============================================================================
# Ubuntu-For-Study v2.0 (Fortress Edition — Arch Linux & Ubuntu GNOME)
# Repository: https://github.com/Shajidur-Rahman/Ubuntu-For-Study.git
# Supported OS: Arch Linux (GNOME 42–51+) & Ubuntu 22.04 / 24.04 LTS (GNOME)
# ==============================================================================
set -e

EXAM_DATE_ARG=""
NON_INTERACTIVE=0
while [[ $# -gt 0 ]]; do
    case "$1" in
        --exam-date) EXAM_DATE_ARG="$2"; shift 2 ;;
        --non-interactive) NON_INTERACTIVE=1; shift ;;
        *) shift ;;
    esac
done

# Detect target normal user (even when run via sudo/pkexec)
if [ -n "$SUDO_USER" ] && [ "$SUDO_USER" != "root" ]; then
    TARGET_USER="$SUDO_USER"
elif [ -n "$PKEXEC_UID" ]; then
    TARGET_USER=$(id -nu "$PKEXEC_UID")
else
    TARGET_USER=$(id -un 1000 2>/dev/null || who | awk 'NR==1{print $1}')
fi

TARGET_HOME=$(getent passwd "$TARGET_USER" | cut -d: -f6)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Detect Distro
DISTRO="unknown"
if [ -f /etc/os-release ]; then
    . /etc/os-release
    case "$ID" in
        arch|endeavouros|manjaro|cachyos) DISTRO="arch" ;;
        ubuntu|debian|pop|linuxmint) DISTRO="ubuntu" ;;
    esac
fi

echo "================================================================="
echo "   UBUNTU-FOR-STUDY v2.0 (FORTRESS EDITION — ARCH & UBUNTU)"
echo "================================================================="
echo " Distro:      $DISTRO"
echo " Target user: $TARGET_USER"
echo " User home:   $TARGET_HOME"
echo "================================================================="

if [ "$EUID" -ne 0 ]; then
    echo "[!] Requesting root privileges..."
    ARGS=()
    [ -n "$EXAM_DATE_ARG" ] && ARGS+=(--exam-date "$EXAM_DATE_ARG")
    [ "$NON_INTERACTIVE" -eq 1 ] && ARGS+=(--non-interactive)
    exec sudo bash "$0" "${ARGS[@]}"
fi

# ------------------------------------------------------------------------------
# 1. Self-Bootstrap if run via curl | sudo bash
# ------------------------------------------------------------------------------
REPO_TAR_URL="https://github.com/Shajidur-Rahman/Ubuntu-For-Study/archive/refs/heads/main.tar.gz"
TMP_DIR="/tmp/ubuntu-for-study-bootstrap"

if [ ! -d "$SCRIPT_DIR/scripts" ]; then
    echo "[1/9] Downloading repository package..."
    rm -rf "$TMP_DIR"
    mkdir -p "$TMP_DIR"
    curl -fsSL "$REPO_TAR_URL" | tar -xz -C "$TMP_DIR" --strip-components=1
    SCRIPT_DIR="$TMP_DIR"
fi

# ------------------------------------------------------------------------------
# 2. Cross-Distro System Dependencies (Arch pacman / Ubuntu apt)
# ------------------------------------------------------------------------------
echo "[2/9] Checking system dependencies ($DISTRO)..."
if [ "$DISTRO" = "arch" ]; then
    pacman -Sy --needed --noconfirm curl python unzip e2fsprogs openssl libnotify nftables librsvg >/dev/null 2>&1 || true
elif [ "$DISTRO" = "ubuntu" ]; then
    apt-get update -qq
    apt-get install -y -qq curl python3 unzip e2fsprogs openssl libnotify-bin nftables librsvg2-bin libglib2.0-bin >/dev/null
fi

# ------------------------------------------------------------------------------
# 3. 150,000+ Domain Sinkhole (Adult + Social + OTT + Gaming + DoH Bypass)
# ------------------------------------------------------------------------------
echo "[3/9] Building 150,000+ domain distraction & adult sinkhole..."

BACKUP_DIR="/etc/study-mode-backup"
mkdir -p "$BACKUP_DIR"
[ ! -f "$BACKUP_DIR/hosts.bak" ] && cp /etc/hosts "$BACKUP_DIR/hosts.bak"
[ ! -f "$BACKUP_DIR/resolv.conf.bak" ] && [ -f /etc/resolv.conf ] && cp -L /etc/resolv.conf "$BACKUP_DIR/resolv.conf.bak" || true

TMP_HOSTS=$(mktemp)
cat << 'EOF' > "$TMP_HOSTS"
# ===============================================================
# Ubuntu-For-Study v2.0 Base System Hosts
# ===============================================================
127.0.0.1 localhost localhost.localdomain local
::1 localhost ip6-localhost ip6-loopback
fe00::0 ip6-localnet
ff00::0 ip6-mcastprefix
ff02::1 ip6-allnodes
ff02::2 ip6-allrouters
ff02::3 ip6-allhosts
0.0.0.0 0.0.0.0

# Core Social & Short-Form Distractions (Permanent Block)
0.0.0.0 instagram.com www.instagram.com cdninstagram.com threads.net www.threads.net
0.0.0.0 tiktok.com www.tiktok.com
0.0.0.0 twitter.com www.twitter.com x.com www.x.com t.co
0.0.0.0 snapchat.com www.snapchat.com
0.0.0.0 twitch.tv www.twitch.tv pinterest.com www.pinterest.com
0.0.0.0 9gag.com www.9gag.com imgur.com www.imgur.com
0.0.0.0 discord.com www.discord.com cdn.discordapp.com

# OTT Streaming, Sports & Gaming Time-Wasters (Permanent Block)
0.0.0.0 netflix.com www.netflix.com
0.0.0.0 hotstar.com www.hotstar.com
0.0.0.0 hoichoi.tv www.hoichoi.tv
0.0.0.0 chorki.com www.chorki.com
0.0.0.0 primevideo.com www.primevideo.com
0.0.0.0 disneyplus.com www.disneyplus.com
0.0.0.0 cricbuzz.com www.cricbuzz.com espncricinfo.com www.espncricinfo.com
0.0.0.0 poki.com www.poki.com crazygames.com www.crazygames.com chess.com www.chess.com

# DoH / Secure DNS Bypass Endpoints
0.0.0.0 dns.google dns.google.com
0.0.0.0 cloudflare-dns.com one.one.one.one mozilla.cloudflare-dns.com
0.0.0.0 use-application-dns.net doh.dns.apple.com
0.0.0.0 dns.quad9.net doh.cleanbrowsing.org dns.adguard.com doh.mullvad.net

# Facebook Base (Locked by default — unlocked via HSC challenge)
0.0.0.0 facebook.com www.facebook.com m.facebook.com l.facebook.com
0.0.0.0 fb.com www.fb.com messenger.com www.messenger.com

# Reddit Base (Locked by default — unlocked via Islamic + HSC challenge)
0.0.0.0 reddit.com www.reddit.com old.reddit.com redd.it

# Regional Adult, Bengali Choti & Leak Networks (Permanent Block)
0.0.0.0 mmsgram.com www.mmsgram.com
0.0.0.0 banglachotikahinii.com www.banglachotikahinii.com
0.0.0.0 banglachoti.net www.banglachoti.net banglachoti.com www.banglachoti.com
0.0.0.0 chotikahini.net www.chotikahini.net chotikahini.com www.chotikahini.com
0.0.0.0 banglachoti69.com www.banglachoti69.com
0.0.0.0 antarchoti.com www.antarchoti.com
0.0.0.0 desimms.com www.desimms.com desimms.net www.desimms.net desimms.org www.desimms.org
0.0.0.0 mmsleak.com www.mmsleak.com mmsbee.com www.mmsbee.com mmsbee.net www.mmsbee.net
0.0.0.0 banglasex.net www.banglasex.net banglasex.com www.banglasex.com
0.0.0.0 desisex.com www.desisex.com desisex.net www.desisex.net
0.0.0.0 erome.com www.erome.com coomer.party coomer.su kemono.party kemono.su
0.0.0.0 thothub.to thothub.is thothub.lol fapello.com www.fapello.com
0.0.0.0 onlyfans.com www.onlyfans.com fansly.com www.fansly.com
0.0.0.0 spankbang.com www.spankbang.com beeg.com www.beeg.com tnaflix.com www.tnaflix.com
0.0.0.0 eporner.com www.eporner.com stripchat.com www.stripchat.com chaturbate.com www.chaturbate.com
0.0.0.0 bongacams.com www.bongacams.com cam4.com www.cam4.com livejasmin.com www.livejasmin.com
EOF

echo "  Downloading StevenBlack porn-social blocklist..."
curl -fsSL --connect-timeout 15 "https://raw.githubusercontent.com/StevenBlack/hosts/master/alternates/porn-social/hosts" >> "$TMP_HOSTS" 2>/dev/null || true

# Preserve WhatsApp & Chronos HSC
sed -i '/whatsapp/d' "$TMP_HOSTS"
sed -i '/to-do-task-842bb/d' "$TMP_HOSTS"

chattr -i /etc/hosts.master 2>/dev/null || true
cp "$TMP_HOSTS" /etc/hosts.master
chmod 644 /etc/hosts.master
chattr +i /etc/hosts.master 2>/dev/null || true
rm -f "$TMP_HOSTS"

# Configure NetworkManager DNS hook on Arch / non-resolved systems so DHCP cannot inject 8.8.8.8
if ! systemctl is-active --quiet systemd-resolved && [ -d /etc/NetworkManager/conf.d ]; then
    cat << 'EOF' > /etc/NetworkManager/conf.d/99-study-dns.conf
[main]
dns=none
EOF
    systemctl reload NetworkManager 2>/dev/null || true
fi

# ------------------------------------------------------------------------------
# 4. Install Core Root-Owned Scripts, State Dir & Signed CRX3 Extension
# ------------------------------------------------------------------------------
echo "[4/9] Installing core binaries, root-only state dir, and signed CRX3 extension..."

BIN_DIR="/usr/local/bin"
USER_BIN="$TARGET_HOME/.local/bin"
STATE_DIR="/etc/study-timer"
SYS_EXT_DIR="/usr/share/study-browser/extension"
CRX_DIR="/usr/share/study-browser/crx"

mkdir -p "$BIN_DIR" "$USER_BIN" "$STATE_DIR" "$SYS_EXT_DIR" "$CRX_DIR" "$TARGET_HOME/.config/study-browser/profile"
chmod 700 "$STATE_DIR"
chown root:root "$STATE_DIR"

cp "$SCRIPT_DIR/scripts/study-timer-daemon.py" "$BIN_DIR/study-timer-daemon"
chmod 755 "$BIN_DIR/study-timer-daemon"
ln -sf "$BIN_DIR/study-timer-daemon" "$BIN_DIR/study-fb-daemon"

# Root-only helper modules used by daemon
for mod in hsc_math_engine.py study_lockout.py build_crx3.py; do
    cp "$SCRIPT_DIR/scripts/$mod" "$BIN_DIR/$mod"
    chmod 755 "$BIN_DIR/$mod"
done

# User CLI commands
for s in study-fb study-reddit study-lock toggle-bw focus study-screen-listener study-browser study-wallpaper; do
    if [ -f "$SCRIPT_DIR/scripts/$s" ]; then
        cp "$SCRIPT_DIR/scripts/$s" "$BIN_DIR/$s"
        chmod 755 "$BIN_DIR/$s"
        cp "$SCRIPT_DIR/scripts/$s" "$USER_BIN/$s"
        chown "$TARGET_USER:$TARGET_USER" "$USER_BIN/$s"
        chmod 755 "$USER_BIN/$s"
    fi
done
if [ -f "$SCRIPT_DIR/scripts/chronos_bridge.py" ]; then
    cp "$SCRIPT_DIR/scripts/chronos_bridge.py" "$BIN_DIR/chronos-sync"
    chmod 755 "$BIN_DIR/chronos-sync"
    cp "$SCRIPT_DIR/scripts/chronos_bridge.py" "$USER_BIN/chronos-sync"
    chown "$TARGET_USER:$TARGET_USER" "$USER_BIN/chronos-sync"
    chmod 755 "$USER_BIN/chronos-sync"
fi

# Prepare user Chronos cache dir & symlink into CRX HTTP server dir (0 sudo needed for cache updates)
mkdir -p "$TARGET_HOME/.cache/study-os"
chown -R "$TARGET_USER:$TARGET_USER" "$TARGET_HOME/.cache/study-os"
ln -sf "$TARGET_HOME/.cache/study-os/chronos.json" "$CRX_DIR/chronos.json"

# Clean up any stale broken brave-locked user launcher
if [ -f "$TARGET_HOME/.local/share/applications/brave-browser.desktop" ] && grep -q "brave-locked" "$TARGET_HOME/.local/share/applications/brave-browser.desktop"; then
    rm -f "$TARGET_HOME/.local/share/applications/brave-browser.desktop"
fi

# Deploy read-only root-owned extension (NOT user-writable!)
rm -rf "$SYS_EXT_DIR"/* "$TARGET_HOME/.config/study-browser/extension"
cp -r "$SCRIPT_DIR/study-browser-extension/"* "$SYS_EXT_DIR/"
chown -R root:root "$SYS_EXT_DIR"
chmod -R a+rX,go-w "$SYS_EXT_DIR"
chown -R "$TARGET_USER:$TARGET_USER" "$TARGET_HOME/.config/study-browser"

# Build cryptographically signed CRX3 package + updates.xml for Enterprise Force-Install
echo "  Packaging signed CRX3 Guardian extension..."
python3 "$BIN_DIR/build_crx3.py" "$SYS_EXT_DIR" "$CRX_DIR" "$STATE_DIR/crx-key.pem" "http://127.0.0.1:49152"
chown -R root:root "$CRX_DIR"

# ------------------------------------------------------------------------------
# 5. Browser Wrappers (Arch /usr/bin/brave + Ubuntu /usr/bin/brave-browser & Chrome)
# ------------------------------------------------------------------------------
echo "[5/9] Configuring cross-distro browser wrappers..."

wrap_browser() {
    local REAL_BIN="$1"
    shift
    if [ -x "$REAL_BIN" ]; then
        local PRIMARY="$1"
        cat << EOF > "$BIN_DIR/$PRIMARY"
#!/usr/bin/env bash
exec "$REAL_BIN" --load-extension="$SYS_EXT_DIR" "\$@"
EOF
        chmod 755 "$BIN_DIR/$PRIMARY"
        shift
        for alias_name in "$@"; do
            ln -sf "$BIN_DIR/$PRIMARY" "$BIN_DIR/$alias_name"
        done
    fi
}

wrap_browser /usr/bin/google-chrome-stable google-chrome-stable google-chrome
if [ -x /usr/bin/brave ]; then
    wrap_browser /usr/bin/brave brave brave-browser brave-browser-stable
elif [ -x /usr/bin/brave-browser ]; then
    wrap_browser /usr/bin/brave-browser brave-browser brave brave-browser-stable
fi

# ------------------------------------------------------------------------------
# 6. Least-Privilege Sudoers (ZERO raw 'unlock' bypass!)
# ------------------------------------------------------------------------------
echo "[6/9] Configuring least-privilege sudoers (closing unlock bypass)..."

cat << EOF > /etc/sudoers.d/study-timer
# Ubuntu-For-Study v3.0 — Least-Privilege Rules (Direct unlock permanently disabled)
$TARGET_USER ALL=(root) NOPASSWD: /usr/local/bin/study-timer-daemon challenge facebook
$TARGET_USER ALL=(root) NOPASSWD: /usr/local/bin/study-timer-daemon challenge reddit
$TARGET_USER ALL=(root) NOPASSWD: /usr/local/bin/study-timer-daemon lock facebook
$TARGET_USER ALL=(root) NOPASSWD: /usr/local/bin/study-timer-daemon lock reddit
$TARGET_USER ALL=(root) NOPASSWD: /usr/local/bin/study-timer-daemon status facebook
$TARGET_USER ALL=(root) NOPASSWD: /usr/local/bin/study-timer-daemon status reddit
$TARGET_USER ALL=(root) NOPASSWD: /usr/local/bin/study-timer-daemon class-mode *
$TARGET_USER ALL=(root) NOPASSWD: /usr/local/bin/study-timer-daemon sprint *
$TARGET_USER ALL=(root) NOPASSWD: /usr/local/bin/study-timer-daemon parent-break *
$TARGET_USER ALL=(root) NOPASSWD: /usr/local/bin/study-timer-daemon curfew *
$TARGET_USER ALL=(root) NOPASSWD: /usr/local/bin/study-timer-daemon report
$TARGET_USER ALL=(root) NOPASSWD: /usr/local/bin/study-timer-daemon lock-status
$TARGET_USER ALL=(root) NOPASSWD: /usr/local/bin/study-timer-daemon set-lock *
$TARGET_USER ALL=(root) NOPASSWD: /usr/local/bin/study-timer-daemon set-guardian-pass
$TARGET_USER ALL=(root) NOPASSWD: /usr/local/bin/study-timer-daemon request-uninstall
$TARGET_USER ALL=(root) NOPASSWD: /usr/local/bin/study-timer-daemon cancel-uninstall
EOF
chmod 440 /etc/sudoers.d/study-timer
visudo -cf /etc/sudoers.d/study-timer

# ------------------------------------------------------------------------------
# 7. Self-Healing Guardian Systemd Service (Watchdog + Local CRX3 Server)
# ------------------------------------------------------------------------------
echo "[7/9] Enabling Self-Healing Guardian & CRX3 server..."

cat << 'EOF' > /etc/systemd/system/study-guardian.service
[Unit]
Description=Ubuntu-For-Study v2.0 Self-Healing Watchdog, Policy Guardian & CRX3 Server
After=network.target

[Service]
Type=simple
ExecStart=/usr/local/bin/study-timer-daemon watchdog
Restart=always
RestartSec=3
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable study-guardian.service
systemctl restart study-guardian.service
"$BIN_DIR/study-timer-daemon" sync

# ------------------------------------------------------------------------------
# 8. Universal GNOME 42–51 Native Grayscale, Wake Hooks & Desktop Launchers
# ------------------------------------------------------------------------------
echo "[8/9] Configuring native GNOME grayscale, sleep/unlock hooks, and launchers..."

mkdir -p /usr/lib/systemd/system-sleep
cp "$SCRIPT_DIR/scripts/study-resume-grayscale.sh" /usr/lib/systemd/system-sleep/study-resume-grayscale.sh
chmod 755 /usr/lib/systemd/system-sleep/study-resume-grayscale.sh

USER_SYSTEMD="$TARGET_HOME/.config/systemd/user"
mkdir -p "$USER_SYSTEMD"
cat << EOF > "$USER_SYSTEMD/study-screen-listener.service"
[Unit]
Description=Ensure Grayscale Study Mode on Screen Unlock
After=graphical-session.target

[Service]
Type=simple
ExecStart=$USER_BIN/study-screen-listener
Restart=always
RestartSec=3

[Install]
WantedBy=default.target
EOF
chown -R "$TARGET_USER:$TARGET_USER" "$TARGET_HOME/.config/systemd"

# M3/M7: Ultra-frugal 2-hour Chronos cache & wallpaper refresh timer (max 12 auto-reads/day)
cat << EOF > "$USER_SYSTEMD/chronos-sync.service"
[Unit]
Description=Chronos HSC Ultra-Frugal Cache & Live Study Wallpaper Sync

[Service]
Type=oneshot
ExecStart=$USER_BIN/chronos-sync
EOF
cat << 'EOF' > "$USER_SYSTEMD/chronos-sync.timer"
[Unit]
Description=Refresh Chronos HSC local cache every 30 minutes (Firebase quota-safe)

[Timer]
OnBootSec=2min
OnUnitActiveSec=30min
Persistent=true

[Install]
WantedBy=timers.target
EOF
chown -R "$TARGET_USER:$TARGET_USER" "$USER_SYSTEMD"

# M8: Native GNOME 45–51 Top-Bar Chronos Study Ticker Extension
GNOME_EXT_DST="$TARGET_HOME/.local/share/gnome-shell/extensions/chronos-topbar@ubuntu-for-study"
if [ -d "$SCRIPT_DIR/gnome-extension/chronos-topbar@ubuntu-for-study" ]; then
    mkdir -p "$GNOME_EXT_DST"
    cp -r "$SCRIPT_DIR/gnome-extension/chronos-topbar@ubuntu-for-study/"* "$GNOME_EXT_DST/"
    chown -R "$TARGET_USER:$TARGET_USER" "$TARGET_HOME/.local/share/gnome-shell"
fi

# Terminal Study Banner hook in ~/.bashrc (zero Firebase reads)
if [ -f "$TARGET_HOME/.bashrc" ] && ! grep -q "UBUNTU-FOR-STUDY-BANNER" "$TARGET_HOME/.bashrc"; then
    cat << 'EOF' >> "$TARGET_HOME/.bashrc"

# UBUNTU-FOR-STUDY-BANNER
[ -t 1 ] && [ -x /usr/local/bin/chronos-sync ] && /usr/local/bin/chronos-sync --banner 2>/dev/null || true
EOF
    chown "$TARGET_USER:$TARGET_USER" "$TARGET_HOME/.bashrc"
fi

su - "$TARGET_USER" -c "
export DBUS_SESSION_BUS_ADDRESS=\"unix:path=/run/user/\$(id -u)/bus\"
systemctl --user daemon-reload
systemctl --user enable --now study-screen-listener.service chronos-sync.timer
gnome-extensions enable chronos-topbar@ubuntu-for-study 2>/dev/null || true
$USER_BIN/chronos-sync --force 2>/dev/null || $USER_BIN/study-wallpaper 2>/dev/null || true
" 2>/dev/null || true

# Apply native GNOME grayscale & dopamine-detox settings (preserving our live Study Wallpaper!)
su - "$TARGET_USER" -c "
export DBUS_SESSION_BUS_ADDRESS=\"unix:path=/run/user/\$(id -u)/bus\"
$USER_BIN/toggle-bw --force-on
gsettings set org.gnome.desktop.interface enable-animations false
gsettings set org.gnome.desktop.sound event-sounds false
gsettings set org.gnome.settings-daemon.plugins.color night-light-enabled true
gsettings set org.gnome.settings-daemon.plugins.color night-light-schedule-automatic false
gsettings set org.gnome.settings-daemon.plugins.color night-light-schedule-from 0.0
gsettings set org.gnome.settings-daemon.plugins.color night-light-schedule-to 24.0
gsettings set org.gnome.settings-daemon.plugins.color night-light-temperature 4000
gsettings set org.gnome.settings-daemon.plugins.media-keys custom-keybindings \"['/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom0/']\"
gsettings set org.gnome.settings-daemon.plugins.media-keys.custom-keybinding:/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom0/ name 'Toggle Study Grayscale'
gsettings set org.gnome.settings-daemon.plugins.media-keys.custom-keybinding:/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom0/ command '/usr/local/bin/toggle-bw'
gsettings set org.gnome.settings-daemon.plugins.media-keys.custom-keybinding:/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom0/ binding '<Super><Alt>b'
" 2>/dev/null || true

# M6: Seal SHA-256 anti-tamper hashes & golden copies of core system files
"$BIN_DIR/study-timer-daemon" seal || true

APP_DIR="$TARGET_HOME/.local/share/applications"
DESKTOP_DIR="$TARGET_HOME/Desktop"
mkdir -p "$APP_DIR" "$DESKTOP_DIR"
for l in online-class-mode.desktop study-fb.desktop study-reddit.desktop study-browser.desktop; do
    if [ -f "$SCRIPT_DIR/desktop/$l" ]; then
        cp "$SCRIPT_DIR/desktop/$l" "$APP_DIR/$l"
        cp "$SCRIPT_DIR/desktop/$l" "$DESKTOP_DIR/$l"
        chown "$TARGET_USER:$TARGET_USER" "$APP_DIR/$l" "$DESKTOP_DIR/$l"
        chmod +x "$APP_DIR/$l" "$DESKTOP_DIR/$l"
        su - "$TARGET_USER" -c "gio set '$DESKTOP_DIR/$l' metadata::trusted true" 2>/dev/null || true
    fi
done
su - "$TARGET_USER" -c "update-desktop-database '$APP_DIR'" 2>/dev/null || true

# ------------------------------------------------------------------------------
# 9. Exam Commitment Lock & Guardian Passphrase Setup
# ------------------------------------------------------------------------------
echo "[9/9] Configuring Exam Commitment Lock..."
if [ -n "$EXAM_DATE_ARG" ]; then
    "$BIN_DIR/study-timer-daemon" set-lock "$EXAM_DATE_ARG"
elif [ "$NON_INTERACTIVE" -eq 0 ] && [ -t 0 ]; then
    echo ""
    echo "Set an Exam Commitment Lock? While active, uninstall.sh is BLOCKED."
    read -r -p "Enter lock-until date (YYYY-MM-DD, e.g. 2027-01-28, or Enter to skip): " LOCK_DATE
    if [ -n "$LOCK_DATE" ]; then
        "$BIN_DIR/study-timer-daemon" set-lock "$LOCK_DATE" || true
    fi
    echo ""
    read -r -p "Set a Guardian Emergency Passphrase (for mom/trusted person)? [y/N]: " SET_GP
    if [[ "$SET_GP" =~ ^[Yy]$ ]]; then
        "$BIN_DIR/study-timer-daemon" set-guardian-pass || true
    fi
fi

echo "================================================================="
echo "  [✓] UBUNTU-FOR-STUDY v2.0 (FORTRESS EDITION) INSTALLED!"
echo "================================================================="
echo "  - OS Support      : Arch Linux & Ubuntu (GNOME 42–51+)"
echo "  - Grayscale       : Native hardware grayscale (60m auto-revert class mode)"
echo "  - Extension       : Signed CRX3 force-installed via 127.0.0.1:49152"
echo "  - DNS + Firewall  : Family DNS + nftables DoH/DoT leak killer"
echo "  - Anti-Bypass     : Root-only lockout, 2/day quota, 60m cooldown"
echo "  - Uninstall Gate  : Exam Lock + Guardian Passphrase + 24h Delay + 3 HSC Math"
echo "  - Check Status    : run 'study-lock status'"
echo "================================================================="
