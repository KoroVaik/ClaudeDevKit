"""The Watcher (plugins/pc-kit/scripts/watch-servers.ps1, saving-lib.ps1) in the two saving modes for the weekly limit
(docs/features/save-the-weekly-limit.md): what it still sends, what it closes and brings back. Uses the harness of watch_servers_harness.py with a
fake `claude` whose `stop` and `respawn` change its session list."""
import json
import os
import sys
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also when run by module name, not only by discover
from watch_servers_harness import LEAD, LEAD_SID, STALE_LINE, TASK, WatchServersWakeHarness  # noqa: E402

FAKE_CLAUDE = r'''import json, sys
from pathlib import Path
d = Path(__file__).parent
args = sys.argv[1:]
f = d / "agents.json"
if args[:1] == ["agents"]:
    print(f.read_text(encoding="utf-8"))
else:
    with open(d / "claude-calls.txt", "a", encoding="utf-8") as log:
        log.write(" ".join(args) + "\n")
    if args[:1] in (["stop"], ["respawn"]):
        rows = json.loads(f.read_text(encoding="utf-8"))
        for row in rows:
            if row["id"] == args[1]:
                if args[0] == "stop":
                    row.update(state="stopped", status="stopped", was=row.pop("pid", None))
                else:
                    row.update(state="idle", status="idle", pid=row.pop("was", None) or 999996)
        f.write_text(json.dumps(rows), encoding="utf-8")
'''
DAY = ("-PushNightFrom", "3", "-PushNightTo", "3")
RETRO, TALK = "44444444-aaaa-bbbb-cccc-000000000004", "55555555-aaaa-bbbb-cccc-000000000005"


