#!/usr/bin/env python3
"""
Ubuntu-For-Study v3.0 (Fortress + HSC Study OS — Arch Linux & Ubuntu GNOME)
- Self-Healing Watchdog + Local CRX3/Chronos HTTP Server (127.0.0.1:49152)
- M1: Rogue Browser & Game Process Guard (epiphany, solitaire, steam, etc.)
- M4: Nuclear Exam Sprint Mode (hard-timed YouTube block + DND + focus stats)
- M5: Late-Night Sleep Curfew Guard (configurable bedtime lock)
- M6: SHA-256 Anti-Tamper Integrity Seal + 7-Day Discipline Scorecard
- Root-Enforced Challenge Gate, Dual-Stack IPv4/IPv6 Hosts, Family DNS & DoH Firewall
"""
import datetime
import fcntl
import getpass
import http.server
import json
import os
import pwd
import re
import signal
import socketserver
import subprocess
import sys
import threading
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from hsc_math_engine import get_hsc_problem
import study_lockout

DRY_RUN = os.environ.get("STUDY_DRY_RUN") == "1"
STATE_DIR = os.environ.get("STUDY_STATE_DIR", "/etc/study-timer")
MASTER_HOSTS = os.environ.get("STUDY_MASTER_HOSTS", "/etc/hosts.master")
CURRENT_HOSTS = os.environ.get("STUDY_HOSTS_PATH", "/etc/hosts")
POLICY_ROOT = os.environ.get("STUDY_POLICY_ROOT", "")
CRX_DIR = os.environ.get("STUDY_CRX_DIR", "/usr/share/study-browser/crx")
RESOLV_PATH = os.environ.get("STUDY_RESOLV_PATH", "/etc/resolv.conf")
CRX_PORT = int(os.environ.get("STUDY_CRX_PORT", "49152"))

CHROME_POLICY = f"{POLICY_ROOT}/etc/opt/chrome/policies/managed/study-restrictions.json"
BRAVE_POLICY = f"{POLICY_ROOT}/etc/brave/policies/managed/study-restrictions.json"
CHROMIUM_POLICY = f"{POLICY_ROOT}/etc/chromium/policies/managed/study-restrictions.json"
FIREFOX_POLICY = f"{POLICY_ROOT}/etc/firefox/policies/policies.json"
FIREFOX_SNAP_POLICY = f"{POLICY_ROOT}/var/snap/firefox/current/policies/policies.json"

os.makedirs(STATE_DIR, exist_ok=True)
try:
    if os.geteuid() == 0 and not DRY_RUN:
        os.chmod(STATE_DIR, 0o700)
except OSError:
    pass

FB_TIMESTAMP = os.path.join(STATE_DIR, "fb.timestamp")
REDDIT_TIMESTAMP = os.path.join(STATE_DIR, "reddit.timestamp")
CLASS_MODE_TIMESTAMP = os.path.join(STATE_DIR, "class_mode.timestamp")
SPRINT_TIMESTAMP = os.path.join(STATE_DIR, "sprint.timestamp")
BREAK_TIMESTAMP = os.path.join(STATE_DIR, "break.timestamp")

HARD_MAX_UNLOCK_MINUTES = 14
HARD_MAX_CLASS_MODE_MINUTES = 90
HARD_MAX_BREAK_SECONDS = 120
SPRINT_MIN_MINUTES = 15
SPRINT_MAX_MINUTES = 180

# M1: Unguarded secondary browsers & games terminated by watchdog
BLOCKED_APP_NAMES = {
    "epiphany",
    "epiphany-browser",
    "falkon",
    "midori",
    "konqueror",
    "tor-browser",
    "solitaire",
    "aisleriot",
    "steam",
    "lutris",
    "retroarch",
    "minecraft-launcher",
}

BYPASS_DOH_IPS = [
    "8.8.8.8",
    "8.8.4.4",
    "1.1.1.1",
    "1.0.0.1",
    "9.9.9.9",
    "149.112.112.112",
]

FAMILY_DNS_SERVERS = [
    "1.1.1.3",          # Cloudflare Family
    "185.228.168.168",  # CleanBrowsing Family
    "94.140.14.15",     # AdGuard Family
]

YOUTUBE_DOMAINS = [
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "youtu.be",
    "music.youtube.com",
]

YOUTUBE_BLOCK_URLS = [
    "*://*.youtube.com/*",
    "*://*.youtu.be/*",
]

BASE_BLOCKED_URLS = [
    # Social & Short-Form
    "*://*.instagram.com/*",
    "*://*.threads.net/*",
    "*://*.tiktok.com/*",
    "*://*.twitter.com/*",
    "*://*.x.com/*",
    "*://*.snapchat.com/*",
    "*://*.twitch.tv/*",
    "*://*.pinterest.com/*",
    "*://*.9gag.com/*",
    "*://*.imgur.com/*",
    "*://*.discord.com/*",
    # OTT, Sports & Gaming
    "*://*.netflix.com/*",
    "*://*.hotstar.com/*",
    "*://*.hoichoi.tv/*",
    "*://*.chorki.com/*",
    "*://*.primevideo.com/*",
    "*://*.disneyplus.com/*",
    "*://*.cricbuzz.com/*",
    "*://*.espncricinfo.com/*",
    "*://*.poki.com/*",
    "*://*.crazygames.com/*",
    "*://*.chess.com/*",
    # YouTube Distraction Surfaces
    "*://*.youtube.com/shorts/*",
    "*://*.youtu.be/shorts/*",
    "*://youtube.com/shorts/*",
    "*://youtu.be/shorts/*",
    "*://*.youtube.com/youtubei/v1/reel/*",
    "*://*.youtube.com/feed/explore*",
    "*://*.youtube.com/feed/trending*",
    "*://*.youtube.com/gaming*",
    # Regional & Adult
    "*://*mmsgram*/*",
    "*://*mmsleak*/*",
    "*://*mmsbee*/*",
    "*://*desimms*/*",
    "*://*banglachoti*/*",
    "*://*choti*/*",
    "*://*banglasex*/*",
    "*://*desisex*/*",
    "*://*bhabhi*/*",
    "*://*antarchoti*/*",
    "*://*porn*/*",
    "*://*xxx*/*",
    "*://*xnxx*/*",
    "*://*xvideos*/*",
    "*://*xhamster*/*",
    "*://*redtube*/*",
    "*://*youporn*/*",
    "*://*pornhub*/*",
    "*://*spankbang*/*",
    "*://*beeg*/*",
    "*://*tnaflix*/*",
    "*://*eporner*/*",
    "*://*txxx*/*",
    "*://*tube8*/*",
    "*://*stripchat*/*",
    "*://*chaturbate*/*",
    "*://*bongacams*/*",
    "*://*cam4*/*",
    "*://*camsoda*/*",
    "*://*livejasmin*/*",
    "*://*myfreecams*/*",
    "*://*streamate*/*",
    "*://*onlyfans*/*",
    "*://*fansly*/*",
    "*://*manyvids*/*",
    "*://*fapello*/*",
    "*://*erome*/*",
    "*://*coomer*/*",
    "*://*kemono*/*",
    "*://*thothub*/*",
    "*://*hentai*/*",
    "*://*nude*/*",
    "*://*erotic*/*",
    "*://*motherless*/*",
    "*://*rule34*/*",
    "*://*brazzers*/*",
    "*://*bangbros*/*",
    "*://*naughtyamerica*/*",
    "*://*realitykings*/*",
    "*://*vixen*/*",
    "*://*blacked*/*",
    "*://*tushy*/*",
    # Facebook Base (Only 4 study groups whitelisted below)
    "*://*.facebook.com/*",
]

