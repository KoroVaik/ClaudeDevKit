"""The owner's full stop of everything automatic (plugins/dev-kit/scripts/autostart.py, hooks/autostart-gate.py, pc-kit's
autostart-lib.ps1, rules-kit's retro.py `start`; docs/features/stop-everything-automatic.md). State, `.claude` folder and
Windows entries are throwaway files: nothing real is stopped or read."""
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

PLUGINS = Path(__file__).resolve().parents[2] / "plugins"
sys.path.insert(0, str(PLUGINS / "dev-kit" / "scripts"))
import autostart  # noqa: E402

SPEC = importlib.util.spec_from_file_location("autostart_gate", PLUGINS / "dev-kit" / "hooks" / "autostart-gate.py")
gate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)
POWERSHELL = shutil.which("powershell.exe")
WATCHER_ENTRIES = [{"where": "task", "name": autostart.KNOWN_TASK, "on": True, "run": "conhost.exe pc-kit"},
                   {"where": "logon", "name": autostart.KNOWN_LINK, "on": True, "run": "powershell pc-kit"}]


def iso(epoch):
    return datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


class Env(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.state, self.claude = self.tmp / "state", self.tmp / "claude"
        self.state.mkdir()
        self.windows = self.tmp / "windows.json"
        self.windows.write_text(json.dumps(WATCHER_ENTRIES), encoding="utf-8")
        patch = mock.patch.dict(os.environ, {"DEV_KIT_STATE_DIR": str(self.state), "AUTOSTART_CLAUDE_DIR": str(self.claude),
                                             "AUTOSTART_WINDOWS_FILE": str(self.windows)})
        patch.start()
        self.addCleanup(patch.stop)

    def run_cmd(self, *args):
        out = io.StringIO()
        with mock.patch("sys.stdout", out), mock.patch("sys.stderr", out):
            code = autostart.main(list(args))
        return code, out.getvalue()

    def stop_file(self):
        return self.state / autostart.STOP_FILE


class SwitchTests(Env):
    # protects: Flow
    def test_stop_switches_all_off_and_start_switches_it_back(self):
        code, out = self.run_cmd("stop")
        self.assertEqual(code, 0)
        self.assertTrue(autostart.stopped())
        autos = [s for s in autostart.starters() if s["kind"] == "auto"]
        self.assertEqual(out.count("[вимкнено]"), len(autos))
        self.assertNotIn("[увімкнено]", out)
        code, out = self.run_cmd("start")
        self.assertEqual(code, 0)
        self.assertFalse(autostart.stopped())
        self.assertEqual(self.run_cmd("list")[1].count("[увімкнено]"), len(autos))

    # protects: Rule
    def test_a_kept_session_pc_service_started_gets_no_warning(self):  # the Watcher brings it back
        started = self.claude / "pc-kit" / "started"
        started.mkdir(parents=True)
        (started / "29ca2aad").write_text("Ідеї", encoding="utf-8")
        out = self.run_cmd("stop", "--keep", "Ідеї", "--keep", "Чужа")[1]
        self.assertNotIn("«Ідеї» не керівник", out)
        self.assertIn("«Чужа» не керівник", out)

    # protects: Rule
    def test_a_plain_stop_over_a_timed_one_has_no_end_and_keep_leaves_the_end(self):
        self.run_cmd("stop", "--until", "2099-01-01 10:00")
        self.run_cmd("keep", "L: Job")
        self.assertIsNotNone(autostart.current()["until"])
        self.run_cmd("stop")
        self.assertEqual((None, ["L: Job"]), (autostart.current()["until"], autostart.current()["keep"]))

    def test_dry_run_changes_nothing(self):
        self.run_cmd("stop", "--dry-run")
        self.assertFalse(self.stop_file().exists())
        self.run_cmd("stop")
        self.run_cmd("start", "--dry-run")
        self.assertTrue(self.stop_file().exists())

    # protects: Rule
    def test_stop_ends_by_itself_at_its_time(self):
        now = datetime(2026, 12, 21, 14, 0).timestamp()
        self.assertEqual(autostart.parse_until("16:00", now), datetime(2026, 12, 21, 16, 0).timestamp())
        self.assertEqual(autostart.parse_until("09:00", now), datetime(2026, 12, 22, 9, 0).timestamp())
        end = autostart.parse_until("2026-12-23 16:00", now)
        with self.assertRaises(ValueError):
            autostart.parse_until("2026-12-20 16:00", now)
        autostart.write({"since": now, "until": end, "keep": []}, self.state)
        self.assertTrue(autostart.stopped(end - 1))
        self.assertFalse(autostart.stopped(end))
        self.assertEqual(self.run_cmd("stop", "--until", "2020-01-01 10:00")[0], 2)

    def test_expire_removes_only_a_passed_stop(self):
        self.run_cmd("stop")
        self.run_cmd("expire")
        self.assertTrue(self.stop_file().exists())
        autostart.write({"since": 1, "until": 2, "keep": []}, self.state)
        self.run_cmd("expire")
        self.assertFalse(self.stop_file().exists())

    # protects: Rule
    def test_broken_switch_file_counts_as_a_stop(self):
        for text in ("", "{", "[]", '{"until": "x"}'):
            self.stop_file().write_text(text, encoding="utf-8")
            self.assertTrue(autostart.stopped(), text)

    def test_second_stop_adds_kept_sessions_and_keeps_its_start_and_end(self):
        self.run_cmd("stop", "--until", "2099-01-01 10:00", "--keep", "L: Job")
        first = autostart.current()
        code, out = self.run_cmd("keep", "Discuss: Меню")
        second = autostart.current()
        self.assertEqual((second["since"], second["until"]), (first["since"], first["until"]))
        self.assertEqual(second["keep"], ["L: Job", "Discuss: Меню"])
        self.assertIn("УВАГА: «Discuss: Меню»", out)  # no lead and no registered session: it would not come back
        self.assertNotIn("УВАГА: «L: Job»", out)

    # protects: Rule
    def test_list_names_an_unknown_windows_start_and_live_timers(self):
        self.windows.write_text(json.dumps(WATCHER_ENTRIES + [
            {"where": "task", "name": "Nightly", "on": True, "run": "claude.exe -p hi"},
            {"where": "task", "name": "Off", "on": False, "run": "claude.exe -p hi"},
            {"where": "logon", "name": "Other", "on": True, "run": "C:\\Users\\me\\.claude\\x\\tool.exe"}]), encoding="utf-8")
        for name, state in (("L: Job", "done"), ("Old", "stopped")):
            job = self.claude / "jobs" / name[-3:]
            job.mkdir(parents=True)
            (job / "state.json").write_text(json.dumps({"name": name, "state": state, "inFlight": {"kinds": ["session_cron"]}}),
                                            encoding="utf-8")
        out = self.run_cmd("list")[1]
        self.assertEqual([l for l in out.splitlines() if "ПРОБЛЕМА" in l], ["ПРОБЛЕМА: невідомий автозапуск Windows: Nightly"])
        self.assertIn("    - L: Job", out)
        self.assertNotIn("    - Old", out)


class CheckTests(Env):
    def setUp(self):
        super().setUp()
        self.since = time.time() - 600
        autostart.write({"since": self.since, "until": None, "keep": []}, self.state)
        self.log("STOP-ALL on (until the owner): nothing automatic starts")

    def log(self, text, after=10):
        path = self.claude / "pc-kit" / "logs" / "servers.log"
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(f"{datetime.fromtimestamp(self.since + after).isoformat(timespec='seconds')} {text}\n")

    def turn(self, text, origin, after=60):
        path = self.claude / "projects" / "p" / "s.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"type": "custom-title", "customTitle": "L: Job"}) + "\n")
            handle.write(json.dumps({"type": "user", "turnOrigin": origin, "timestamp": iso(self.since + after),
                                     "message": {"role": "user", "content": text}}) + "\n")

    # protects: Flow
    def test_clean_stop_is_confirmed(self):
        self.turn("before", "scheduled", after=-60)
        self.turn("Так", "human")
        self.turn("<task-notification> x", "task_notification")
        self.log("RESUMED L: Job 1 no turn")
        code, out = self.run_cmd("check")
        self.assertEqual(code, 0, out)
        self.assertIn("ПЕРЕВІРЕНО", out)

    # protects: Rule
    def test_every_automatic_turn_after_the_stop_is_named(self):
        self.turn("alert-push", "scheduled")
        self.turn("Another Claude session", "peer")
        self.turn("resume: you are still the Lead", "human")
        self.turn("<command-name>/rules-kit:retro</command-name>", "human")
        self.log("WAKE-SENT L: Job 12-ab (try 1)", after=70)
        code, out = self.run_cmd("check")
        self.assertEqual(code, 1)
        found = [l for l in out.splitlines() if l.startswith("ПРОЙШЛО")]
        self.assertEqual(len(found), 5, out)
        self.assertIn("| L: Job | таймер | alert-push", out)

    # protects: Rule
    def test_custom_compact_of_a_kept_session_is_no_leak(self):
        self.turn("/dev-kit:project-lead handoff: h.md", "human")
        self.log("MOVE L: Job 1 h.md")
        self.assertEqual(2, self.run_cmd("check")[1].count("ПРОЙШЛО"))
        autostart.write({"since": self.since, "until": None, "keep": ["L: Job"]}, self.state)
        code, out = self.run_cmd("check")
        self.assertEqual(0, code, out)
        self.assertIn("Кастомних компактів у сесіях на зв'язку: 1", out)

    # protects: Rule
    def test_app_turn_is_named_and_allowed_messages_are_not(self):
        self.turn("I hit my usage limit while you were working", "host_synthetic")
        self.turn('<cross-session-message from="x" from-name="wake-1">\nДОРУЧЕННЯ - «x»', "peer")
        out = self.run_cmd("check")[1]
        self.assertEqual(1, out.count("ПРОЙШЛО"), out)
        self.assertIn("запуск самого Claude", out)
        self.assertIn("Дозволених повідомлень (твої прохання і сесії на зв'язку): 1", out)

    def test_watcher_that_did_not_see_the_stop_is_a_problem(self):
        (self.claude / "pc-kit" / "logs" / "servers.log").unlink()
        code, out = self.run_cmd("check")
        self.assertEqual(code, 1)
        self.assertIn("Watcher не підтвердив стоп", out)


class GateTests(Env):
    def call(self, prompt, fire=None, name="L: Job", session="s1"):
        path = self.tmp / "t.jsonl"
        lines = [{"type": "assistant"}]
        if fire:
            lines.append({"type": "system", "subtype": "scheduled_task_fire", "prompt": fire, "timestamp": iso(time.time())})
        path.write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")
        return gate.handle({"hook_event_name": "UserPromptSubmit", "prompt": prompt, "transcript_path": str(path),
                            "session_id": session, "session_title": name})

    def peer(self, text, sender="M: Task"):
        return f'<cross-session-message from="uds:x" from-name="{sender}" from-mode="bypass">\n{text}\n</cross-session-message>'

    def test_without_a_stop_everything_passes(self):
        for prompt in ("TICK", self.peer("ГОТОВО"), self.peer("[EVT-1] Watcher: x")):
            self.assertIsNone(self.call(prompt, fire="TICK"))

    # protects: Rule
    def test_stop_blocks_timers_and_messages_but_never_the_owner(self):
        self.run_cmd("stop")
        for prompt in ("TICK", self.peer("ГОТОВО"), self.peer("[EVT-1] Watcher: x"), "[SELF-PUSH] The owner",
                       "I hit my usage limit while you were working, but it has reset now. Please continue"):
            self.assertEqual(self.call(prompt, fire="TICK")["decision"], "block", prompt)
        for prompt in ("Так", "TICK tock", "<task-notification> done", "/clear", self.peer("ВКАЗІВКА - На прохання власника: x"),
                       self.peer("ДОРУЧЕННЯ - «додай X»", sender="wake-a1")):
            self.assertNotIn("decision", self.call(prompt, fire="TICK") or {}, prompt)

    # protects: Rule
    def test_kept_session_is_woken_only_by_a_letter_that_work_stands_on(self):
        # Owner, 2026-12-26: leads and their sessions wake each other only when they must.
        self.run_cmd("stop", "--keep", "L: Job")
        for text in ("ПИТАННЯ терміново - x", "ЗАСТРЯГ терміново - x", "ВІДПОВІДЬ - x"):
            self.assertIsNone(self.call(self.peer(text)), text)
        self.assertIsNone(self.call(self.peer("ВІДПОВІДЬ - x", sender="L: Job"), name="M: Task"))
        self.assertIsNone(self.call(self.peer("ВІДПОВІДЬ - x"), name="(Z) L: Job"))  # brought back, its app title's mark stays
        self.assertEqual(self.call(self.peer("ВІДПОВІДЬ - x", sender="L: X"), name="M: Task")["decision"], "block")
        for text in ("ГОТОВО - x", "ДО ВІДОМА - x", "ПИТАННЯ - x", "ВКАЗІВКА - x", "ВЛАСНИК ВІДПОВІВ - x"):
            self.assertEqual(self.call(self.peer(text))["decision"], "block", text)
        self.assertEqual(self.call("TICK", fire="TICK")["decision"], "block")

    # protects: Regression
    def test_a_talk_closed_during_the_stop_wakes_its_lead(self):
        # Zhratva, 2026-12-27: a talk ended with his «Так» hung open for three days, the lead never got its letter.
        self.run_cmd("stop")
        self.assertNotIn("decision", self.call(self.peer("ЗАКРИТО - усе вже в main", sender="Discuss: X")) or {})
        self.assertIn("ДОРУЧЕННЯ", str(self.call("Напиши Ліду", name="Discuss: X")))

    # protects: Regression
    def test_a_talk_the_stop_does_not_name_gets_its_idle_compact(self):
        # 2026-12-29: a talk opened during the stop was never asked, and his next word paid for a cold cache.
        self.run_cmd("stop")
        ask = self.peer("[EVT-1] Watcher:\nMOVE idle: you have been idle 50 min")
        self.assertIsNone(self.call(ask, name="Discuss: Вигляд"))
        self.assertEqual(self.call(ask, name="M: Task")["decision"], "block")

    # protects: Rule
    def test_held_letters_come_once_with_the_owners_next_message_during_the_stop(self):
        self.run_cmd("stop", "--keep", "L: Job")
        self.call(self.peer("ДО ВІДОМА - Частина готова"))
        self.call("TICK", fire="TICK")
        for prompt in (self.peer("ВІДПОВІДЬ - x"), "<task-notification> done", "/clear"):
            self.assertNotIn("Частина готова", str(self.call(prompt)), prompt)
        text = str(self.call("Так"))
        self.assertIn("Частина готова", text)
        self.assertNotIn("TICK", text)
        self.assertNotIn("Частина готова", str(self.call("Так")))

    # protects: Regression
    def test_timer_with_a_long_text_is_held(self):
        # L: Job, 2026-12-26: the fire line holds only 200 characters, so an hourly timer passed the stop.
        prompt = "alert-push: " + "x y " * 100
        self.run_cmd("stop", "--keep", "L: Job")
        self.assertEqual(self.call(prompt, fire=prompt[:200])["decision"], "block")
        self.assertNotIn("decision", self.call("Так, " + prompt, fire=prompt[:200]))

    # protects: Rule
    def test_kept_lead_is_told_to_do_only_what_the_owner_asks(self):
        # Owner, 2026-12-26: leads he can write to must start nothing by themselves until the limit resets.
        self.assertIsNone(self.call("Так"))
        self.run_cmd("stop", "--keep", "L: Job", "--keep", "Discuss: X")
        for prompt in ("Так", "/dev-kit:project-lead handoff: h.md"):
            self.assertIn("Token-saving mode", self.call(prompt, name="(Z) L: Job")["hookSpecificOutput"]["additionalContext"])
        self.assertIn("wakes nobody", str(self.call("Так", name="Discuss: X")))
        self.assertIsNone(self.call("Так", name="Own idea"))
        self.assertIsNone(self.call("<task-notification> done"))

    # protects: Rule
    def test_held_messages_reach_their_session_once_after_the_stop(self):
        self.run_cmd("stop")
        self.call(self.peer("ГОТОВО - зроблено"))
        self.call("TICK", fire="TICK")
        self.call("TICK", fire="TICK")
        self.call(self.peer("інше"), name="L: X", session="s2")
        self.assertIn("L: Job, L: X", self.run_cmd("start")[1])
        text = self.call("Так", session="after-clear")["hookSpecificOutput"]["additionalContext"]
        self.assertIn("ГОТОВО - зроблено", text)
        self.assertEqual(text.count("TICK"), 1)
        self.assertNotIn("інше", text)
        self.assertIsNone(self.call("Так"))
        self.assertEqual(len(autostart.held()), 1)

    # protects: Regression
    def test_watcher_message_on_its_way_and_a_quoted_event_are_held_a_move_ask_is_not(self):
        self.run_cmd("stop")
        self.call(self.peer("[EVT-1] Watcher:\ngone: M: x"))
        self.call(self.peer("[EVT-2] Watcher:\nMOVE idle: you have been idle"))
        self.call(self.peer("ВІДПОВІДЬ - про [EVT-1] Watcher"))
        self.assertEqual(["watcher", "peer"], [r["kind"] for r in autostart.held()])
        self.run_cmd("stop", "--keep", "L: Job")
        self.assertIsNone(self.call(self.peer("ВІДПОВІДЬ - про [EVT-1] Watcher")))

    # protects: Rule
    def test_no_new_timer_or_cloud_task_during_the_stop(self):
        def tool(name, **tool_input):
            return gate.handle({"hook_event_name": "PreToolUse", "tool_name": name, "tool_input": tool_input})
        self.assertIsNone(tool("CronCreate"))
        self.run_cmd("stop")
        for out in (tool("CronCreate"), tool("ScheduleWakeup"), tool("RemoteTrigger", action="create")):
            self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertIsNone(tool("RemoteTrigger", action="list"))


class OtherReadersTests(Env):
    # protects: Rule
    def test_retro_is_not_started_and_not_stamped_during_the_stop(self):
        def start():
            env = dict(os.environ, RULES_KIT_DIR=str(self.tmp / "rules"), PYTHONUTF8="1")
            return subprocess.run([sys.executable, "-I", "-X", "utf8", str(PLUGINS / "rules-kit" / "scripts" / "retro.py"),
                                   "start", "--project", str(self.tmp)], env=env, capture_output=True, text=True,
                                  encoding="utf-8", timeout=60)
        self.assertNotIn("stopped everything automatic", start().stdout)
        self.run_cmd("stop")
        out = start()
        self.assertEqual(out.returncode, 1)
        self.assertIn("stopped everything automatic", out.stdout)

    # protects: Rule
    @unittest.skipUnless(os.name == "nt" and POWERSHELL, "pc-kit runs on Windows PowerShell")
    def test_powershell_reader_and_sender_follow_the_same_rule(self):
        scripts = PLUGINS / "pc-kit" / "scripts"
        ask = (f". '{scripts / 'send-lib.ps1'}'; $WakeExe = ''; $StateDir = '{self.tmp}'; "
               "\"$(Test-AutostartStopped) $(Test-AutostartBlocks 'L: Job') $(Test-AutostartBlocks 'L: X') "
               "$((Send-Wake 'x' 'y' 'z').Reason)\"; $OwnerAsk = $true; (Send-Wake 'x' 'y' 'z').Reason")

        def read():
            out = subprocess.run([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ask],
                                 capture_output=True, text=True, timeout=60)
            return out.stdout.splitlines()
        none = "no claude program found"
        self.assertEqual(read(), [f"False False False {none}", none])
        autostart.write({"since": 1, "until": None, "keep": ["L: Job"]}, self.state)
        self.assertEqual(read(), ["True False True autostart stopped", none])
        autostart.write({"since": 1, "until": 2, "keep": []}, self.state)
        self.assertEqual(read(), [f"False False False {none}", none])
        self.stop_file().write_text("{", encoding="utf-8")
        self.assertEqual(read(), ["True True True autostart stopped", none])


if __name__ == "__main__":
    unittest.main()
