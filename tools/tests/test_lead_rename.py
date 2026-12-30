"""Leads are named "L: <project>"; the ones already running carry the old "P: <project>" until one resume renames them
(plugins/pc-kit/scripts/resume-lib.ps1: Get-LegacyLeadName, Test-LeadName, Test-LeadEntryName, Get-LeadResumeEntry,
Set-LeadStateName). Dot-sources resume-lib.ps1 in Windows PowerShell with throwaway jobs folders; starts no session."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
LIB = ROOT / "plugins" / "pc-kit" / "scripts" / "resume-lib.ps1"
sys.path.insert(0, str(ROOT / "plugins" / "dev-kit" / "scripts"))
import session_titles  # noqa: E402

POWERSHELL = shutil.which("powershell.exe") or shutil.which("powershell")


def ps(script):
    out = subprocess.run([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
                          f". '{LIB}'; {script}"], capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        raise AssertionError(out.stderr)
    return out.stdout.strip()


@unittest.skipUnless(POWERSHELL, "Windows PowerShell needed")
class LeadRenameTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.jobs = self.tmp / "jobs"

    def job(self, short, state_text):
        folder = self.jobs / short
        folder.mkdir(parents=True)
        (folder / "state.json").write_bytes(state_text.encode("utf-8"))
        return folder / "state.json"

    # protects: Rule
    def test_name_helpers_map_and_match_both_prefixes(self):
        # Data rows: (call, expected). Every place that finds a lead by its name goes through these.
        rows = [
            ("Get-LegacyLeadName 'L: X'", "P: X"),
            ("[string](Get-LegacyLeadName 'P: X')", ""),  # no old name for an old name or another role
            ("[string](Get-LegacyLeadName 'M: X')", ""),
            ("Test-LeadName 'L: X'", "True"),
            ("Test-LeadName 'P: X'", "True"),
            ("Test-LeadName 'C: X'", "False"),
            ("Test-LeadName 'PC Service'", "False"),
            ("Test-LeadEntryName 'P: X' 'L: X'", "True"),
            ("Test-LeadEntryName 'L: X' 'L: X'", "True"),
            ("Test-LeadEntryName 'P: Y' 'L: X'", "False"),
            ("Test-LeadEntryName 'L: X' 'P: X'", "False"),  # the old name never gets the new one's sessions
            ("Test-AnyLeadEntryName 'P: X' @('L: Y', 'L: X')", "True"),
            ("Test-LeadEntryName '(Z) L: Y' 'L: X'", "False"),
            ("Test-LeadEntryName '(x) L: X' 'L: X'", "False"),  # no mark of dev-kit
        ]
        got = ps("; ".join(f"Write-Output ({call})" for call, _ in rows))
        self.assertEqual([want for _, want in rows], got.split("\n") if got else [])

    # protects: Bug - a lead brought back by `claude respawn` was named «(Z) L: X» and a second one was started
    def test_a_title_mark_does_not_hide_a_lead(self):
        marks = ("(2) ", "(13) ", "(3!) ", "(2>) ", "(3!>) ", "(>) ", "(Z) ", "(?) ", "(!?) ", "(M) ", "(Z) (2) ")
        calls = []
        for mark in marks:
            self.assertEqual("L: X", session_titles.bare(mark + "L: X"), mark)  # the same marks as dev-kit's
            calls += [f"Write-Output (Test-LeadEntryName '{mark}{lead}: X' 'L: X')" for lead in "LP"]
            calls += [f"Write-Output (Test-LeadName '{mark}L: X')"]
        self.assertEqual(["True"] * len(calls), ps("; ".join(calls)).split("\n"))

    # protects: Bug
    def test_resume_lookup_and_rename_take_a_marked_name(self):
        folder = self.tmp / "proj"
        folder.mkdir()
        f = self.tmp / "agents.json"
        f.write_text(json.dumps([{"kind": "background", "name": "(Z) L: X", "sessionId": "s1", "cwd": str(folder),
                                  "startedAt": 5}]), encoding="utf-8")
        self.assertEqual("s1 L: X", ps(f"$e = Get-LeadResumeEntry 'L: X' '{folder}' (Get-Content -Raw '{f}' | "
                                       "ConvertFrom-Json); \"$($e.SessionId) $($e.Name)\""))
        state = self.job("abc", '{"name": "(Z) P: X", "sessionId": "s1", "respawnFlags": ["--name", "(Z) P: X"]}')
        self.assertEqual("True", ps(f"Set-LeadStateName 'L: X' 's1' '{self.jobs}'"))
        self.assertEqual({"name": "L: X", "sessionId": "s1", "respawnFlags": ["--name", "L: X"]},
                         json.loads(state.read_text(encoding="utf-8")))

    # protects: Bug
    def test_a_message_names_the_live_lead_as_it_is_called_now(self):
        (self.tmp / "claude.cmd").write_text('@type "%~dp0agents.json"\r\n', encoding="ascii")
        (self.tmp / "agents.json").write_text(json.dumps([{"name": "(Z) L: X", "pid": 5}]), encoding="utf-8")
        (self.tmp / "wake.py").write_text("import sys\nfrom pathlib import Path\n"
                                          "Path(__file__).with_name('sent.txt').write_bytes(sys.stdin.buffer.read())\n"
                                          "print('{\"result\": \"sent\"}')\n", encoding="ascii")
        (self.tmp / "wake.cmd").write_text(f'@"{sys.executable}" "%~dp0wake.py"\r\n', encoding="ascii")
        text = self.tmp / "text.txt"
        text.write_text("ДОРУЧЕННЯ - x", encoding="utf-8")
        out = subprocess.run([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                              str(LIB.with_name("send-to-lead.ps1")), "-Lead", "L: X", "-TextFile", str(text),
                              "-WakeExe", str(self.tmp / "wake.cmd"), "-StateDir", str(self.tmp / "state")],
                             capture_output=True, text=True, timeout=60,
                             env={**os.environ, "PATH": f"{self.tmp}{os.pathsep}{os.environ['PATH']}"})
        self.assertEqual("sent", out.stdout.strip(), out.stderr)
        self.assertIn("(Z) L: X", (self.tmp / "sent.txt").read_text(encoding="utf-8").splitlines()[0])

    # protects: Rule
    def test_only_a_session_at_work_asked_to_stop_for_a_restart_is_noted(self):
        # The watcher tells a noted session to go on after the restart; a finished one must make no turn.
        text = self.tmp / "text.txt"
        text.write_text("ДОРУЧЕННЯ - x", encoding="utf-8")
        (self.tmp / "wake.cmd").write_text('@echo {"result": "sent"}\r\n', encoding="ascii")
        for number, (status, flags, noted) in enumerate((("busy", ["-ForRestart"], ["s-1"]), ("idle", ["-ForRestart"], []), ("busy", [], []))):
            with self.subTest(status=status, flags=flags):
                asked = self.tmp / f"asked{number}"
                (self.tmp / "agents.json").write_text(json.dumps([
                    {"pid": 1, "name": "L: X", "sessionId": "s-1", "status": status},
                    {"pid": 2, "name": "L: Y", "sessionId": "s-2", "status": "busy"}]), encoding="utf-8")
                (self.tmp / "claude.cmd").write_text('@type "%~dp0agents.json"\r\n', encoding="ascii")
                out = subprocess.run([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                                      str(LIB.with_name("send-to-lead.ps1")), "-Lead", "L: X", "-TextFile", str(text),
                                      "-WakeExe", str(self.tmp / "wake.cmd"), "-StateDir", str(self.tmp / "state"),
                                      "-AskedDir", str(asked), *flags], capture_output=True, text=True, timeout=60,
                                     env={**os.environ, "PATH": f"{self.tmp}{os.pathsep}{os.environ['PATH']}"})
                self.assertEqual("sent", out.stdout.strip(), out.stderr)
                self.assertEqual(noted, sorted(f.name for f in asked.glob("*")))

    # protects: Bug - start-servers.ps1 took any server whose command line merely held the name as already running
    def test_server_counts_as_running_only_by_its_exact_name(self):
        rc = "claude.exe remote-control --continue"
        rows = [
            (f"{rc} --name \"PC Service\" --permission-mode auto", "True"),  # how PowerShell passes it to claude.exe
            (f"{rc} --name 'PC Service' --permission-mode auto", "True"),
            (f"{rc} --name PC Service --permission-mode auto", "True"),
            (f"{rc} --name \"PC Service\"", "True"),
            (f"{rc} --name Other --remote-control-session-name-prefix 'PC Service'", "False"),
            (f"{rc} --name \"PC Service 2\" --permission-mode auto", "False"),
            (f"{rc} --name \"pc service\" --permission-mode auto", "False"),
            (f"{rc} --name Pult --permission-mode auto", "False"),
        ]
        calls = []
        for line, _ in rows:
            quoted = line.replace("'", "''").replace('"', "' + [char]34 + '")  # no " on the powershell command line
            calls.append(f"Write-Output (Test-ServerNameRunning @('x', ('{quoted}')) 'PC Service')")
        got = ps("; ".join(calls))
        self.assertEqual([want for _, want in rows], got.split("\n") if got else [])

    # protects: Flow
    def test_resume_lookup_falls_back_to_the_old_name_and_prefers_the_new_one(self):
        folder = self.tmp / "proj"
        folder.mkdir()
        old = {"kind": "background", "name": "P: X", "sessionId": "old-id", "cwd": str(folder), "startedAt": 5}
        new = {"kind": "background", "name": "L: X", "sessionId": "new-id", "cwd": str(folder), "startedAt": 1}
        other = {"kind": "background", "name": "P: X", "sessionId": "far-id", "cwd": str(self.tmp), "startedAt": 9}
        for sessions, want in (([old, other], "old-id P: X"), ([old, new, other], "new-id L: X"), ([other], "")):
            f = self.tmp / "agents.json"
            f.write_text(json.dumps(sessions), encoding="utf-8")
            got = ps(f"$e = Get-LeadResumeEntry 'L: X' '{folder}' (Get-Content -Raw '{f}' | ConvertFrom-Json); "
                     "if ($e) { \"$($e.SessionId) $($e.Name)\" }")
            self.assertEqual(want, got, sessions)

    # protects: Flow
    def test_rename_rewrites_the_name_and_flags_and_keeps_every_other_byte(self):
        text = ('{\n  "state": "stopped",\n  "note": "P: X stays in prose",\n  "name": "P: X",\n'
                '  "nameSource": "user",\n  "sessionId": "s1",\n'
                '  "respawnFlags": ["--remote-control", "P: X", "--name", "P: X", "--model", "opus"],\n  "tokens": 5\n}\n')
        state = self.job("abc", text)
        self.assertEqual("True", ps(f"Set-LeadStateName 'L: X' 's1' '{self.jobs}'"))
        want = (text.replace('"name": "P: X"', '"name": "L: X"')
                .replace('["--remote-control", "P: X", "--name", "P: X", "--model", "opus"]',
                         '["--remote-control", "L: X", "--name", "L: X", "--model", "opus"]'))
        self.assertEqual(want, state.read_bytes().decode("utf-8"))
        self.assertEqual("False", ps(f"Set-LeadStateName 'L: X' 's1' '{self.jobs}'"), "already renamed: no change")

    # protects: Rule
    def test_rename_leaves_other_jobs_alone(self):
        # Another lead's job, a job of another session id and a job already on the new name are not touched.
        other_lead = '{"name": "P: Y", "sessionId": "s1", "respawnFlags": ["--name", "P: Y"]}'
        other_sid = '{"name": "P: X", "sessionId": "s2", "respawnFlags": ["--name", "P: X"]}'
        files = [self.job("a", other_lead), self.job("b", other_sid)]
        self.assertEqual("False", ps(f"Set-LeadStateName 'L: X' 's1' '{self.jobs}'"))
        self.assertEqual([other_lead, other_sid], [f.read_text(encoding="utf-8") for f in files])

    # protects: Flow
    def test_saved_model_is_set_on_a_job_that_still_has_the_old_name(self):
        # Resume order: the rename comes first, but a job the rename did not reach must still get its model.
        state = self.job("abc", json.dumps({"name": "P: X", "sessionId": "s1", "respawnFlags": [
            "--name", "P: X", "--model", "sonnet"]}))
        ps(f"Set-LeadRespawnModel 'L: X' 's1' '{self.jobs}' | Out-Null")
        flags = json.loads(state.read_text(encoding="utf-8"))["respawnFlags"]
        self.assertEqual(["--name", "P: X", "--model", "opus", "--effort", "medium",
                          "--permission-mode", "bypassPermissions"], flags)


if __name__ == "__main__":
    unittest.main()
