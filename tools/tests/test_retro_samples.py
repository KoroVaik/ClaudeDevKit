"""The sample stage of the retro (`retro_samples.py`): the talks with helpers in `rules-kit messages`, their finds, and
`rules-kit auto-picks`. Synthetic transcripts and a store built from dev-kit's schema, in temp folders."""
import datetime
import json
import os
import random
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
from test_retro import SessionMovesTestCase, owner_says  # noqa: E402
from test_retro_messages import MessagesFixture, ago, says, send, sent  # noqa: E402

import retro  # noqa: E402  (the path is set by test_retro)

AGENT = "a1b2c3d4e5f60718"


def launch(call, kind, brief, stamp):
    return {"type": "assistant", "timestamp": stamp, "message": {"content": [
        {"type": "tool_use", "id": call, "name": "Agent",
         "input": {"subagent_type": kind, "description": "a step", "prompt": brief}}]}}


def notice(agent, stamp):
    return {"type": "user", "timestamp": stamp, "origin": {"kind": "task-notification"}, "message": {
        "content": f"<task-notification>\n<task-id>{agent}</task-id>\n<result>done</result>\n</task-notification>"}}


def talk(kind, number, sends=0, background=False):
    return {"type": kind, "line": number, "time": f"2026-12-23T10:{number:02}:00Z", "background": background,
            "sends": [(number, "", "again")] * sends}


class HelperTalksTestCase(MessagesFixture):
    def helper(self, call, agent, *texts):
        """The transcript and meta file of a helper of the lead session."""
        self.write(f"proj/{self.LEAD}/subagents/agent-{agent}.jsonl", [says(text, stamp) for text, stamp in texts])
        (self.projects / f"proj/{self.LEAD}/subagents/agent-{agent}.meta.json").write_text(
            json.dumps({"agentType": "dev-kit:coder", "toolUseId": call}), encoding="utf-8")

    def session(self):
        """L1 title, L2 the launch, L3 its first notice, L4 a send-back, L5 its result, L6 the second notice, L7 the
        session's next text, L8 a launch whose helper still runs."""
        self.helper("c1", AGENT, ("first report", ago(hours=4)), ("second report", ago(hours=2)))
        self.helper("c2", "beef0000beef0000", ("not done yet", ago(minutes=9)))
        return self.write(f"proj/{self.LEAD}.jsonl", [
            {"type": "custom-title", "customTitle": "M: task"},
            launch("c1", "dev-kit:coder", "build the button", ago(hours=5)), notice(AGENT, ago(hours=4)),
            send("s1", AGENT, "it must be blue, I forgot to say", ago(hours=3)), sent("s1", True, ago(hours=3)),
            notice(AGENT, ago(hours=2)), says("the button is blue now", ago(hours=2)),
            launch("c2", "dev-kit:coder", "build the menu", ago(minutes=10))])

    # protects: Flow
    def test_messages_lays_out_a_sent_back_talk_and_counts_the_running_one(self):
        self.session()
        paths, _ = self.messages()
        text = next(path for path in paths if path.name == "helpers-1.md").read_text(encoding="utf-8")
        shown = [text.index(words) for words in (
            f"### M: task ({self.LEAD[:8]}) L2", "brief: build the button", "report: first report",
            "L4 sent back: it must be blue", "report: second report", "L7 said: the button is blue now")]
        self.assertEqual(shown, sorted(shown))
        self.assertNotIn("build the menu", text)
        self.assertIn("helper talks: read 1 of 1 (1 sent back, 0 at random); not read: 0 sent back (over the cap), 0 with "
                      "no sign; still running: 1", self.project_cmd("messages"))

    # protects: Rule
    def test_a_talk_already_read_comes_back_only_with_a_new_report_or_send_back(self):
        path = self.session()
        self.messages()
        self.project_cmd("done")
        self.assertNotIn("helper talks", self.project_cmd("messages"), "only a weekly reading takes them")
        week = self.enterContext(mock.patch.object(retro, "WEEKLY_DAYS", 0))  # noqa: F841  a week later
        self.assertIn("helper talks: read 0 of 0", self.project_cmd("messages"))
        with path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(notice("beef0000beef0000", ago(minutes=1))) + "\n")
        self.assertIn("helper talks: read 1 of 1 (0 sent back, 1 at random)", self.project_cmd("messages"))

    # protects: Flow
    def test_a_find_on_a_talk_becomes_a_finding_that_quotes_the_brief(self):
        self.session()
        answers = self.tmp / "answers.txt"
        answers.write_text(f"M: task ({self.LEAD[:8]}) L2 | missing fact | the colour was left out\n"
                           f"M: task ({self.LEAD[:8]}) L2 | misread report | it said blue\n", encoding="utf-8")
        said = self.project_cmd("message-finds", "--file", str(answers))
        self.assertIn("finds: 2 written", said)
        self.assertIn("missing fact: the colour was left out; to helper dev-kit:coder: «build the button»", self.new_text())


    # protects: Bug - a helper sent back and still at work was read with its interim text as the report
    def test_a_talk_sent_back_with_no_new_report_is_still_running(self):
        self.helper("c1", AGENT, ("first report", ago(hours=4)), ("looking again", ago(minutes=5)))
        self.write(f"proj/{self.LEAD}.jsonl", [
            {"type": "custom-title", "customTitle": "M: task"}, launch("c1", "dev-kit:coder", "build it", ago(hours=5)),
            notice(AGENT, ago(hours=4)), send("s1", AGENT, "make it blue", ago(minutes=6))])
        self.assertIn("helper talks: read 0 of 0 (0 sent back, 0 at random); not read: 0 sent back (over the cap), 0 with "
                      "no sign; still running: 1", self.project_cmd("messages"))

    # protects: Bug - a «Docs:» session that ended minutes before a run was left as running and never read
    def test_a_background_session_left_as_running_is_found_by_the_next_run(self):
        path = self.write("proj/dddd0001-0000-0000-0000-000000000000.jsonl", [
            {"type": "custom-title", "customTitle": "Docs: other"}, says("done", ago(minutes=70))])
        project = retro.project_for(str(self.repo))
        ended = []
        with mock.patch.object(retro, "background_sets_of", return_value={retro.DOCS_SET}):
            for age in (300, 3600):  # the first run, then the next one, whose floor lies after the session's last line
                os.utime(path, (time.time() - age,) * 2)
                ended.append([row[3] for row in retro.background_transcripts(project, None, time.time() - 120)])
        self.assertEqual(ended, [[False], [True]])


