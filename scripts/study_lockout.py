#!/usr/bin/env python3
"""
Root-Owned Lockout, Daily Quota, Cooldown, Commitment Lock, Sleep Curfew,
Focus Sprint Stats & SHA-256 Integrity Seal Engine (v3.0)

All state lives in root-owned STATE_DIR (default /etc/study-timer, chmod 700).
"""
import datetime
import hashlib
import hmac
import json
import os
import secrets
import shutil
import subprocess
import time

DEFAULT_STATE_DIR = os.environ.get("STUDY_STATE_DIR", "/etc/study-timer")
PBKDF2_ITERATIONS = 200_000

MAX_ATTEMPTS = 3
LOCKOUT_SECONDS = 30 * 60            # 30 minutes after 3 failed attempts
DAILY_MAX_UNLOCKS = 2                # Hard cap: max 2 unlocks per service per day
COOLDOWN_SECONDS = 60 * 60           # Minimum 60-minute gap after an unlock ends
UNINSTALL_WAIT_SECONDS = 24 * 3600   # 24-hour cooling-off period
UNINSTALL_WINDOW_SECONDS = 12 * 3600 # 12-hour window after the 24h wait (24h..36h)


def _state_dir(state_dir=None):
    d = state_dir or os.environ.get("STUDY_STATE_DIR", DEFAULT_STATE_DIR)
    os.makedirs(d, exist_ok=True)
    return d


def _set_immutable(path, enable):
    if os.environ.get("STUDY_DRY_RUN") == "1":
        return
    if os.geteuid() != 0:
        return
    flag = "+i" if enable else "-i"
    subprocess.run(["chattr", flag, path], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)


def _read_json(path, default):
    if not os.path.exists(path):
        return default.copy()
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            merged = default.copy()
            merged.update(data)
            return merged
    except Exception:
        pass
    return default.copy()


def _write_json(path, data, immutable=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    _set_immutable(path, False)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, sort_keys=True)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    if immutable:
        _set_immutable(path, True)


def audit_log(event, details="", state_dir=None, now=None):
    """Append a timestamped line to root-owned audit.log."""
    ts = now if now is not None else time.time()
    iso = datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
    path = os.path.join(_state_dir(state_dir), "audit.log")
    try:
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"[{iso}] {event}: {details}\n")
        os.chmod(path, 0o600)
    except OSError:
        pass


# =============================================================================
# SERVICE LOCKOUT + DAILY QUOTA + COOLDOWN (Facebook / Reddit)
# =============================================================================

def _service_path(service, state_dir=None):
    return os.path.join(_state_dir(state_dir), f"{service}_lockout.json")


def _today_str(now=None):
    ts = now if now is not None else time.time()
    return datetime.date.fromtimestamp(ts).isoformat()


def _load_service(service, state_dir=None, now=None):
    default = {
        "attempts_left": MAX_ATTEMPTS,
        "lockout_until": 0,
        "quota_date": _today_str(now),
        "unlocks_today": 0,
        "last_unlock_end": 0,
    }
    st = _read_json(_service_path(service, state_dir), default)
    today = _today_str(now)
    if st.get("quota_date") != today:
        st["quota_date"] = today
        st["unlocks_today"] = 0
    return st


