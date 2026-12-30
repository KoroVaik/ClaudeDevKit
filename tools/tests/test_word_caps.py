import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import owner_values

PLUGINS = Path(__file__).resolve().parents[2] / "plugins"
SCRIPT = PLUGINS / "agent-kit" / "hooks" / "word-caps.py"
LEAD_SCRIPT = PLUGINS / "dev-kit" / "hooks" / "word-caps.py"
SKIP = ["L:", "P:", "Retro:", "Ретро:", "Docs:", "Документація:"]  # the owner's titles (proposal for his agent-kit.json)
_spec = importlib.util.spec_from_file_location("word_caps", SCRIPT)
caps = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(caps)

OWNER = {"type": "user", "turnOrigin": "human", "origin": {"kind": "human"},
         "message": {"role": "user", "content": "Як там?"}}
PEER = {"type": "user", "isMeta": True, "turnOrigin": "peer", "origin": {"kind": "peer"},
        "message": {"role": "user", "content": "ГОТОВО - ..."}}

LONG_ITEM = "- " + " ".join(["слово"] * 16)
GOOD_REPORT = """- Хук тепер рахує слова в пунктах і реченнях відповіді.
- Рядок про підрахунок слів прибрано з правил."""
QUESTIONS = """**Відкриті питання**

1. Лишаємо хук м'яким, без повтору відповіді? (власник не бачить дублів)
   (раджу так, бо так само працює хук форми Lead)"""


def hook(call, state, script=SCRIPT, skip=SKIP):
    """One hook run with its state root, home and project in `state` (the project's agent-kit.json sets
    `skip_title_prefixes`): its parsed output, or None when it printed nothing."""
    project = Path(state) / "project"
    (project / ".claude").mkdir(parents=True, exist_ok=True)
    (project / ".claude" / "agent-kit.json").write_text(json.dumps({"skip_title_prefixes": skip}), encoding="utf-8")
    env = {**os.environ, "AGENT_KIT_STATE_DIR": str(state), "CLAUDE_PROJECT_DIR": str(project),
           "HOME": str(state), "USERPROFILE": str(state)}
    out = subprocess.run([sys.executable, "-I", "-X", "utf8", str(script)], input=json.dumps(call).encode(),
                         capture_output=True, timeout=30, env=env)
    text = out.stdout.decode("utf-8").strip()
    return json.loads(text) if text else None


