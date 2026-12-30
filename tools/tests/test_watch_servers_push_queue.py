"""The Watcher (plugins/pc-kit/scripts/watch-servers.ps1). Dated pushes other plugins leave in the push queue folder
(Invoke-PushQueue; docs/features/claude-updates-news.md). Uses the harness of watch_servers_harness.py."""
import json
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also when run by module name, not only by discover
from watch_servers_harness import LEAD, LEAD_SID, WatchServersWakeHarness  # noqa: E402

DAY = ("-PushNightFrom", "0", "-PushNightTo", "0")  # no night, whatever the clock of the test run
NIGHT = ("-PushNightFrom", "0", "-PushNightTo", "24")


class PushQueueTest(WatchServersWakeHarness):
    def put(self, push_id, text, at=-60, expires=3600, n=1, **more):
        folder = self.state / "push-queue"
        folder.mkdir(exist_ok=True)
        now = time.time()
        (folder / f"{push_id}--{n}.json").write_text(json.dumps(
            {"id": push_id, "text": text, "at": now + at, "expires": now + expires, **more}, ensure_ascii=False),
            encoding="utf-8")

    def left(self):
        return sorted(f.name for f in (self.state / "push-queue").glob("*.json"))

    def pushes(self):
        return [self.push(w) for w in self.wakes()]

    # protects: Flow
    def test_due_push_goes_once_and_its_other_wordings_and_covered_reminder_never(self):
        self.put("a", "Claude дає подарунок до завтра", covers=["a-end"])
        self.put("a", "Claude дає подарунок до сьогодні", n=2)
        self.put("a-end", "Подарунок згорить завтра", needs="a")
        self.put("later", "ще не час", at=3000)
        log = self.run_watch(4, *DAY)
        self.assertEqual(["Claude дає подарунок до завтра"], self.pushes(), log)
        self.assertEqual(LEAD, self.to(self.wakes()[0]))
        self.assertEqual(["later--1.json"], self.left())
        self.put("a", "Claude дає подарунок до завтра")
        self.run_watch(2, *DAY)  # a new Watcher run remembers the id
        self.assertEqual(1, len(self.wakes()))

    # protects: Contract
    def test_memory_push_goes_once_with_the_text_for_the_chat_and_waits_out_the_night(self):
        file = self.pult / "memory" / "push.json"  # what plugins/pc-kit/scripts/pc_memory.py leaves
        file.parent.mkdir(parents=True)
        file.write_text(json.dumps({"id": "m1", "text": "Бракує пам'яті: «M: x»", "detail": "**Бракує пам'яті:** x\n\n- Чекає"},
                                   ensure_ascii=False), encoding="utf-8")
        self.run_watch(2, *NIGHT)
        self.assertEqual((True, []), (file.exists(), self.wakes()))
        log = self.run_watch(3, *DAY)
        self.assertEqual((False, 1), (file.exists(), len(self.wakes())), log)
        lines = self.message(self.wakes()[0]).split("\n")
        self.assertEqual(["Бракує пам'яті: «M: x»", "**Бракує пам'яті:** x", "", "- Чекає"], lines[2:])
        self.assertTrue([line for line in log if line.startswith("WAKE-TAKEN phone")], log)

    # protects: Rule
    def test_no_push_of_a_benefit_the_owner_pressed_until_the_mark_is_taken_away(self):
        mark = self.state / "benefit-pressed.json"
        mark.write_text(json.dumps({"20261224-reset-1": {"at": 1, "end": 2}, "https://x/y": {}}), encoding="utf-8")
        self.put("claude-20261224-reset-1-end-202612250859-1766600000", "Скидання згорить завтра")
        self.put("claude-20261224-reset-12", "Інша вигода")
        log = self.run_watch(4, *DAY)
        self.assertEqual(["Інша вигода"], self.pushes(), log)
        mark.unlink()
        log = self.run_watch(4, *DAY)
        self.assertEqual(["Інша вигода", "Скидання згорить завтра"], self.pushes(), log)

    # protects: Flow
    def test_reminder_waits_for_its_first_push(self):
        self.put("b-end", "Подарунок згорить завтра", needs="b")
        self.run_watch(2, *DAY)
        self.assertEqual([], self.pushes())
        self.put("b", "Claude дає подарунок")
        self.run_watch(5, *DAY)
        self.assertEqual(["Claude дає подарунок", "Подарунок згорить завтра"], self.pushes())

    # protects: Rule
    def test_night_and_full_stop_hold_a_push_and_an_expired_one_is_dropped(self):
        self.put("live", "Claude дає подарунок")
        self.put("over", "старе", at=-900, expires=-10)
        stop = self.state / "autostart-stop.json"
        stop.write_text(json.dumps({"since": 1, "until": None, "keep": []}), encoding="utf-8")
        self.run_watch(2, *DAY)
        self.assertEqual([], self.wakes())
        self.assertEqual(["live--1.json", "over--1.json"], self.left())
        stop.unlink()
        log = self.run_watch(2, *NIGHT)
        self.assertEqual([], self.wakes())
        self.assertIn("PUSH-EXPIRED over", log)
        self.run_watch(3, *DAY)
        self.assertEqual(["Claude дає подарунок"], self.pushes())

    # protects: Rule
    def test_push_with_no_live_session_expires_and_the_next_wording_is_still_sent(self):
        self.config(lead=False, server=True)
        self.put("c", "до завтра", expires=3600)
        self.put("c", "до сьогодні", at=3600, expires=7200, n=2)
        self.run_watch(2, "-MaxHeals", "0", "-WakeDownSec", "9999", *DAY)
        pending = self.pult / "wake-pending.json"
        items = json.loads(pending.read_text(encoding="utf-8"))
        held = [i for i in items if i["Cause"] == "queued"]
        self.assertEqual(1, len(held), items)
        held[0].update(Expires=time.time() - 1, NextTry=0)  # the time of the first wording passed
        pending.write_text(json.dumps(held), encoding="utf-8")
        self.put("c", "до завтра", expires=-1)
        self.put("c", "до сьогодні", at=-1, n=2)
        self.config(lead=True)
        log = self.run_watch(4, *DAY)
        self.assertEqual(["до сьогодні"], self.pushes(), log)

    # protects: Bug
    def test_expired_push_a_session_already_has_counts_as_sent(self):
        self.put("d", "до завтра", expires=-1)
        self.put("d", "до сьогодні", n=2)
        now = time.time()
        for sent, expected in ((now - 60, []), (now - 700, [])):  # still waited for; then taken as sent
            (self.pult / "wake-pending.json").write_text(json.dumps([{
                "Id": "x-1", "Target": "phone", "Kind": "phone", "Cause": "queued", "Text": "до завтра", "Tries": 1,
                "Sent": sent, "NextTry": 0, "Expires": now - 1, "SessionId": LEAD_SID, "Relay": LEAD, "Created": sent,
                "EventKeys": ["push|d"], "Kinds": ["queued"], "Lines": [], "Marks": [{"Tool": "push", "Id": "d"}]}]),
                encoding="utf-8")
            with open(self.lead_transcript, "a", encoding="utf-8") as out:
                out.write(json.dumps({"type": "user", "isMeta": True, "origin": {"kind": "peer"},
                                      "message": {"role": "user", "content": "[EVT-x-1] Watcher: ..."}}) + "\n")
            self.agents(lead="busy")
            log = self.run_watch(2, *DAY)
            self.assertEqual(expected, self.pushes(), log)
        state = json.loads((self.pult / "wake-state.json").read_text(encoding="utf-8"))
        self.assertIn("d", state["PushSent"])

    # protects: Bug
    def test_unreadable_file_is_named_and_the_others_go(self):
        self.put("good", "Claude дає подарунок")
        (self.state / "push-queue" / "bad.json").write_text("{", encoding="utf-8")
        log = self.run_watch(3, *DAY)
        self.assertEqual(["Claude дає подарунок"], self.pushes())
        self.assertEqual(1, len([line for line in log if "queued push bad.json unreadable" in line]), log)


if __name__ == "__main__":
    unittest.main()
