"""`rules-kit messages`, `message-finds` and the messages reasons of `due` (retro.py, module doc "Messages" and
"Due"). Synthetic transcripts in temp folders."""
import datetime
import io
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
from test_retro import RetroFixture, owner_says  # noqa: E402

import record_events  # noqa: E402  (the path is set by test_retro)
import retro  # noqa: E402


def ago(**delta):
    return (retro.now_utc() - datetime.timedelta(**delta)).strftime("%Y-%m-%dT%H:%M:%SZ")


def says(text, stamp):
    return {"type": "assistant", "timestamp": stamp, "message": {"content": [{"type": "text", "text": text}]}}


def send(tool_id, to, message, stamp):
    return {"type": "assistant", "timestamp": stamp, "message": {"content": [
        {"type": "tool_use", "id": tool_id, "name": "SendMessage", "input": {"to": to, "message": message}}]}}


def sent(tool_id, success, stamp):
    text = json.dumps({"success": success, "message": "ok" if success else "not delivered"})
    return {"type": "user", "timestamp": stamp, "message": {"content": [
        {"type": "tool_result", "tool_use_id": tool_id, "content": [{"type": "text", "text": text}]}]}}


def mail(tool_id, command, stamp, tool="Bash"):
    return {"type": "assistant", "timestamp": stamp, "message": {"content": [
        {"type": "tool_use", "id": tool_id, "name": tool, "input": {"command": command}}]}}


def mailed(tool_id, text, stamp, error=False):
    block = {"type": "tool_result", "tool_use_id": tool_id, "content": text}
    if error:
        block["is_error"] = True
    return {"type": "user", "timestamp": stamp, "message": {"content": [block]}}


def mail_session(stamp):
    """L1 a SendMessage, L2 its result, L3 a Bash `mail send`, L4 its echo and two text lines, L5 a failed PowerShell
    send, L6 its error (no echo)."""
    return [send("s1", "M: task", "ГОТОВО - done", stamp), sent("s1", True, stamp),
            mail("b1", "dev-kit-sessions mail send --to 'L: repo' --kind ПИТАННЯ --wait 30", stamp),
            mailed("b1", "mail sent | to=L: repo | id=1204-ab | kind=ПИТАННЯ | wait=30\nПИТАННЯ - merge?\nline two", stamp),
            mail("b2", "dev-kit-sessions mail send --to nobody", stamp, "PowerShell"),
            mailed("b2", "Exit code 2\nno session named nobody", stamp, error=True)]


class MessagesFixture(RetroFixture):
    LEAD = "aaaa1111-0000-0000-0000-000000000000"

    def setUp(self):
        super().setUp()
        self.live = self.tmp / "records" / "live.jsonl"
        os.environ[record_events.DIR_ENV] = str(self.live.parent)  # restored by the fixture's patch
        self.addCleanup(os.environ.pop, record_events.DIR_ENV, None)

    def lead_session(self):
        """L1 title, L2 reply, L3 calm correction, L4 named send, L5 its result, L6 send to a subagent id, L7 to a pipe,
        L8 a protocol object, L9 a bare ack that failed, L10 its result, L11 a strong-word re-ask."""
        return self.write(f"proj/{self.LEAD}.jsonl", [
            {"type": "custom-title", "customTitle": "L: repo"},
            says("Готово, кнопку додав", ago(hours=5)),
            owner_says("кнопка не та, зроби синю", ago(hours=4, minutes=50)),
            send("s1", "M: task", "ПИТАННЯ - редактор вільний?", ago(hours=4, minutes=40)),
            sent("s1", True, ago(hours=4, minutes=40)),
            send("s2", "a1b2c3d4e5f60718", "subagent brief", ago(hours=4, minutes=30)),
            send("s3", "uds:/tmp/pipe", "pipe text", ago(hours=4, minutes=30)),
            send("s4", "M: task", {"type": "shutdown_request"}, ago(hours=4, minutes=30)),
            send("s5", "M: task", "ок", ago(hours=4, minutes=20)),
            sent("s5", False, ago(hours=4, minutes=20)),
            owner_says("не так, я ж казав: синю", ago(hours=4, minutes=10)),
        ])

    def messages(self, *args):
        """`(printed batch paths, the summary line)` of `rules-kit messages`."""
        lines = self.project_cmd("messages", *args).splitlines()
        return [Path(line) for line in lines if line.endswith(".md") and not line.startswith("counts:")], lines[-1]