def run(entries, extra=None, skip=SKIP):
    """The Stop runs (agent-kit's, then dev-kit's lead check) on the transcript, then two prompts: (Stop outputs,
    hint of the first prompt, of the second)."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "t.jsonl"
        path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in entries), encoding="utf-8")
        call = {"hook_event_name": "Stop", "session_id": "s-1", "transcript_path": str(path), **(extra or {})}
        stopped = hook(call, tmp, skip=skip) or hook(call, tmp, LEAD_SCRIPT, skip)
        prompt = {"hook_event_name": "UserPromptSubmit", "session_id": "s-1", "transcript_path": str(path)}
        first, second = hook(prompt, tmp), hook(prompt, tmp)
        hints = [o["hookSpecificOutput"]["additionalContext"] if o else None for o in (first, second)]
        return stopped, *hints


def hint(entries, extra=None, skip=SKIP):
    """The hint the next prompt gets; also asserts the turn is never blocked and the hint comes only once."""
    stopped, first, second = run(entries, extra, skip)
    assert stopped is None and second is None, (stopped, second)
    return first


def reply(text):
    return {"type": "assistant", "message": {"id": "m1", "role": "assistant", "content": [{"type": "text", "text": text}]}}


def title(name):
    return {"type": "custom-title", "customTitle": name}


class CapsTest(unittest.TestCase):
    def setUp(self):
        owner_values.use_owner(self)

    def test_long_item_refused(self):
        self.assertIn("16 слів", caps.caps_problem(LONG_ITEM))

    # protects: Bug
    def test_item_of_two_sentences_is_counted_whole(self):
        # Each sentence of an item was counted apart, so an item of two 15-word sentences passed.
        sentence = " ".join(["слово"] * 15) + "."
        self.assertIn("30 слів", caps.caps_problem(f"- {sentence} {sentence}"))
        self.assertIn("30 слів", caps.caps_problem(f"- {sentence}\n  {sentence}"))
        self.assertIsNone(caps.caps_problem(f"- {sentence}"))

    def test_good_report_and_questions_pass(self):
        self.assertIsNone(caps.caps_problem(GOOD_REPORT + "\n\n" + QUESTIONS))

    def test_long_bracket_and_advice(self):
        self.assertIn("дужки", caps.caps_problem("**Відкриті питання**\n\n1. Робимо? (" + "а " * 7 + ")"))
        self.assertIn("дужки", caps.caps_problem("**Питання:** (14:05)\n\n1. Робимо? (" + "а " * 7 + ")"))
        # Rule: the bracketed advice line counts its reason against advice_words, under either title.
        self.assertIn("«бо» має 13", caps.caps_problem("**Раджу погодитись:**\n\n1. Робимо?\n   (бо " + "б " * 13 + ")"))
        self.assertIn("«раджу так, бо» має 13",
                      caps.caps_problem("**Питання:**\n\n1. Робимо?\n   (раджу так, бо " + "б " * 13 + ")"))
        self.assertIsNone(caps.caps_problem("**Раджу погодитись:**\n\n1. Робимо?\n   (бо " + "б " * 12 + ")"))
        # Edge: a prose line that only starts with the word «бо» is no advice line.
        self.assertIsNone(caps.caps_problem("бо так простіше."))

    def test_long_sentence_and_many_sentences(self):
        self.assertIn("речення", caps.caps_problem(" ".join(["слово"] * 16) + "."))
        self.assertIn("6 речень", caps.caps_problem("Раз. Два. Три. Чотири. Пять. Шість."))

    def test_whole_reply_caps(self):
        many = "\n".join(f"- Пункт номер {n}." for n in range(6))
        self.assertIn("6 пунктів", caps.caps_problem(many))
        self.assertIn("6 речень поза списком", caps.caps_problem("Раз. Два. Три.\n\nЧотири. Пять.\n\nШість?"))
        self.assertIsNone(caps.caps_problem("Раз. Два.\n\n" + "\n".join(f"- Пункт {n}." for n in range(5))))

    def test_whole_reply_caps_per_block_and_not_in_questions(self):
        block = "Раз. Два. Три.\n" + "\n".join(f"- Пункт {n}." for n in range(4))
        self.assertIsNone(caps.caps_problem("### Перше\n\n" + block + "\n\n### Друге\n\n" + block))
        batch = "\n".join(f"{n}. Лишаємо {n}?\n   (бо добре)" for n in range(1, 8))
        self.assertIsNone(caps.caps_problem("Раз.\n\n**Відкриті питання**\n\n" + batch))  # the old title still parses
        self.assertIsNone(caps.caps_problem("Раз.\n\n**Питання:**\n\n" + batch))  # Rule: the new title opens the block

    # protects: Rule - marks and grey lines are no words; the caps count per topic; the advice bracket keeps its cap
    def test_dot_and_grey_lines(self):
        dot, long = r"$\color{D9A05B}{\bullet}$ ", " ".join(["слово"] * 15)
        grey = r"$\color{5F6875}{\small\textsf{Помічник: coder, opus - " + long + r" (5 хв)}}$"
        block = "Раз. Два. Три.\n" + "\n".join(f"- Пункт {n}." for n in range(4))
        ask = f"{dot}**Виріши:** {long}? (для меню)\n(раджу так, бо добре)"
        self.assertIsNone(caps.caps_problem(f"# Перше\n\n{block}\n\n{ask}\n\n---\n\n# Друге\n\n{block}\n\n{ask}\n\n{grey}"))
        self.assertIn("6 речень", caps.caps_problem("# Перше\n\nРаз. Два. Три.\n\nЧотири. Пять. Шість."))
        self.assertIsNone(caps.caps_problem(f"Раз. Два. Три. Чотири. Пять.\n{grey}"))
        batch = "\n".join(f"{n}. Лишаємо {n}?\n   (раджу так, бо добре)" for n in range(1, 8))
        self.assertIsNone(caps.caps_problem(f"Раз.\n\n{dot}**Виріши (7):**\n\n{batch}"))
        self.assertIn("16 слів", caps.caps_problem(f"{dot}**Виріши:** {long} ще?"))
        self.assertIn("має 13", caps.caps_problem(f"{dot}**Виріши:** Робимо?\n(раджу так, бо " + "б " * 13 + ")"))

    def test_topic_title_opens_the_questions(self):
        # Rule: a reply with a rule-edit proposal puts its questions under the topic title, not the questions title.
        batch = "\n".join(f"{n}. Лишаємо {n}?\n   (бо добре)" for n in range(1, 8))
        self.assertIsNone(caps.caps_problem("Раз.\n\n**Тема: Підписи картинок**\n\n" + batch))
        self.assertIn("7 пунктів", caps.caps_problem("Раз.\n\n**Інше: Підписи**\n\n" + batch))

    def test_picture_captions_list_outside_the_caps(self):
        # Rule: the final text repeats the turn's picture captions; that list keeps no item or word cap.
        captions = [f"{n}. Екран {n}\n<u>" + " ".join(["слово"] * 16) + "</u>" for n in range(1, 8)]
        listed = "\n".join(f"{n}. Екран {n} - " + " ".join(["слово"] * 16) for n in range(1, 8))
        self.assertIsNone(caps.caps_problem("Готово.\n\n" + listed, captions=captions))
        self.assertIsNotNone(caps.caps_problem("Готово.\n\n" + listed))
        self.assertIn("6 пунктів", caps.caps_problem(
            "\n".join(f"- Пункт {n}." for n in range(6)) + "\n\n1. Екран 1", captions=captions[:1]) or "")

    def test_paragraph_above_questions_and_heading_in_code_counted(self):
        text = "Раз. Два. Три.\n\nЧотири. Пять. Шість.\n**Відкриті питання**\n\n1. Так?\n   (бо добре)"
        self.assertIn("6 речень", caps.caps_problem(text))
        self.assertIn("6 речень", caps.caps_problem("Раз. Два. Три.\n\n```\n### x\n```\n\nЧотири. Пять. Шість."))

    def test_path_is_one_word(self):
        self.assertIsNone(caps.caps_problem("- Зміни в plugins/dev-kit/hooks/word-caps.py і tools/tests."))

    def test_code_quote_table_launch_skipped(self):
        text = ("```\n" + LONG_ITEM + "\n```\n\n> " + "x " * 30 + "\n\n| " + "y " * 30 + "|\n\n"
                "**Помічник:** coder · opus - виправляє варіанти (~15 хв)")
        self.assertIsNone(caps.caps_problem(text))

    def test_new_launch_lines_skipped(self):
        # Rule: the helper and session launch lines (templates launch, launch_session) are not counted.
        tail = " ".join(["слово"] * 20)
        for line in ("**Помічник:** reviewer · sonnet · reasoning **high** - " + tail + " (~5 хв)",
                     "**Запущено:** «Discuss: Меню» · opus - " + tail):
            self.assertIsNone(caps.caps_problem("Раз.\n\n" + line), line)
        # Rule: the short launch line beside a long reply is not counted either: five full sentences still pass.
        full = "Раз. Два. Три. Чотири. Пять."
        self.assertIsNone(caps.caps_problem(full + "\n**Помічник:** готує гру (~7 хв)"))
        self.assertIsNotNone(caps.caps_problem("**Помічник:** " + tail))
        # Edge: the old launch form is prose now that the values hold the new templates.
        self.assertIsNotNone(caps.caps_problem("помічник: coder · модель: opus · скіл: " + tail))


class NeutralTest(unittest.TestCase):
    def setUp(self):
        owner_values.use_neutral(self)

    def test_launch_line_labels_come_from_the_values(self):
        # Rule: a session's launch label comes from the values; the older bold lines of a helper are skipped for any user.
        long_tail = " - " + "word " * 30
        self.assertIsNone(caps.caps_problem("**Helper:** coder · opus" + long_tail))
        self.assertIsNone(caps.caps_problem("**Launched:** «M: X» · opus" + long_tail))
        self.assertIsNone(caps.caps_problem("**Помічник:** coder · opus" + long_tail))
        self.assertIsNotNone(caps.caps_problem("**Запущено:** «M: X» · opus" + long_tail))

    def test_neutral_caps_and_english_hint_without_overrides(self):
        # Rule: a user with no overrides gets the base caps and English texts, not the owner's 15 words and Ukrainian.
        self.assertIsNone(caps.caps_problem(LONG_ITEM))
        long_item = "- " + " ".join(["word"] * 26)
        self.assertIn("has 26 words (cap 25)", hint([title("M: Hook"), OWNER, reply(long_item)]))


class HookTest(unittest.TestCase):
    def setUp(self):
        owner_values.use_owner(self)

    def test_owner_turn_gets_one_hint_without_block(self):
        self.assertIn("16 слів", hint([title("M: Хук"), OWNER, reply(LONG_ITEM)]))

    def test_story_and_question_have_a_cap_each(self):
        # Rule: a question with a topic holds a story and a question of 15 words each; the topic is not counted.
        dot, words = r"$\color{D9A05B}{\bullet}$ ", " ".join(["слово"] * 15)
        self.assertIsNone(caps.caps_problem(f"{dot}**1. Тема на кілька слів:** {words}. {words}?"))
        self.assertIn("16", caps.caps_problem(f"{dot}**Тема:** {words} ще. Так?"))
        self.assertIn("16", caps.caps_problem(f"{dot}**Тема:** Так. {words} ще?"))
        self.assertIsNone(caps.caps_problem(r"$\color{5F6875}{\small\textsf{" + words + " ще одне (5 хв)}}$"))

    def test_later_good_turn_clears_hint(self):
        with tempfile.TemporaryDirectory() as tmp:
            calls = []
            for n, text in enumerate((LONG_ITEM, GOOD_REPORT)):
                path = Path(tmp) / f"t{n}.jsonl"
                path.write_text("\n".join(json.dumps(e, ensure_ascii=False)
                                          for e in (title("M: Хук"), OWNER, reply(text))), encoding="utf-8")
                calls.append({"hook_event_name": "Stop", "session_id": "s-1", "transcript_path": str(path)})
            for call in calls:
                self.assertIsNone(hook(call, tmp))
            self.assertIsNone(hook({"hook_event_name": "UserPromptSubmit", "session_id": "s-1"}, tmp))

    def test_last_reply_not_yet_in_transcript_gets_hint(self):
        self.assertIn("16 слів", hint([title("M: Хук"), OWNER], {"last_assistant_message": LONG_ITEM}))

    def test_host_last_message_wins_over_older_transcript_reply(self):
        self.assertIsNone(hint([title("M: Хук"), OWNER, reply(LONG_ITEM)], {"last_assistant_message": GOOD_REPORT}))

    # protects: Bug
    # Broke: dev-kit's lead check read only the transcript, where the last reply was not written yet
    def test_a_leads_last_reply_not_yet_in_transcript_gets_hint(self):
        lead = [title("L: Kit"), OWNER]
        self.assertIn("16 слів", hint(lead, {"last_assistant_message": LONG_ITEM}))
        self.assertIsNone(hint([*lead, reply(LONG_ITEM)], {"last_assistant_message": GOOD_REPORT}))

    def test_bracketed_caption_matches_its_list_item(self):
        # Rule: a caption in the form `*[2. ...]*` is the same caption as the list item "2. ...".
        self.assertTrue(caps.is_caption_item("Варіант Б (легше)", ["*[2. Варіант Б (легше)]*"]))

    def test_captions_read_from_the_turns_picture_sends(self):
        # Flow: the captions come from the turn's SendUserFile calls in the transcript.
        sends = [{"type": "assistant", "message": {"id": f"p{n}", "role": "assistant", "content": [
            {"type": "tool_use", "name": "SendUserFile", "input": {"files": [f"{n}.png"], "caption": f"{n}. Екран {n}"}}]}}
            for n in range(1, 8)]
        listed = "\n".join(f"{n}. Екран {n}" for n in range(1, 8))
        self.assertIsNone(hint([title("M: Хук"), OWNER, *sends, reply(listed)]))
        self.assertIn("7 пунктів", hint([title("M: Хук"), OWNER, reply(listed)]))

    def test_good_reply_passes(self):
        self.assertIsNone(hint([title("M: Хук"), OWNER, reply(GOOD_REPORT)]))

    def test_retry_passes(self):
        self.assertIsNone(hint([OWNER, reply(LONG_ITEM)], {"stop_hook_active": True}))

    def test_lead_event_turn_and_retro_skipped(self):
        self.assertIsNone(hint([title("L: Kit"), PEER, reply(LONG_ITEM)]))
        self.assertIsNone(hint([title("Retro: Kit"), OWNER, reply(LONG_ITEM)]))
        self.assertIn("16 слів", hint([title("L: Kit"), OWNER, reply(LONG_ITEM)]))

    def test_skip_list_is_a_setting_and_a_skipped_turn_keeps_the_pending_hint(self):
        # Rule: with no skip_title_prefixes every title is checked; a skipped session (a lead's event turn) must not
        # delete the hint its owner turn left, or dev-kit's lead check and agent-kit race over one file.
        self.assertIn("16 слів", hint([title("Retro: Kit"), OWNER, reply(LONG_ITEM)], skip=[]))
        with tempfile.TemporaryDirectory() as tmp:
            calls = []
            for n, entries in enumerate(([title("M: Хук"), OWNER, reply(LONG_ITEM)],
                                         [title("L: Kit"), OWNER, reply(GOOD_REPORT)])):
                path = Path(tmp) / f"t{n}.jsonl"
                path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in entries), encoding="utf-8")
                calls.append({"hook_event_name": "Stop", "session_id": "s-1", "transcript_path": str(path)})
            hook(calls[0], tmp)
            hook(calls[1], tmp)  # agent-kit skips the lead title
            out = hook({"hook_event_name": "UserPromptSubmit", "session_id": "s-1"}, tmp)
            self.assertIn("16 слів", out["hookSpecificOutput"]["additionalContext"])

    def test_lead_template_skipped(self):
        status = "**Статуси сесій:** на 14:05\n\n- ще працюють: " + ", ".join(f"«M: Сесія {n}»" for n in range(9))
        self.assertIsNone(hint([title("L: Kit"), OWNER, reply(status)]))
        # Edge: the old title form is no longer the template, so its long line is counted.
        old = status.replace("**Статуси сесій:** на 14:05", "**Статуси сесій** (14:05)")
        self.assertIsNotNone(hint([title("L: Kit"), OWNER, reply(old)]))


if __name__ == "__main__":
    unittest.main()