class WatchServersSavingTest(WatchServersWakeHarness):
    def setUp(self):
        super().setUp()
        patch = mock.patch.dict(os.environ, {"DEV_KIT_SESSIONS_API": "http://127.0.0.1:9"})  # never the owner's real session list
        patch.start()
        self.addCleanup(patch.stop)
        (self.bin / "fake_claude.py").write_text(FAKE_CLAUDE, encoding="utf-8")
        (self.bin / "claude.cmd").write_text(f'@"{sys.executable}" "%~dp0fake_claude.py" %*\r\n', encoding="ascii")
        self.wake_state(ServiceNote=True, MoveBase={LEAD_SID: 200000, TASK: 200000, RETRO: 200000})  # not grown

    def mode(self, mode, keep=(), since=1, **more):
        (self.state / "autostart-stop.json").write_text(json.dumps(
            {"since": since, "until": None, "keep": list(keep), "mode": mode, **more}), encoding="utf-8")

    def end(self):
        (self.state / "autostart-stop.json").unlink()

    def add(self, name, sid, status="idle", started=0, idle_min=30):
        path = self.bin / "agents.json"
        rows = json.loads(path.read_text(encoding="utf-8"))
        rows.append({"pid": 999995, "kind": "background", "name": name, "sessionId": sid, "id": sid[:8], "state": status, "status": status,
                     "startedAt": started})
        path.write_text(json.dumps(rows), encoding="utf-8")
        self.turn(self.projects / f"{sid}.jsonl", idle_min)

    def turn(self, path, minutes):
        at = datetime.fromtimestamp(time.time() - minutes * 60, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        path.write_text(json.dumps({"type": "assistant", "timestamp": at, "message": {"role": "assistant", "content": "x"}}) + "\n",
                        encoding="utf-8")

    def calls(self, word):
        f = self.bin / "claude-calls.txt"
        return [line for line in f.read_text(encoding="utf-8").splitlines() if line.startswith(word)] if f.exists() else []

    def closed(self):
        f = self.state / "autostart-closed.json"
        return [r["name"] for r in json.loads(f.read_text(encoding="utf-8-sig"))] if f.exists() else []

    # protects: Rule
    def test_saving_mode_wakes_a_lead_only_when_work_stands(self):
        self.registry_task()
        self.mode("saving")
        (self.bin / "check.txt").write_text("restart | - | - | 9.9 | 9.9\n", encoding="utf-8")
        log = self.run_watch(2)
        self.assertEqual([], self.wakes(), log)
        (self.bin / "check.txt").write_text(STALE_LINE + "\n", encoding="utf-8")
        self.reset_wakes()
        log = self.run_watch(2)
        self.assertEqual([LEAD], [self.to(w) for w in self.wakes()], log)
        self.assertIn("stale:", self.message(self.wakes()[0]))

    # protects: Rule
    def test_super_mode_sends_a_lead_nothing(self):
        self.registry_task()
        self.mode("super", [LEAD, "C: task"])
        (self.bin / "check.txt").write_text(STALE_LINE + "\n", encoding="utf-8")
        log = self.run_watch(2)
        self.assertEqual([], self.wakes(), log)

    # protects: Rule
    def test_a_talk_the_full_stop_does_not_name_gets_the_idle_ask(self):
        # 2026-12-29: «Discuss: Вигляд тексту в чаті», opened during the stop, was never asked and went cold.
        self.registry_task()
        for path in (self.bin / "agents.json", self.registry / "sessions.json"):
            path.write_text(path.read_text(encoding="utf-8").replace("C: task", "Discuss: x").replace('"busy"', '"idle"'), encoding="utf-8")
        self.wake_state(ServiceNote=True, MoveBase={LEAD_SID: 200000, TASK: -1e6})
        self.turn(self.projects / f"{TASK}.jsonl", 51)
        (self.state / "autostart-stop.json").write_text(json.dumps({"since": 1, "until": None, "keep": []}), encoding="utf-8")
        log = self.run_watch(1)
        self.assertEqual(["Discuss: x"], [self.to(w) for w in self.wakes()], log)
        self.assertIn("MOVE idle", self.message(self.wakes()[0]))

    # protects: Rule
    def test_only_the_push_of_the_mode_itself_goes(self):
        folder = self.state / "push-queue"
        folder.mkdir()
        now = time.time()
        for push_id, more in (("other", {}), ("saving-on-1", {"saving": True})):
            (folder / f"{push_id}--1.json").write_text(json.dumps({"id": push_id, "text": push_id, "at": now - 1, "expires": now + 3600,
                                                                   **more}), encoding="utf-8")
        self.mode("saving")
        log = self.run_watch(2, *DAY)
        self.assertEqual(["saving-on-1"], [self.push(w) for w in self.wakes()], log)
        self.assertTrue((folder / "other--1.json").exists())

    # protects: Flow
    def test_saving_mode_closes_a_finished_retro_and_brings_it_back_after(self):
        self.registry_task()
        self.add("Retro: project", RETRO)
        self.mode("saving")
        log = self.run_watch(2)
        self.assertEqual(["stop 44444444"], self.calls("stop"), log)
        self.assertEqual(["Retro: project"], self.closed())
        self.assertEqual([], self.calls("respawn"))
        self.end()
        log = self.run_watch(2)
        self.assertEqual(["respawn 44444444"], self.calls("respawn"), log)
        self.assertEqual([], self.closed())

    # protects: Rule
    def test_all_sessions_closed_for_the_mode_come_back_in_one_round(self):
        self.registry_task()
        self.add("Retro: project", RETRO)
        self.add("Docs: project", TALK)
        self.mode("saving")
        self.run_watch(2)
        self.assertEqual(2, len(self.closed()))
        self.end()
        (self.tmp / "free.txt").write_text("5000")
        with mock.patch.dict(os.environ, {"PC_MEMORY_TEST_FREE": str(self.tmp / "free.txt")}):
            log = self.run_watch(1, "-MinFreeMB", "100")
        self.assertEqual(["respawn 44444444", "respawn 55555555"], sorted(self.calls("respawn")), log)
        self.assertEqual([], self.closed())

    # protects: Edge
    def test_saving_mode_waits_for_the_idle_ask_only_of_a_session_big_enough_to_get_it(self):
        for tokens, stops in ((160000, []), (140000, ["stop 22222222"])):
            with self.subTest(tokens=tokens):
                self.agents(lead="busy", task="idle")
                self.registry_task()
                for path in (self.bin / "agents.json", self.registry / "sessions.json"):
                    path.write_text(path.read_text(encoding="utf-8").replace("C: task", "Docs: x"), encoding="utf-8")
                self.wake_state(ServiceNote=True, MoveBase={TASK: tokens - 60000})
                self.sizes(TASK, tokens)
                self.turn(self.projects / f"{TASK}.jsonl", 20)
                self.mode("saving")
                log = self.run_watch(2)
                self.assertEqual(stops, self.calls("stop"), log)

    # protects: Rule
    def test_saving_mode_never_closes_one_at_work_or_just_done(self):
        self.add("Retro: a", RETRO, status="busy")
        self.add("Docs: b", TALK, idle_min=2)
        self.mode("saving")
        log = self.run_watch(2)
        self.assertEqual([], self.calls("stop"), log)

    # protects: Flow
    def test_super_mode_closes_all_but_the_list_and_what_he_opened_after(self):
        self.agents(lead="idle", task="idle")
        self.registry_task()
        self.add("Discuss: x", RETRO)
        self.add("Discuss: new", TALK, started=time.time() * 1000)
        self.turn(self.projects / f"{TASK}.jsonl", 30)
        self.mode("super", ["Discuss: x"], since=time.time() - 60)
        log = self.run_watch(3)
        self.assertEqual({"stop 11111111", "stop 22222222"}, set(self.calls("stop")), log)
        self.assertEqual({LEAD, "C: task"}, set(self.closed()))
        self.assertIn("SAVING-KEPT Discuss: new (the owner is in it)", log)
        self.assertIn("Discuss: new", json.loads((self.state / "autostart-stop.json").read_text(encoding="utf-8"))["keep"])
        self.assertFalse([line for line in log if line.startswith("HEAL")], log)
        self.mode("super", ["Discuss: x", "C: task"], since=time.time() - 60)  # he keeps one more
        log = self.run_watch(1)
        self.assertEqual(["respawn 22222222"], self.calls("respawn"), log)

    # protects: Rule
    def test_a_warm_grown_session_saves_its_notes_before_it_is_closed(self):
        self.agents(lead="idle", task="idle")
        self.registry_task()
        self.wake_state(ServiceNote=True, MoveBase={LEAD_SID: 200000, TASK: -1e6})
        self.turn(self.projects / f"{TASK}.jsonl", 20)
        self.mode("super", [LEAD])
        log = self.run_watch(2)
        self.assertEqual([], self.calls("stop"), log)
        self.assertEqual(["C: task"], [self.to(w) for w in self.wakes()], log)
        self.assertIn("MOVE close:", self.message(self.wakes()[0]))
        self.assertIn(f"--session {TASK} --file", self.message(self.wakes()[0]))
        (self.registry / f"handoff-{TASK}.json").write_text(json.dumps(
            {"file": "h.md", "saved_at": time.time(), "paused": True, "paused_at": time.time()}), encoding="utf-8")
        log = self.run_watch(1)
        self.assertEqual(["stop 22222222"], self.calls("stop"), log)

    # protects: Flow
    def test_a_finished_talk_is_closed_for_good(self):
        self.agents(lead="idle", task="idle")
        self.registry_task()
        self.turn(self.projects / f"{TASK}.jsonl", 0)
        (self.state / "autostart-finish.json").write_text(json.dumps(
            [{"id": TASK, "short": "22222222", "name": "C: task", "project": str(self.project), "at": time.time()}]), encoding="utf-8")
        self.mode("super", [LEAD])
        log = self.run_watch(3)
        self.assertEqual(["stop 22222222"], self.calls("stop"), log)
        self.assertEqual("done", json.loads((self.registry / "sessions.json").read_text(encoding="utf-8"))[0]["status"], log)
        self.assertEqual([], self.closed())
        self.assertFalse((self.state / "autostart-finish.json").exists())

    # protects: Regression
    def test_a_session_he_writes_to_is_never_closed_under_him(self):
        self.agents(lead="idle", task="idle")
        self.registry_task()
        path = self.projects / f"{TASK}.jsonl"
        self.turn(path, 30)
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"type": "user", "turnOrigin": "human", "timestamp": now, "message": {"content": "Так"}}) + "\n")
        (self.state / "autostart-finish.json").write_text(json.dumps(
            [{"id": TASK, "short": "22222222", "name": "C: task", "project": str(self.project), "at": time.time() - 600}]), encoding="utf-8")
        log = self.run_watch(1)  # its end was asked for, the mode is over, he goes on in it
        self.assertIn("SAVING-FINISH-OFF C: task 22222222 (the owner wrote to it again)", log)
        self.mode("super", [LEAD], since=time.time() - 60)
        log = self.run_watch(2)
        self.assertEqual([], self.calls("stop"), log)
        self.assertIn("C: task", json.loads((self.state / "autostart-stop.json").read_text(encoding="utf-8"))["keep"])

    # protects: Regression
    def test_a_held_line_never_takes_a_waiting_event_with_it(self):
        self.registry_task()
        self.mode("saving")
        (self.bin / "check.txt").write_text("restart | - | - | 9.9 | 9.9\n" + STALE_LINE + "\n", encoding="utf-8")
        log = self.run_watch(2)
        self.assertEqual(1, len(self.wakes()), log)
        self.assertNotIn("restart requested", self.message(self.wakes()[0]))


if __name__ == "__main__":
    unittest.main()
