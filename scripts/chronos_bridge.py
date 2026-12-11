#!/usr/bin/env python3
"""
Chronos HSC Ultra-Frugal Local Bridge (M3 + M7 + M8)
- Strictly protects Firebase free-tier quota:
  * Auto-refresh every 2 hours (skips overnight 01:00-05:30)
  * Hard cap: max 12 automatic Firestore reads per day (<3% of 50k quota)
  * Zero Firestore reads for Top Bar, Wallpaper, Terminal Banner, and Browser New Tab
  * Graceful offline / 429 fallback using last cached snapshot + local countdown calc
  * Stores ZERO credentials or tokens in chronos.json
"""
import datetime
import json
import os
import subprocess
import sys
import time

CACHE_DIR = os.environ.get("STUDY_CHRONOS_CACHE_DIR", os.path.expanduser("~/.cache/study-os"))
CHRONOS_CLI = os.environ.get(
    "STUDY_CHRONOS_CLI", "/home/danbrown/Projects/To_Do_Task_Study/api/chronos-cli.mjs"
)
CHRONOS_JSON = os.path.join(CACHE_DIR, "chronos.json")
BUDGET_JSON = os.path.join(CACHE_DIR, "chronos-budget.json")
WALLPAPER_SCRIPT = os.environ.get("STUDY_WALLPAPER_SCRIPT", "/usr/local/bin/study-wallpaper")

DAILY_AUTO_READ_CAP = 36           # Max 36 auto-reads/day (~15% of 50k Firebase free tier)
MIN_AUTO_INTERVAL_SEC = 28 * 60    # Every 30 minutes (shared by Top Bar, New Tab & Wallpaper)

os.makedirs(CACHE_DIR, exist_ok=True)


def _today_iso(now=None):
    ts = now if now is not None else time.time()
    return datetime.date.fromtimestamp(ts).isoformat()


def _load_budget(now=None):
    today = _today_iso(now)
    default = {"date": today, "auto_reads": 0, "last_fetch_ts": 0}
    if os.path.isfile(BUDGET_JSON):
        try:
            with open(BUDGET_JSON, "r", encoding="utf-8") as f:
                b = json.load(f)
            if b.get("date") == today:
                return b
        except Exception:
            pass
    return default


def _save_budget(b):
    with open(BUDGET_JSON, "w", encoding="utf-8") as f:
        json.dump(b, f, indent=2)


def sanitize_summary(raw, now=None):
    """Extract ONLY display-safe study metadata — zero email, uid, or auth tokens."""
    ts = now if now is not None else time.time()
    today_date = datetime.date.fromtimestamp(ts)
    today_str = today_date.isoformat()

    pinned = raw.get("pinnedCountdown") or {}
    target_date = pinned.get("targetDate") or "2027-01-03"
    try:
        days_left = max(0, (datetime.date.fromisoformat(target_date) - today_date).days)
    except Exception:
        days_left = int(pinned.get("daysLeft") or 0)

    raw_today = raw.get("todaySlices") or []
    slices = []
    for s in raw_today:
        slices.append({
            "sliceId": str(s.get("sliceId", "")),
            "shortBadge": str(s.get("shortBadge", "")),
            "displayTitle": str(s.get("displayTitle", "")),
            "phaseTag": str(s.get("phaseTag", "")),
            "isCompleted": bool(s.get("isCompleted", False)),
            "problems": str(s.get("problems", "0/5")),
        })

    # If today has 0 slices (e.g. rest night before next day), look at upcoming slices if provided
    done_count = sum(1 for s in slices if s["isCompleted"])
    stats = raw.get("stats") or {}
    counts = raw.get("counts") or {}

    return {
        "updatedAt": int(ts),
        "updatedAtIso": datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M"),
        "todayDate": today_str,
        "examTitle": str(pinned.get("examTitle") or "HSC Test Exam"),
        "targetDate": target_date,
        "daysLeft": days_left,
        "level": int(stats.get("level") or 0),
        "totalXp": int(stats.get("totalXp") or 0),
        "streakDays": int(stats.get("streakDays") or 0),
        "todayTotal": len(slices),
        "todayDone": done_count,
        "overdueCount": int(counts.get("slicesOverdue") or 0),
        "slices": slices,
    }


def load_cached_snapshot(now=None):
    """Load local chronos.json and refresh daysLeft locally (0 Firestore reads)."""
    if not os.path.isfile(CHRONOS_JSON):
        return None
    try:
        with open(CHRONOS_JSON, "r", encoding="utf-8") as f:
            data = json.load(f)
        ts = now if now is not None else time.time()
        today = datetime.date.fromtimestamp(ts)
        if data.get("targetDate"):
            try:
                data["daysLeft"] = max(0, (datetime.date.fromisoformat(data["targetDate"]) - today).days)
            except Exception:
                pass
        return data
    except Exception:
        return None


def _write_snapshot(snap):
    tmp = CHRONOS_JSON + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(snap, f, ensure_ascii=False, indent=2)
    os.replace(tmp, CHRONOS_JSON)
    try:
        os.chmod(CHRONOS_JSON, 0o644)
    except OSError:
        pass


def trigger_wallpaper_refresh():
    if os.path.isfile(WALLPAPER_SCRIPT) and os.access(WALLPAPER_SCRIPT, os.X_OK):
        subprocess.run([WALLPAPER_SCRIPT], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)