REDDIT_BLOCK_URLS = ["*://*.reddit.com/*", "*://*.redd.it/*"]

UNIFIED_ALLOWLIST = [
    "https://www.facebook.com/groups/fabzoology27/*",
    "https://www.facebook.com/groups/fabbotany27/*",
    "https://www.facebook.com/groups/1612120089807832/*",
    "https://www.facebook.com/groups/saikatvaisengineeringchemistryhsc26/*",
    "https://www.facebook.com/login/*",
    "https://www.facebook.com/checkpoint/*",
    "https://www.facebook.com/two_factor/*",
    "https://www.facebook.com/recover/*",
    "https://www.facebook.com/auth/*",
    "*://*.fbcdn.net/*",
    "*://*.fbsbx.com/*",
]

ISLAMIC_GATES = [
    (
        "Stage 1/5 — Awareness of Allah (Muraqabah)",
        "\"Does he not know that Allah sees?\" (Surah Al-Alaq 96:14)\n"
        "  Is this Reddit visit strictly for studying, and would you be proud if Allah witnesses every tab?",
        "yes",
    ),
    (
        "Stage 2/5 — Guarding the Gaze & Heart",
        "\"Tell the believing men to lower their gaze and guard their modesty.\" (Surah An-Nur 24:30)\n"
        "  Do you promise to immediately close the browser if any distracting or impure content appears?",
        "yes",
    ),
    (
        "Stage 3/5 — Accountability of Time (Amanah)",
        "\"By time, indeed mankind is in loss, except those who believe and do righteous deeds.\" (Surah Al-Asr)\n"
        "  Type the exact phrase 'I will only study' to commit your next 14 minutes:",
        "i will only study",
    ),
    (
        "Stage 4/5 — Parents' Trust & Sacrifice",
        "Think of your mother's dua and hopes for your HSC exam.\n"
        "  Will this 14-minute visit genuinely improve your exam readiness? (yes/no)",
        "yes",
    ),
    (
        "Stage 5/5 — Final Intention (Niyyah)",
        "Type 'bismillah' to begin your strict 14-minute study lookup:",
        "bismillah",
    ),
]


def _set_immutable(path, enable):
    if DRY_RUN or os.geteuid() != 0:
        return
    flag = "+i" if enable else "-i"
    subprocess.run(["chattr", flag, path], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)


def get_desktop_user_info():
    try:
        res = subprocess.run(["loginctl", "list-sessions", "--no-legend"], capture_output=True, text=True)
        for line in res.stdout.strip().splitlines():
            parts = line.split()
            if len(parts) >= 3:
                _, uid, user = parts[0], parts[1], parts[2]
                if uid.isdigit() and int(uid) >= 1000 and user != "root":
                    return user, uid
    except Exception:
        pass
    sudo_user = os.environ.get("SUDO_USER")
    if sudo_user and sudo_user != "root":
        try:
            return sudo_user, str(pwd.getpwnam(sudo_user).pw_uid)
        except Exception:
            pass
    for p in pwd.getpwall():
        if 1000 <= p.pw_uid < 60000 and os.path.exists(p.pw_dir):
            return p.pw_name, str(p.pw_uid)
    return "danbrown", "1000"


def get_extension_id():
    id_file = os.path.join(CRX_DIR, "extension-id.txt")
    if os.path.exists(id_file):
        try:
            with open(id_file, "r", encoding="utf-8") as f:
                ext_id = f.read().strip()
            if len(ext_id) == 32 and ext_id.isalpha():
                return ext_id
        except Exception:
            pass
    return "kmipjahpplnmohdfjbdbfdopdlpbapnn"


def is_active(ts_file, now=None):
    if not os.path.exists(ts_file):
        return False, 0
    try:
        with open(ts_file, "r", encoding="utf-8") as f:
            lines = [l.strip() for l in f if l.strip()]
        if len(lines) < 2:
            return False, 0
        start, dur = int(lines[0]), int(lines[1])
        cur = int(now if now is not None else time.time())
        rem = (start + dur) - cur
        return (rem > 0), max(0, rem)
    except Exception:
        return False, 0