class ChooseTalksTestCase(unittest.TestCase):
    # protects: Rule
    def test_the_cap_keeps_the_random_places_and_counts_what_it_left_out(self):
        talks = [talk("dev-kit:reviewer", number, sends=1) for number in range(30)]
        talks += [talk(f"kit:type-{number}", number) for number in range(12)] + [talk("dev-kit:coder", 40)]
        drawn, signed, left = retro.choose_talks(talks, random.Random(1))
        self.assertEqual((len(drawn), len(signed), left), (13, 30, 0))
        with mock.patch.object(retro, "HELPER_RANDOM", 10), mock.patch.object(retro, "HELPER_SIGNED", 20):
            drawn, signed, left = retro.choose_talks(talks, random.Random(1))
        self.assertEqual((len(drawn), len(signed), left), (10, 20, 10))
        self.assertEqual(drawn[0]["type"], "dev-kit:coder")
        self.assertEqual(len({found["type"] for found in drawn}), 10, "spread over the types")
        self.assertEqual([found["line"] for found in signed], list(range(29, 9, -1)), "the newest first")

    # protects: Rule
    def test_line_checks_and_the_retros_own_helpers_only_enter_the_random_part(self):
        talks = [talk("dev-kit:question-reader", 1, sends=1), talk("rules-kit:part-reader", 2, sends=1, background=True)]
        drawn, signed, _ = retro.choose_talks(talks, random.Random(1))
        self.assertEqual((len(drawn), signed), (2, []))