class MessagesTestCase(MessagesFixture):
    # protects: Flow
    def test_messages_lays_out_the_owner_messages_and_the_named_sends_once_per_review(self):
        self.lead_session()
        self.write("proj/bbbb2222.jsonl", [{"type": "custom-title", "customTitle": "Retro: repo"},
                                           owner_says("retro words", ago(hours=3))])  # a retro session: never read
        notes = self.retro / "notes.md"
        notes.parent.mkdir(parents=True, exist_ok=True)
        day = retro.local_day(ago(hours=4, minutes=50))
        notes.write_text(f"- {day} | repo | L: repo | correction | noted already\n"
                         f"- {day} | other | L: x | correction | another project\n", encoding="utf-8")
        paths, summary = self.messages()
        self.assertEqual([path.name for path in paths], ["owner-1.md", "sends-1.md"])
        self.assertIn("messages: 2 owner in 1 session(s), 2 sends (1 failed)", summary)
        owner = paths[0].read_text(encoding="utf-8")
        self.assertTrue(owner.startswith("# Owner messages, batch 1 of 1: repo"))
        self.assertIn("### L: repo (aaaa1111) L3\n", owner)
        self.assertIn("reply before: Готово, кнопку додав\nowner: кнопка не та, зроби синю", owner)
        self.assertIn("### L: repo (aaaa1111) L11\n", owner)
        self.assertIn("noted already", owner)
        self.assertNotIn("another project", owner)
        self.assertNotIn("retro words", owner)
        sends = paths[1].read_text(encoding="utf-8")
        self.assertIn("## From L: repo (aaaa1111) to M: task", sends)
        self.assertEqual(sends.count("\n### "), 2, sends)  # no subagent id, no pipe, no protocol object
        self.assertIn("| FAILED SEND\nmessage: ок", sends)
        counts = (paths[0].parent / "counts.md").read_text(encoding="utf-8")
        self.assertIn("| ПИТАННЯ | 1 |", counts)
        self.assertIn("| L: repo (aaaa1111) | M: task | 2 |", counts)
        self.assertEqual(self.messages()[1], summary, "no `done`: an aborted run reads the same lines again")
        answers = self.tmp / "answers.txt"
        answers.write_text("L: repo (aaaa1111) L3 | medium | not that button\nL: repo (aaaa1111) L11 | none\n", encoding="utf-8")
        self.project_cmd("message-finds", "--file", str(answers))
        self.project_cmd("done")
        self.assertIn("messages: 0 owner", self.messages()[1])
        state = retro.load_project(self.pfolder)
        retro.save_project(self.pfolder, {**state, "owner_read_at": ago(days=3)})  # the daily read has stopped: the run reads them
        self.write(f"proj/{self.LEAD}.jsonl", [owner_says("а тепер?", ago(minutes=1))], mode="a")
        self.assertIn("messages: 1 owner in 1 session(s), 0 sends", self.messages()[1])

    # protects: Flow
    def test_a_mail_send_letter_counts_as_a_send_and_a_failed_one_does_not(self):
        self.write(f"proj/{self.LEAD}.jsonl", [{"type": "custom-title", "customTitle": "L: repo"}]
                   + mail_session(ago(hours=1)))
        paths, summary = self.messages()
        self.assertIn("2 sends (0 failed)", summary)
        sends = paths[-1].read_text(encoding="utf-8")
        self.assertIn("## From L: repo (aaaa1111) to L: repo", sends)
        self.assertIn("### L: repo (aaaa1111) L5\n", sends)  # the letter's line is its result's
        self.assertIn(" | stated wait: 30 min\nmessage: ПИТАННЯ - merge? line two", sends)
        self.assertNotIn("nobody", sends)
        entries = dict(retro.parts.read_entries(
            [json.dumps(entry).encode() for entry in [{"type": "custom-title"}] + mail_session(ago(hours=1))]))
        self.assertEqual(retro.message_at(entries[5]), ("ПИТАННЯ - merge?\nline two", "L: repo"))
        self.assertEqual(retro.message_at(entries[7]), ("", None))

    # protects: Bug
    # Broke: a send piped to `head -1` echoed no text and the letter read as empty; a send chained before another
    # command took that command's output as part of the letter
    def test_a_mail_letters_text_comes_from_its_command_when_the_output_is_cut_or_mixed(self):
        echo = "mail sent | to=L: repo | id=1 | kind=ДО ВІДОМА | wait=-"
        piped = ("f=/tmp/m.txt; cat > $f <<'EOF'\nДО ВІДОМА - from a file\nline two\nEOF\n"
                 "cd /repo; dev-kit-sessions mail send --to \"L: repo\" --text-file $f | head -1")
        chained = "dev-kit-sessions mail send --to 'L: repo' --text 'ДО ВІДОМА - inline' && git status"
        stdin = "cd /repo && dev-kit-sessions mail send --to 'L: repo' --text - <<'EOF'\nДО ВІДОМА - stdin\nEOF"
        cases = [(piped, echo, "ДО ВІДОМА - from a file\nline two"),
                 (chained, echo + "\nДО ВІДОМА - inline\nOn branch main", "ДО ВІДОМА - inline"),
                 (stdin, echo + "\nДО ВІДОМА - stdin", "ДО ВІДОМА - stdin"),
                 ("git pull; dev-kit-sessions mail send --to x --text-file f.txt", echo + "\nfrom the echo", "from the echo"),
                 ("dev-kit-sessions mail send --to x --text \"$(cat <<'EOF'\nДО ВІДОМА - substituted\nEOF\n)\"",
                  echo + "\nДО ВІДОМА - substituted", "ДО ВІДОМА - substituted"),
                 ("dev-kit-sessions mail send --to x --text \"$msg\"", echo + "\nfrom a variable", "from a variable")]
        for command, output, text in cases:
            with self.subTest(command=command):
                entries = list(enumerate([{"type": "custom-title"}, mail("b1", command, ago(hours=1)),
                                          mailed("b1", output, ago(hours=1))], 1))
                self.assertEqual(retro.message_items(entries, "L: repo")[1][0]["text"], text)
                self.assertEqual(retro.message_at(entries[2][1], retro.mail_commands(entries)), (text, "L: repo"))

    # protects: Bug
    # Broke: a letter whose file came from `printf` or an earlier call, its output cut by `head -1`, read as «(empty)»
    def test_a_mail_letters_text_comes_from_printf_or_an_earlier_call_and_is_never_empty(self):
        echo = "mail sent | to=L: repo | id=1 | kind=ГОТОВО | wait=-"
        head = "dev-kit-sessions mail send --to 'L: repo' --text-file "
        write = {"type": "assistant", "timestamp": ago(hours=2), "message": {"content": [
            {"type": "tool_use", "id": "w1", "name": "Write",
             "input": {"file_path": "C:\\jobs\\tmp\\msg3.txt", "content": "ГОТОВО - written\n"}}]}}
        earlier = mail("w2", "cat > \"$DIR/msg4.txt\" <<'EOF'\nГОТОВО - heredoc\nEOF", ago(hours=2))
        cases = [
            ("printf 'ГОТОВО - printed 100%%.\\nline two\\n' > C:/tmp/g3.txt; " + head + "C:/tmp/g3.txt 2>&1 | head -1",
             "ГОТОВО - printed 100%.\nline two"),
            ("f=\"$DIR/m.txt\"; printf '%s\\n' \"ГОТОВО - a\" \"b\" > \"$f\"; " + head + "\"$f\"; date +%H:%M", "ГОТОВО - a\nb"),
            (head + "$DIR/msg3.txt | head -1", "ГОТОВО - written"),
            (head + "/c/jobs/msg4.txt | head -1", "ГОТОВО - heredoc"),
            (head + "unknown.txt | head -1", "ГОТОВО - " + retro.LETTER_UNSEEN)]
        for command, text in cases:
            with self.subTest(command=command):
                entries = list(enumerate([write, earlier, mail("b1", command, ago(hours=1)),
                                          mailed("b1", echo, ago(hours=1))], 1))
                self.assertEqual(retro.message_items(entries, "L: repo")[1][0]["text"], text)
                self.assertEqual(retro.message_at(entries[3][1], retro.mail_commands(entries)), (text, "L: repo"))

    # protects: Flow
    def test_a_pairs_two_directions_share_a_batch_in_time_order(self):
        def item(line, to, minute):
            return {"line": line, "time": f"2026-12-23T10:{minute:02}:00Z", "to": to, "text": "x", "failed": False}
        lead, task = "L: repo (aaaa1111)", "M: task (bbbb2222)"
        rows = [(lead, item(1, "M: other", 0)), (lead, item(2, "M: other", 1)), (lead, item(3, "M: task", 2)),
                (lead, item(9, "M: task", 5)), (task, item(4, "L: repo [aaaa1111]", 3))]
        batches = [[row[1]["line"] for row in batch] for batch in retro.pair_chunks(rows, 4)]
        self.assertEqual(batches, [[1, 2], [3, 4, 9]])
        self.assertEqual([len(batch) for batch in retro.pair_chunks(rows, 2)], [2, 2, 1])

    # protects: Edge
    def test_a_small_batch_size_splits_the_items_over_files(self):
        self.lead_session()
        paths, _ = self.messages("--batch", "1")
        self.assertEqual([path.name for path in paths], ["owner-1.md", "owner-2.md", "sends-1.md", "sends-2.md"])
        self.assertIn("batch 2 of 2", paths[1].read_text(encoding="utf-8"))


