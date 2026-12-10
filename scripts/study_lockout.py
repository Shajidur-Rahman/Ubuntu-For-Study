#!/usr/bin/env python3
"""
Root-Owned Lockout, Daily Quota, Cooldown, Commitment Lock & Guardian Passphrase Engine (v2.0)

All state is stored in root-owned STATE_DIR (default /etc/study-timer, chmod 700),
preventing normal users from wiping lockouts, skipping cooldowns, or bypassing uninstall locks.
"""
import datetime
import hashlib
import hmac
import json
import os
import secrets
import subprocess
import time

DEFAULT_STATE_DIR = os.environ.get("STUDY_STATE_DIR", "/etc/study-timer")
PBKDF2_ITERATIONS = 200_000

MAX_ATTEMPTS = 3
LOCKOUT_SECONDS = 30 * 60          # 30 minutes after 3 failed attempts
DAILY_MAX_UNLOCKS = 2              # Hard cap: max 2 unlocks per service per day
COOLDOWN_SECONDS = 60 * 60         # Minimum 60-minute gap after an unlock ends
UNINSTALL_WAIT_SECONDS = 24 * 3600 # 24-hour cooling-off period
UNINSTALL_WINDOW_SECONDS = 12 * 3600  # 12-hour window after the 24h wait (24h..36h)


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
    """Append a tamper-evident line to root-owned audit.log."""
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
    """
    Returns (allowed: bool, reason: str, wait_minutes: int)
    Checks: 3-strike lockout, daily quota (max 2/day), and 60-min cooldown.
    """
    ts = now if now is not None else time.time()
    st = _load_service(service, state_dir, now=ts)

    # 1. 3-strike lockout check
    lockout_until = float(st.get("lockout_until", 0))
    if lockout_until > ts:
        rem = int((lockout_until - ts) // 60) + 1
        return False, "LOCKOUT", rem
    if lockout_until != 0 and lockout_until <= ts:
        st["attempts_left"] = MAX_ATTEMPTS
        st["lockout_until"] = 0
        _write_json(_service_path(service, state_dir), st)

    # 2. Daily quota check
    if int(st.get("unlocks_today", 0)) >= DAILY_MAX_UNLOCKS:
        return False, "DAILY_QUOTA", 0

    # 3. Cooldown check since last unlock ended
    last_end = float(st.get("last_unlock_end", 0))
    cooldown_until = last_end + COOLDOWN_SECONDS
    if last_end > 0 and cooldown_until > ts:
        rem = int((cooldown_until - ts) // 60) + 1
        return False, "COOLDOWN", rem

    return True, "OK", 0


def check_lockout(service, state_dir=None, now=None):
    """Backwards-compatible helper: returns (is_locked_out, rem_minutes)."""
    ok, reason, rem = check_access_eligibility(service, state_dir=state_dir, now=now)
    return (not ok and reason == "LOCKOUT"), (rem if reason == "LOCKOUT" else 0)


def get_attempts_left(service, state_dir=None, now=None):
    st = _load_service(service, state_dir, now=now)
    return int(st.get("attempts_left", MAX_ATTEMPTS))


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
# COMMITMENT LOCK + GUARDIAN PASSPHRASE + 24-HOUR UNINSTALL COOLING-OFF GATE
# =============================================================================

def _commitment_path(state_dir=None):
    return os.path.join(_state_dir(state_dir), "commitment.json")


def load_commitment(state_dir=None):
    default = {
        "exam_lock_until": None,         # "YYYY-MM-DD" (inclusive)
        "guardian_salt": None,           # hex
        "guardian_hash": None,           # hex PBKDF2-HMAC-SHA256
        "uninstall_requested_at": 0,     # unix timestamp
        "created_at": 0,
    }
    return _read_json(_commitment_path(state_dir), default)


def save_commitment(data, state_dir=None):
    _write_json(_commitment_path(state_dir), data, immutable=True)


def set_exam_lock(until_date_str, state_dir=None, now=None):
    """Set or extend the Exam Commitment Lock (strictly refuses to shorten an active lock)."""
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
    """Hash and store Guardian Passphrase with salted PBKDF2-HMAC-SHA256."""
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


def request_uninstall(state_dir=None, now=None):
    """Initiate a 24-hour cooling-off timer before uninstall is permitted."""
    ts = now if now is not None else time.time()
    c = load_commitment(state_dir)
    # If an exam lock is active, requesting still logs it, though exam lock blocks until date expires
    c["uninstall_requested_at"] = int(ts)
    save_commitment(c, state_dir)
    audit_log("UNINSTALL_REQUESTED", "24-hour cooling-off timer started", state_dir, now=ts)
    return int(ts) + UNINSTALL_WAIT_SECONDS


def cancel_uninstall(state_dir=None, now=None):
    ts = now if now is not None else time.time()
    c = load_commitment(state_dir)
    c["uninstall_requested_at"] = 0
    save_commitment(c, state_dir)
    audit_log("UNINSTALL_CANCELLED", "Uninstall request cancelled (good discipline!)", state_dir, now=ts)


def evaluate_uninstall_gate(guardian_passphrase=None, state_dir=None, now=None):
    """
    Most-restricted uninstall evaluation:
    1. If Guardian Passphrase is set and the provided passphrase matches -> ALLOW (emergency override).
    2. If Exam Commitment Lock is active (today <= exam_lock_until) -> DENY (only Guardian Passphrase overrides).
    3. Otherwise require a valid 24h..36h cooling-off request:
       - If no request -> DENY (must run `study-lock request-uninstall` and wait 24h).
       - If elapsed < 24h -> DENY (show remaining hours/minutes).
       - If elapsed > 36h -> DENY (window expired, must request again).
       - If 24h <= elapsed <= 36h -> ALLOW (caller still enforces oath + 3 HSC math problems).
    Returns (allowed: bool, code: str, message: str)
    """
    ts = now if now is not None else time.time()
    c = load_commitment(state_dir)

    if guardian_passphrase is not None:
        if has_guardian_passphrase(state_dir) and verify_guardian_passphrase(guardian_passphrase, state_dir):
            audit_log("UNINSTALL_GUARDIAN_OVERRIDE", "Valid guardian passphrase accepted", state_dir, now=ts)
            return True, "GUARDIAN_OVERRIDE", "Guardian emergency passphrase verified."
        if guardian_passphrase != "":
            audit_log("UNINSTALL_GUARDIAN_FAIL", "Invalid guardian passphrase entered", state_dir, now=ts)
            return False, "BAD_PASSPHRASE", "Incorrect Guardian Passphrase."

    # Check Exam Commitment Lock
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

    # Check 24-hour cooling-off gate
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
        mins = rem // 60
        return (
            False,
            "COOLDOWN_PENDING",
            f"24-hour cooling-off period still active: {hrs}h {mins}m remaining. "
            "Impulses pass — stay focused!",
        )

    if elapsed > (UNINSTALL_WAIT_SECONDS + UNINSTALL_WINDOW_SECONDS):
        return (
            False,
            "WINDOW_EXPIRED",
            "Your 12-hour uninstall window expired (>36h since request). "
            "Run 'study-lock request-uninstall' again if you still genuinely need to uninstall.",
        )

    return True, "COOLDOWN_READY", "24-hour cooling-off period satisfied."
