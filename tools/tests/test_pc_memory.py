"""plugins/pc-kit/scripts/pc_memory.py: one place decides who gets the PC's memory (docs/features/
share-pc-memory-between-projects.md). Runs the script on a temp state folder with a fake free-memory figure, fake process and
session lists, a stub `claude` and a stub sessions.py, so no real session, program or letter is touched."""
import contextlib
import datetime
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

PLUGINS = Path(__file__).resolve().parents[2] / "plugins"
SCRIPT = PLUGINS / "pc-kit" / "scripts" / "pc_memory.py"
HOOK = PLUGINS / "pc-kit" / "hooks" / "raw-session-start.py"
LEAD_SID, TASK_SID, OTHER_SID = "aaaaaaaa-1", "bbbbbbbb-2", "cccccccc-3"

# Records its arguments, writes the session's file and prints what `claude --bg` prints. fail.txt: it fails.
CLAUDE = r'''import json, os, sys, time, uuid
from pathlib import Path
d = Path(__file__).parent
if (d / "fail.txt").exists():
    print("boom"); sys.exit(1)
a = sys.argv[1:]
short = uuid.uuid4().hex[:8]
with open(d / "started.jsonl", "a", encoding="utf-8") as f:
    f.write(json.dumps({"name": a[a.index("--name") + 1], "args": a, "cwd": os.getcwd()}) + "\n")
(d / "sessions" / (short + ".json")).write_text(json.dumps({"pid": 900000 + int(short[:4], 16), "sessionId": short + "-full", "jobId": short,
    "name": a[a.index("--name") + 1], "cwd": os.getcwd(), "status": "busy", "startedAt": time.time() * 1000}), encoding="utf-8")
sys.stdout.reconfigure(encoding="utf-8")
print("backgrounded \u00b7 " + short + " \u00b7 x")
'''
SESSIONS = r'''import json, sys
from pathlib import Path
a = sys.argv[1:]
row = {"args": a}
if "--text-file" in a:
    row["text"] = Path(a[a.index("--text-file") + 1]).read_text(encoding="utf-8")
with open(Path(__file__).parent / "devkit.jsonl", "a", encoding="utf-8") as f:
    f.write(json.dumps(row) + "\n")
'''


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    with mock.patch.object(sys, "path", [str(path.parent), *sys.path]):
        spec.loader.exec_module(module)
    return module


class PcMemoryTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        for name in ("sessions", "logs", "game/.claude", "game/.git", "site/.git"):
            (self.tmp / name).mkdir(parents=True)
        (self.tmp / "claude.py").write_text(CLAUDE, encoding="utf-8")
        (self.tmp / "devkit.py").write_text(SESSIONS, encoding="utf-8")
        (self.tmp / "prompt.txt").write_text('Рядок 1\nрядок "2"', encoding="utf-8")
        (self.tmp / "servers.psd1").write_text("", encoding="utf-8")
        self.game, self.site = self.tmp / "game", self.tmp / "site"
        self.free(10000)
        self.procs()
        self.pc_log()

    # ---- the fake PC ----

    def free(self, mb):
        (self.tmp / "free.txt").write_text(str(mb))

    def procs(self, *rows):
        (self.tmp / "procs.json").write_text(json.dumps([
            {"pid": pid, "parent": 1, "name": name, "path": "", "line": line, "mb": mb, "created": time.time()}
            for pid, name, line, mb in rows]), encoding="utf-8")

    def pc_log(self, foreground="chrome", minutes=40):
        """The PC logger's file: a row a minute, the last one now; `foreground` in front 5 minutes ago."""
        for old in (self.tmp / "logs").glob("pc-*.csv"):  # just after midnight yesterday's file of the call before would fill the gap
            old.unlink()
        rows = {}
        for back in range(minutes, -1, -1):
            at = datetime.datetime.now() - datetime.timedelta(minutes=back)
            rows.setdefault(f"{at:%Y-%m-%d}", []).append(f'"{at:%Y-%m-%d %H:%M:%S}","{foreground if back == 5 else "chrome"}","1"')
        for day, lines in rows.items():
            (self.tmp / "logs" / f"pc-{day}.csv").write_text("\n".join(['"Time","Foreground","IdleSec"', *lines]), encoding="utf-8-sig")

    def session(self, sid, name, folder, status="busy"):
        (self.tmp / "sessions" / f"{sid}.json").write_text(json.dumps(
            {"pid": 1, "sessionId": sid, "name": name, "cwd": str(folder), "status": status}), encoding="utf-8")

    def unity(self, in_use="-", lower="-", close="-"):
        def command(code):
            return code if code == "-" else f'"{sys.executable}" -c "{code}"'
        (self.game / ".claude" / "dev-kit.md").write_text(
            "# x\n\n## memory\n\n| Program | Size MB | Processes | In use | Lower | Close |\n|---|---|---|---|---|---|\n"
            f"| Unity | 3000 | Unity.exe | {command(in_use)} | {command(lower)} | {command(close)} |\n\n## other\n", encoding="utf-8")

    def env(self, sid=""):
        env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}
        return dict(env, PC_MEMORY_DIR=str(self.tmp / "state"), DEV_KIT_STATE_DIR=str(self.tmp), PC_MEMORY_TEST_FREE=str(self.tmp / "free.txt"),
                    PC_MEMORY_TEST_PROCS=str(self.tmp / "procs.json"), PC_MEMORY_SESSIONS_DIR=str(self.tmp / "sessions"),
                    PC_MEMORY_TEST_ALL_ALIVE="1", PC_MEMORY_PCLOGS=str(self.tmp / "logs"), PC_MEMORY_MIN_FREE_MB="1500",
                    PC_MEMORY_CLAUDE=str(self.tmp / "claude.py"), PC_MEMORY_SESSIONS_PY=str(self.tmp / "devkit.py"),
                    PC_MEMORY_SERVERS=str(self.tmp / "servers.psd1"), CLAUDE_CODE_SESSION_ID=sid)

    def call(self, *words, cwd=None, sid="", given=None):
        done = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT), *words], cwd=cwd or self.tmp, env=self.env(sid),
                              capture_output=True, timeout=120, encoding="utf-8", input=given)
        return done.returncode, done.stdout

    def start(self, name, *more):
        return self.call("session", "--name", name, "--cwd", str(self.site), "--prompt-file", str(self.tmp / "prompt.txt"), *more)

    def serve(self):
        self.assertEqual(0, self.call("serve")[0], self.log())

    def state(self):
        return json.loads((self.tmp / "state" / "state.json").read_text(encoding="utf-8"))

    def shift(self, seconds):
        """Every time in the state moves back, as if `seconds` had passed."""
        def moved(value):
            if isinstance(value, dict):
                return {k: moved(v) for k, v in value.items()}
            if isinstance(value, list):
                return [moved(v) for v in value]
            return value - seconds if isinstance(value, float) and value > 1e9 else value
        (self.tmp / "state" / "state.json").write_text(json.dumps(moved(self.state())), encoding="utf-8")

    def rows(self, name):
        path = self.tmp / name
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []

    def started(self):
        return [row["name"] for row in self.rows("started.jsonl")]

    def letters(self):
        return [row for row in self.rows("devkit.jsonl") if "post" in row["args"]]

    def log(self):
        path = self.tmp / "state" / "memory.log"
        return path.read_text(encoding="utf-8") if path.exists() else ""

    def running_unity(self, mb=5000):
        """Unity started by the task session through the script, and grown."""
        self.session(TASK_SID, "M: Гра", self.game)
        self.assertEqual(0, self.call("program", "--program", "Unity", "--why", "bake", cwd=self.game, sid=TASK_SID)[0])
        self.procs((50, "Unity.exe", f"Unity.exe -projectPath {self.game}", mb))
        self.serve()
        self.assertEqual("running", self.state()["programs"][0]["state"], self.log())

    def one_waits(self):
        self.free(1600)
        self.assertEqual(75, self.start("M: Нова")[0])

    # ---- the queue ----

    # protects: Rule
    def test_three_starts_at_once_with_room_for_one_give_one_start_and_two_in_the_queue(self):
        self.free(1500 + 1000 + 300)
        with ThreadPoolExecutor(3) as pool:
            codes = sorted(code for code, _ in pool.map(self.start, ("M: 1", "M: 2", "M: 3")))
        self.assertEqual([0, 75, 75], codes, self.log())
        self.assertEqual(1, len(self.started()))
        self.free(9000)
        self.serve()
        self.assertEqual(["M: 1", "M: 2", "M: 3"], sorted(self.started()), self.log())
        self.assertEqual([], self.state()["queue"])

    # protects: Bug
    def test_replay_of_the_mass_start_that_got_leads_closed_keeps_the_memory_free(self):
        # 2026-12-30: at the weekly reset the queue let 9 new sessions start in 3 minutes; their builds and tests took the memory and
        # Claude closed idle leads. Seconds after 16:00 -> the lowest free GB of each half minute (the PC log), the times each new session
        # asked and really started (memory.log). A session not started yet has not taken its memory: 450-690 MB within 4 minutes, a guess.
        seen = {int(k): float(v) * 1024 for k, v in (row.split(":") for row in (
            "30:6.6 60:6.3 90:5.9 120:4.9 150:2.8 180:2.9 210:3.3 240:2.5 270:2.1 300:2.4 330:1.3 360:1 390:1.8 420:0.9 "
            "450:0.8 480:0.8 510:1.2 540:0.5 570:1 600:0.5 630:0.6 660:0.8 690:0.9 720:0.8 750:1.2 780:1.6 810:1.8 840:3.5 "
            "870:2.9 930:1.9 990:1.4 1020:2.1 1050:1.5 1110:2.5 1140:2.9 1170:1.8 1200:1.1 1260:1.7 1290:1.1 1350:2 "
            "1410:2.9 1440:1.9 1470:2.1 1530:2 1590:2.8 1620:2.2 1650:2.9 1680:1.8 1740:1.5 1770:2.4 1830:2.6 1860:2.9 "
            "1890:2.1 1920:2 1950:1.9 1980:2 2010:1.9 2040:3.5 2070:3.7 2100:3.6 2130:3.2 "
        ).split())}
        asks = {"Retro: 1": (101, 103), "Retro: 2": (116, 118), "M: 1": (138, 144), "M: 2": (142, 147), "M: 3": (146, 151), "Retro: 3": (196, 199),
                "Retro: 4": (206, 217), "Retro: 5": (219, 225), "M: 4": (261, 294), "M: 5": (387, 1849)}
        pm, base = load(SCRIPT), 1.8e9
        with mock.patch.dict(os.environ, {"PC_MEMORY_DIR": str(self.tmp / "state"), "DEV_KIT_STATE_DIR": str(self.tmp)}):
            for growth in (450, 690):
                state, begun, lowest = json.loads(json.dumps(pm.EMPTY)), {}, 99999

                def taken(start, now):
                    return growth * min(1, max(0, now - start) / 240)

                def free_at(now):
                    late = sum(taken(real, now) - taken(begun.get(name, 1e9), now) for name, (_, real) in asks.items())
                    return seen[max(k for k in seen if k <= now)] + late
                for now in range(90, 2100, 1):
                    lowest = min(lowest, free_at(now))
                    due = [name for name, (asked, _) in asks.items() if asked == now or (now % 60 == 0 and asked < now)]
                    for name in due:
                        if name in begun:
                            continue
                        with mock.patch.object(pm, "free_mb", lambda: free_at(now)):
                            rank = pm.rank_of(name)
                            go, _ = pm.ask_for(state, pm.new_item("session", name, "x", pm.session_mb(state, rank), rank, base + now, key=name),
                                               1536, base + now)
                        if go:
                            begun[name] = now
                with self.subTest(growth=growth):
                    self.assertGreaterEqual(lowest, 1500, begun)
                    self.assertGreaterEqual(len([1 for start in begun.values() if start < 300]), 3, "the first ones do not wait")
                    self.assertEqual(sorted(asks), sorted(begun), "all of them start in the end")

    # protects: Rule
    def test_new_session_counts_as_one_gigabyte_for_ten_minutes_and_a_talk_as_its_process(self):
        self.free(1500 + 1000 + 900)
        self.assertEqual(0, self.start("M: 1")[0])
        self.assertEqual(75, self.start("M: 2")[0])
        self.shift(500)
        self.serve()
        self.assertEqual(["M: 1"], self.started(), "its work still counts")
        self.assertEqual(0, self.start("Discuss: 1")[0])
        self.shift(200)
        self.serve()
        self.assertEqual(["M: 1", "Discuss: 1", "M: 2"], self.started(), self.log())

    # protects: Rule
    def test_new_session_that_went_idle_gives_its_promise_back_early(self):
        self.free(1500 + 1000 + 900)
        self.start("M: 1")
        self.start("M: 2")
        entry = next((self.tmp / "sessions").glob("*.json"))
        busy = entry.read_text(encoding="utf-8")
        for status, back, started in (("idle", 60, 1), ("shell", 100, 1), ("idle", 0, 2)):
            entry.write_text(json.dumps(dict(json.loads(busy), status=status)), encoding="utf-8")
            self.shift(back)
            self.serve()
            self.assertEqual(started, len(self.started()), (status, back))

    # protects: Edge
    def test_memory_promised_to_a_session_that_ended_is_free_again(self):
        pm = load(SCRIPT)
        state = {"reservations": [{"key": "a", "mb": 1000, "until": time.time() + 600, "pids": [4000000]},
                                  {"key": "b", "mb": 1000, "until": time.time() + 600, "pids": []}]}
        self.assertEqual(1000, pm.reserved(state, time.time()))

    # protects: Bug
    def test_return_somebody_else_made_holds_no_place_and_one_that_came_back_gives_its_promise_up(self):
        # 2026-12-30: eight sessions brought back by hand still stood in the queue before the others.
        self.free(1000)
        for name, key in (("Discuss: A", "aaaa1111"), ("Discuss: B", "bbbb2222")):
            self.assertEqual(75, self.call("return", "--name", name, "--id", key)[0])
        both = ("fits", "--id", "aaaa1111", "--id", "bbbb2222")
        self.assertEqual(75, self.call(*both)[0])
        self.free(1500 + 400)
        self.assertEqual(0, self.call(*both)[0])
        self.assertEqual(75, self.call("fits", "--id", "bbbb2222")[0], "A, which nobody asked about, is the one that fits")
        self.session("x", "Discuss: A", self.site, "idle")
        self.assertEqual(0, self.call("return", "--name", "Discuss: B", "--id", "bbbb2222")[0], self.log())
        self.assertEqual([], self.state()["queue"])
        self.assertEqual(75, self.call("return", "--name", "Discuss: C", "--id", "cccc3333")[0], "B's size is promised")
        self.session("y", "Discuss: B", self.site, "idle")
        self.shift(21)
        self.assertEqual(0, self.call("fits", "--id", "cccc3333")[0])

    # protects: Bug
    def test_failed_ask_for_a_return_is_no_yes(self):
        # A 0 would let every closed session back at once, uncounted: the crowd that made Claude close them all.
        pm = load(SCRIPT)
        with mock.patch.dict(os.environ, {"PC_MEMORY_DIR": str(self.tmp / "state")}), \
                mock.patch.object(pm, "ask_for", side_effect=OSError("broken")), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(1, pm.main(["return", "--name", "M: A", "--id", "aaaa1111"]))

    # protects: Contract
    def test_queued_session_starts_later_with_its_prompt_model_folder_and_registry_record(self):
        self.free(1600)
        code, out = self.start("M: x", "--model", "sonnet", "--effort", "low", "--arg=--add-dir=C:/a", "--task", "plans/x.md", "--estimate", "30")
        self.assertEqual((75, True), (code, out.startswith("queued | M: x | place 1")))
        (self.tmp / "prompt.txt").write_text("changed later", encoding="utf-8")
        self.assertEqual(75, self.start("M: x")[0])  # asked again: still one place
        self.free(9000)
        self.serve()
        self.assertEqual(["M: x"], self.started())
        args = self.rows("started.jsonl")[0]["args"]
        self.assertEqual('Рядок 1\nрядок "2"', args[-1])
        self.assertEqual(("sonnet", "low"), (args[args.index("--model") + 1], args[args.index("--effort") + 1]))
        self.assertIn("--add-dir=C:/a", args)
        self.assertEqual(os.path.normcase(self.site), os.path.normcase(self.rows("started.jsonl")[0]["cwd"]))
        add = next(row["args"] for row in self.rows("devkit.jsonl") if "add" in row["args"])
        self.assertEqual(["plans/x.md", "30"], [add[add.index("--task") + 1], add[add.index("--estimate") + 1]])
        self.assertTrue(add[add.index("--id") + 1].endswith("-full"))
        self.assertIn("--quiet", self.letters()[0]["args"])
        self.assertEqual([], list((self.tmp / "state" / "prompts").iterdir()))

    # protects: Bug
    def test_session_in_no_registry_is_kept_open_by_the_watcher(self):
        # «Discuss: Ідеї», 2026-12-27: started with no --task, so nothing pinned it and Claude closed it after 8 h.
        self.assertEqual(0, self.start("Discuss: Ідеї")[0])
        self.start("Retro: x")
        self.start("Discuss: у реєстрі", "--task", "plans/x.md")
        kept = list((self.tmp / "started").iterdir())
        self.assertEqual(["Discuss: Ідеї"], [path.read_text(encoding="utf-8") for path in kept])
        self.assertRegex(kept[0].name, "^[0-9a-f]{8}$")

    # protects: Rule
    def test_order_is_the_owners_talks_then_returns_then_new_sessions(self):
        self.free(1600)
        self.start("M: перша")
        self.call("return", "--name", "M: стара", "--id", "r1")
        self.start("Discuss: розмова")
        self.free(1500 + 400 + 100)  # room for one
        self.assertEqual(75, self.call("return", "--name", "M: стара", "--id", "r1")[0])
        self.serve()
        self.assertEqual(["Discuss: розмова"], self.started())
        self.shift(200)  # its promise ended: room for one again
        self.serve()
        self.assertEqual(["Discuss: розмова"], self.started(), "the returning session goes before the new one")
        self.assertEqual(0, self.call("return", "--name", "M: стара", "--id", "r1")[0])

    # protects: Rule
    def test_small_start_passes_a_large_one_that_does_not_fit(self):
        self.unity()
        self.session(TASK_SID, "M: Гра", self.game)
        self.free(3000)
        self.assertEqual(75, self.call("program", "--program", "Unity", cwd=self.game, sid=TASK_SID)[0])
        self.assertEqual(0, self.start("M: мала")[0])

    # protects: Edge
    def test_failed_queued_start_is_tried_in_three_rounds_then_told(self):
        self.one_waits()
        (self.tmp / "fail.txt").write_text("")
        self.free(9000)
        for left in (1, 1, 0):
            self.serve()
            self.assertEqual(left, len(self.state()["queue"]), self.log())
        self.assertIn("не запустилась", self.letters()[-1]["text"])

    # protects: Rule
    def test_a_broken_state_or_unknown_memory_lets_the_start_go(self):
        self.free("?")
        self.assertEqual(0, self.start("M: 1")[0])
        self.free(100)
        for name in ("state.json", "state.prev.json"):
            (self.tmp / "state" / name).write_text("{broken", encoding="utf-8")
        self.assertEqual(0, self.start("M: 2")[0])
        self.assertEqual(["M: 1", "M: 2"], self.started())
        self.assertEqual(75, self.start("M: 3")[0], "the next start is checked again")

    # protects: Edge
    def test_cancel_takes_a_session_off_the_queue(self):
        self.one_waits()
        self.assertEqual(0, self.call("cancel", "--name", "M: Нова")[0])
        self.assertEqual([], self.state()["queue"])

    # protects: Rule
    def test_nothing_starts_during_a_hold_or_the_full_stop(self):
        self.one_waits()
        self.free(9000)
        for name, text in (("hold", ""), ("autostart-stop.json", '{"since": 1, "until": null}')):
            (self.tmp / name).write_text(text, encoding="utf-8")
            self.serve()
            self.assertEqual([], self.started(), name)
            (self.tmp / name).unlink()
        self.serve()
        self.assertEqual(["M: Нова"], self.started())

    # protects: Rule
    def test_a_talk_the_owner_asked_for_starts_from_the_queue_during_the_full_stop(self):
        self.free(1600)
        self.start("M: Нова")
        self.start("Discuss: розмова")
        (self.tmp / "autostart-stop.json").write_text('{"since": 1, "until": null}', encoding="utf-8")
        self.free(9000)
        (self.tmp / "hold").write_text("", encoding="utf-8")
        self.serve()
        self.assertEqual([], self.started())
        (self.tmp / "hold").unlink()
        self.serve()
        self.assertEqual(["Discuss: розмова"], self.started())

    # protects: Rule
    def test_super_saving_mode_starts_only_what_the_owner_said_yes_to(self):
        self.free(1600)
        self.start("Retro: site")
        self.start("M: Нова")
        switch = self.tmp / "autostart-stop.json"
        switch.write_text('{"since": 1, "until": null, "mode": "saving"}', encoding="utf-8")
        self.free(9000)
        self.serve()
        self.assertEqual(["M: Нова"], self.started())
        self.free(1600)
        self.start("Discuss: стара")
        switch.write_text('{"since": 1, "until": null, "mode": "super"}', encoding="utf-8")
        self.free(9000)
        self.serve()
        code, out = self.start("M: Ще")
        self.assertEqual((1, True), (code, "--approved" in out), out)
        self.assertEqual(["M: Нова"], self.started())
        self.assertEqual(0, self.start("M: Ще", "--approved", "Так")[0])
        self.assertEqual(["M: Нова", "M: Ще"], self.started())
        self.assertEqual(76, self.call("raw", "--name", "x")[0])

    # protects: Edge
    def test_start_whose_answer_was_lost_is_not_made_twice(self):
        self.free(1600)
        self.start("M: Нова", "--task", "plans/x.md")
        (self.tmp / "sessions" / "x.json").write_text(json.dumps({"pid": 5, "sessionId": "x-full", "jobId": "12345678", "name": "M: Нова",
            "cwd": str(self.site), "status": "busy", "startedAt": (time.time() + 1) * 1000}), encoding="utf-8")
        state = self.state()
        state["queue"][0].update(tries=1, tried=time.time() - 1)  # its first try was cut off
        (self.tmp / "state" / "state.json").write_text(json.dumps(state), encoding="utf-8")
        self.free(9000)
        self.serve()
        self.assertEqual(([], []), (self.started(), self.state()["queue"]))
        self.assertTrue([row for row in self.rows("devkit.jsonl") if "add" in row["args"] and "x-full" in row["args"]])

    # protects: Rule
    def test_predecessor_that_came_back_is_not_taken_for_the_queued_session(self):
        self.free(1600)
        self.start("M: Нова")
        (self.tmp / "sessions" / "x.json").write_text(json.dumps({"pid": 5, "sessionId": "x-full", "jobId": "12345678", "name": "M: Нова",
            "cwd": str(self.site), "status": "busy", "startedAt": (time.time() + 1) * 1000}), encoding="utf-8")
        self.free(9000)
        self.serve()
        self.assertEqual((["M: Нова"], []), (self.started(), self.state()["queue"]))

    # ---- programs ----

    # protects: Rule
    def test_program_the_owner_opened_after_ours_ended_is_never_closed(self):
        self.unity(close="open('closed','w')")
        self.running_unity()
        self.session(TASK_SID, "M: Гра", self.game, "idle")
        self.one_waits()
        self.procs((77, "Unity.exe", f"Unity.exe -projectPath {self.game}", 5000))
        self.serve()
        self.assertEqual([], self.state()["programs"], self.log())
        self.assertFalse((self.game / "closed").exists())

    # protects: Rule
    def test_critical_mark_set_while_the_use_is_checked_stops_the_close(self):
        until = datetime.datetime.now() + datetime.timedelta(hours=1)
        self.unity(close="open('closed','w')")
        self.running_unity()
        self.session(TASK_SID, "M: Гра", self.game, "idle")
        self.one_waits()
        # The «in use» check itself writes the mark, as a session would in that moment.
        (self.game / "mark.py").write_text(
            "import json, os\np = os.path.join(os.environ['PC_MEMORY_DIR'], 'state.json')\ns = json.load(open(p, encoding='utf-8'))\n"
            f"s['critical'].append(dict(program='Unity', project={str(self.game)!r}, until={until.timestamp()}, why='x'))\n"
            "json.dump(s, open(p, 'w', encoding='utf-8'))\n", encoding="utf-8")
        self.unity(in_use="exec(open('mark.py').read())", close="open('closed','w')")
        self.serve()
        self.assertFalse((self.game / "closed").exists(), self.log())
        self.assertIn("KEPT Unity", self.log())

    # protects: Rule
    def test_session_that_starts_to_work_while_the_use_is_checked_stops_the_close_and_a_queued_start_is_told(self):
        self.unity(close="open('closed','w')")
        self.running_unity()
        self.session(TASK_SID, "M: Гра", self.game, "idle")
        self.one_waits()
        # The «in use» check itself wakes the session, which asks for the program and is queued: the close is on.
        busy = json.dumps({"pid": 1, "sessionId": TASK_SID, "name": "M: Гра", "cwd": str(self.game), "status": "busy"})
        (self.game / "wake.py").write_text(
            f"import subprocess, sys\nopen({str(self.tmp / 'sessions' / (TASK_SID + '.json'))!r}, 'w', encoding='utf-8').write({busy!r})\n"
            f"import os\nos.environ['CLAUDE_CODE_SESSION_ID'] = {TASK_SID!r}\n"
            f"r = subprocess.run([sys.executable, '-X', 'utf8', {str(SCRIPT)!r}, 'program', '--program', 'Unity'])\n"
            "open('asked', 'w').write(str(r.returncode))\n", encoding="utf-8")
        self.unity(in_use="exec(open('wake.py', encoding='utf-8').read())", close="open('closed','w')")
        self.serve()
        self.assertEqual((False, "75"), ((self.game / "closed").exists(), (self.game / "asked").read_text()), self.log())
        self.serve()
        self.assertTrue([row for row in self.letters() if "не закрито" in row["text"] and TASK_SID in row["args"]], self.log())
        self.assertEqual(["M: Нова"], [q["name"] for q in self.state()["queue"]])

    # protects: Rule
    def test_program_started_again_by_our_command_keeps_its_record(self):
        self.unity()
        self.running_unity()
        self.assertEqual(0, self.call("program", "--program", "Unity", "--pid", str(os.getpid()), cwd=self.game, sid=TASK_SID)[0])
        self.procs()  # the first run ended, the second does not show yet
        self.serve()
        self.assertEqual("granted", self.state()["programs"][0]["state"], self.log())
        self.assertEqual(1, len(self.rows("state/uses.jsonl")))
        self.procs((60, "Unity.exe", f"Unity.exe -projectPath {self.game}", 4000))
        self.serve()
        self.assertEqual(("running", 4000), tuple(self.state()["programs"][0][k] for k in ("state", "peak")), self.log())

    # protects: Bug (2026-12-24: a working session was missing from the list for the seconds of its custom compact)
    def test_session_in_a_worktree_that_moves_to_a_fresh_context_keeps_the_program(self):
        self.unity(close="open('closed','w')")
        self.running_unity()
        self.session(TASK_SID, "M: Гра", self.game, "idle")
        tree = self.game / ".claude" / "worktrees" / "skin"
        self.session(OTHER_SID, "Interaction: Шкіра", tree, "idle")
        self.serve()
        self.one_waits()
        (self.tmp / "sessions" / f"{OTHER_SID}.json").unlink()  # its process ended, the new one is not there yet
        self.serve()
        self.assertFalse((self.game / "closed").exists(), self.log())
        self.session("dddddddd-4", "Interaction: Шкіра", tree)  # back under a new id, at work: asked, not closed
        self.serve()
        self.assertFalse((self.game / "closed").exists(), self.log())
        self.assertIn("ASK Interaction: Шкіра", self.log())
        (self.tmp / "sessions" / "dddddddd-4.json").unlink()  # this one really ended
        state = self.state()
        state["asks"] = []
        for seen in state["seen"]:
            seen["at"] -= 200
        (self.tmp / "state" / "state.json").write_text(json.dumps(state), encoding="utf-8")
        self.serve()
        self.assertTrue((self.game / "closed").exists(), self.log())

    # protects: Contract
    def test_mark_on_an_undeclared_program_is_refused(self):
        self.unity()
        self.assertEqual(2, self.call("critical", "--program", "Untiy", "--until", "10:00", "--why", "x", cwd=self.game)[0])

    # protects: Flow
    def test_every_session_that_waits_for_one_program_is_told(self):
        self.unity()
        self.free(2000)
        for sid, name in ((TASK_SID, "M: Гра"), (OTHER_SID, "M: Друга")):
            self.session(sid, name, self.game)
            self.assertEqual(75, self.call("program", "--program", "Unity", cwd=self.game, sid=sid)[0])
        self.free(9000)
        self.serve()
        self.assertEqual({TASK_SID, OTHER_SID}, {row["args"][row["args"].index("--to-id") + 1] for row in self.letters()})
        for _ in range(2):  # asked twice before the program shows up: no second place
            self.assertEqual(0, self.call("program", "--program", "Unity", cwd=self.game, sid=TASK_SID)[0])

    # protects: Contract
    def test_queued_program_tells_its_session_and_holds_the_memory_until_it_comes(self):
        self.unity()
        self.session(TASK_SID, "M: Гра", self.game)
        self.free(2000)
        code, out = self.call("program", "--program", "Unity", cwd=self.game, sid=TASK_SID)
        self.assertEqual((75, True), (code, "Do not retry" in out))
        self.free(1500 + 3000 + 100)
        self.serve()
        self.assertIn("запусти ту саму команду", self.letters()[0]["text"])
        self.assertIn(TASK_SID, self.letters()[0]["args"])
        self.assertEqual(75, self.start("M: Нова")[0], "the memory is kept for Unity")
        self.assertEqual(0, self.call("program", "--program", "Unity", cwd=self.game, sid=TASK_SID)[0])

    # protects: Rule
    def test_queued_program_is_dropped_when_its_session_is_gone(self):
        self.unity()
        self.free(2000)
        self.assertEqual(75, self.call("program", "--program", "Unity", cwd=self.game, sid=TASK_SID)[0])
        self.serve()
        self.assertEqual([], self.state()["queue"])
        self.assertIn("--quiet", self.letters()[0]["args"])

    # protects: Rule
    def test_program_of_a_project_where_nobody_works_is_lowered_then_closed_with_a_quiet_letter(self):
        self.unity(lower="open('lowered','w')", close="open('closed','w')")
        self.running_unity()
        self.session(TASK_SID, "M: Гра", self.game, "idle")
        self.serve()
        self.assertFalse((self.game / "lowered").exists(), "nobody waits: nothing is touched")
        self.one_waits()
        self.serve()
        self.assertEqual((True, False), ((self.game / "lowered").exists(), (self.game / "closed").exists()), self.log())
        self.serve()
        self.assertTrue((self.game / "closed").exists(), self.log())
        self.assertEqual(75, self.call("use", "--program", "Unity", cwd=self.game)[0], "it is closing")
        self.procs()
        self.serve()
        self.assertEqual([], self.state()["programs"])
        self.assertEqual((5000, "bake", "M: Гра"), tuple(self.rows("state/uses.jsonl")[0][k] for k in ("peak", "why", "session_name")))
        told = [row for row in self.letters() if "Unity" in row["text"]]
        self.assertEqual(2, len(told))
        self.assertTrue(all("--quiet" in row["args"] and "L: game" in row["args"] for row in told), told)

    # protects: Rule
    def test_program_in_use_is_never_closed(self):
        def owner():
            self.pc_log(foreground="Unity")

        def gap():
            self.pc_log(minutes=3)

        def critical():
            until = datetime.datetime.now() + datetime.timedelta(hours=1)
            self.call("critical", "--program", "Unity", "--until", f"{until:%H:%M}", "--why", "запікання", cwd=self.game)

        def runner():
            self.call("use", "--program", "Unity", "--pid", str(os.getpid()), cwd=self.game)

        def broken():
            self.unity(in_use="raise SystemExit(1)", close="open('closed','w')")

        def play():
            self.unity(in_use="raise SystemExit(3)", close="open('closed','w')")

        self.unity(close="open('closed','w')")
        self.running_unity()
        self.session(TASK_SID, "M: Гра", self.game, "idle")
        self.one_waits()
        saved = self.state()
        for case in (owner, gap, critical, runner, broken, play):
            with self.subTest(case=case.__name__):
                (self.tmp / "state" / "state.json").write_text(json.dumps(saved), encoding="utf-8")
                self.unity(close="open('closed','w')")
                self.pc_log()
                case()
                self.serve()
                self.assertFalse((self.game / "closed").exists(), self.log())
                self.assertEqual("running", self.state()["programs"][0]["state"])

    # protects: Rule
    def test_program_with_no_start_record_or_older_than_its_record_is_the_owners(self):
        self.unity(close="open('closed','w')")
        self.procs((50, "Unity.exe", f"Unity.exe -projectPath {self.game}", 5000))
        self.one_waits()
        self.serve()
        self.free(9000)
        self.call("program", "--program", "Unity", cwd=self.game)
        rows = json.loads((self.tmp / "procs.json").read_text(encoding="utf-8"))
        rows[0]["created"] -= 600
        (self.tmp / "procs.json").write_text(json.dumps(rows), encoding="utf-8")
        self.free(1600)
        self.start("M: Ще одна")
        self.serve()
        self.assertEqual([], self.state()["programs"])
        self.assertFalse((self.game / "closed").exists())

    # protects: Edge
    def test_program_of_a_worktree_is_not_the_main_checkouts(self):
        self.unity()
        tree = self.game / ".claude" / "worktrees" / "a"
        self.session(TASK_SID, "M: Гра", self.game)
        self.call("program", "--program", "Unity", cwd=self.game, sid=TASK_SID)
        self.procs((50, "Unity.exe", f"Unity.exe -projectPath {tree}", 5000))
        self.serve()
        self.assertEqual("granted", self.state()["programs"][0]["state"])

    # ---- the guard ----

    def guard(self, *looks, free=1900, critical=False, foreground="chrome", hold=False, back=1):
        """What guard_step trims at each time of `looks` (seconds): pids. Sessions 10 (idle, host 9), 11 (busy), 12 (idle, the
        owner's own window); Unity 50 of an agent with a compiler 51 born after the last round; Unity 60 the owner started."""
        pm, base, trimmed = load(SCRIPT), time.time(), []
        self.unity()
        self.pc_log(foreground=foreground)
        record = {"program": "Unity", "folder": str(self.game), "project": str(self.game), "state": "running", "pids": [50],
                  "born": {"50": base - 100}}
        state = dict(json.loads(json.dumps(pm.EMPTY)), programs=[record], critical=[
            {"program": "Unity", "project": str(self.game), "until": base + 900}] if critical else [])
        tree = {1: (0, "claude.exe"), 9: (1, "claude.exe"), 10: (9, "claude.exe"), 8: (1, "claude.exe"), 11: (8, "claude.exe"),
                12: (2, "claude.exe"), 50: (3, "Unity.exe"), 51: (50, "UnityShaderCompiler.exe"), 60: (4, "Unity.exe")}
        live = [{"pid": pid, "name": f"M: {pid}", "kind": kind, "status": status} for pid, kind, status in (
            (10, "bg", "idle"), (11, "bg", "busy"), (12, "interactive", "idle"))]
        with mock.patch.dict(os.environ, {"PC_MEMORY_DIR": str(self.tmp / "pc" / "state"), "DEV_KIT_STATE_DIR": str(self.tmp),
                                          "PC_MEMORY_PCLOGS": str(self.tmp / "logs")}), \
                mock.patch.multiple(pm, free_mb=lambda: free, process_tree=lambda: tree, sessions=lambda: live,
                                    process_info=lambda pid: (base - 100 + pid - 50, 500 * (back if trimmed else 1)),
                                    trim=lambda pid: trimmed.append(pid) or True):
            pm.save(state)
            if hold:
                (self.tmp / "pc" / "hold").write_text("x")
            done, seen = {}, []
            for look in looks:
                if pm.guard_step(done, base + look):
                    pm.settle(done, base + look + 3)
                seen.append(sorted(trimmed))
                trimmed.clear()
            self.assertEqual(any(seen), bool(pm.load().get("low")))
        (self.tmp / "pc" / "hold").unlink(missing_ok=True)
        return seen

    # protects: Rule
    def test_memory_running_out_is_taken_back_from_idle_sessions_then_from_what_the_grown_program_does_not_touch(self):
        # 2026-12-30 22:38: 16 shader compilers took 4 GB in a minute, and Claude closed 10 sessions before anybody was asked.
        self.assertEqual([[9, 10], [], [50, 51], [], [50, 51], [9, 10]], self.guard(0, 1, 3, 7, 8, 60, back=0.5))
        self.assertEqual([[9, 10], [50, 51], [], [50, 51]], self.guard(0, 3, 30, 36), "it took all back at once: a longer pause")
        self.assertEqual([[], []], self.guard(0, 3, free=2048), "enough is free")
        self.assertEqual([[], []], self.guard(0, 3, hold=True))

    # protects: Rule
    def test_guard_leaves_a_critical_program_and_one_the_owner_used_lately(self):
        self.assertEqual([[9, 10], []], self.guard(0, 3, critical=True))
        self.assertEqual([[9, 10], []], self.guard(0, 3, foreground="Unity"))
        self.assertEqual([[9, 10], [50]], self.guard(0, 3, foreground="UnityShaderCompiler"), "a window he opened from the program is his")

    # protects: Bug
    def test_real_process_that_grew_after_its_start_gives_memory_back_and_goes_on(self):
        self.unity()
        grown = subprocess.Popen([sys.executable, "-c", "import time\nb=[]\nfor i in range(150): b.append(bytearray(b'x')*1048576)\n"
                                  "print('grown',flush=True)\ninput()\nprint(sum(x[5] for x in b),flush=True)"],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.addCleanup(grown.stdout.close)
        self.addCleanup(grown.kill)
        self.assertEqual("grown", grown.stdout.readline().strip())
        pm = load(SCRIPT)
        born, before = pm.process_info(grown.pid)
        # A venv's python.exe starts the real one as its child: the whole tree is looked at.
        state = dict(json.loads(json.dumps(pm.EMPTY)), programs=[{
            "program": "Unity", "folder": str(self.game), "project": str(self.game), "state": "running", "pids": [grown.pid],
            "born": {str(grown.pid): born}}])
        (self.tmp / "state").mkdir()
        (self.tmp / "state" / "state.json").write_text(json.dumps(state), encoding="utf-8")
        (self.tmp / "state" / "round").write_text("0")
        self.free(1500)
        env = {k: v for k, v in self.env().items() if k != "PC_MEMORY_TEST_PROCS"}
        done = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT), "guard", "--seconds", "9"], env=env, timeout=60)
        self.assertEqual(0, done.returncode)
        self.assertIn("TRIMMED Unity (", self.log())
        self.assertIn("GUARD ended", self.log())
        held = pm.process_info(grown.pid)
        self.assertIsNotNone(held, "it still runs")
        self.assertLess(held[1], max(before / 3, 40))
        out, _ = grown.communicate("\n", timeout=30)
        self.assertEqual(str(150 * ord("x")), out.strip(), "its memory is whole")

    # protects: Rule
    def test_after_a_low_spell_an_unused_program_is_freed_with_nobody_waiting_and_a_used_one_asked_about_only_while_low(self):
        def low():
            state = self.state()
            (self.tmp / "state" / "state.json").write_text(json.dumps(dict(state, low=time.time())), encoding="utf-8")
        self.unity(close="open('closed','w')")
        self.running_unity()
        self.session(TASK_SID, "M: Гра", self.game, "busy")
        low()
        self.free(5000)
        self.serve()
        self.assertEqual([], self.state()["asks"], "the trim was enough")
        self.free(1000)
        self.serve()
        asks = [row["text"] for row in self.letters() if row["text"].startswith("ПИТАННЯ - на ПК закінчується пам'ять")]
        self.assertEqual(1, len(asks), self.log())
        self.assertFalse((self.game / "closed").exists())
        state = dict(self.state(), asks=[])
        (self.tmp / "state" / "state.json").write_text(json.dumps(state), encoding="utf-8")
        self.session(TASK_SID, "M: Гра", self.game, "idle")
        self.free(5000)
        self.serve()
        self.assertTrue((self.game / "closed").exists(), self.log())

    # ---- the ask ----

    def asked(self):
        self.free(10000)
        self.unity(close="open('closed','w')")
        self.running_unity()
        self.session(LEAD_SID, "L: game", self.game, "busy")
        self.one_waits()
        self.serve()
        asks = [row for row in self.letters() if row["text"].startswith("ПИТАННЯ")]
        self.assertEqual(1, len(asks), self.log())
        self.assertIn(TASK_SID, asks[0]["args"], "the session that used it last is asked")
        self.assertFalse((self.game / "closed").exists())

    # protects: Rule
    def test_working_session_is_asked_and_yes_closes(self):
        self.asked()
        self.serve()
        self.assertFalse((self.game / "closed").exists())
        self.assertEqual(0, self.call("answer", "yes", cwd=self.game, sid=TASK_SID)[0])
        self.serve()
        self.assertTrue((self.game / "closed").exists(), self.log())

    # protects: Rule
    def test_no_or_silence_stops_nothing_and_is_not_asked_again_at_once(self):
        for silent in (False, True):
            with self.subTest(silent=silent):
                self.asked()
                if silent:
                    self.shift(601)
                    self.pc_log()
                else:
                    self.call("answer", "no", cwd=self.game, sid=TASK_SID)
                self.serve()
                self.session(TASK_SID, "M: Гра", self.game, "idle")  # it answered, or not, and ended its turn
                self.session(LEAD_SID, "L: game", self.game, "idle")
                self.serve()
                self.assertFalse((self.game / "closed").exists())
                self.assertEqual(1, len([row for row in self.letters() if row["text"].startswith("ПИТАННЯ")]))
                (self.tmp / "devkit.jsonl").unlink()
                (self.tmp / "state" / "state.json").unlink()

    # ---- the push ----

    # protects: Rule
    def test_one_push_per_shortage_after_ten_minutes(self):
        push = self.tmp / "state" / "push.json"
        self.procs((7, "chrome.exe", "", 1800), (8, "java.exe", "", 1200), (9, "claude.exe", "", 4000))
        self.one_waits()
        self.serve()
        self.assertFalse(push.exists())
        self.shift(660)
        self.serve()
        data = json.loads(push.read_text(encoding="utf-8"))
        self.assertLess(len(data["text"]), 200)
        for word in ("«M: Нова»", "Chrome (1.8 ГБ)", "java", "11 хв"):
            self.assertIn(word, data["text"])
        self.assertNotIn("claude", data["text"] + data["detail"])
        self.assertIn("Закрити можеш тільки ти: Chrome", data["detail"])
        push.unlink()  # the Watcher took it
        self.serve()
        self.assertFalse(push.exists(), "one push per shortage")
        self.free(9000)
        self.serve()  # the queue is empty: the shortage is over
        self.one_waits()
        self.shift(660)
        self.serve()
        self.assertTrue(push.exists(), "a new shortage")

    # protects: Rule
    def test_five_waiting_sessions_are_pushed_about_at_once(self):
        self.free(1600)
        for n in range(1, 6):
            self.serve()
            self.assertFalse((self.tmp / "state" / "push.json").exists(), n)
            self.start(f"M: {n}")
        self.serve()
        self.assertTrue((self.tmp / "state" / "push.json").exists())

    # protects: Rule
    def test_the_push_counts_the_open_sessions(self):
        self.start("Discuss: стара")
        pid = json.loads(next((self.tmp / "sessions").glob("*.json")).read_text(encoding="utf-8"))["pid"]
        self.procs((pid, "claude.exe", "", 2048))
        self.one_waits()
        self.shift(660)
        self.serve()
        data = json.loads((self.tmp / "state" / "push.json").read_text(encoding="utf-8"))
        self.assertIn("відкрито сесій: 1, 2.0 ГБ", data["text"])
        self.assertLess(len(data["text"]), 200)

    # ---- the hook and copies ----

    # protects: Contract
    def test_hook_holds_only_a_raw_new_session_without_memory(self):
        self.free(1600)
        for command, held in (('Push-Location x; claude --bg --name "M: a" --model opus -- "hi"', True), ("claude --bg --resume 1234 -- hi", False),
                              ("git log -- --bg", False), ("claude agents --json", False), ("echo 'claude --bg --name x'", False)):
            with self.subTest(command=command):
                done = subprocess.run([sys.executable, str(HOOK)], env=self.env(), capture_output=True, encoding="utf-8", timeout=60,
                                      input=json.dumps({"tool_name": "Bash", "tool_input": {"command": command}}))
                self.assertEqual((0, held), (done.returncode, "deny" in done.stdout), done.stderr)
        self.free(9000)
        done = subprocess.run([sys.executable, str(HOOK)], env=self.env(), capture_output=True, encoding="utf-8", timeout=60,
                              input=json.dumps({"tool_input": {"command": "claude --bg --name x -- hi"}}))
        self.assertEqual("", done.stdout)

    # protects: Contract
    def test_owner_prefixes_match_dev_kits(self):
        found = []
        for path in (SCRIPT, PLUGINS / "dev-kit" / "scripts" / "session_titles.py"):
            found.append(load(path))
        self.assertEqual(found[0].MARK.pattern, found[1].MARK_RE.pattern)
        self.assertEqual(sorted(found[0].OWNER_PREFIXES), sorted(found[1].LEAD_PREFIXES + found[1].TALK_PREFIXES))


if __name__ == "__main__":
    unittest.main()