class MessageFindsTestCase(MessagesFixture):
    def finds(self, text):
        answers = self.tmp / "answers.txt"
        answers.write_text(text, encoding="utf-8")
        err = io.StringIO()
        with mock.patch("sys.stderr", err):
            out = self.project_cmd("message-finds", "--file", str(answers))
        return out, err.getvalue()

    # protects: Flow
    def test_finds_become_findings_records_and_part_packets_once(self):
        self.lead_session()
        answers = ("L: repo (aaaa1111) L3 | owner says wrong | he asked for a blue button\n"
                   "- `L: repo (aaaa1111) L9` | bare ack | a bare «ок»\n"
                   "L: repo (aaaa1111) L4 | reversed order | replaced a minute later\n"
                   "L: repo (aaaa1111) L11 | owner re-asks | the scan has it already\n"
                   "L: repo (aaaa1111) L5 | ok\n"
                   "L: repo (aaaa1111) L7 | owner says wrong | «не так» | noted\n"
                   "none\n\nsome chatter\nL: repo (aaaa1111) L4 | no such kind | x\n")
        out, err = self.finds(answers)
        self.assertIn("finds: 3 written, 1 already a scan re-ask", out)
        self.assertIn("1 already a notes line", out)
        self.assertIn("2 malformed line(s)", err)
        text = self.new_text()
        self.assertIn("- proj | L: repo (aaaa1111) | owner correction | L3: owner says wrong: he asked for a blue "
                      "button; owner: «кнопка не та, зроби синю» | part: session\n", text)
        self.assertIn("| needless message | L9: bare ack: a bare «ок»; to M: task: «ок» | part: session\n", text)
        self.assertIn("| needless message | L4: reversed order: replaced a minute later; to M: task:", text)
        self.assertNotIn("L11", text)
        packet_lines = [line for line in out.splitlines() if " | signs: " in line]
        self.assertEqual(len(packet_lines), 1, out)  # both finds lie in one part
        packet = Path(packet_lines[0].split(" | ")[0])
        self.assertIn("- sign: owner correction: L3 owner says wrong", packet.read_text(encoding="utf-8"))
        self.assertIn("- sign: needless message: L9 bare ack", packet.read_text(encoding="utf-8"))
        records = [json.loads(line) for line in self.live.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(sorted(row["key"] for row in records if row["problem_kind"] != "packet"),
                         [f"{self.LEAD}|message|3|owner_says_wrong", f"{self.LEAD}|message|4|reversed_order",
                          f"{self.LEAD}|message|9|bare_ack"])
        out, _ = self.finds(answers)
        self.assertIn("finds: 0 written, 1 already a scan re-ask, 3 already written", out)


    # protects: Flow
    def test_owner_levels_become_findings_and_none_is_recorded_nowhere(self):
        self.lead_session()
        out, err = self.finds("L: repo (aaaa1111) L3 | medium | «кнопка не та»\n"
                              "L: repo (aaaa1111) L9 | none\n"
                              "L: repo (aaaa1111) L5 | none | plain info\n"
                              "L: repo (aaaa1111) L11 | hint | he asks what blue means\n")
        self.assertIn("finds: 1 written, 1 already a scan re-ask", out)
        self.assertEqual(err, "")
        self.assertIn("| owner correction | L3: medium: «кнопка не та»", self.new_text())
        with mock.patch.object(retro, "scan_reask_at", return_value=False):  # L11 is a scan re-ask; see the hint
            self.finds("L: repo (aaaa1111) L11 | hint | he asks what blue means\n")
        self.assertIn("| owner correction | L11: hint (improvement sign): he asks", self.new_text())


def levels(title, id8, *marks):
    """Answer lines of one session: one per level given, lines L1, L2, ..."""
    return "".join(f"{title} ({id8}) L{number} | {level} | why {number}\n" for number, level in enumerate(marks, 1))


class TalkScoresTestCase(MessagesFixture):
    def scores(self, text):
        answers = self.tmp / "levels.txt"
        answers.write_text(text, encoding="utf-8")
        with mock.patch("sys.stderr", io.StringIO()):
            return self.project_cmd("talk-scores", "--file", str(answers)).splitlines()

    # protects: Rule
    def test_the_score_is_ten_minus_points_per_ten_messages_at_least_one(self):
        self.assertEqual(retro.talk_score(["high"] * 2 + ["medium"] + ["none"] * 17), 6)  # the approved example
        self.assertEqual(retro.talk_score(["low", "hint", "none", "hint", "none"]), 8)
        self.assertEqual(retro.talk_score(["high"] * 10), 1)
        self.assertIsNone(retro.talk_score(["high"] * (retro.SCORE_MIN_MESSAGES - 1)))
        self.assertEqual(retro.talk_kind("P: old lead"), "L:")
        self.assertEqual(retro.talk_kind("Обговорення: x"), "Discuss:")

    # protects: Flow
    def test_the_lowest_score_under_ten_per_kind_is_picked_and_every_score_kept(self):
        self.lead_session()
        text = (levels("L: repo", "aaaa1111", "none", "none", "medium", "high", "none", "none")
                + levels("L: other", "bbbb2222", "low", "none", "none", "none", "none")
                + levels("M: task", "cccc3333", "none", "hint", "none", "none", "none")
                + levels("Discuss: x", "dddd4444", "high", "high", "high", "high"))
        lines = self.scores(text)
        self.assertIn("score | L: | L: repo (aaaa1111) | 1.7 | messages 6 | high 1 medium 1 low 0 hint 0 none 4", lines)
        self.assertIn("score | Discuss: | Discuss: x (dddd4444) | not scored | messages 4 | high 4 medium 0 low 0 hint 0 "
                      "none 0", lines)
        picks = [line for line in lines if line.startswith("pick | ")]
        self.assertEqual(len(picks), 1, lines)  # L: other scores 8 but is not the lowest; M: task scores 10
        self.assertTrue(picks[0].startswith("pick | L: | L: repo (aaaa1111) | score 1.7 | "), picks)
        packet = Path(picks[0].split(" | ")[-1]).read_text(encoding="utf-8")
        self.assertIn("\nL: repo (aaaa1111) L3 owner [medium: why 3]: кнопка не та, зроби синю", packet)
        self.assertIn("L2 agent: Готово, кнопку додав", packet)
        self.assertIn("## Earlier fixes\n\n", packet)
        # Bug - BACKLOG retro defects: `add --packet` refused a talk packet, which had no `.json` beside it
        self.assertIn("added to", self.project_cmd("add", "--text", "talk reader: asked twice",
                                                   "--packet", picks[0].split(" | ")[-1]))
        self.assertIn("average | L: | this run 4.8 (2) | earlier - (0)", lines)
        history = retro.read_history(self.pfolder / retro.TALK_HISTORY)
        self.assertEqual(len(history), 4)
        self.assertEqual(history[3]["levels"]["high"], 4)
        self.assertIn("average | L: | this run 4.8 (2) | earlier 4.8 (2)", self.scores(text))
        self.assertEqual(len(retro.read_history(self.pfolder / retro.TALK_HISTORY)), 8)


    # protects: Flow
    def test_earlier_fixes_list_the_fixed_worked_and_second_try_items_of_the_sets(self):
        items = self.retro / retro.SETS_FOLDER / "repo" / "items"
        items.mkdir(parents=True)
        fix = "- fix: 2026-12-01 | repo | abcdef1 | rules/a.md, rules/b.md | merged two lines\n"
        for key, status in (("one", "fixed"), ("two", "worked"), ("three", "second-try"), ("four", "waiting"),
                            ("five", "reverted")):
            (items / f"{key}.md").write_text(f"# {key}\n- status: {status}\n{fix}", encoding="utf-8")
        (items / "six.md").write_text("# six\n- status: fixed\n", encoding="utf-8")  # no fix line
        self.assertEqual(sorted(retro.earlier_fixes(["repo", "missing"])),
                         [f"{key} | repo | rules/a.md, rules/b.md | 2026-12-01 | merged two lines"
                          for key in ("one", "three", "two")])
        self.assertEqual(retro.earlier_fixes([]), [])


class MessageDueTestCase(MessagesFixture):
    def retro_reasons(self):
        lines = self.project_cmd("due").splitlines()
        return [line.split(" | ")[4] for line in lines if line.split(" | ")[3] == "retro"]

    # protects: Rule
    def test_new_messages_make_only_the_weekly_reading_due_and_no_message_makes_none(self):
        week = retro.WEEKLY_DAYS
        retro.save_project(self.pfolder, {"root": str(self.repo), "last_review": ago(days=retro.FIX_GAP_DAYS),
                                          "deep_read_at": ago(days=week - 1)})
        self.write("proj/dddd4444.jsonl", [{"type": "custom-title", "customTitle": "Retro: repo"}]
                   + [owner_says("x", ago(minutes=50)) for _ in range(5)])  # a retro session: not counted
        self.write("proj/cccc3333.jsonl", [owner_says(f"m{n}", ago(minutes=50)) for n in range(150)])
        self.assertEqual(self.retro_reasons(), [], "any number of messages waits for the week")
        state = retro.load_project(self.pfolder)
        retro.save_project(self.pfolder, {**state, "deep_read_at": ago(days=week)})
        self.assertEqual(self.retro_reasons(), ["weekly reading: 150 new messages"])
        self.assertEqual(self.retro_reasons(), ["weekly reading: 150 new messages"], "a second due counts no line twice")
        self.assertIn("weekly reading: yes", self.project_cmd("messages"))
        self.project_cmd("done")
        state = retro.load_project(self.pfolder)
        retro.save_project(self.pfolder, {**state, "last_review": ago(days=30), "deep_read_at": ago(days=30)})
        self.assertEqual(self.retro_reasons(), [], "nothing new came: a quiet project starts none")

    # protects: Rule
    def test_a_fixing_run_between_two_weekly_readings_reads_the_letters_and_leaves_the_week_alone(self):
        self.lead_session()
        read = ago(days=2)
        retro.save_project(self.pfolder, {"root": str(self.repo), "last_review": read, "deep_read_at": read, "messages_at": read})
        out = self.project_cmd("messages")
        self.assertIn("weekly reading: no", out)
        self.assertIn("2 sends", out)
        self.project_cmd("done")
        state = retro.load_project(self.pfolder)
        self.assertEqual(state["deep_read_at"], read)
        self.assertIn("0 sends", self.project_cmd("messages"))

    # protects: Rule
    def test_the_due_count_takes_a_mail_send_letter_but_not_a_failed_send(self):
        raw = [json.dumps(entry, ensure_ascii=False).encode() for entry in mail_session(ago(minutes=5))]
        self.assertEqual(retro.count_messages(raw, retro.now_utc() - datetime.timedelta(hours=1)), (2, False))


if __name__ == "__main__":
    unittest.main()