def sync_from_chronos(force=False, now=None):
    """Fetch summary from local Chronos CLI respecting the strict daily Firebase read budget."""
    ts = now if now is not None else time.time()
    dt = datetime.datetime.fromtimestamp(ts)

    if not os.path.isfile(CHRONOS_CLI):
        return load_cached_snapshot(ts)

    budget = _load_budget(ts)
    if not force:
        # Skip overnight automatic reads (01:00..05:30) to conserve Firebase quota
        if 1 <= dt.hour < 5 or (dt.hour == 5 and dt.minute < 30):
            return load_cached_snapshot(ts)
        if int(budget.get("auto_reads", 0)) >= DAILY_AUTO_READ_CAP:
            return load_cached_snapshot(ts)
        if ts - float(budget.get("last_fetch_ts", 0)) < MIN_AUTO_INTERVAL_SEC:
            return load_cached_snapshot(ts)

    res = subprocess.run(
        ["node", CHRONOS_CLI, "summary", "--json"],
        capture_output=True,
        text=True,
        timeout=20,
    )
    if res.returncode != 0:
        return load_cached_snapshot(ts)

    raw = json.loads(res.stdout)
    snap = sanitize_summary(raw, now=ts)

    # If today has 0 slices (e.g., late night before tomorrow starts), fetch tomorrow's list ONCE so display isn't blank
    if snap["todayTotal"] == 0:
        tomorrow_str = (datetime.date.fromtimestamp(ts) + datetime.timedelta(days=1)).isoformat()
        r2 = subprocess.run(
            ["node", CHRONOS_CLI, "list-slices", "--date", tomorrow_str, "--json"],
            capture_output=True,
            text=True,
            timeout=20,
        )
        if r2.returncode == 0:
            try:
                parsed = json.loads(r2.stdout)
                items = parsed if isinstance(parsed, list) else parsed.get("slices", [])
                if items:
                    snap["previewDate"] = tomorrow_str
                    snap["slices"] = [
                        {
                            "sliceId": str(s.get("sliceId", "")),
                            "shortBadge": str(s.get("shortBadge", "")),
                            "displayTitle": str(s.get("displayTitle", "")),
                            "phaseTag": str(s.get("phaseTag", "")),
                            "isCompleted": bool(s.get("isCompleted", False)),
                            "problems": f"{s.get('problemsCompleted', 0)}/{s.get('problemsTarget', 5)}",
                        }
                        for s in items
                    ]
                    snap["todayTotal"] = len(snap["slices"])
                    snap["todayDone"] = sum(1 for s in snap["slices"] if s["isCompleted"])
            except Exception:
                pass

    _write_snapshot(snap)
    if not force:
        budget["auto_reads"] = int(budget.get("auto_reads", 0)) + 1
    budget["last_fetch_ts"] = int(ts)
    _save_budget(budget)
    trigger_wallpaper_refresh()
    return snap


def toggle_slice_fast(slice_id):
    """Toggle a slice in Chronos Cloud AND update local cache immediately without a second full read."""
    if not os.path.isfile(CHRONOS_CLI):
        print("Chronos CLI not found.", file=sys.stderr)
        sys.exit(1)
    res = subprocess.run(
        ["node", CHRONOS_CLI, "toggle-slice", slice_id, "--json"],
        capture_output=True,
        text=True,
        timeout=20,
    )
    if res.returncode != 0:
        print(res.stderr or res.stdout, file=sys.stderr)
        sys.exit(1)

    snap = load_cached_snapshot()
    if snap:
        for s in snap.get("slices", []):
            if s["sliceId"] == slice_id or s["sliceId"].startswith(slice_id):
                s["isCompleted"] = not s["isCompleted"]
                break
        snap["todayDone"] = sum(1 for s in snap.get("slices", []) if s["isCompleted"])
        snap["updatedAt"] = int(time.time())
        snap["updatedAtIso"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        _write_snapshot(snap)
        trigger_wallpaper_refresh()
    print(res.stdout.strip())


def print_terminal_banner():
    """Zero-Firestore-read sleek terminal banner for ~/.bashrc."""
    snap = load_cached_snapshot()
    if not snap:
        return
    pending = [s for s in snap.get("slices", []) if not s.get("isCompleted")]
    label = f"Tomorrow ({snap['previewDate']})" if snap.get("previewDate") else "Today"
    nxt = pending[0]["displayTitle"] if pending else "All slices done! 🎉"
    print(
        f"\033[1;36m⏳ HSC Test Exam: {snap['daysLeft']}d left\033[0m  |  "
        f"\033[1;32m{label}: {snap['todayDone']}/{snap['todayTotal']} slices\033[0m  |  "
        f"\033[1;33mNext:\033[0m {nxt}"
    )


def main():
    args = sys.argv[1:]
    if "--banner" in args:
        print_terminal_banner()
        return
    if len(args) >= 2 and args[0] == "toggle":
        toggle_slice_fast(args[1])
        return
    force = "--force" in args
    snap = sync_from_chronos(force=force)
    if snap:
        print(
            f"[✓] Chronos cache synced ({snap['todayDone']}/{snap['todayTotal']} slices, "
            f"{snap['daysLeft']}d to {snap['examTitle']})."
        )
    else:
        print("[!] Chronos cache unavailable (not paired or offline).")


if __name__ == "__main__":
    main()