def _read_duration_mins(ts_file):
    try:
        with open(ts_file, "r", encoding="utf-8") as f:
            lines = [l.strip() for l in f if l.strip()]
        if len(lines) >= 2:
            return max(1, int(lines[1]) // 60)
    except Exception:
        pass
    return 25


# =============================================================================
# M1: ROGUE BROWSER & GAME PROCESS GUARD
# =============================================================================

def find_blocked_processes(proc_entries, blocklist=BLOCKED_APP_NAMES):
    """
    Pure helper: given list of (pid, comm, cmdline_lower), return [(pid, matched_name)].
    Matches exact executable comm OR flatpak app tokens (e.g. org.gnome.gitlab.wwarner.Solitaire).
    """
    hits = []
    for pid, comm, cmdline in proc_entries:
        c_low = (comm or "").strip().lower()
        cmd_low = (cmdline or "").lower()
        matched = None
        if c_low in blocklist:
            matched = c_low
        else:
            for name in blocklist:
                # Match exact token or Flatpak reverse-DNS suffix (e.g. ".solitaire")
                if f".{name}" in cmd_low or f"/{name}" in cmd_low:
                    matched = name
                    break
        if matched:
            hits.append((pid, matched))
    return hits


def enforce_app_blocklist():
    """Scan /proc for blocked unguarded browsers/games and terminate them cleanly."""
    if DRY_RUN:
        return []
    entries = []
    for entry in os.listdir("/proc"):
        if not entry.isdigit():
            continue
        pid = int(entry)
        try:
            with open(f"/proc/{pid}/comm", "r", encoding="utf-8", errors="ignore") as f:
                comm = f.read().strip()
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                cmdline = f.read().replace(b"\x00", b" ").decode("utf-8", errors="ignore")
            entries.append((pid, comm, cmdline))
        except OSError:
            continue

    hits = find_blocked_processes(entries)
    terminated = []
    for pid, name in hits:
        try:
            os.kill(pid, signal.SIGTERM)
            terminated.append(name)
        except OSError:
            pass
    if terminated:
        uniq = sorted(set(terminated))
        study_lockout.audit_log("APP_BLOCKED", ", ".join(uniq), state_dir=STATE_DIR)
        notify_user(
            "Distraction App Blocked",
            f"Closed {', '.join(uniq)}. Use StudyBrowser / Chrome / Brave for studying!",
            urgency="critical",
        )
    return terminated


# =============================================================================
# POLICY & NETWORK SYNC (Dual-Stack IPv4/IPv6 + Sprint/Curfew YouTube Lock)
# =============================================================================

def build_chromium_policy(reddit_unlocked=False, block_youtube=False, break_active=False, ext_id=None, port=CRX_PORT):
    ext_id = ext_id or get_extension_id()
    blocklist = list(BASE_BLOCKED_URLS)
    if break_active:
        blocklist = [u for u in blocklist if "facebook.com" not in u and "instagram.com" not in u]
    if not reddit_unlocked:
        blocklist.extend(REDDIT_BLOCK_URLS)
    if block_youtube:
        blocklist.extend(YOUTUBE_BLOCK_URLS)
    return {
        "IncognitoModeAvailability": 1,
        "ForceGoogleSafeSearch": True,
        "ForceYouTubeSafetyMode": True,
        "DnsOverHttpsMode": "off",
        "BackgroundModeEnabled": False,
        "SearchSuggestEnabled": False,
        "AutoplayAllowed": False,
        "URLBlocklist": blocklist,
        "URLAllowlist": list(UNIFIED_ALLOWLIST),
        "ExtensionInstallSources": [f"http://127.0.0.1:{port}/*"],
        "ExtensionInstallForcelist": [f"{ext_id};http://127.0.0.1:{port}/updates.xml"],
        "ExtensionSettings": {
            ext_id: {
                "installation_mode": "force_installed",
                "update_url": f"http://127.0.0.1:{port}/updates.xml",
            }
        },
    }


def build_firefox_policy(reddit_unlocked=False, block_youtube=False, break_active=False):
    blocklist = list(BASE_BLOCKED_URLS)
    if break_active:
        blocklist = [u for u in blocklist if "facebook.com" not in u and "instagram.com" not in u]
    if not reddit_unlocked:
        blocklist.extend(REDDIT_BLOCK_URLS)
    if block_youtube:
        blocklist.extend(YOUTUBE_BLOCK_URLS)
    return {
        "policies": {
            "DisablePrivateBrowsing": True,
            "SearchSuggestEnabled": False,
            "Homepage": {"URL": "https://to-do-task-842bb.web.app", "StartPage": "homepage"},
            "NewTabPage": False,
            "DNSOverHTTPS": {"Enabled": False, "Locked": True},
            "WebsiteFilter": {"Block": blocklist, "Exceptions": list(UNIFIED_ALLOWLIST)},
        }
    }


def enforce_dns():
    if DRY_RUN:
        return
    resolved_active = subprocess.run(["systemctl", "is-active", "--quiet", "systemd-resolved"]).returncode == 0
    if resolved_active:
        os.makedirs("/etc/systemd/resolved.conf.d", exist_ok=True)
        conf_path = "/etc/systemd/resolved.conf.d/strict-study-dns.conf"
        conf_content = (
            "[Resolve]\n"
            f"DNS={' '.join(FAMILY_DNS_SERVERS)} 1.0.0.3 2606:4700:4700::1113\n"
            "FallbackDNS=94.140.15.16 185.228.169.168\n"
            "Domains=~.\n"
            "DNSOverTLS=no\n"
            "DNSSEC=no\n"
            "Cache=yes\n"
        )
        if not os.path.exists(conf_path) or open(conf_path, "r").read() != conf_content:
            with open(conf_path, "w", encoding="utf-8") as f:
                f.write(conf_content)
            subprocess.run(["systemctl", "restart", "systemd-resolved"], stderr=subprocess.DEVNULL)
        subprocess.run(["resolvectl", "flush-caches"], stderr=subprocess.DEVNULL)
    else:
        resolv_content = (
            "# Enforced by Ubuntu-For-Study v3.0 (Family DNS — zero unfiltered leak)\n"
            + "".join(f"nameserver {ip}\n" for ip in FAMILY_DNS_SERVERS)
        )
        needs_write = True
        if os.path.exists(RESOLV_PATH):
            try:
                with open(RESOLV_PATH, "r", encoding="utf-8") as f:
                    if f.read() == resolv_content:
                        needs_write = False
            except Exception:
                pass
        if needs_write:
            _set_immutable(RESOLV_PATH, False)
            if os.path.islink(RESOLV_PATH):
                os.unlink(RESOLV_PATH)
            with open(RESOLV_PATH, "w", encoding="utf-8") as f:
                f.write(resolv_content)
            os.chmod(RESOLV_PATH, 0o644)
        _set_immutable(RESOLV_PATH, True)


def enforce_doh_firewall():
    if DRY_RUN or os.geteuid() != 0:
        return
    if subprocess.run(["which", "nft"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
        ips_set = ", ".join(BYPASS_DOH_IPS)
        ruleset = (
            "table inet study_guard {\n"
            "  chain output {\n"
            "    type filter hook output priority 0; policy accept;\n"
            "    tcp dport 853 reject\n"
            "    udp dport 853 reject\n"
            f"    ip daddr {{ {ips_set} }} tcp dport 443 reject\n"
            f"    ip daddr {{ {ips_set} }} udp dport 443 reject\n"
            "  }\n"
            "}\n"
        )
        subprocess.run(["nft", "delete", "table", "inet", "study_guard"], stderr=subprocess.DEVNULL)
        subprocess.run(["nft", "-f", "-"], input=ruleset, text=True, stderr=subprocess.DEVNULL)


def sync(now=None):
    """Serialized sync of /etc/hosts (dual-stack), browser policies, DNS, and DoH firewall."""
    os.makedirs(STATE_DIR, exist_ok=True)
    lock_path = os.path.join(STATE_DIR, "sync.lock")
    with open(lock_path, "w", encoding="utf-8") as lock_fh:
        fcntl.flock(lock_fh, fcntl.LOCK_EX)
        try:
            _sync_unlocked(now=now)
        finally:
            fcntl.flock(lock_fh, fcntl.LOCK_UN)


def _sync_unlocked(now=None):
    fb_unlocked, _ = is_active(FB_TIMESTAMP, now=now)
    reddit_unlocked, _ = is_active(REDDIT_TIMESTAMP, now=now)
    sprint_active, _ = is_active(SPRINT_TIMESTAMP, now=now)
    break_active, _ = is_active(BREAK_TIMESTAMP, now=now)
    curfew_active = study_lockout.check_curfew_active(state_dir=STATE_DIR, now=now)
    block_youtube = sprint_active or curfew_active

    # During curfew or Nuclear Sprint, force FB & Reddit locked too
    if sprint_active or curfew_active:
        fb_unlocked = False
        reddit_unlocked = False
        break_active = False

    patterns = []
    if fb_unlocked or break_active:
        patterns.append(r"(facebook|fbcdn|fbsbx|fb\.com|messenger)")
    if break_active:
        patterns.append(r"(instagram\.com|cdninstagram\.com)")
    if reddit_unlocked:
        patterns.append(r"(reddit|redd\.it)")
    regex = re.compile("|".join(patterns), re.IGNORECASE) if patterns else None

    if not os.path.exists(MASTER_HOSTS) and os.path.exists(CURRENT_HOSTS):
        with open(CURRENT_HOSTS, "r", encoding="utf-8", errors="ignore") as src:
            with open(MASTER_HOSTS, "w", encoding="utf-8") as dst:
                dst.write(src.read())

    if os.path.exists(MASTER_HOSTS):
        with open(MASTER_HOSTS, "r", encoding="utf-8", errors="ignore") as f:
            master_lines = f.readlines()

        if regex:
            filtered_lines = []
            for line in master_lines:
                if regex.search(line):
                    lower = line.lower()
                    if any(k in lower for k in ("porn", "incest", "nsfw", "sex", "choti", "mms")):
                        filtered_lines.append(line)
                else:
                    filtered_lines.append(line)
        else:
            filtered_lines = list(master_lines)

        if block_youtube:
            filtered_lines.append("\n# Temporary Nuclear Sprint / Sleep Curfew YouTube Block\n")
            filtered_lines.append("0.0.0.0 " + " ".join(YOUTUBE_DOMAINS) + "\n")

        _set_immutable(CURRENT_HOSTS, False)
        os.makedirs(os.path.dirname(os.path.abspath(CURRENT_HOSTS)), exist_ok=True)
        dual_stack_lines = []
        for line in filtered_lines:
            dual_stack_lines.append(line)
            stripped = line.strip()
            if stripped.startswith("0.0.0.0 ") and stripped != "0.0.0.0 0.0.0.0":
                dual_stack_lines.append(":: " + stripped[8:] + "\n")
        with open(CURRENT_HOSTS, "w", encoding="utf-8") as f:
            f.writelines(dual_stack_lines)
        _set_immutable(CURRENT_HOSTS, True)

    chromium_pol = build_chromium_policy(reddit_unlocked=reddit_unlocked, block_youtube=block_youtube, break_active=break_active)
    for pol_path in [CHROME_POLICY, BRAVE_POLICY, CHROMIUM_POLICY]:
        try:
            os.makedirs(os.path.dirname(pol_path), exist_ok=True)
            _set_immutable(pol_path, False)
            with open(pol_path, "w", encoding="utf-8") as f:
                json.dump(chromium_pol, f, indent=2)
            _set_immutable(pol_path, True)
        except Exception:
            pass

    firefox_pol = build_firefox_policy(reddit_unlocked=reddit_unlocked, block_youtube=block_youtube, break_active=break_active)
    ff_targets = [FIREFOX_POLICY]
    if os.path.isdir(os.path.dirname(os.path.dirname(FIREFOX_SNAP_POLICY))):
        ff_targets.append(FIREFOX_SNAP_POLICY)
    for pol_path in ff_targets:
        try:
            os.makedirs(os.path.dirname(pol_path), exist_ok=True)
            _set_immutable(pol_path, False)
            with open(pol_path, "w", encoding="utf-8") as f:
                json.dump(firefox_pol, f, indent=2)
            _set_immutable(pol_path, True)
        except Exception:
            pass

    enforce_dns()
    enforce_doh_firewall()

    # Publish root-owned read-only break-status.json for Chrome extension (user cannot edit!)
    try:
        os.makedirs(CRX_DIR, exist_ok=True)
        until_ms = 0
        if break_active and os.path.exists(BREAK_TIMESTAMP):
            with open(BREAK_TIMESTAMP, "r", encoding="utf-8") as bf:
                blines = [l.strip() for l in bf if l.strip()]
            if len(blines) >= 2:
                until_ms = (int(blines[0]) + int(blines[1])) * 1000
        status_path = os.path.join(CRX_DIR, "break-status.json")
        with open(status_path, "w", encoding="utf-8") as sf:
            json.dump({"active": bool(break_active), "untilMs": until_ms}, sf)
        os.chmod(status_path, 0o644)
    except OSError:
        pass


def verify_integrity(now=None):
    """Self-healing: verify /etc/hosts, browser policies, DNS, AND sealed SHA-256 files (M6)."""
    repaired = []

    hosts_ok = False
    if os.path.exists(CURRENT_HOSTS):
        try:
            with open(CURRENT_HOSTS, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
            if "instagram.com" in content and "tiktok.com" in content and "netflix.com" in content:
                hosts_ok = True
        except Exception:
            pass
    if not hosts_ok:
        repaired.append("hosts")

    for label, path in [
        ("chrome_policy", CHROME_POLICY),
        ("brave_policy", BRAVE_POLICY),
        ("chromium_policy", CHROMIUM_POLICY),
        ("firefox_policy", FIREFOX_POLICY),
    ]:
        if not os.path.exists(path):
            repaired.append(label)
            continue
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if label == "firefox_policy":
                if not data.get("policies", {}).get("DisablePrivateBrowsing"):
                    repaired.append(label)
            else:
                if data.get("IncognitoModeAvailability") != 1 or not data.get("ExtensionInstallForcelist"):
                    repaired.append(label)
        except Exception:
            repaired.append(label)

    # M6: Verify SHA-256 sealed critical files
    sealed_repaired = study_lockout.verify_and_heal_sealed_files(state_dir=STATE_DIR, now=now)
    repaired.extend(sealed_repaired)

    if repaired:
        study_lockout.audit_log("TAMPER_REPAIRED", ", ".join(repaired), state_dir=STATE_DIR, now=now)
        sync(now=now)
    elif not DRY_RUN and os.geteuid() == 0:
        for p in [CURRENT_HOSTS, CHROME_POLICY, BRAVE_POLICY, CHROMIUM_POLICY, FIREFOX_POLICY]:
            if os.path.exists(p):
                _set_immutable(p, True)
        enforce_dns()

    return repaired


def run_seal():
    """Seal SHA-256 hashes & golden copies of core system files."""
    targets = [
        "/usr/local/bin/study-timer-daemon",
        "/usr/local/bin/study_lockout.py",
        "/usr/local/bin/hsc_math_engine.py",
        "/usr/local/bin/study-lock",
        "/etc/sudoers.d/study-timer",
        "/etc/systemd/system/study-guardian.service",
    ]
    ext_root = "/usr/share/study-browser/extension"
    if os.path.isdir(ext_root):
        for fname in sorted(os.listdir(ext_root)):
            fpath = os.path.join(ext_root, fname)
            if os.path.isfile(fpath):
                targets.append(fpath)
    entries = study_lockout.seal_files(targets, state_dir=STATE_DIR)
    print(f"[✓] Sealed {len(entries)} critical files with SHA-256 anti-tamper protection.")


def notify_user(title, message, urgency="normal"):
    if DRY_RUN:
        return
    user, uid = get_desktop_user_info()
    env = os.environ.copy()
    env["DISPLAY"] = ":0"
    env["WAYLAND_DISPLAY"] = "wayland-0"
    env["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path=/run/user/{uid}/bus"
    subprocess.run(
        ["su", "-", user, "-c", f"notify-send -u {urgency} -i accessories-calculator {json.dumps(title)} {json.dumps(message)}"],
        env=env,
        stderr=subprocess.DEVNULL,
    )


def _run_as_user(cmd_str):
    if DRY_RUN:
        return
    user, uid = get_desktop_user_info()
    env = os.environ.copy()
    env["DISPLAY"] = ":0"
    env["WAYLAND_DISPLAY"] = "wayland-0"
    env["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path=/run/user/{uid}/bus"
    subprocess.run(["su", "-", user, "-c", cmd_str], env=env, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)


def force_user_grayscale():
    _run_as_user("/usr/local/bin/toggle-bw --force-on")


def set_user_dnd(enable=True):
    val = "false" if enable else "true"
    _run_as_user(f"gsettings set org.gnome.desktop.notifications show-banners {val}")


# =============================================================================
# BUILT-IN LOCAL HTTP SERVER (127.0.0.1:49152 — CRX3 + Live Chronos JSON)
# =============================================================================

_LAST_HTTP_REFRESH = 0.0


class _CrxHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, directory=None, **kwargs):
        super().__init__(*args, directory=directory or CRX_DIR, **kwargs)

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        global _LAST_HTTP_REFRESH
        if self.path.split("?")[0] == "/refresh":
            now = time.time()
            # Throttle manual Firebase refreshes to once every 15s to protect free-tier quota
            if now - _LAST_HTTP_REFRESH >= 15:
                _LAST_HTTP_REFRESH = now
                if not DRY_RUN:
                    _run_as_user("/usr/local/bin/chronos-sync --force")
            body = json.dumps({"ok": True, "refreshedAt": int(now)}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        return super().do_GET()

    def guess_type(self, path):
        if path.endswith(".crx"):
            return "application/x-chrome-extension"
        if path.endswith(".xml"):
            return "application/xml"
        if path.endswith(".json"):
            return "application/json"
        return super().guess_type(path)

    def log_message(self, format, *args):
        pass


class _ReuseTCPServer(socketserver.TCPServer):
    allow_reuse_address = True


def start_crx_server(port=CRX_PORT, directory=CRX_DIR):
    os.makedirs(directory, exist_ok=True)
    handler = lambda *a, **kw: _CrxHandler(*a, directory=directory, **kw)
    server = _ReuseTCPServer(("127.0.0.1", port), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


# =============================================================================
# WATCHDOG LOOP
# =============================================================================

def watchdog():
    print(f"[✓] Ubuntu-For-Study v3.0 Self-Healing Guardian Active (HTTP 127.0.0.1:{CRX_PORT}).")
    try:
        start_crx_server()
    except OSError as e:
        print(f"[!] Local HTTP server bind warning: {e}", file=sys.stderr)

    last_curfew_state = study_lockout.check_curfew_active(state_dir=STATE_DIR)
    sync()

    while True:
        try:
            time.sleep(10)

            # 1. Facebook timer expiration
            if os.path.exists(FB_TIMESTAMP):
                active, _ = is_active(FB_TIMESTAMP)
                if not active:
                    os.remove(FB_TIMESTAMP)
                    sync()
                    notify_user("Facebook Locked", "14-minute study window ended. Back to studying!", urgency="critical")

            # 2. Reddit timer expiration
            if os.path.exists(REDDIT_TIMESTAMP):
                active, _ = is_active(REDDIT_TIMESTAMP)
                if not active:
                    os.remove(REDDIT_TIMESTAMP)
                    sync()
                    notify_user("Reddit Locked", "14-minute study window ended. Back to studying!", urgency="critical")

            # 2b. Parent-approved break expiration (hard-capped at 60s)
            if os.path.exists(BREAK_TIMESTAMP):
                active, _ = is_active(BREAK_TIMESTAMP)
                if not active:
                    os.remove(BREAK_TIMESTAMP)
                    sync()
                    notify_user("Break Ended", "Facebook & Instagram re-locked. Back to studying!", urgency="critical")

            # 3. Online Class Mode expiration -> auto-revert to Grayscale
            if os.path.exists(CLASS_MODE_TIMESTAMP):
                active, _ = is_active(CLASS_MODE_TIMESTAMP)
                if not active:
                    os.remove(CLASS_MODE_TIMESTAMP)
                    force_user_grayscale()
                    study_lockout.audit_log("CLASS_MODE_EXPIRED", "Auto-reverted display to Grayscale", state_dir=STATE_DIR)
                    notify_user("Study Mode Restored", "Online Class color timer ended. Grayscale re-enabled.")

            # 4. M4: Nuclear Exam Sprint expiration -> restore YouTube & record focus stats
            if os.path.exists(SPRINT_TIMESTAMP):
                active, _ = is_active(SPRINT_TIMESTAMP)
                if not active:
                    mins = _read_duration_mins(SPRINT_TIMESTAMP)
                    os.remove(SPRINT_TIMESTAMP)
                    study_lockout.record_focus_sprint(mins, state_dir=STATE_DIR)
                    sync()
                    set_user_dnd(False)
                    notify_user(
                        "🎉 Exam Sprint Complete!",
                        f"Locked in for {mins} min! YouTube lectures restored. Take a 5-min water break.",
                        urgency="normal",
                    )

            # 5. M5: Sleep Curfew transition check
            curfew_now = study_lockout.check_curfew_active(state_dir=STATE_DIR)
            if curfew_now != last_curfew_state:
                last_curfew_state = curfew_now
                sync()
                if curfew_now:
                    force_user_grayscale()
                    notify_user(
                        "🌙 Sleep Curfew Active",
                        "YouTube & social media locked until morning. Rest well for your HSC exam!",
                        urgency="critical",
                    )
                else:
                    notify_user("☀️ Good Morning", "Sleep Curfew lifted. Ready for today's Chronos slices!")

            # 6. M1: Rogue browser & game guard
            enforce_app_blocklist()

            # 7. M6: Self-heal hosts, browser policies, DNS & sealed SHA-256 files
            verify_integrity()

        except Exception:
            time.sleep(5)


# =============================================================================
# CHALLENGE, SPRINT, CURFEW & COMMITMENT COMMANDS
# =============================================================================

def _grant_internal_unlock(service, minutes=HARD_MAX_UNLOCK_MINUTES):
    mins = min(HARD_MAX_UNLOCK_MINUTES, max(1, int(minutes)))
    ts_file = FB_TIMESTAMP if service == "facebook" else REDDIT_TIMESTAMP
    now = int(time.time())
    duration = mins * 60
    with open(ts_file, "w", encoding="utf-8") as f:
        f.write(f"{now}\n{duration}\n")
    try:
        os.chmod(ts_file, 0o600)
    except OSError:
        pass
    study_lockout.record_success(service, duration_seconds=duration, state_dir=STATE_DIR, now=now)
    sync(now=now)
    notify_user(f"{service.capitalize()} Study Access", f"Unlocked for {mins} minutes. Stay focused!")


def start_parent_break(seconds, passphrase, now=None):
    """Guardian-Passphrase-gated break for FB & Instagram, hard-capped at 120 seconds (2 minutes)."""
    if not study_lockout.has_guardian_passphrase(STATE_DIR):
        raise PermissionError("No Guardian Passphrase configured. Run 'study-lock guardian' first.")
    if not study_lockout.verify_guardian_passphrase(passphrase, STATE_DIR):
        study_lockout.audit_log("PARENT_BREAK_FAIL", "Incorrect Guardian Passphrase", state_dir=STATE_DIR, now=now)
        raise PermissionError("Incorrect Guardian Passphrase.")
    cur = int(now if now is not None else time.time())
    secs = min(HARD_MAX_BREAK_SECONDS, max(1, int(seconds)))
    with open(BREAK_TIMESTAMP, "w", encoding="utf-8") as f:
        f.write(f"{cur}\n{secs}\n")
    try:
        os.chmod(BREAK_TIMESTAMP, 0o600)
    except OSError:
        pass
    study_lockout.audit_log("PARENT_BREAK_START", f"Guardian-approved break for {secs}s", state_dir=STATE_DIR, now=cur)
    sync(now=cur)
    notify_user("Guardian Break Active", f"Facebook & Instagram unlocked for {secs} seconds.")
    return secs


def start_sprint(minutes, now=None):
    """M4: Start a non-cancellable Nuclear Exam Sprint (blocks YouTube + forces Grayscale + DND)."""
    cur = int(now if now is not None else time.time())
    active, rem = is_active(SPRINT_TIMESTAMP, now=cur)
    if active:
        raise RuntimeError(f"Nuclear Exam Sprint already active ({rem // 60}m {rem % 60}s remaining — cannot cancel early).")
    mins = min(SPRINT_MAX_MINUTES, max(SPRINT_MIN_MINUTES, int(minutes)))
    with open(SPRINT_TIMESTAMP, "w", encoding="utf-8") as f:
        f.write(f"{cur}\n{mins * 60}\n")
    try:
        os.chmod(SPRINT_TIMESTAMP, 0o600)
    except OSError:
        pass
    study_lockout.audit_log("SPRINT_START", f"Started {mins}m Nuclear Exam Sprint", state_dir=STATE_DIR, now=cur)
    sync(now=cur)
    force_user_grayscale()
    set_user_dnd(True)
    notify_user("🔥 Nuclear Exam Sprint Active", f"{mins} minutes of pure focus. YouTube paused — crush your Chronos slice!")
    return mins


def run_challenge(service):
    ts_file = FB_TIMESTAMP if service == "facebook" else REDDIT_TIMESTAMP
    title = "FACEBOOK STUDY GROUP" if service == "facebook" else "REDDIT STUDY LOOKUP"
    print("=" * 66)
    print(f"     {title} — ROOT-ENFORCED HSC CHALLENGE GATE")
    print("=" * 66)

    if study_lockout.check_curfew_active(state_dir=STATE_DIR):
        print("\n🌙 SLEEP CURFEW ACTIVE — No social unlocks allowed during bedtime hours. Rest up!\n")
        sys.exit(1)

    sp_active, sp_rem = is_active(SPRINT_TIMESTAMP)
    if sp_active:
        print(f"\n🔥 NUCLEAR EXAM SPRINT ACTIVE ({sp_rem // 60}m left) — Unlocks blocked until sprint finishes!\n")
        sys.exit(1)

    active, rem = is_active(ts_file)
    if active:
        print(f"\n[!] {service.capitalize()} is CURRENTLY UNLOCKED ({rem // 60}m {rem % 60}s left).")
        choice = input("Choose: (1) Keep using it, or (2) Lock it NOW [1/2]: ").strip()
        if choice == "2":
            if os.path.exists(ts_file):
                os.remove(ts_file)
            sync()
            print(f"[✓] {service.capitalize()} locked immediately. Great discipline!")
        return

    ok, reason, wait_mins = study_lockout.check_access_eligibility(service, state_dir=STATE_DIR)
    if not ok:
        print("\n" + "!" * 66)
        if reason == "LOCKOUT":
            print(f"  ⛔ LOCKED OUT (3 failed attempts): {wait_mins} minute(s) remaining.")
        elif reason == "DAILY_QUOTA":
            used, cap = study_lockout.get_quota_status(service, state_dir=STATE_DIR)
            print(f"  ⛔ DAILY LIMIT REACHED ({used}/{cap} unlocks used today).")
        elif reason == "COOLDOWN":
            print(f"  ⛔ COOLDOWN ACTIVE: Wait {wait_mins} more minute(s) before requesting again.")
        print("!" * 66 + "\n")
        sys.exit(1)

    used, cap = study_lockout.get_quota_status(service, state_dir=STATE_DIR)
    attempts_left = study_lockout.get_attempts_left(service, state_dir=STATE_DIR)
    print(f"\n[QUOTA] Today: {used}/{cap} unlocks used | Attempts left: {attempts_left}/3")
    print(f"[LIMIT] Hard cap: {HARD_MAX_UNLOCK_MINUTES} minutes max, then 60-minute cooldown.\n")

    if service == "reddit":
        for stage_title, prompt_text, expected in ISLAMIC_GATES:
            print("-" * 66)
            print(f"  {stage_title}")
            print(f"  {prompt_text}")
            try:
                ans = input("  > ").strip().lower()
            except (KeyboardInterrupt, EOFError):
                print("\nAborted.")
                sys.exit(1)
            if ans != expected:
                print("\n[✓] Aborted. Choosing discipline over impulse is a victory!\n")
                sys.exit(1)

    prob, correct = get_hsc_problem()
    print("-" * 66)
    print(prob)
    print("-" * 66)
    try:
        raw = input("\nYour calculated answer (integer): ").strip()
    except (KeyboardInterrupt, EOFError):
        print("\nAborted.")
        sys.exit(1)

    valid_int = raw.lstrip("-").isdigit() and len(raw.lstrip("-")) > 0
    if valid_int and int(raw) == correct:
        _grant_internal_unlock(service, HARD_MAX_UNLOCK_MINUTES)
        print(f"\n[✓] VERIFIED! {service.capitalize()} unlocked for {HARD_MAX_UNLOCK_MINUTES} minutes.\n")
    else:
        rem_att, locked = study_lockout.record_failure(service, state_dir=STATE_DIR)
        if locked:
            print(f"\n[✗] INCORRECT (Answer was {correct}). 3 failures -> 30-MINUTE LOCKOUT.\n")
        else:
            print(f"\n[✗] INCORRECT. {rem_att} attempt(s) remaining before 30-minute lockout.\n")
        sys.exit(1)


def run_verify_uninstall():
    print("=" * 66)
    print("   UBUNTU-FOR-STUDY v3.0 — STRICT UNINSTALL VERIFICATION GATE")
    print("=" * 66)

    has_gp = study_lockout.has_guardian_passphrase(STATE_DIR)
    c = study_lockout.load_commitment(STATE_DIR)
    if c.get("exam_lock_until"):
        print(f"  Active Exam Commitment Lock: through {c['exam_lock_until']}")
    print(f"  Guardian Passphrase configured: {'YES' if has_gp else 'NO'}")

    gp_input = None
    if has_gp:
        print("\nIf you have the Guardian Emergency Passphrase, enter it now (or press Enter to skip):")
        try:
            gp_input = getpass.getpass("Guardian Passphrase: ")
        except (KeyboardInterrupt, EOFError):
            sys.exit(1)
        if gp_input == "":
            gp_input = None

    allowed, code, msg = study_lockout.evaluate_uninstall_gate(guardian_passphrase=gp_input, state_dir=STATE_DIR)
    if not allowed:
        print(f"\n⛔ UNINSTALL BLOCKED [{code}]:\n  {msg}\n")
        sys.exit(1)

    print(f"\n[✓] Gate 1 passed: {msg}")
    if code == "GUARDIAN_OVERRIDE":
        return

    oath = "I choose to remove my study protection and accept full responsibility"
    print("\nGate 2 — Type this exact sentence to continue:")
    print(f"  {oath}")
    try:
        typed = input("  > ").strip()
    except (KeyboardInterrupt, EOFError):
        sys.exit(1)
    if typed != oath:
        print("\n[✓] Oath mismatch — uninstall cancelled. Stay strong!\n")
        sys.exit(1)

    print("\nGate 3 — Solve 3 consecutive HSC math problems:")
    for idx in range(1, 4):
        prob, ans = get_hsc_problem()
        print(f"\n--- Problem {idx}/3 ---")
        print(prob)
        try:
            raw = input("Answer (integer): ").strip()
        except (KeyboardInterrupt, EOFError):
            sys.exit(1)
        if not (raw.lstrip("-").isdigit() and len(raw.lstrip("-")) > 0 and int(raw) == ans):
            print("\n[✗] Incorrect — uninstall cancelled. Return to studying!\n")
            study_lockout.audit_log("UNINSTALL_MATH_FAIL", f"Failed problem {idx}/3", state_dir=STATE_DIR)
            sys.exit(1)

    study_lockout.audit_log("UNINSTALL_VERIFIED", "All uninstall gates passed", state_dir=STATE_DIR)


def print_lock_status():
    c = study_lockout.load_commitment(STATE_DIR)
    fb_ok, fb_rem = is_active(FB_TIMESTAMP)
    rd_ok, rd_rem = is_active(REDDIT_TIMESTAMP)
    cm_ok, cm_rem = is_active(CLASS_MODE_TIMESTAMP)
    sp_ok, sp_rem = is_active(SPRINT_TIMESTAMP)
    curfew_on = study_lockout.check_curfew_active(state_dir=STATE_DIR)
    fb_u, fb_cap = study_lockout.get_quota_status("facebook", state_dir=STATE_DIR)
    rd_u, rd_cap = study_lockout.get_quota_status("reddit", state_dir=STATE_DIR)
    allowed, code, msg = study_lockout.evaluate_uninstall_gate(state_dir=STATE_DIR)
    curfew_cfg = f"{c.get('curfew_start')}–{c.get('curfew_end')}" if c.get("curfew_enabled") else "OFF"

    print("=" * 64)
    print("       UBUNTU-FOR-STUDY v3.0 — FORTRESS STATUS")
    print("=" * 64)
    print(f"  Exam Commitment Lock : {c.get('exam_lock_until') or 'Not set'}")
    print(f"  Guardian Passphrase  : {'Configured' if study_lockout.has_guardian_passphrase(STATE_DIR) else 'Not set'}")
    print(f"  Uninstall Gate       : {'OPEN' if allowed else 'LOCKED'} ({code})")
    print(f"    -> {msg}")
    print(f"  Nuclear Exam Sprint  : {'ACTIVE (' + str(sp_rem // 60) + 'm ' + str(sp_rem % 60) + 's left)' if sp_ok else 'Idle'}")
    print(f"  Sleep Curfew         : {curfew_cfg} ({'ACTIVE NOW' if curfew_on else 'Standby'})")
    print(f"  Facebook             : {'UNLOCKED (' + str(fb_rem // 60) + 'm)' if fb_ok else 'LOCKED'} (today {fb_u}/{fb_cap})")
    print(f"  Reddit               : {'UNLOCKED (' + str(rd_rem // 60) + 'm)' if rd_ok else 'LOCKED'} (today {rd_u}/{rd_cap})")
    print(f"  Online Class Color   : {'ACTIVE (' + str(cm_rem // 60) + 'm left)' if cm_ok else 'OFF (Grayscale)'}")
    print("=" * 64)


def main():
    if len(sys.argv) < 2:
        print(
            "Usage: study-timer-daemon [watchdog | sync | seal | report | sprint <mins> | "
            "curfew [HH:MM HH:MM|off] | challenge <facebook|reddit> | lock <facebook|reddit> | "
            "status <facebook|reddit> | class-mode [mins|off] | lock-status | "
            "set-lock YYYY-MM-DD | set-guardian-pass | request-uninstall | cancel-uninstall | verify-uninstall]"
        )
        sys.exit(1)

    cmd = sys.argv[1].lower()
    if cmd == "watchdog":
        watchdog()
    elif cmd == "sync":
        sync()
        print("[✓] Synchronized dual-stack hosts, browser policies, DNS, and firewall.")
    elif cmd == "seal":
        run_seal()
    elif cmd == "report":
        print(study_lockout.build_discipline_report(state_dir=STATE_DIR))
    elif cmd == "parent-break":
        secs_req = int(sys.argv[2]) if len(sys.argv) >= 3 and sys.argv[2].isdigit() else HARD_MAX_BREAK_SECONDS
        if secs_req > HARD_MAX_BREAK_SECONDS:
            print(f"[!] Requested {secs_req}s exceeds hard limit; clamping to {HARD_MAX_BREAK_SECONDS}s.")
        try:
            gp = getpass.getpass("Guardian Passphrase: ")
            secs = start_parent_break(secs_req, gp)
        except (PermissionError, KeyboardInterrupt, EOFError) as e:
            print(f"⛔ {e}")
            sys.exit(1)
        print(f"[✓] Guardian break active for {secs} seconds (auto-locks automatically).")
        if not DRY_RUN:
            pid = os.fork()
            if pid == 0:
                os.setsid()
                time.sleep(secs)
                if os.path.exists(BREAK_TIMESTAMP):
                    try:
                        os.remove(BREAK_TIMESTAMP)
                    except OSError:
                        pass
                sync()
                notify_user("Break Ended", f"{secs}s Guardian break ended. Facebook & Instagram re-locked!", urgency="critical")
                os._exit(0)
    elif cmd == "sprint":
        mins = int(sys.argv[2]) if len(sys.argv) >= 3 and sys.argv[2].isdigit() else 50
        try:
            applied = start_sprint(mins)
            print(f"[✓] 🔥 Nuclear Exam Sprint active for {applied} minutes (YouTube blocked, Grayscale + DND ON).")
        except RuntimeError as e:
            print(f"⛔ {e}")
            sys.exit(1)
    elif cmd == "curfew":
        if len(sys.argv) >= 3 and sys.argv[2].lower() == "off":
            study_lockout.set_curfew(enabled=False, state_dir=STATE_DIR)
            sync()
            print("[✓] Sleep Curfew disabled.")
        elif len(sys.argv) >= 4:
            try:
                study_lockout.set_curfew(sys.argv[2], sys.argv[3], enabled=True, state_dir=STATE_DIR)
                sync()
                print(f"[✓] Sleep Curfew set to {sys.argv[2]}–{sys.argv[3]}.")
            except ValueError as e:
                print(f"⛔ {e}")
                sys.exit(1)
        else:
            c = study_lockout.load_commitment(STATE_DIR)
            print(f"Sleep Curfew: {'ON ' + c['curfew_start'] + '–' + c['curfew_end'] if c.get('curfew_enabled') else 'OFF'}")
    elif cmd == "challenge":
        service = sys.argv[2].lower() if len(sys.argv) >= 3 else "facebook"
        if service not in ("facebook", "reddit"):
            print("Service must be 'facebook' or 'reddit'.")
            sys.exit(1)
        run_challenge(service)
    elif cmd == "unlock":
        print("⛔ Direct 'unlock' has been permanently disabled to prevent impulsive bypass.")
        print("   Use 'study-fb' or 'study-reddit' to complete the verified HSC challenge.")
        sys.exit(1)
    elif cmd == "lock":
        service = sys.argv[2].lower() if len(sys.argv) >= 3 else "facebook"
        ts_file = FB_TIMESTAMP if service == "facebook" else REDDIT_TIMESTAMP
        if os.path.exists(ts_file):
            os.remove(ts_file)
        sync()
        print(f"[✓] {service.capitalize()} locked.")
    elif cmd == "status":
        service = sys.argv[2].lower() if len(sys.argv) >= 3 else "facebook"
        ts_file = FB_TIMESTAMP if service == "facebook" else REDDIT_TIMESTAMP
        active, rem = is_active(ts_file)
        print(f"UNLOCKED: {rem // 60}m {rem % 60}s remaining" if active else "LOCKED")
    elif cmd == "class-mode":
        arg = sys.argv[2].lower() if len(sys.argv) >= 3 else "60"
        if arg == "off":
            if os.path.exists(CLASS_MODE_TIMESTAMP):
                os.remove(CLASS_MODE_TIMESTAMP)
            print("[✓] Online Class color timer cleared.")
        else:
            mins = min(HARD_MAX_CLASS_MODE_MINUTES, max(5, int(arg))) if arg.isdigit() else 60
            with open(CLASS_MODE_TIMESTAMP, "w", encoding="utf-8") as f:
                f.write(f"{int(time.time())}\n{mins * 60}\n")
            study_lockout.audit_log("CLASS_MODE_START", f"Full color allowed for {mins}m", state_dir=STATE_DIR)
            print(f"[✓] Online Class color mode will auto-revert to Grayscale in {mins} minutes.")
    elif cmd == "lock-status":
        print_lock_status()
    elif cmd == "set-lock":
        if len(sys.argv) < 3:
            print("Usage: study-timer-daemon set-lock YYYY-MM-DD")
            sys.exit(1)
        try:
            study_lockout.set_exam_lock(sys.argv[2], state_dir=STATE_DIR)
            print(f"[✓] Exam Commitment Lock active through {sys.argv[2]}.")
        except ValueError as e:
            print(f"⛔ {e}")
            sys.exit(1)
    elif cmd == "set-guardian-pass":
        print("Ask a trusted person (e.g. your mother) to type a secret emergency passphrase:")
        p1 = getpass.getpass("Enter Guardian Passphrase (min 6 chars): ")
        p2 = getpass.getpass("Confirm Guardian Passphrase: ")
        if p1 != p2:
            print("⛔ Passphrases do not match.")
            sys.exit(1)
        try:
            study_lockout.set_guardian_passphrase(p1, state_dir=STATE_DIR)
            print("[✓] Guardian Passphrase saved securely (root-only PBKDF2-HMAC-SHA256).")
        except ValueError as e:
            print(f"⛔ {e}")
            sys.exit(1)
    elif cmd == "request-uninstall":
        ready_ts = study_lockout.request_uninstall(state_dir=STATE_DIR)
        ready_str = datetime.datetime.fromtimestamp(ready_ts).strftime("%Y-%m-%d %H:%M")
        print(f"[!] 24-hour cooling-off timer started. Earliest uninstall time: {ready_str}")
    elif cmd == "cancel-uninstall":
        study_lockout.cancel_uninstall(state_dir=STATE_DIR)
        print("[✓] Uninstall request cancelled. Excellent self-control!")
    elif cmd == "verify-uninstall":
        run_verify_uninstall()
    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)


if __name__ == "__main__":
    main()
