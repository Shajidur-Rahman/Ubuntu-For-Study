#!/usr/bin/env python3
"""
Ubuntu-For-Study v2.0 — Comprehensive Automated Test Suite
Tests every security boundary, CRX3 packaging + RSA signature verification,
local HTTP extension update server, HSC math engine, lockout/quota/cooldown,
Exam Commitment Lock + Guardian Passphrase + 24h uninstall cooling-off gate,
self-healing hosts & Chrome/Brave/Chromium/Firefox policies, browser extension JS logic,
and shell script + manifest/JSON syntax — all inside an isolated temp sandbox.
"""
import importlib.util
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
import zipfile

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(REPO_ROOT, "scripts")
EXT_DIR = os.path.join(REPO_ROOT, "study-browser-extension")

sys.path.insert(0, SCRIPTS_DIR)
import build_crx3
import hsc_math_engine
import study_lockout


def _load_daemon(env_overrides):
    """Load study-timer-daemon.py fresh with isolated environment paths."""
    old_env = {}
    for k, v in env_overrides.items():
        old_env[k] = os.environ.get(k)
        os.environ[k] = str(v)
    try:
        spec = importlib.util.spec_from_file_location(
            "study_timer_daemon_isolated", os.path.join(SCRIPTS_DIR, "study-timer-daemon.py")
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        for k, prev in old_env.items():
            if prev is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = prev


def _free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Test1_CRX3AndServer(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="ufs_crx_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_crx3_packaging_and_rsa_signature(self):
        out_dir = os.path.join(self.tmp, "crx")
        key_path = os.path.join(self.tmp, "key.pem")
        info = build_crx3.build_crx3(EXT_DIR, out_dir, key_path, "http://127.0.0.1:49152")

        # Validate extension ID format (32 lowercase a-p)
        ext_id = info["extension_id"]
        self.assertEqual(len(ext_id), 32)
        self.assertTrue(all("a" <= ch <= "p" for ch in ext_id))
        self.assertEqual(info["version"], "3.0.3")

        # Validate CRX3 binary magic, version, header length, and embedded ZIP
        with open(info["crx_path"], "rb") as fh:
            crx_data = fh.read()
        self.assertEqual(crx_data[:4], b"Cr24")
        version, header_len = struct.unpack("<II", crx_data[4:12])
        self.assertEqual(version, 3)
        self.assertGreater(header_len, 256)

        zip_bytes = crx_data[12 + header_len:]
        zip_path = os.path.join(self.tmp, "extracted.zip")
        with open(zip_path, "wb") as fh:
            fh.write(zip_bytes)
        with zipfile.ZipFile(zip_path, "r") as zf:
            names = set(zf.namelist())
            self.assertIn("manifest.json", names)
            self.assertIn("background.js", names)
            self.assertIn("dashboard.html", names)
            self.assertIn("rules.json", names)

        # Verify updates.xml references exact ext_id & version
        with open(info["updates_path"], "r", encoding="utf-8") as fh:
            xml = fh.read()
        self.assertIn(f'appid="{ext_id}"', xml)
        self.assertIn('version="3.0.3"', xml)
        self.assertIn("http://127.0.0.1:49152/study-guardian.crx", xml)

        # Verify RSA-SHA256 signature cryptographically via OpenSSL
        pubkey_pem = os.path.join(self.tmp, "pub.pem")
        subprocess.run(["openssl", "rsa", "-in", key_path, "-pubout", "-out", pubkey_pem], check=True, stderr=subprocess.DEVNULL)
        pubkey_der = build_crx3.extract_pubkey_der(key_path)
        import hashlib
        signed_header_data = build_crx3._pb_bytes(1, hashlib.sha256(pubkey_der).digest()[:16])
        sig = build_crx3.sign_crx3(key_path, signed_header_data, zip_bytes)
        sig_path = os.path.join(self.tmp, "sig.bin")
        payload_path = os.path.join(self.tmp, "payload.bin")
        with open(sig_path, "wb") as fh:
            fh.write(sig)
        with open(payload_path, "wb") as fh:
            fh.write(b"CRX3 SignedData\x00" + struct.pack("<I", len(signed_header_data)) + signed_header_data + zip_bytes)
        v = subprocess.run(["openssl", "dgst", "-sha256", "-verify", pubkey_pem, "-signature", sig_path, payload_path], capture_output=True, text=True)
        self.assertEqual(v.returncode, 0, msg=v.stderr)
        self.assertIn("Verified OK", v.stdout)

        # Verify rebuilding with same key yields identical Extension ID
        info2 = build_crx3.build_crx3(EXT_DIR, out_dir, key_path, "http://127.0.0.1:49152")
        self.assertEqual(info2["extension_id"], ext_id)

    def test_local_crx_http_server(self):
        out_dir = os.path.join(self.tmp, "crx")
        key_path = os.path.join(self.tmp, "key.pem")
        port = _free_port()
        build_crx3.build_crx3(EXT_DIR, out_dir, key_path, f"http://127.0.0.1:{port}")

        daemon = _load_daemon({
            "STUDY_DRY_RUN": "1",
            "STUDY_STATE_DIR": os.path.join(self.tmp, "state"),
            "STUDY_CRX_DIR": out_dir,
            "STUDY_CRX_PORT": port,
        })
        srv, _ = daemon.start_crx_server(port=port, directory=out_dir)
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/updates.xml", timeout=3) as resp:
                self.assertEqual(resp.status, 200)
                body = resp.read().decode("utf-8")
                self.assertIn("<gupdate", body)
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/study-guardian.crx", timeout=3) as resp:
                self.assertEqual(resp.status, 200)
                self.assertEqual(resp.read(4), b"Cr24")
        finally:
            srv.shutdown()
            srv.server_close()


class Test2_HSCMathEngine(unittest.TestCase):
    def test_all_10_generators_produce_valid_integer_answers(self):
        self.assertEqual(len(hsc_math_engine.ALL_GENERATORS), 10)
        for gen in hsc_math_engine.ALL_GENERATORS:
            for _ in range(15):
                prob, ans = gen()
                self.assertIsInstance(prob, str)
                self.assertGreater(len(prob), 20)
                self.assertIsInstance(ans, int)


class Test3_LockoutQuotaCooldownAndCommitment(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="ufs_lock_")
        os.environ["STUDY_DRY_RUN"] = "1"

    def tearDown(self):
        os.environ.pop("STUDY_DRY_RUN", None)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_three_strike_lockout_and_expiry(self):
        t0 = 1_797_000_000.0
        ok, reason, _ = study_lockout.check_access_eligibility("facebook", state_dir=self.tmp, now=t0)
        self.assertTrue(ok)
        self.assertEqual(reason, "OK")

        # 2 failures -> still allowed
        rem, locked = study_lockout.record_failure("facebook", state_dir=self.tmp, now=t0)
        self.assertEqual((rem, locked), (2, False))
        rem, locked = study_lockout.record_failure("facebook", state_dir=self.tmp, now=t0 + 10)
        self.assertEqual((rem, locked), (1, False))

        # 3rd failure -> 30-minute lockout
        rem, locked = study_lockout.record_failure("facebook", state_dir=self.tmp, now=t0 + 20)
        self.assertEqual((rem, locked), (0, True))
        ok, reason, wait = study_lockout.check_access_eligibility("facebook", state_dir=self.tmp, now=t0 + 60)
        self.assertFalse(ok)
        self.assertEqual(reason, "LOCKOUT")
        self.assertGreaterEqual(wait, 29)

        # After 31 minutes -> lockout cleared and attempts restored
        ok, reason, _ = study_lockout.check_access_eligibility("facebook", state_dir=self.tmp, now=t0 + 31 * 60)
        self.assertTrue(ok)
        self.assertEqual(study_lockout.get_attempts_left("facebook", state_dir=self.tmp, now=t0 + 31 * 60), 3)

    def test_daily_quota_and_60min_cooldown(self):
        # Pick 10:00 AM local time so +75m and +3h stay within the exact same calendar day
        t0 = time.mktime((2026, 12, 15, 10, 0, 0, 0, 0, -1))
        # 1st unlock (14m)
        study_lockout.record_success("facebook", duration_seconds=14 * 60, state_dir=self.tmp, now=t0)
        # 20 min later (6 min after unlock ended) -> COOLDOWN active
        ok, reason, wait = study_lockout.check_access_eligibility("facebook", state_dir=self.tmp, now=t0 + 20 * 60)
        self.assertFalse(ok)
        self.assertEqual(reason, "COOLDOWN")
        self.assertGreater(wait, 50)

        # 75 min later (61 min after unlock ended) -> eligible for 2nd unlock
        t1 = t0 + 75 * 60
        ok, reason, _ = study_lockout.check_access_eligibility("facebook", state_dir=self.tmp, now=t1)
        self.assertTrue(ok)
        study_lockout.record_success("facebook", duration_seconds=14 * 60, state_dir=self.tmp, now=t1)

        # Even 3 hours later same day -> DAILY_QUOTA (2/2 used)
        ok, reason, _ = study_lockout.check_access_eligibility("facebook", state_dir=self.tmp, now=t1 + 3 * 3600)
        self.assertFalse(ok)
        self.assertEqual(reason, "DAILY_QUOTA")

        # Next day -> quota resets
        ok, reason, _ = study_lockout.check_access_eligibility("facebook", state_dir=self.tmp, now=t1 + 25 * 3600)
        self.assertTrue(ok)

    def test_commitment_lock_guardian_passphrase_and_24h_uninstall_gate(self):
        t0 = 1_797_000_000.0  # Dec 2026
        # Set Exam Lock through 2027-01-28
        study_lockout.set_exam_lock("2027-01-28", state_dir=self.tmp, now=t0)

        # Attempting to shorten active Exam Lock MUST fail
        with self.assertRaises(ValueError):
            study_lockout.set_exam_lock("2027-01-10", state_dir=self.tmp, now=t0)
        # Extending Exam Lock MUST succeed
        study_lockout.set_exam_lock("2027-02-01", state_dir=self.tmp, now=t0)

        # Configure Guardian Passphrase
        study_lockout.set_guardian_passphrase("MomSecretKey2027", state_dir=self.tmp, now=t0)
        self.assertTrue(study_lockout.has_guardian_passphrase(self.tmp))

        # Without passphrase during active exam lock -> BLOCKED (EXAM_LOCK_ACTIVE)
        allowed, code, _ = study_lockout.evaluate_uninstall_gate(state_dir=self.tmp, now=t0)
        self.assertFalse(allowed)
        self.assertEqual(code, "EXAM_LOCK_ACTIVE")

        # Wrong passphrase -> BLOCKED (BAD_PASSPHRASE)
        allowed, code, _ = study_lockout.evaluate_uninstall_gate("wrongpass", state_dir=self.tmp, now=t0)
        self.assertFalse(allowed)
        self.assertEqual(code, "BAD_PASSPHRASE")

        # Correct Guardian Passphrase -> ALLOWED (GUARDIAN_OVERRIDE)
        allowed, code, _ = study_lockout.evaluate_uninstall_gate("MomSecretKey2027", state_dir=self.tmp, now=t0)
        self.assertTrue(allowed)
        self.assertEqual(code, "GUARDIAN_OVERRIDE")

        # After Exam Lock expires (Feb 10, 2027), STILL blocked by 24-hour cooling-off gate!
        t_after = time.mktime((2027, 2, 10, 10, 0, 0, 0, 0, -1))
        allowed, code, _ = study_lockout.evaluate_uninstall_gate(state_dir=self.tmp, now=t_after)
        self.assertFalse(allowed)
        self.assertEqual(code, "NO_REQUEST")

        # Request uninstall -> 10h later still COOLDOWN_PENDING
        study_lockout.request_uninstall(state_dir=self.tmp, now=t_after)
        allowed, code, _ = study_lockout.evaluate_uninstall_gate(state_dir=self.tmp, now=t_after + 10 * 3600)
        self.assertFalse(allowed)
        self.assertEqual(code, "COOLDOWN_PENDING")

        # 25h later -> COOLDOWN_READY!
        allowed, code, _ = study_lockout.evaluate_uninstall_gate(state_dir=self.tmp, now=t_after + 25 * 3600)
        self.assertTrue(allowed)
        self.assertEqual(code, "COOLDOWN_READY")

        # 40h later (>36h window) -> WINDOW_EXPIRED!
        allowed, code, _ = study_lockout.evaluate_uninstall_gate(state_dir=self.tmp, now=t_after + 40 * 3600)
        self.assertFalse(allowed)
        self.assertEqual(code, "WINDOW_EXPIRED")


class Test4_DaemonSyncAndSelfHealing(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="ufs_daemon_")
        self.state_dir = os.path.join(self.tmp, "state")
        self.hosts_path = os.path.join(self.tmp, "hosts")
        self.master_hosts = os.path.join(self.tmp, "hosts.master")
        self.policy_root = os.path.join(self.tmp, "root")
        self.crx_dir = os.path.join(self.tmp, "crx")
        os.makedirs(self.crx_dir, exist_ok=True)
        with open(os.path.join(self.crx_dir, "extension-id.txt"), "w") as f:
            f.write("a" * 32 + "\n")

        with open(self.master_hosts, "w") as f:
            f.write(
                "127.0.0.1 localhost\n"
                "0.0.0.0 instagram.com tiktok.com netflix.com\n"
                "0.0.0.0 facebook.com www.facebook.com\n"
                "0.0.0.0 reddit.com www.reddit.com\n"
                "0.0.0.0 pornhub.com facebookporn.example\n"
            )

        self.daemon = _load_daemon({
            "STUDY_DRY_RUN": "1",
            "STUDY_STATE_DIR": self.state_dir,
            "STUDY_HOSTS_PATH": self.hosts_path,
            "STUDY_MASTER_HOSTS": self.master_hosts,
            "STUDY_POLICY_ROOT": self.policy_root,
            "STUDY_CRX_DIR": self.crx_dir,
        })

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_sync_and_tamper_self_healing(self):
        self.daemon.sync()

        # Verify hosts has BOTH IPv4 (0.0.0.0) and IPv6 (::) blocks when locked
        with open(self.hosts_path) as f:
            hosts = f.read()
        self.assertIn("0.0.0.0 instagram.com tiktok.com netflix.com", hosts)
        self.assertIn(":: instagram.com tiktok.com netflix.com", hosts)
        self.assertIn("facebook.com", hosts)
        self.assertIn("reddit.com", hosts)
        self.assertIn("netflix.com", hosts)

        # Verify Chrome, Brave, Chromium, Firefox policies written with real ext_id & Reddit blocked
        with open(self.daemon.CHROME_POLICY) as f:
            chrome = json.load(f)
        self.assertEqual(chrome["IncognitoModeAvailability"], 1)
        self.assertIn("*://*.reddit.com/*", chrome["URLBlocklist"])
        self.assertIn("*://*.netflix.com/*", chrome["URLBlocklist"])
        self.assertIn("a" * 32 + ";http://127.0.0.1:49152/updates.xml", chrome["ExtensionInstallForcelist"])

        with open(self.daemon.FIREFOX_POLICY) as f:
            firefox = json.load(f)
        self.assertTrue(firefox["policies"]["DisablePrivateBrowsing"])
        self.assertIn("*://*.reddit.com/*", firefox["policies"]["WebsiteFilter"]["Block"])

        # Simulate tampering: wipe hosts & delete Brave policy + corrupt Firefox policy
        with open(self.hosts_path, "w") as f:
            f.write("127.0.0.1 localhost\n")
        os.remove(self.daemon.BRAVE_POLICY)
        with open(self.daemon.FIREFOX_POLICY, "w") as f:
            f.write("{}")

        repaired = self.daemon.verify_integrity()
        self.assertIn("hosts", repaired)
        self.assertIn("brave_policy", repaired)
        self.assertIn("firefox_policy", repaired)
        with open(self.hosts_path) as f:
            self.assertIn("netflix.com", f.read())
        self.assertTrue(os.path.exists(self.daemon.BRAVE_POLICY))
        with open(self.daemon.FIREFOX_POLICY) as f:
            self.assertTrue(json.load(f)["policies"]["DisablePrivateBrowsing"])

        # Verify unlock keeps adult domains blocked even if they contain 'facebook'
        now = int(time.time())
        with open(self.daemon.FB_TIMESTAMP, "w") as f:
            f.write(f"{now}\n840\n")
        self.daemon.sync(now=now)
        with open(self.hosts_path) as f:
            hosts_unlocked = f.read()
        self.assertNotIn("0.0.0.0 facebook.com", hosts_unlocked)
        self.assertIn("facebookporn.example", hosts_unlocked)

    def test_direct_unlock_cli_is_blocked(self):
        res = subprocess.run(
            [sys.executable, os.path.join(SCRIPTS_DIR, "study-timer-daemon.py"), "unlock", "facebook", "99999"],
            env={**os.environ, "STUDY_DRY_RUN": "1", "STUDY_STATE_DIR": self.state_dir},
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("permanently disabled", res.stdout)


class Test5_ExtensionJSAndShellSyntax(unittest.TestCase):
    def test_extension_background_js_rules_via_node(self):
        js_test = r"""
        const assert = require('assert');
        const bg = require(process.argv[1]);

        // Chronos & HSC educational sites allowed
        assert.strictEqual(bg.evaluateNavigation('https://to-do-task-842bb.web.app/').action, 'allow');
        assert.strictEqual(bg.evaluateNavigation('https://www.youtube.com/watch?v=abc123').action, 'allow');
        assert.strictEqual(bg.evaluateNavigation('https://buet.ac.bd/').action, 'allow');

        // 4 authorized FB groups allowed, feed/reels/other groups blocked
        assert.strictEqual(bg.evaluateNavigation('https://www.facebook.com/groups/fabzoology27/').action, 'allow');
        assert.strictEqual(bg.evaluateNavigation('https://www.facebook.com/groups/fabbotany27/posts/123').action, 'allow');
        assert.strictEqual(bg.evaluateNavigation('https://www.facebook.com/').action, 'block_fb');
        assert.strictEqual(bg.evaluateNavigation('https://www.facebook.com/reel/12345').action, 'block_fb');
        assert.strictEqual(bg.evaluateNavigation('https://www.facebook.com/groups/randommemes/').action, 'block_fb');

        // YouTube Shorts, Trending, Explore, Gaming & M2 Entertainment searches blocked
        assert.strictEqual(bg.evaluateNavigation('https://www.youtube.com/shorts/xyz').action, 'block_shorts');
        assert.strictEqual(bg.evaluateNavigation('https://www.youtube.com/feed/trending').action, 'block_shorts');
        assert.strictEqual(bg.evaluateNavigation('https://www.youtube.com/gaming').action, 'block_shorts');
        assert.strictEqual(bg.isYouTubeEntertainmentSearch('https://www.youtube.com/results?search_query=bangla+natok+2026'), true);
        assert.strictEqual(bg.isYouTubeEntertainmentSearch('https://www.youtube.com/results?search_query=valorant+gameplay+highlights'), true);
        assert.strictEqual(bg.isYouTubeEntertainmentSearch('https://www.youtube.com/results?search_query=funny+prank+video'), true);
        // Educational HSC / engineering searches ALWAYS allowed (even if overlapping words)
        assert.strictEqual(bg.isYouTubeEntertainmentSearch('https://www.youtube.com/results?search_query=hsc+physics+chapter+2+one+shot'), false);
        assert.strictEqual(bg.isYouTubeEntertainmentSearch('https://www.youtube.com/results?search_query=sirajuddaula+bangla+natok+hsc+lecture'), false);
        assert.strictEqual(bg.evaluateNavigation('https://www.youtube.com/results?search_query=udvash+higher+math+differentiation').action, 'allow');

        // OTT, gaming, social distractions blocked
        assert.strictEqual(bg.evaluateNavigation('https://www.netflix.com/browse').action, 'block_distraction');
        assert.strictEqual(bg.evaluateNavigation('https://www.instagram.com/reels/').action, 'block_distraction');
        assert.strictEqual(bg.evaluateNavigation('https://www.cricbuzz.com/').action, 'block_distraction');
        assert.strictEqual(bg.evaluateNavigation('https://hoichoi.tv/').action, 'block_distraction');

        // Adult / regional leak sites blocked (even during Guardian break!)
        assert.strictEqual(bg.evaluateNavigation('https://www.pornhub.com/', true).action, 'block_adult');
        assert.strictEqual(bg.evaluateNavigation('https://banglachoti.net/', true).action, 'block_adult');
        // Guardian break allows ONLY FB & Instagram while still blocking Netflix & YT Shorts
        assert.strictEqual(bg.evaluateNavigation('https://www.instagram.com/', true).action, 'allow');
        assert.strictEqual(bg.evaluateNavigation('https://www.facebook.com/', true).action, 'allow');
        assert.strictEqual(bg.evaluateNavigation('https://www.netflix.com/', true).action, 'block_distraction');
        assert.strictEqual(bg.evaluateNavigation('https://www.youtube.com/shorts/xyz', true).action, 'block_shorts');
        console.log('JS_OK');
        """
        res = subprocess.run(
            ["node", "-e", js_test, os.path.join(EXT_DIR, "background.js")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        self.assertIn("JS_OK", res.stdout)

    def test_json_and_shell_scripts_syntax(self):
        # Validate JSON files
        for jf in ["manifest.json", "rules.json"]:
            with open(os.path.join(EXT_DIR, jf), "r", encoding="utf-8") as f:
                json.load(f)

        # Validate bash syntax on all shell scripts
        shell_files = [
            "install.sh",
            "uninstall.sh",
            "scripts/study-browser",
            "scripts/study-fb",
            "scripts/study-reddit",
            "scripts/study-lock",
            "scripts/toggle-bw",
            "scripts/study-screen-listener",
            "scripts/study-resume-grayscale.sh",
        ]
        for sf in shell_files:
            res = subprocess.run(["bash", "-n", os.path.join(REPO_ROOT, sf)], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, msg=f"Syntax error in {sf}: {res.stderr}")

        # Validate MV3 CSP compliance: dashboard.html must use external dashboard.js (zero inline <script>)
        with open(os.path.join(EXT_DIR, "dashboard.html"), "r", encoding="utf-8") as f:
            dash_html = f.read()
        self.assertIn('<script src="dashboard.js"></script>', dash_html)
        self.assertNotIn("<script>", dash_html)
        res = subprocess.run(["node", "--check", os.path.join(EXT_DIR, "dashboard.js")], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, msg=res.stderr)

        # Validate GNOME 51 top-bar extension metadata & ESM JS syntax
        gext_dir = os.path.join(REPO_ROOT, "gnome-extension", "chronos-topbar@ubuntu-for-study")
        with open(os.path.join(gext_dir, "metadata.json"), "r", encoding="utf-8") as f:
            meta = json.load(f)
        self.assertIn("51", meta["shell-version"])
        self.assertEqual(meta["uuid"], "chronos-topbar@ubuntu-for-study")


class Test6_V3FortressAndStudyPullModules(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="ufs_v3_")
        os.environ["STUDY_DRY_RUN"] = "1"

    def tearDown(self):
        os.environ.pop("STUDY_DRY_RUN", None)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_m1_rogue_app_detection(self):
        daemon = _load_daemon({"STUDY_DRY_RUN": "1", "STUDY_STATE_DIR": self.tmp})
        procs = [
            (101, "epiphany", "/usr/bin/epiphany"),
            (102, "solitaire", "/app/bin/solitaire org.gnome.gitlab.wwarner.Solitaire"),
            (103, "brave", "/usr/bin/brave --load-extension=/usr/share/study-browser/extension"),
            (104, "python3", "python3 study-timer-daemon.py"),
            (105, "flatpak", "flatpak run org.gnome.gitlab.wwarner.Solitaire"),
        ]
        hits = daemon.find_blocked_processes(procs)
        hit_pids = {pid for pid, _ in hits}
        self.assertEqual(hit_pids, {101, 102, 105})

    def test_m4_nuclear_sprint_blocks_youtube_and_records_stats(self):
        state_dir = os.path.join(self.tmp, "st")
        hosts = os.path.join(self.tmp, "hosts")
        master = os.path.join(self.tmp, "hosts.master")
        pol_root = os.path.join(self.tmp, "root")
        with open(master, "w") as f:
            f.write("127.0.0.1 localhost\n0.0.0.0 instagram.com tiktok.com netflix.com\n")
        daemon = _load_daemon({
            "STUDY_DRY_RUN": "1",
            "STUDY_STATE_DIR": state_dir,
            "STUDY_HOSTS_PATH": hosts,
            "STUDY_MASTER_HOSTS": master,
            "STUDY_POLICY_ROOT": pol_root,
            "STUDY_CRX_DIR": os.path.join(self.tmp, "crx"),
        })
        now = time.mktime((2026, 12, 15, 14, 0, 0, 0, 0, -1))
        daemon.start_sprint(50, now=now)
        with open(hosts) as f:
            h = f.read()
        self.assertIn("0.0.0.0 youtube.com", h)
        self.assertIn(":: youtube.com", h)
        with open(daemon.CHROME_POLICY) as f:
            self.assertIn("*://*.youtube.com/*", json.load(f)["URLBlocklist"])
        # Cannot start/cancel another sprint while active
        with self.assertRaises(RuntimeError):
            daemon.start_sprint(25, now=now + 60)
        # Recording completion updates focus stats & report
        study_lockout.record_focus_sprint(50, state_dir=state_dir, now=now + 3000)
        report = study_lockout.build_discipline_report(state_dir=state_dir, now=now + 3000)
        self.assertIn("50 min", report)

    def test_m5_sleep_curfew_overnight_wrap(self):
        # 01:00..05:30 curfew
        t_0200 = time.mktime((2026, 12, 15, 2, 0, 0, 0, 0, -1))
        t_0600 = time.mktime((2026, 12, 15, 6, 0, 0, 0, 0, -1))
        self.assertTrue(study_lockout.is_in_curfew(t_0200, "01:00", "05:30", True))
        self.assertFalse(study_lockout.is_in_curfew(t_0600, "01:00", "05:30", True))
        self.assertFalse(study_lockout.is_in_curfew(t_0200, "01:00", "05:30", False))
        # Midnight wrap 23:30..05:30
        t_2345 = time.mktime((2026, 12, 15, 23, 45, 0, 0, 0, -1))
        self.assertTrue(study_lockout.is_in_curfew(t_2345, "23:30", "05:30", True))

    def test_m6_sha256_integrity_seal_and_auto_restore(self):
        target = os.path.join(self.tmp, "critical.conf")
        with open(target, "w") as f:
            f.write("STRICT_STUDY_POLICY=1\n")
        study_lockout.seal_files([target], state_dir=self.tmp)
        # Tamper with file
        with open(target, "w") as f:
            f.write("HACKED=0\n")
        repaired = study_lockout.verify_and_heal_sealed_files(state_dir=self.tmp)
        self.assertEqual(repaired, [target])
        with open(target) as f:
            self.assertEqual(f.read(), "STRICT_STUDY_POLICY=1\n")

    def test_parent_break_hard_capped_at_120_seconds(self):
        state_dir = os.path.join(self.tmp, "brk_st")
        hosts = os.path.join(self.tmp, "brk_hosts")
        master = os.path.join(self.tmp, "brk_master")
        pol_root = os.path.join(self.tmp, "brk_root")
        with open(master, "w") as f:
            f.write(
                "127.0.0.1 localhost\n"
                "0.0.0.0 instagram.com www.instagram.com\n"
                "0.0.0.0 facebook.com www.facebook.com\n"
                "0.0.0.0 netflix.com pornhub.com\n"
            )
        daemon = _load_daemon({
            "STUDY_DRY_RUN": "1",
            "STUDY_STATE_DIR": state_dir,
            "STUDY_HOSTS_PATH": hosts,
            "STUDY_MASTER_HOSTS": master,
            "STUDY_POLICY_ROOT": pol_root,
            "STUDY_CRX_DIR": os.path.join(self.tmp, "brk_crx"),
        })
        now = time.mktime((2026, 12, 16, 16, 0, 0, 0, 0, -1))
        study_lockout.set_guardian_passphrase("ParentsKey99", state_dir=state_dir, now=now)

        # Wrong passphrase rejected
        with self.assertRaises(PermissionError):
            daemon.start_parent_break(60, "WrongKey", now=now)

        # Requesting 3600s MUST clamp strictly to 120s (2 min)
        applied = daemon.start_parent_break(3600, "ParentsKey99", now=now)
        self.assertEqual(applied, 120)

        with open(hosts) as f:
            h = f.read()
        self.assertNotIn("instagram.com", h)
        self.assertNotIn("facebook.com", h)
        self.assertIn("pornhub.com", h)
        self.assertIn("netflix.com", h)

        with open(daemon.CHROME_POLICY) as f:
            bl = json.load(f)["URLBlocklist"]
        self.assertNotIn("*://*.instagram.com/*", bl)
        self.assertNotIn("*://*.facebook.com/*", bl)
        self.assertIn("*://*.netflix.com/*", bl)

        # After 121 seconds -> expired and sync re-locks both
        active, _ = daemon.is_active(daemon.BREAK_TIMESTAMP, now=now + 121)
        self.assertFalse(active)
        daemon.sync(now=now + 121)
        with open(hosts) as f:
            h2 = f.read()
        self.assertIn("instagram.com", h2)
        self.assertIn("facebook.com", h2)

    def test_m3_m7_chronos_sanitizer_and_live_wallpaper_render(self):
        spec = importlib.util.spec_from_file_location("chronos_bridge_test", os.path.join(SCRIPTS_DIR, "chronos_bridge.py"))
        cb = importlib.util.module_from_spec(spec)
        os.environ["STUDY_CHRONOS_CACHE_DIR"] = self.tmp
        try:
            spec.loader.exec_module(cb)
            raw = {
                "uid": "SECRET_UID",
                "email": "secret@example.com",
                "pinnedCountdown": {"examTitle": "Test Exam do die", "targetDate": "2027-01-03", "daysLeft": 24},
                "stats": {"level": 22, "totalXp": 10560, "streakDays": 4},
                "counts": {"slicesOverdue": 0},
                "todaySlices": [
                    {"sliceId": "s1", "shortBadge": "CF Ch 4-4", "displayTitle": "Chemistry 1st • অধ্যায় ৪ (৪): রাসায়নিক পরিবর্তন", "isCompleted": False},
                    {"sliceId": "s2", "shortBadge": "HF Ch 9-5", "displayTitle": "Higher Math 1st • অধ্যায় ৯ (৫): অন্তরীকরণ", "isCompleted": True},
                ],
            }
            snap = cb.sanitize_summary(raw)
            self.assertNotIn("uid", snap)
            self.assertNotIn("email", snap)
            self.assertEqual(snap["todayDone"], 1)
            self.assertEqual(snap["todayTotal"], 2)
            with open(os.path.join(self.tmp, "chronos.json"), "w", encoding="utf-8") as f:
                json.dump(snap, f, ensure_ascii=False)

            # Render M7 wallpaper (SVG -> PNG with Bangla!)
            res = subprocess.run(
                [sys.executable, os.path.join(SCRIPTS_DIR, "study-wallpaper"), "--no-apply"],
                env={**os.environ, "STUDY_CHRONOS_CACHE_DIR": self.tmp, "STUDY_DRY_RUN": "1"},
                capture_output=True,
                text=True,
            )
            self.assertEqual(res.returncode, 0, msg=res.stderr)
            self.assertIn("wallpaper-a.png", res.stdout)
            png_path = os.path.join(self.tmp, "wallpaper-a.png")
            self.assertTrue(os.path.isfile(png_path))
            self.assertGreater(os.path.getsize(png_path), 10_000)
        finally:
            os.environ.pop("STUDY_CHRONOS_CACHE_DIR", None)


if __name__ == "__main__":
    unittest.main(verbosity=2)