def check_access_eligibility(service, state_dir=None, now=None):
    """Returns (allowed: bool, reason: str, wait_minutes: int)."""
    ts = now if now is not None else time.time()
    st = _load_service(service, state_dir, now=ts)

    lockout_until = float(st.get("lockout_until", 0))
    if lockout_until > ts:
        rem = int((lockout_until - ts) // 60) + 1
        return False, "LOCKOUT", rem
    if lockout_until != 0 and lockout_until <= ts:
        st["attempts_left"] = MAX_ATTEMPTS
        st["lockout_until"] = 0
        _write_json(_service_path(service, state_dir), st)

    if int(st.get("unlocks_today", 0)) >= DAILY_MAX_UNLOCKS:
        return False, "DAILY_QUOTA", 0

    last_end = float(st.get("last_unlock_end", 0))
    cooldown_until = last_end + COOLDOWN_SECONDS
    if last_end > 0 and cooldown_until > ts:
        rem = int((cooldown_until - ts) // 60) + 1
        return False, "COOLDOWN", rem

    return True, "OK", 0


def check_lockout(service, state_dir=None, now=None):
    ok, reason, rem = check_access_eligibility(service, state_dir=state_dir, now=now)
    return (not ok and reason == "LOCKOUT"), (rem if reason == "LOCKOUT" else 0)


def get_attempts_left(service, state_dir=None, now=None):
    return int(_load_service(service, state_dir, now=now).get("attempts_left", MAX_ATTEMPTS))


def get_quota_status(service, state_dir=None, now=None):
    st = _load_service(service, state_dir, now=now)
    return int(st.get("unlocks_today", 0)), DAILY_MAX_UNLOCKS


def record_failure(service, state_dir=None, now=None):
    ts = now if now is not None else time.time()
    st = _load_service(service, state_dir, now=ts)
    attempts = int(st.get("attempts_left", MAX_ATTEMPTS)) - 1
    if attempts <= 0:
        st["attempts_left"] = 0
        st["lockout_until"] = ts + LOCKOUT_SECONDS
        _write_json(_service_path(service, state_dir), st)
        audit_log("CHALLENGE_LOCKOUT", f"{service} locked for 30m after 3 failures", state_dir, now=ts)
        return 0, True
    st["attempts_left"] = attempts
    _write_json(_service_path(service, state_dir), st)
    audit_log("CHALLENGE_FAIL", f"{service} failed ({attempts} attempts left)", state_dir, now=ts)
    return attempts, False


def record_success(service, duration_seconds=14 * 60, state_dir=None, now=None):
    ts = now if now is not None else time.time()
    st = _load_service(service, state_dir, now=ts)
    st["attempts_left"] = MAX_ATTEMPTS
    st["lockout_until"] = 0
    st["unlocks_today"] = int(st.get("unlocks_today", 0)) + 1
    st["last_unlock_end"] = ts + duration_seconds
    _write_json(_service_path(service, state_dir), st)
    audit_log(
        "CHALLENGE_SUCCESS",
        f"{service} unlocked for {duration_seconds // 60}m (today {st['unlocks_today']}/{DAILY_MAX_UNLOCKS})",
        state_dir,
        now=ts,
    )


# =============================================================================
# COMMITMENT LOCK + GUARDIAN PASSPHRASE + 24H UNINSTALL GATE + SLEEP CURFEW (M5)
# =============================================================================

def _commitment_path(state_dir=None):
    return os.path.join(_state_dir(state_dir), "commitment.json")


def load_commitment(state_dir=None):
    default = {
        "exam_lock_until": None,
        "guardian_salt": None,
        "guardian_hash": None,
        "uninstall_requested_at": 0,
        "created_at": 0,
        "curfew_enabled": True,
        "curfew_start": "01:00",
        "curfew_end": "05:30",
    }
    return _read_json(_commitment_path(state_dir), default)


def save_commitment(data, state_dir=None):
    _write_json(_commitment_path(state_dir), data, immutable=True)


def set_exam_lock(until_date_str, state_dir=None, now=None):
    ts = now if now is not None else time.time()
    target = datetime.date.fromisoformat(until_date_str)
    today = datetime.date.fromtimestamp(ts)
    if target < today:
        raise ValueError(f"Lock date {until_date_str} is in the past.")
    c = load_commitment(state_dir)
    current = c.get("exam_lock_until")
    if current:
        cur_date = datetime.date.fromisoformat(current)
        if cur_date >= today and target < cur_date:
            raise ValueError(
                f"Cannot shorten active Exam Commitment Lock ({current} -> {until_date_str}). "
                "You can only extend it, or unlock with the Guardian Passphrase."
            )
    c["exam_lock_until"] = until_date_str
    if not c.get("created_at"):
        c["created_at"] = int(ts)
    save_commitment(c, state_dir)
    audit_log("EXAM_LOCK_SET", f"Locked until {until_date_str}", state_dir, now=ts)
    return c


def set_guardian_passphrase(passphrase, state_dir=None, now=None):
    if not passphrase or len(passphrase.strip()) < 6:
        raise ValueError("Guardian passphrase must be at least 6 characters.")
    ts = now if now is not None else time.time()
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", passphrase.encode("utf-8"), bytes.fromhex(salt), PBKDF2_ITERATIONS)
    c = load_commitment(state_dir)
    c["guardian_salt"] = salt
    c["guardian_hash"] = dk.hex()
    if not c.get("created_at"):
        c["created_at"] = int(ts)
    save_commitment(c, state_dir)
    audit_log("GUARDIAN_PASS_SET", "Guardian emergency passphrase configured", state_dir, now=ts)
    return True


def has_guardian_passphrase(state_dir=None):
    c = load_commitment(state_dir)
    return bool(c.get("guardian_salt") and c.get("guardian_hash"))


def verify_guardian_passphrase(passphrase, state_dir=None):
    c = load_commitment(state_dir)
    salt = c.get("guardian_salt")
    expected = c.get("guardian_hash")
    if not salt or not expected or not passphrase:
        return False
    dk = hashlib.pbkdf2_hmac("sha256", passphrase.encode("utf-8"), bytes.fromhex(salt), PBKDF2_ITERATIONS)
    return hmac.compare_digest(dk.hex(), expected)


def _parse_hhmm(hhmm):
    parts = str(hhmm).strip().split(":")
    if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit():
        raise ValueError(f"Invalid time format '{hhmm}' (expected HH:MM)")
    h, m = int(parts[0]), int(parts[1])
    if not (0 <= h <= 23 and 0 <= m <= 59):
        raise ValueError(f"Invalid clock time '{hhmm}'")
    return h * 60 + m


def set_curfew(start_hhmm=None, end_hhmm=None, enabled=True, state_dir=None, now=None):
    c = load_commitment(state_dir)
    if enabled:
        if start_hhmm is not None:
            _parse_hhmm(start_hhmm)
            c["curfew_start"] = start_hhmm
        if end_hhmm is not None:
            _parse_hhmm(end_hhmm)
            c["curfew_end"] = end_hhmm
    c["curfew_enabled"] = bool(enabled)
    save_commitment(c, state_dir)
    desc = f"{c['curfew_start']}..{c['curfew_end']}" if enabled else "OFF"
    audit_log("CURFEW_UPDATED", desc, state_dir, now=now)
    return c


def is_in_curfew(now=None, start_hhmm="01:00", end_hhmm="05:30", enabled=True):
    """Pure curfew checker supporting overnight wrap-around (e.g. 23:30..05:30 or 01:00..05:30)."""
    if not enabled:
        return False
    ts = now if now is not None else time.time()
    dt = datetime.datetime.fromtimestamp(ts)
    cur = dt.hour * 60 + dt.minute
    start = _parse_hhmm(start_hhmm)
    end = _parse_hhmm(end_hhmm)
    if start == end:
        return False
    if start < end:
        return start <= cur < end
    # Wraps across midnight (e.g. 23:30 -> 05:30)
    return cur >= start or cur < end


def check_curfew_active(state_dir=None, now=None):
    c = load_commitment(state_dir)
    return is_in_curfew(
        now=now,
        start_hhmm=c.get("curfew_start", "01:00"),
        end_hhmm=c.get("curfew_end", "05:30"),
        enabled=bool(c.get("curfew_enabled", True)),
    )


def request_uninstall(state_dir=None, now=None):
    ts = now if now is not None else time.time()
    c = load_commitment(state_dir)
    c["uninstall_requested_at"] = int(ts)
    save_commitment(c, state_dir)
    audit_log("UNINSTALL_REQUESTED", "24-hour cooling-off timer started", state_dir, now=ts)
    return int(ts) + UNINSTALL_WAIT_SECONDS


def cancel_uninstall(state_dir=None, now=None):
    ts = now if now is not None else time.time()
    c = load_commitment(state_dir)
    c["uninstall_requested_at"] = 0
    save_commitment(c, state_dir)
    audit_log("UNINSTALL_CANCELLED", "Uninstall request cancelled", state_dir, now=ts)


def evaluate_uninstall_gate(guardian_passphrase=None, state_dir=None, now=None):
    ts = now if now is not None else time.time()
    c = load_commitment(state_dir)

    if guardian_passphrase is not None:
        if has_guardian_passphrase(state_dir) and verify_guardian_passphrase(guardian_passphrase, state_dir):
            audit_log("UNINSTALL_GUARDIAN_OVERRIDE", "Valid guardian passphrase accepted", state_dir, now=ts)
            return True, "GUARDIAN_OVERRIDE", "Guardian emergency passphrase verified."
        if guardian_passphrase != "":
            audit_log("UNINSTALL_GUARDIAN_FAIL", "Invalid guardian passphrase entered", state_dir, now=ts)
            return False, "BAD_PASSPHRASE", "Incorrect Guardian Passphrase."

    lock_str = c.get("exam_lock_until")
    if lock_str:
        today = datetime.date.fromtimestamp(ts)
        lock_date = datetime.date.fromisoformat(lock_str)
        if today <= lock_date:
            days_left = (lock_date - today).days + 1
            hint = (
                "Only your Guardian Passphrase can override an active Exam Commitment Lock."
                if has_guardian_passphrase(state_dir)
                else "No Guardian Passphrase is set — this Exam Lock cannot be bypassed early."
            )
            return (
                False,
                "EXAM_LOCK_ACTIVE",
                f"Exam Commitment Lock is active through {lock_str} ({days_left} day(s) remaining). {hint}",
            )

    req_at = int(c.get("uninstall_requested_at") or 0)
    if req_at <= 0:
        return (
            False,
            "NO_REQUEST",
            "Uninstall requires a mandatory 24-hour cooling-off period. "
            "Run 'study-lock request-uninstall' and come back in 24 hours.",
        )

    elapsed = ts - req_at
    if elapsed < UNINSTALL_WAIT_SECONDS:
        rem_sec = int(UNINSTALL_WAIT_SECONDS - elapsed)
        hrs, rem = divmod(rem_sec, 3600)
        return (
            False,
            "COOLDOWN_PENDING",
            f"24-hour cooling-off period still active: {hrs}h {rem // 60}m remaining.",
        )

    if elapsed > (UNINSTALL_WAIT_SECONDS + UNINSTALL_WINDOW_SECONDS):
        return (
            False,
            "WINDOW_EXPIRED",
            "Your 12-hour uninstall window expired (>36h since request). Request again if genuinely needed.",
        )

    return True, "COOLDOWN_READY", "24-hour cooling-off period satisfied."


# =============================================================================
# FOCUS SPRINT STATS (M4)
# =============================================================================

def _focus_stats_path(state_dir=None):
    return os.path.join(_state_dir(state_dir), "focus_stats.json")


def record_focus_sprint(minutes, state_dir=None, now=None):
    ts = now if now is not None else time.time()
    today = _today_str(ts)
    st = _read_json(_focus_stats_path(state_dir), {"days": {}, "total_minutes": 0, "total_sprints": 0})
    days = st.setdefault("days", {})
    day_rec = days.get(today, {"minutes": 0, "sprints": 0})
    day_rec["minutes"] = int(day_rec.get("minutes", 0)) + int(minutes)
    day_rec["sprints"] = int(day_rec.get("sprints", 0)) + 1
    days[today] = day_rec
    st["total_minutes"] = int(st.get("total_minutes", 0)) + int(minutes)
    st["total_sprints"] = int(st.get("total_sprints", 0)) + 1
    _write_json(_focus_stats_path(state_dir), st)
    audit_log("SPRINT_COMPLETE", f"Completed {minutes}m Nuclear Exam Sprint", state_dir, now=ts)
    return st


def get_focus_stats(state_dir=None):
    return _read_json(_focus_stats_path(state_dir), {"days": {}, "total_minutes": 0, "total_sprints": 0})


# =============================================================================
# SHA-256 ANTI-TAMPER INTEGRITY SEAL + GOLDEN BACKUPS (M6)
# =============================================================================

def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _integrity_path(state_dir=None):
    return os.path.join(_state_dir(state_dir), "integrity.json")


def _golden_dir(state_dir=None):
    d = os.path.join(_state_dir(state_dir), "golden")
    os.makedirs(d, exist_ok=True)
    return d


def seal_files(file_paths, state_dir=None, now=None):
    """Snapshot SHA-256 hashes + root-only golden copies of critical files."""
    gdir = _golden_dir(state_dir)
    entries = {}
    for p in file_paths:
        if not os.path.isfile(p):
            continue
        digest = _sha256_file(p)
        key = hashlib.sha256(p.encode("utf-8")).hexdigest()[:16]
        golden_copy = os.path.join(gdir, key)
        shutil.copy2(p, golden_copy)
        try:
            os.chmod(golden_copy, 0o600)
        except OSError:
            pass
        entries[p] = {"sha256": digest, "golden": golden_copy, "mode": os.stat(p).st_mode & 0o777}
    _write_json(_integrity_path(state_dir), {"files": entries}, immutable=True)
    audit_log("INTEGRITY_SEALED", f"Sealed {len(entries)} critical files", state_dir, now=now)
    return entries


def verify_and_heal_sealed_files(state_dir=None, now=None):
    """Compare live files against sealed SHA-256 hashes; restore tampered files from golden copies."""
    manifest = _read_json(_integrity_path(state_dir), {"files": {}})
    repaired = []
    for path, meta in manifest.get("files", {}).items():
        expected = meta.get("sha256")
        golden = meta.get("golden")
        mode = meta.get("mode", 0o644)
        needs_restore = (not os.path.isfile(path)) or (_sha256_file(path) != expected)
        if needs_restore and golden and os.path.isfile(golden):
            try:
                _set_immutable(path, False)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                shutil.copy2(golden, path)
                os.chmod(path, mode)
                repaired.append(path)
            except OSError:
                pass
    if repaired:
        audit_log("TAMPER_ALERT", f"Restored {len(repaired)} tampered file(s): {', '.join(repaired)}", state_dir, now=now)
    return repaired


# =============================================================================
# 7-DAY DISCIPLINE & ACCOUNTABILITY REPORT (M6)
# =============================================================================

def build_discipline_report(state_dir=None, now=None):
    ts = now if now is not None else time.time()
    today = datetime.date.fromtimestamp(ts)
    fstats = get_focus_stats(state_dir)
    days_map = fstats.get("days", {})

    last7_mins = 0
    last7_sprints = 0
    daily_rows = []
    for offset in range(6, -1, -1):
        d = (today - datetime.timedelta(days=offset)).isoformat()
        rec = days_map.get(d, {"minutes": 0, "sprints": 0})
        m, sp = int(rec.get("minutes", 0)), int(rec.get("sprints", 0))
        last7_mins += m
        last7_sprints += sp
        daily_rows.append((d, m, sp))

    audit_path = os.path.join(_state_dir(state_dir), "audit.log")
    cutoff = (today - datetime.timedelta(days=6)).isoformat()
    counts = {"TAMPER": 0, "UNINSTALL": 0, "APP_BLOCKED": 0, "UNLOCKS": 0, "FAILS": 0}
    if os.path.isfile(audit_path):
        with open(audit_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                if len(line) < 12 or line[1:11] < cutoff:
                    continue
                if "TAMPER_" in line:
                    counts["TAMPER"] += 1
                elif "UNINSTALL_REQUESTED" in line or "UNINSTALL_GUARDIAN_FAIL" in line or "UNINSTALL_MATH_FAIL" in line:
                    counts["UNINSTALL"] += 1
                elif "APP_BLOCKED" in line:
                    counts["APP_BLOCKED"] += 1
                elif "CHALLENGE_SUCCESS" in line:
                    counts["UNLOCKS"] += 1
                elif "CHALLENGE_FAIL" in line or "CHALLENGE_LOCKOUT" in line:
                    counts["FAILS"] += 1

    c = load_commitment(state_dir)
    lines = [
        "=" * 64,
        "   UBUNTU-FOR-STUDY v3.0 — 7-DAY DISCIPLINE SCORECARD",
        "=" * 64,
        f"  Exam Commitment Lock : {c.get('exam_lock_until') or 'Not set'}",
        f"  Sleep Curfew         : {c.get('curfew_start')}–{c.get('curfew_end') if c.get('curfew_enabled') else 'OFF'}",
        f"  7-Day Focus Sprints  : {last7_sprints} sprint(s) ({last7_mins} min = {last7_mins / 60:.1f} hrs)",
        f"  Lifetime Deep Focus  : {fstats.get('total_sprints', 0)} sprints ({fstats.get('total_minutes', 0)} min)",
        "-" * 64,
        "  Daily Focus Breakdown (last 7 days):",
    ]
    for d, m, sp in daily_rows:
        bar = "█" * min(24, m // 10)
        lines.append(f"    {d}  {m:3d} min ({sp} sprints)  {bar}")
    lines.extend([
        "-" * 64,
        f"  7-Day Unlocks Used   : {counts['UNLOCKS']}  (failed attempts: {counts['FAILS']})",
        f"  Rogue Apps Blocked   : {counts['APP_BLOCKED']}",
        f"  Uninstall Attempts   : {counts['UNINSTALL']}",
        f"  Tamper Self-Heals    : {counts['TAMPER']}",
        "=" * 64,
    ])
    return "\n".join(lines)
