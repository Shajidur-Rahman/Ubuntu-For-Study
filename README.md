<div align="center">

# 🧠 Ubuntu-For-Study v3.0 (Fortress + HSC Study OS)
### Cross-Distro (Arch Linux & Ubuntu GNOME 45–51) Distraction-Free Study Environment

**Not just a blocker — a complete ambient Study OS that pulls you into your next Chronos HSC slice on your Top Bar, Desktop Wallpaper, New Tab, and Terminal.**

</div>

---

## ⚡ One-Command Installation (Arch Linux & Ubuntu)

```bash
curl -fsSL https://raw.githubusercontent.com/Shajidur-Rahman/Ubuntu-For-Study/main/install.sh | sudo bash
```

Or with an immediate Exam Commitment Lock:

```bash
git clone https://github.com/Shajidur-Rahman/Ubuntu-For-Study.git
cd Ubuntu-For-Study
sudo bash install.sh --exam-date 2027-01-28
```

---

## 🛡️ Full v3.0 Architecture (M1–M8)

| Module | What It Does |
| :--- | :--- |
| **Core Fortress (v2.0)** | Dual-stack IPv4+IPv6 (`0.0.0.0` + `::`) 150k+ domain sinkhole, Family DNS (`1.1.1.3` / `185.228.168.168` / `94.140.14.15`), `nftables` DoH/DoT leak killer, signed CRX3 force-installed via `127.0.0.1:49152`, native GNOME 42–51 hardware grayscale (60m auto-revert class mode), 3-layer Uninstall Gate (Exam Lock + Guardian Passphrase + 24h delay + oath + 3 HSC problems). |
| **M1. Rogue Browser & Game Guard** | Watchdog terminates unguarded browsers (`epiphany`, `falkon`, `tor-browser`) and games (`solitaire`, `steam`, `lutris`) automatically. |
| **M2. YouTube Study-Only Guard** | Strips Shorts, Home Feed, Sidebar, Comments, Live Chat & End-Screen cards; blocks pure entertainment searches while preserving all HSC/engineering/coding lectures. |
| **M3. Live Chronos New-Tab Dashboard** | Ultra-frugal 2-hour local cache (max 12 auto-reads/day, **<3% Firebase quota**) served at `127.0.0.1:49152/chronos.json` (**0 Firebase reads per tab**). |
| **M4. Nuclear Exam Sprint** | `study-lock sprint 50` locks YouTube + forces Grayscale & DND for 15–180 min (cannot cancel early) and logs completed focus hours. |
| **M5. Late-Night Sleep Curfew** | Default `01:00–05:30` (configurable via `study-lock curfew`): pauses YouTube & social unlocks overnight so sleep stays protected. |
| **M6. SHA-256 Anti-Tamper Seal & Scorecard** | Seals core binaries, sudoers, systemd unit & extension files against tampering (`study-lock report` shows 7-day focus hours, unlocks & tamper attempts). |
| **M7. Live Dynamic Study Wallpaper** | Auto-renders a high-contrast 1920×1080 monochrome HSC Mission Board with Noto Sans Bengali showing Exam Countdown, progress bar & today's slices. |
| **M8. GNOME 51 Top-Bar Chronos Ticker** | Always-visible top-bar pill (`⏳ 24d • 0/8 • ▶ CF Ch 4-4`) with clickable slice-toggle menu, Sprint launcher & 0 Firebase read polling. |

---

## ⌨️ Command Line Reference

| Command | Action |
| :--- | :--- |
| `study-lock status` | Exam Lock, Sprint, Curfew, daily quotas & timers |
| `study-lock sprint [50]` | Start Nuclear Exam Sprint (blocks YouTube, forces Grayscale + DND) |
| `study-lock report` | 7-day discipline & deep-focus scorecard |
| `study-lock curfew HH:MM HH:MM \| off` | Configure or toggle Sleep Curfew |
| `study-lock refresh` | Force-sync Chronos cache + repaint Live Study Wallpaper |
| `study-lock set YYYY-MM-DD` | Set or extend Exam Commitment Lock |
| `study-lock guardian` | Set Guardian Emergency Passphrase (for mom/trusted person) |
| `study-fb` / `study-reddit` | Root-enforced HSC challenge gates (max 14m, 2/day, 60m cooldown) |
| `toggle-bw` (`Super+Alt+B`) | Toggle Grayscale / 60-min auto-reverting Online Class color mode |

---

## 🧪 Automated Verification

```bash
python3 tests/test_suite.py
```
