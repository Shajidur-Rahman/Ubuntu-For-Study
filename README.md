<div align="center">

# 🧠 Ubuntu-For-Study v2.0 (Fortress Edition)
### Cross-Distro (Arch Linux & Ubuntu GNOME) Distraction-Free Study OS

**Transform your Arch Linux or Ubuntu GNOME desktop into a tamper-resistant academic fortress.**
Engineered for HSC and Engineering/University Admission candidates who want real system-level guardrails that cannot be impulsively bypassed in 5 seconds.

</div>

---

## ⚡ One-Command Installation (Arch Linux & Ubuntu)

```bash
curl -fsSL https://raw.githubusercontent.com/Shajidur-Rahman/Ubuntu-For-Study/main/install.sh | sudo bash
```

Or from a local clone with an immediate Exam Commitment Lock:

```bash
git clone https://github.com/Shajidur-Rahman/Ubuntu-For-Study.git
cd Ubuntu-For-Study
sudo bash install.sh --exam-date 2027-01-28
```

---

## 🛡️ What's New in v2.0 (All Loopholes Closed)

| Loophole in v1 | Fixed in v2.0 (Fortress Edition) |
| :--- | :--- |
| Instant 2-second `uninstall.sh` | **3-Layer Uninstall Gate:** Active **Exam Commitment Lock** (cannot be shortened) + optional **Guardian Emergency Passphrase** (PBKDF2-HMAC-SHA256, for mom/trusted person) + mandatory **24-hour cooling-off delay**, reflection oath, and **3 consecutive HSC math problems**. |
| `sudo study-timer-daemon unlock facebook 99999` bypass | **Least-privilege sudoers** + direct `unlock` disabled permanently. Challenges, verification, lockouts, **2/day quota**, and **60-min cooldown** all run inside root-only `/etc/study-timer/` (`chmod 700`). |
| Dead `127.0.0.1:49152` extension force-install | Pure Python + OpenSSL **CRX3 packager** (`scripts/build_crx3.py`) + embedded **local CRX3 HTTP server** inside `study-guardian.service` so Chrome/Brave/Chromium genuinely force-install the extension via Enterprise Policy. |
| Broken on Arch Linux & GNOME 51 | Full **Arch (`pacman`) + Ubuntu (`apt`)** support, `/usr/bin/brave` detection, NetworkManager + immutable Family DNS (`1.1.1.3`, `185.228.168.168`, `94.140.14.15`), **`nftables` DoH/DoT leak killer**, and **native GNOME 42–51 compositor hardware grayscale** (zero outdated extensions). |
| Online Class full color left on forever | Root-enforced **60-minute auto-revert** back to grayscale (`toggle-bw` / `Super+Alt+B`). |
| Watchdog only checked `/etc/hosts` | Watchdog auto-heals `/etc/hosts`, Chrome/Brave/Chromium/Firefox policies, DNS, and logs tamper repairs to `/etc/study-timer/audit.log`. |
| OTT/Gaming distractions & empty dashboard | Blocks Netflix, Hotstar, Hoichoi, Chorki, Cricbuzz, Discord, Poki, Chess.com, YT Trending/Gaming + upgraded **HSC Command Center** new-tab page with **Chronos HSC**, Exam Countdown, and Focus Pomodoro. |

---

## ⌨️ Command Line Reference

| Command | Action |
| :--- | :--- |
| `study-lock status` | Check Exam Commitment Lock, Guardian Passphrase, daily quotas & timers |
| `study-lock set YYYY-MM-DD` | Set or extend Exam Commitment Lock (cannot be shortened once active) |
| `study-lock guardian` | Set Guardian Emergency Passphrase (for a parent/trusted person) |
| `study-lock request-uninstall` | Start mandatory 24-hour cooling-off timer |
| `study-lock cancel-uninstall` | Cancel pending uninstall request |
| `study-browser` | Launch strict StudyBrowser (root-owned read-only extension) |
| `study-fb` | Root-enforced HSC math challenge (max 14m, max 2/day, 60m cooldown) |
| `study-reddit` | 5 Islamic reflection gates + HSC math challenge (max 14m, max 2/day) |
| `toggle-bw` | Toggle Grayscale / timed 60-min Online Class color mode (`Super+Alt+B`) |
| `focus [minutes]` | Terminal Pomodoro timer with GNOME Do Not Disturb |

---

## 🧪 Automated Test Suite

Run all isolated security, CRX3 cryptographic signature, daemon self-healing, extension JS, and shell syntax tests without touching your host `/etc`:

```bash
python3 tests/test_suite.py
```

---

## 🔄 Guarded Uninstallation

```bash
sudo bash uninstall.sh
```

`uninstall.sh` refuses to run while an Exam Commitment Lock is active (unless the Guardian Passphrase is provided) or before the 24-hour cooling-off window + oath + 3 HSC math problems are completed.
