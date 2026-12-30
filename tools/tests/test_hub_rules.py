import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "pc-kit"
SCRIPT = PLUGIN / "hooks" / "hub-rules.py"


class HubRulesTests(unittest.TestCase):
    def setUp(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        self.home = tmp / "home"
        self.project = self.home / "repos" / "Proj"
        self.project.mkdir(parents=True)
        self.elsewhere = tmp / "elsewhere"
        self.elsewhere.mkdir()
        # The hook compares the cwd with the user's home folder; point that at the temp folder.
        self.env = {**os.environ, "USERPROFILE": str(self.home), "HOME": str(self.home)}

    def run_hook(self, payload):
        data = payload if isinstance(payload, bytes) else json.dumps(payload).encode("utf-8")
        result = subprocess.run([sys.executable, str(SCRIPT)], input=data, capture_output=True, env=self.env,
                                cwd=self.elsewhere)
        self.assertEqual(0, result.returncode, result.stderr.decode("utf-8", "replace"))
        return result.stdout.decode("utf-8")

    def test_home_session_gets_the_rules_with_real_paths(self):  # Flow
        data = json.loads(self.run_hook({"cwd": str(self.home)}))["hookSpecificOutput"]
        self.assertEqual("SessionStart", data["hookEventName"])
        text = data["additionalContext"]
        self.assertNotIn("{PLUGIN}", text)
        self.assertNotIn("{DEVKIT}", text)
        self.assertNotIn("{SPENDKIT}", text)
        self.assertNotIn("{RULESKIT}", text)
        self.assertIn(PLUGIN.resolve().as_posix() + "/scripts/servers.psd1", text)
        self.assertIn(PLUGIN.resolve().parent.as_posix() + "/dev-kit/bin/dev-kit-records sql", text)
        self.assertIn(PLUGIN.resolve().parent.as_posix() + "/dev-kit/bin/dev-kit-bans add-approved", text)

    def test_rules_carry_the_plugin_version_for_the_update_check(self):  # Rule
        text = json.loads(self.run_hook({"cwd": str(self.home)}))["hookSpecificOutput"]["additionalContext"]
        version = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
        self.assertNotIn("{VERSION}", text)
        self.assertIn(f"pc-kit {version}", text)

    def test_home_cwd_matches_ignoring_case_and_slashes(self):  # Edge
        # Windows reports the folder in any case and slash form.
        for spelled in (str(self.home).upper(), str(self.home).replace("\\", "/") + "/"):
            self.assertIn("SessionStart", self.run_hook({"cwd": spelled}), spelled)

    def test_project_folder_under_home_gets_nothing(self):  # Rule
        # Home is a prefix of every project; only the home folder itself is the hub.
        self.assertEqual("", self.run_hook({"cwd": str(self.project)}))
        self.assertEqual("", self.run_hook({"cwd": str(self.elsewhere)}))

    def test_missing_cwd_falls_back_to_the_process_folder(self):  # Edge
        self.assertEqual("", self.run_hook({"session_id": "x"}))  # the process runs in `elsewhere`

    def test_garbage_input_never_blocks(self):  # Edge
        for data in (b"not json", b"", b"[1, 2]", b'{"cwd": 5}', b"\xff\xfe"):
            self.assertEqual("", self.run_hook(data), data)


class ServiceSessionTests(HubRulesTests):
    """PC Service is a spawn server in the home folder: only its own session gets the rules, not a «+» session."""

    SERVER = "claude.exe remote-control --name 'PC Service' --permission-mode bypassPermissions --spawn same-dir --capacity 4"

    def session(self, pid, cse, at):
        return {"pid": pid, "ppid": 10, "created": at,
                "cmd": f"claude.exe --print --sdk-url https://x/v1/code/sessions/{cse} --session-id {cse} --input-format stream-json"}

    def run_in(self, own_pid, rows, server=None):
        rows = [{"pid": 10, "ppid": 1, "created": "2026-12-11T00:00", "cmd": server or self.SERVER}, *rows,
                {"pid": os.getpid(), "ppid": own_pid, "created": "2026-12-11T01:00", "cmd": "python -m unittest"}]
        f = self.home.parent / "procs.json"
        f.write_text(json.dumps(rows), encoding="utf-8")
        self.env["PC_KIT_TEST_PROCS"] = str(f)
        return self.run_hook({"cwd": str(self.home), "session_id": f"local-{own_pid}"})

    def kept(self):
        return json.loads((self.home / ".claude" / "pc-kit" / "service-session.json").read_text(encoding="utf-8"))["session"]

    def two(self):
        return [self.session(11, "cse_own", "2026-12-11T00:01"), self.session(12, "cse_plus", "2026-12-11T00:05")]

    def test_fresh_server_own_session_gets_rules_and_is_kept(self):  # Flow
        self.assertIn("SessionStart", self.run_in(11, self.two()))
        self.assertEqual("cse_own", self.kept())
        log = (self.home / ".claude" / "pc-kit" / "logs" / "servers.log").read_text(encoding="utf-8")
        self.assertIn("SERVICE-SESSION PC Service cse_own", log)

    def test_plus_session_gets_nothing(self):  # Rule
        self.assertEqual("", self.run_in(12, self.two()))

    def test_kept_session_wins_after_restart_even_if_younger(self):  # Edge
        self.run_in(11, self.two())
        # After a restart the sessions come back in any order; the kept id stays PC Service.
        back = [self.session(13, "cse_plus", "2026-12-11T02:00"), self.session(14, "cse_own", "2026-12-11T02:01")]
        self.assertEqual("", self.run_in(13, back))
        self.assertIn("SessionStart", self.run_in(14, back))
        self.assertEqual("cse_own", self.kept())

    # Owner, 2026-12-30: «Чогось 2 сесії ПК-сервіс.»: after a PC restart the server brought the talk back and opened an empty one.
    def test_spare_session_of_a_server_start_is_noted_and_a_plus_one_never(self):  # Rule
        self.run_in(11, self.two())
        self.run_in(12, self.two())
        self.assertEqual((["cse_plus"], []), (self.state().get("plus"), self.state()["empty"]))
        back = [self.session(13, "cse_own", "2026-12-11T00:00:03"), self.session(14, "cse_spare", "2026-12-11T00:00:04.1234567"),
                self.session(15, "cse_plus", "2026-12-11T00:00:05")]
        for pid in (14, 15, 14):
            self.assertEqual("", self.run_in(pid, back))
        self.assertEqual([("cse_spare", "local-14")], [(x["session"], x["id"]) for x in self.state()["empty"]])
        self.assertGreater(self.state()["empty"][0]["after"], self.state()["empty"][0]["at"])
        self.assertIn("SessionStart", self.run_in(13, back))
        self.assertEqual("cse_own", self.kept())

    def test_gone_kept_session_hands_over_to_the_fresh_one(self):  # Edge
        self.run_in(11, self.two())
        fresh = [self.session(15, "cse_new", "2026-12-12T09:00")]
        self.assertIn("SessionStart", self.run_in(15, fresh))
        self.assertEqual("cse_new", self.kept())

    OWNER = {"type": "user", "origin": {"kind": "human"}, "message": {"content": "Привіт"}}

    def transcript(self, pid, entries):
        folder = self.home / ".claude" / "projects" / "home"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"local-{pid}.jsonl").write_text("\n".join(map(json.dumps, entries)), encoding="utf-8")

    def state(self):
        return json.loads((self.home / ".claude" / "pc-kit" / "service-session.json").read_text(encoding="utf-8"))

    def after_a_long_time_off(self, fresh_entries=None):
        """The kept talk did not come back, the server's fresh session was kept; then the owner wrote in the old one."""
        self.run_in(11, [self.session(11, "cse_own", "2026-12-11T00:01")])
        self.transcript(11, [self.OWNER])
        fresh = self.session(15, "cse_new", "2026-12-13T09:00")
        self.run_in(15, [fresh])
        self.assertEqual("cse_new", self.kept())
        if fresh_entries is not None:
            self.transcript(15, fresh_entries)
        return [fresh, self.session(16, "cse_own", "2026-12-13T09:10"), self.session(17, "cse_plus", "2026-12-13T09:20")]

    def test_old_talk_takes_over_from_an_empty_fresh_session(self):  # Flow
        peer = {"type": "user", "origin": {"kind": "peer"}, "message": {"content": "watcher line"}}
        for entries in (None, [peer]):
            rows = self.after_a_long_time_off(entries)
            self.assertEqual("", self.run_in(17, rows), "a «+» session never takes over")
            self.assertIn("SessionStart", self.run_in(16, rows))
            self.assertEqual("cse_own", self.kept())
            self.assertEqual("", self.run_in(15, rows), "the empty one is not PC Service any more")
            self.assertEqual([("cse_new", "local-15")], [(x["session"], x["id"]) for x in self.state()["empty"]])
            shutil.rmtree(self.home / ".claude")

    def test_many_long_breaks_lose_no_talk_and_leave_no_entry(self):  # Edge
        self.after_a_long_time_off()
        for n in range(20, 28):
            self.run_in(n, [self.session(n, f"cse_{n}", "2026-12-14T09:00")])
        self.assertEqual(["cse_own"], self.state()["earlier"])
        rows = [self.session(27, "cse_27", "2026-12-14T09:00"), self.session(30, "cse_own", "2026-12-14T09:10")]
        self.assertIn("SessionStart", self.run_in(30, rows))
        self.assertEqual({"cse_new", *(f"cse_{n}" for n in range(20, 28))}, {x["session"] for x in self.state()["empty"]})

    def test_talk_with_a_deleted_transcript_is_not_called_empty(self):  # Edge
        self.run_in(11, [self.session(11, "cse_own", "2026-12-11T00:01")])
        file = self.home / ".claude" / "pc-kit" / "service-session.json"
        file.write_text(json.dumps({**self.state(), "at": 1.0}), encoding="utf-8")
        self.run_in(15, [self.session(15, "cse_new", "2026-12-13T09:00")])
        self.assertEqual((["cse_own"], []), (self.state()["earlier"], self.state()["empty"]))

    def test_fresh_session_the_owner_wrote_in_stays(self):  # Rule
        rows = self.after_a_long_time_off([self.OWNER])
        self.assertEqual("", self.run_in(16, rows))
        self.assertEqual("cse_new", self.kept())

    def test_unreadable_fresh_session_counts_as_written_in(self):  # Edge
        rows = self.after_a_long_time_off(["not an entry"])
        self.assertEqual("", self.run_in(16, rows))
        self.assertEqual("cse_new", self.kept())

    def test_session_of_another_server_or_plain_home_session_keeps_rules(self):  # Rule
        other = "claude.exe remote-control --name 'RC Test' --spawn same-dir"
        self.assertIn("SessionStart", self.run_in(12, self.two(), server=other))
        plain = [{"pid": 30, "ppid": 1, "created": "2026-12-11T00:00", "cmd": "claude.exe"}]
        self.assertIn("SessionStart", self.run_in(30, plain))


if __name__ == "__main__":
    unittest.main()