class AutoPicksTestCase(SessionMovesTestCase):
    """On the store fixture of the session moves; its own tests are not run again."""

    def turn(self, minute, kind, text):
        return {"type": "user", "timestamp": self.at(minute), "origin": {"kind": kind}, "message": {"content": text}}

    # protects: Flow
    def test_one_kind_per_cause_with_its_count_cost_and_a_read_action(self):
        self.session("aaaa0001", (0, "human", ""), (1, 10_000), (10, "peer", "wake-1f"), (11, 40_000), (20, "human", ""),
                     (21, 5_000), lines=[self.turn(0, "human", "go"), self.turn(10, "peer", "Watcher: one letter"),
                                         says("nothing to do", self.at(11)), owner_says("next", self.at(20))])
        self.conn.execute("INSERT INTO messages (file_id, message_id, session_id, agent_id, helper, ts, project, model,"
                          " input) SELECT id, 'h', 'aaaa0001', 'h1', 'dev-kit:question-reader', ?, 'repo', 'm', 7000"
                          " FROM files", (self.at(22),))
        self.conn.commit()
        lines = self.project_cmd("auto-picks", "--days", "3").splitlines()
        self.assertRegex(lines[0], r"^auto \| сторож \| 1 actions \| 40000 units \| ~[\d.e-]+% \| read 1$")
        self.assertRegex(lines[1], r"^auto \| помічники за правилом \| 1 actions \| 7000 units \| .* \| read 0$")
        text = Path(lines[2]).read_text(encoding="utf-8")
        self.assertIn("opened by: Watcher: one letter", text)
        self.assertIn("said: nothing to do", text)
        self.assertNotIn("next", text.split("nothing to do")[1])
        self.assertIn("read 1 of 2 actions", lines[3])

    # protects: Bug - two notices in one second: the action was read at the first one and showed "(did nothing)"
    def test_notices_of_one_second_are_one_action_read_to_its_end(self):
        self.session("aaaa0001", (0, "human", ""), (1, 10_000), (10, "peer", "wake-1f"), (11, 40_000),
                     lines=[self.turn(0, "human", "go"), self.turn(10, "peer", "first notice"),
                            self.turn(10, "peer", "second notice"), says("looked at both", self.at(11)),
                            owner_says("next", self.at(20))])
        self.conn.commit()
        path = next(line for line in self.project_cmd("auto-picks", "--days", "3").splitlines() if line.endswith(".md"))
        text = Path(path).read_text(encoding="utf-8")
        self.assertIn("said: looked at both", text)
        self.assertNotIn("(did nothing)", text)
        self.assertIn("opened by: first notice | second notice", text)
        self.assertNotIn("next", text.split("looked at both")[1])

    # protects: Bug - a retro was judged by the cost of its last words, after its own review stamp
    def test_a_background_session_shows_its_whole_cost(self):
        self.session("aaaa0001", (0, "human", ""), (1, 90_000), (100, 500))
        self.conn.execute("UPDATE sessions SET name = 'Retro: repo'")
        found = retro.background_actions(self.conn, retro.project_for(str(self.repo)),
                                         self.start + datetime.timedelta(minutes=50))
        self.assertEqual(list(found.values()), [90_500])

    # protects: Rule
    def test_a_scheduled_first_prompt_is_a_cause_of_its_own_and_a_load_under_that_title_is_not(self):
        for session, sender in (("aaaa0001", ""), ("aaaa0002", "command")):
            self.session(session, (0, "human", sender), (1, 10_000))
        self.conn.execute("UPDATE sessions SET name = 'Scheduled: news'")
        self.conn.commit()
        actions = retro.unattended_actions(self.conn, retro.project_for(str(self.repo)), self.start, [])
        self.assertEqual([key[0] for key in actions[retro.SCHEDULE_CAUSE]], ["aaaa0001"])


for _name in [name for name in dir(SessionMovesTestCase) if name.startswith("test_")]:
    setattr(AutoPicksTestCase, _name, None)  # inherited for the fixture only


if __name__ == "__main__":
    unittest.main()
