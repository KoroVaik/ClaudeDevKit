import importlib.util
import io
import json
import os
import re
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
from test_retro import RetroFixture, make_repo  # noqa: E402
import fixes  # noqa: E402
import owner_values  # noqa: E402

PLUGIN = TESTS.parent.parent / "plugins" / "rules-kit"
sys.path.insert(0, str(PLUGIN / "scripts"))
import packets  # noqa: E402
import parts  # noqa: E402
import retro  # noqa: E402
import subscriptions  # noqa: E402
import talk  # noqa: E402

STAMP = "2026-11-24T10:00:00Z"
DEMO_SUBSCRIPTION = """| Setting | Value |
|---|---|
| set | demo |
| reviewed by | repo |
| lands by | merged |

## Files

| Path | Type | Part kinds |
|---|---|---|
| skills/lead/SKILL.md | process | skill demo:lead |
| skills/build/SKILL.md | process | skill demo:build |
| agents/coder.md | process | agent demo:coder |
| hooks/*.py | technical | hook demo |

## Signs

| Sign | Kind | Pattern |
|---|---|---|
| deploy asked | process | the owner is asked to deploy: «deploy now\\?» |
| talk sign | talk | «зараз» |
"""
GLOBAL_RULES = """# Global

## Check before you act or agree

- A yes/no question gets "так" or "ні" as the first word.

## Chat replies

- Ordinary reply: 2-5 short, plain sentences.
- Report: one list, at most 5 items, each one sentence of at most 15 words.

## Reply language

- Reply in Ukrainian whenever any paragraph of the reply has more than two sentences.

## No em dash

Never use the em dash anywhere.

## Process

Always run the build before you deploy the build.
"""


def line(kind, **fields):
    return {"type": kind, "timestamp": STAMP, **fields}


def owner(text, origin="human"):
    return line("user", origin={"kind": origin}, message={"role": "user", "content": text})


def command(name):
    return line("user", origin={"kind": "human"},
                message={"content": f"<command-message>{name}</command-message>\n<command-name>/{name}</command-name>"})


def said(text):
    return line("assistant", message={"content": [{"type": "text", "text": text}]})


def use(tool_id, name, tool_input):
    return line("assistant", message={"content": [{"type": "tool_use", "id": tool_id, "name": name, "input": tool_input}]})


def done(tool_id, text="ok", error=False):
    return line("user", message={"content": [{"type": "tool_result", "tool_use_id": tool_id, "content": text,
                                              "is_error": error}]})


def numbered(entries):
    return [(number, entry) for number, entry in enumerate(entries, 1)]


def plugins_with_demo(folder):
    """A plugins folder with the plugin `demo`: its subscription and a hook whose refusal text is known."""
    (folder / "demo" / "hooks").mkdir(parents=True)
    (folder / "demo" / "skills" / "lead").mkdir(parents=True)
    (folder / "demo" / "skills" / "build").mkdir(parents=True)
    (folder / "demo" / "rules-subscription.md").write_text(DEMO_SUBSCRIPTION, encoding="utf-8")
    (folder / "demo" / "hooks" / "guard.py").write_text(
        "REASON = 'Deploy guard (docs/deploy.md): ' + fix  # the reason of a refusal\n", encoding="utf-8")
    (folder / "demo" / "skills" / "lead" / "SKILL.md").write_text(
        "# Lead\n\n## Deploy\n\nAsk the owner before a deploy of the build.\n", encoding="utf-8")
    (folder / "demo" / "skills" / "build" / "SKILL.md").write_text(
        "# Build\n\n## Steps\n\nRun the build and check the deploy target.\n", encoding="utf-8")


class ResumeNoteTestCase(unittest.TestCase):
    # protects: Bug
    # Broke: the note pc-kit resumes a Lead with was recorded as three corrections by the owner
    def test_the_resume_note_of_pc_kit_is_no_owner_message(self):
        script = Path(parts.__file__).resolve().parents[2] / "pc-kit" / "scripts" / "resume-lib.ps1"
        note = re.search(r"^\$PlainResumeNote = '([^']+)'", script.read_text(encoding="utf-8-sig"), re.M).group(1)
        self.assertEqual(parts.prompt_kind(owner(note)), "command")
        self.assertTrue(packets.render(1, owner(note)).startswith("L1 message (script): resume:"), packets.render(1, owner(note)))
        self.assertFalse(fixes.real_work(numbered([owner(note), said("ok")])))  # the resume alone is no work to check
        path = Path(parts.__file__).resolve().parents[2] / "spend-kit" / "scripts" / "signals.py"
        spec = importlib.util.spec_from_file_location("spend_kit_signals_note", path)
        signals = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(signals)
        self.assertIsNone(signals.owner_text(owner(note)))  # its copy of the owner-message test
        self.assertEqual(parts.prompt_kind(owner("resume: ти ще Lead?")), "owner")  # Edge: the owner's own words


class SplitTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        plugins_with_demo(self.tmp / "plugins")
        self.hooks = parts.HookIndex(self.tmp / "plugins")

    # protects: Flow
    def test_a_session_splits_by_slash_command_skill_call_agent_call_and_hook_refusal(self):
        entries = numbered([
            command("demo:lead"),                                            # 1: a skill by slash command
            said("starting"),                                                # 2
            use("s", "Skill", {"skill": "demo:build"}),                      # 3: a skill inside the lead's
            use("a", "Agent", {"subagent_type": "demo:coder"}),              # 4
            done("a", "launched"),                                           # 5
            use("b", "Bash", {"command": "deploy"}),                         # 6
            done("b", "PreToolUse:Bash hook error: Deploy guard (docs/deploy.md): ask first", True),  # 7
            command("clear"),                                                # 8: ends the skills
            said("fresh"),                                                   # 9
        ])
        found = parts.split(entries, hooks=self.hooks)
        self.assertEqual([(p.label(), p.start, p.end) for p in found],
                         [("session", 1, 9), ("skill demo:lead", 1, 7), ("skill demo:build", 3, 7),
                          ("agent demo:coder", 4, 5), ("hook PreToolUse:Bash (demo)", 7, 7)])
        self.assertEqual(parts.innermost(found, 6).label(), "skill demo:build")
        self.assertEqual(parts.innermost(found, 7).plugin, "demo")
        self.assertEqual(parts.innermost(found, 9).label(), "session")
        self.assertEqual(parts.body(parts.innermost(found, 7)).label(), "skill demo:build")

    # protects: Bug
    # Broke: a handoff skill ran to the file's end, so later findings named it instead of the lead's skill
    def test_a_handoff_skill_ends_before_the_next_owner_message(self):
        entries = numbered([
            command("demo:lead"),                                                    # 1
            use("h", "Skill", {"skill": "dev-kit:continue-work-in-another-context"}),  # 2: a handoff
            said("handed off"),                                                      # 3
            owner("next task"),                                                      # 4
            said("on it"),                                                           # 5
        ])
        found = parts.split(entries, hooks=self.hooks)
        self.assertEqual([(p.label(), p.start, p.end) for p in found],
                         [("session", 1, 5), ("skill demo:lead", 1, 5),
                          ("skill dev-kit:continue-work-in-another-context", 2, 3)])
        self.assertEqual(parts.innermost(found, 5).label(), "skill demo:lead")

    # protects: Rule
    def test_a_hooks_plugin_comes_from_its_command_path_else_from_the_words_only_one_plugin_holds(self):
        self.assertEqual(self.hooks.plugin("x", "python C:/a/.claude/plugins/cache/mkt/web-kit/1.0/hooks/h.py"), "web-kit")
        self.assertEqual(self.hooks.plugin("x", "python C:/repo/plugins/pult/hooks/hub.py"), "pult")
        self.assertEqual(self.hooks.plugin("Deploy guard (docs/deploy.md): ask first", "command hook"), "demo")
        self.assertIsNone(self.hooks.plugin("Something no plugin says at all", "command hook"))
        self.assertEqual(parts.hook_refusal("PreToolUse:Bash hook error: [powershell -File C:/u/.claude/hooks/f.ps1]: "
                                            "BLOCKED: find /"),
                         ("PreToolUse:Bash", "BLOCKED: find /", "powershell -File C:/u/.claude/hooks/f.ps1"))

    # protects: Rule
    def test_candidates_are_the_parts_own_sets_then_its_parents_then_global_and_the_project(self):
        (self.tmp / "global").mkdir()
        (self.tmp / "global" / "rules-subscription.md").write_text(
            DEMO_SUBSCRIPTION.replace("| set | demo |", "| set | global |"), encoding="utf-8")
        with mock.patch.dict(os.environ, {subscriptions.GLOBAL_ENV: str(self.tmp / "global")}):
            registry = subscriptions.discover(plugins=self.tmp / "plugins", global_folder=self.tmp / "global")
            entries = numbered([use("s", "Skill", {"skill": "other:x"}), use("b", "Bash", {}),
                                done("b", "PreToolUse:Bash hook error: Deploy guard (docs/deploy.md): no", True)])
            found = parts.split(entries, hooks=self.hooks)
            hook = parts.innermost(found, 3)
            self.assertEqual(parts.candidates(hook, registry, "repo"), ["demo", "global", "repo"])
            self.assertEqual(parts.target(hook, registry, "repo"), "demo")
            self.assertEqual(parts.target(parts.innermost(found, 2), registry, "repo"), "repo")  # no set names other:x


class TalkTestCase(unittest.TestCase):
    def setUp(self):
        owner_values.use_owner(self)

    def hits(self, owner_text, reply):
        return [check for check, _ in talk.check_reply(owner_text, reply)]

    # protects: Rule
    def test_each_talk_check_catches_its_breach(self):
        self.assertEqual(self.hits("ok", "Done — all green."), ["dash"])
        self.assertEqual(self.hits("ok", "One. Two. Three. Four. Five. Six."), ["long reply"])
        self.assertEqual(self.hits("ok", "- a\n- b\n- c\n- d\n- e\n- f"), ["long list"])
        self.assertEqual(self.hits("ok", "- " + " ".join(["word"] * 16)), ["long item"])
        self.assertEqual(self.hits("Що там із тестами?", "The tests pass now. The lint is green. Nothing is left."),
                         ["not ukrainian"])
        self.assertEqual(self.hits("Тести зелені?", "Усі тести пройшли."), ["yes-no first"])
        self.assertEqual(self.hits("Тести зелені?", "**Так**, усі тести пройшли."), [])
        self.assertEqual(self.hits("Ти думаєш, що це добре?", "Думаю, так."), ["yes-no first"])  # «що» as "that"

    # protects: Rule - dot and grey lines are no prose, and the caps count per topic
    def test_dot_grey_and_topics(self):
        dot, grey = r"$\color{D9A05B}{\bullet}$ ", r"$\color{5F6875}{\small\textsf{Працює: меню (5 хв)}}$"
        three = "Раз. Два. Три."
        self.assertEqual(self.hits("ok", f"# Меню\n\n{three}\n\n{dot}**Виріши:** лишити?\n(раджу так, бо добре)\n\n---\n\n"
                                         f"# Вхід\n\n{three}\n\n{grey}"), [])
        self.assertEqual(self.hits("ok", f"{three}\n\n{three}\n\n{grey}"), ["long reply"])
        self.assertEqual(self.hits("Тести зелені?", grey), [])  # a status line is no answer yet
        self.assertEqual(self.hits("Тести зелені?", grey.replace("Працює: меню", "Прогін тестів")), [])
        self.assertEqual(self.hits("Чому впало?", f"Впало вчора.\n\n{dot}**Виріши:** лишити?"), ["why no cause"])
        for asked in ("Чому б зараз не закрити сесію?", "А чому би не закрити?"):  # a suggestion, not a «why»
            self.assertEqual(self.hits(asked, f"Впало вчора.\n\n{dot}**Виріши:** лишити?"), [], asked)
        self.assertEqual(self.hits("Чому впало?", f"Впало вчора.\n\n{dot}**Збій:** він третій. Лишити?"), ["why no cause"])

    # protects: Edge
    def test_an_event_wake_ends_the_owner_turn_and_yakomu_asks(self):
        def say(text):
            return {"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}
        entries = list(enumerate([
            {"type": "user", "origin": {"kind": "human"}, "message": {"content": "Тести зелені?"}},
            say("Так, усі пройшли."),
            {"type": "user", "isMeta": True, "origin": {"kind": "peer"}, "message": {"content": "ГОТОВО"}},
            say("Прийняв звіт."),
        ], 1))
        self.assertEqual([(turn[1], turn[3]) for turn in talk.owner_turns(entries)],
                         [("Тести зелені?", "Так, усі пройшли.")])
        self.assertFalse(talk.is_yes_no("А якому файлу це писати?"))

    # protects: Bug
    # Broke: «на що ти чекаєш?» and «що це за процеси?» were read as yes/no questions
    def test_a_what_question_with_the_word_inside_is_no_yes_no_question(self):
        for question in ("Не зрозумів, на що ти чекаєш?", "Так, а на що ти просиш мене тут плюс написати?",
                         "А ці процеси, що це за процеси?", "разом із кнопкою «+» на телефоні Що це значить?",
                         "Це меню внизу екрана, шо то за меню таке?", "Чим стало краще?"):
            self.assertFalse(talk.is_yes_no(question), question)
        for question in ("Ти думаєш, що це добре?", "Він сказав, що за тиждень усе буде готово?",
                         "Ти зважаєш на те, що тести падають?", "Стало краще, ніж було, чим учора?",
                         "Я правильно розумію, що це означає видалення всіх файлів?", "Це ні на що не вплине?",
                         "Стало краще чим учора?", "Ти впевнений що за день встигнеш?"):
            self.assertTrue(talk.is_yes_no(question), question)

    # protects: Edge
    def test_bold_or_italic_title_lines_are_not_counted_as_sentences(self):
        reply = "**Питання:** (14:18)\n\n*Lead*\n\nOne. Two. Three. Four. Five."
        self.assertEqual(self.hits("ok", reply), [])

    # protects: Edge
    def test_a_task_notice_queued_mid_turn_ends_the_owner_turn(self):
        notice = {"type": "attachment", "attachment": {"type": "queued_command",
                                                       "prompt": "<task-notification>\n<status>completed</status>"}}
        entries = numbered([owner("Тести зелені?"), said("Так, усі пройшли."), notice, said("**Працює:** збірка (~2 хв)")])
        self.assertEqual([(turn[1], turn[3]) for turn in talk.owner_turns(entries)],
                         [("Тести зелені?", "Так, усі пройшли.")])

    # protects: Edge
    def test_an_answer_label_and_question_words_like_yakykh_skiky_yak_zhe_raise_no_yes_no_hit(self):
        self.assertEqual(self.hits("Тести зелені?", "**Відповідь:** Так, усі пройшли."), [])
        self.assertEqual(self.hits("Тести зелені?", "Відповідь: ні, два падають."), [])
        for question in ("Для яких файлів це треба?", "А скіки тестів падає?", "Це як же так вийшло?"):
            self.assertFalse(talk.is_yes_no(question), question)

    # protects: Bug
    # Broke: «чого» and a short «А дизайнер що каже?» were read as yes/no, and a status line as the answer
    def test_a_short_question_with_shcho_inside_and_a_status_line_raise_no_yes_no_hit(self):
        for question in ("Чого тіки з відгуків?", "А дизайнер що каже?", "А без now що буде ?"):
            self.assertFalse(talk.is_yes_no(question), question)
        for question in ("Думаєш, що так?", "Ти впевнений що воно тепер працює?"):
            self.assertTrue(talk.is_yes_no(question), question)
        self.assertEqual(self.hits("Тести зелені?", "**Працює:** перевіряю відповідь (~1 хв)"), [])

    # protects: Bug
    # Broke: «Окей, що ...?» was read as yes/no, and a status line as an answer with no example
    def test_okay_before_a_question_word_and_a_status_line_to_a_lost_owner_raise_no_hit(self):
        for question in ("Окей, що далі робимо з тестами?", "Okay, як це працює на телефоні?"):
            self.assertFalse(talk.is_yes_no(question), question)
        self.assertTrue(talk.is_yes_no("Окей, тести зелені?"))
        self.assertEqual(self.hits("Не розумію", "**Працює:** шукаю причину (~1 хв)"), [])
        self.assertEqual(self.hits("Не розумію", "Хук читає запис."), ["no example"])

    # protects: Edge
    def test_text_that_is_not_the_agents_own_prose_and_the_allowed_extras_raise_nothing(self):
        cases = [
            ("ok", "Code:\n```\na — b\n```\nQuote: «a — b». Also “c – d”."),  # code and quotes keep their dashes
            ("ok", "> owner wrote — this\n| a | b — c |\nFine."),  # a quote line and a table row
            ("ok", "One. Two. Three. Four. Five.\n\nЗакриваємо?\nРекомендую: так - готово."),  # closing question, advice
            ("ok", "1. Лишаємо всі шістнадцять правил як є, без змін у жодному файлі? (бо всі вони вже перевірені)"
                   " Рекомендую: так - нічого не ламається і не треба переписувати нічого."),  # a batch item
            ("Тести зелені?", "Ні, один падає."),
            ("<!-- reply 1 -->\n> Лишаємо як є?\n\nЧОМУ?!", "Бо так простіше."),  # the app's quote of a reply
            ("Чому тести червоні?", "Бо лінт падає."),  # a question word first: no yes/no question
            ("Чо тести червоні?", "Бо лінт падає."),  # the owner's own question words
            ("Нахера ти це зробив?", "Бо тест падав."),
            ("Яком чином це працює?", "Через хук."),
            ("1 так, а як тести?", "Зелені."),  # a numbered answer: the number is skipped before the first word
            ("Тож ти думаєш, коли це буде?", "Завтра."),  # a question word inside the question, not first
            ("Then what do you think?", "Ship it."),
            ("Робимо A чи B?", "B, бо дешевше."),  # either-or
            ("What now?", "Run the tests. Then the lint. Then report. Then wait."),  # an English owner: no language check
            # launch lines (new «помічник:», «сесія:», English and the old «агент:») are not prose
            ("ok", "One. Two. Three. Four. Five.\nпомічник: Coder. Sonnet. Medium."),
            ("ok", "One. Two. Three. Four. Five.\nhelper: Coder. Sonnet. Medium."),
            ("ok", "One. Two. Three. Four. Five.\nсесія: Coder. Sonnet. Medium."),
            ("ok", "One. Two. Three. Four. Five.\nsession: Coder. Sonnet. Medium."),
            ("ok", "One. Two. Three. Four. Five.\nагент: Coder. Sonnet. Medium."),
            # the one template of service lines: launch, request and the bracketed advice line are not prose
            ("ok", "One. Two. Three. Four. Five.\n**Помічник:** coder · opus - Fixes. Tests. Lint. (~15 хв)"),
            ("ok", "One. Two. Three. Four. Five.\n**Запущено:** «Discuss: Меню» · opus - Talk. Plan."),
            ("ok", "One. Two. Three. Four. Five.\n**Зроби:** вхід. Console - вкладка Chrome."),
            ("ok", "One. Two. Three. Four. Five.\n\n**Раджу погодитись:**\n\n1. Закриваємо?\n   (бо готово. Все зелене.)"),
            ("ok", "1. Лишаємо всі шістнадцять правил як є, без змін у жодному файлі?\n"
                   "   (раджу так, бо нічого не ламається і не треба переписувати нічого)"),  # a batch item
        ]
        for owner_text, reply in cases:
            with self.subTest(reply=reply):
                self.assertEqual(self.hits(owner_text, reply), [])

    # protects: Rule
    def test_a_why_needs_its_cause_before_the_questions_and_a_lost_owner_needs_an_example(self):
        # real cases: Zhratva in-app-feedback-review 86935d0f L553/L600, Job schedule-talk 46395c2c L804/L830,
        # Zhratva pilot-usability d9e3b705 L1004/L1020, Zhratva composition-source 0aaf7a7f L329/L334
        why_bad = ("1. Як зараз: великий порожній блок займає пів колонки.\n2. Як можна: один сірий рядок.\n\n"
                   "**Питання:**\n\n1. Робимо один рядок замість великого блоку? (варіант 2)\n"
                   "   Рекомендую: так - коротше і не схоже на поле завантаження.")
        self.assertEqual(self.hits("А нащо варіант без знімка? Про що ти?", why_bad), ["why no cause"])
        topic_bad = why_bad.replace("**Питання:**", "**Тема: Порожній блок**")  # the topic title beside a rule proposal
        self.assertEqual(self.hits("А нащо варіант без знімка? Про що ти?", topic_bad), ["why no cause"])
        why_good = ("Список склеївся через мою помилку в розмітці.\n\n**Питання:**\n\n"
                    "1. Одне оновлення щодня о 9:00? (як у файлі)\n   Рекомендую: так - одне пробудження на день.")
        self.assertEqual(self.hits("Чому нема переходу на наступний рядок для не IT?", why_good), [])
        self.assertEqual(self.hits("Що далі?", why_bad), [])  # not a «чому»
        lost_bad = ("Що треба обрати страву, зрозуміло всім. Незрозуміло інше: як саме обрати.\n\n"
                    "**Відкриті питання**\n\n1. Беремо палець у куті кожного фото?\n   Рекомендую: так - видно одразу.")
        self.assertEqual(self.hits("І все не розумію як може буть незрозуміло що треба вибрать страву", lost_bad),
                         ["no example"])
        lost_good = "Ось як це йде. Лишаються товари без складу (наприклад, борошно). Так стало зрозуміліше?"
        self.assertEqual(self.hits("поясни простими словами, бо щось я заплутався", lost_good), [])
        self.assertEqual(self.hits("Не зрозумів.", "Ти мав на увазі «кнопку Зберегти»?"), ["no example"])

    # protects: Rule
    def test_only_turns_the_owner_opened_are_checked_on_their_last_reply(self):
        entries = numbered([
            owner("Brief from the lead: build it."),             # 1: the first prompt (a Manager gets it from the Lead)
            said("Working — first note."), said("Done — built."),  # 2, 3: the reply is the last text
            owner("Status from M", origin="peer"),               # 4: another session's message
            said("Noted — fine."),                               # 5: not a reply to the owner
            line("user", isMeta=True, message={"content": "Base directory for this skill: x"}),
            owner("Ну як?"),                                     # 7
            said("[SYSTEM NOTIFICATION - NOT USER INPUT]\nThis is an automated event — not a reply."),  # an echo
        ])
        self.assertEqual([(hit["check"], hit["line"], hit["first_prompt"]) for hit in talk.check_entries(entries)],
                         [("dash", 3, True)])
        self.assertEqual([hit["first_prompt"] for hit in talk.check_entries(entries, at_start=False)], [False])

    # protects: Rule
    def test_the_rule_line_of_a_check_is_found_in_the_talk_sections_then_the_whole_file_else_the_fallback(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "CLAUDE.md").write_text(GLOBAL_RULES, encoding="utf-8")
        shutil.copy(PLUGIN / "templates" / "global-rules-subscription.md", tmp / "rules-subscription.md")
        with mock.patch.dict(os.environ, {subscriptions.GLOBAL_ENV: str(tmp)}):
            registry = subscriptions.discover(plugins=tmp / "none", global_folder=tmp)
            refs = talk.rule_refs(registry)
        # The reply caps and the answering rules moved to agent-kit's rules.md (step c); the em dash ban stays global.
        self.assertEqual((refs["long reply"].set, refs["long reply"].section), ("agent-kit", "Reply style"))
        self.assertEqual((refs["dash"].set, refs["dash"].line, refs["dash"].section), ("global", 16, "No em dash"))
        self.assertEqual((refs["yes-no first"].set, refs["yes-no first"].section), ("agent-kit", "Answering"))
        for check in ("long list", "long item", "why no cause", "no example"):  # every probe still finds its rule line
            self.assertEqual(refs[check].set, "agent-kit", check)
            self.assertGreater(refs[check].line, 0, check)
        (tmp / "CLAUDE.md").write_text("# Empty\n", encoding="utf-8")
        with mock.patch.dict(os.environ, {subscriptions.GLOBAL_ENV: str(tmp)}), \
                mock.patch.object(talk.user_values, "agent_kit_root", return_value=None):
            fallback = talk.rule_refs(subscriptions.discover(plugins=tmp / "none", global_folder=tmp))["long list"]
        self.assertEqual((fallback.set, fallback.rel, fallback.line, fallback.section), ("global", "CLAUDE.md", 0, "Reply style"))

    # protects: Rule
    def test_a_rule_moved_from_the_global_rules_to_an_installed_agent_kit_is_still_found(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "global").mkdir()
        (tmp / "global" / "CLAUDE.md").write_text("# Empty\n", encoding="utf-8")
        shutil.copy(PLUGIN / "templates" / "global-rules-subscription.md", tmp / "global" / "rules-subscription.md")
        kit = tmp / "cache" / "agent-kit"
        kit.mkdir(parents=True)
        (kit / "rules-subscription.md").write_text(
            "| Setting | Value |\n|---|---|\n| set | agent-kit |\n| reviewed by | ClaudeDevKit |\n| lands by | x |\n\n"
            "## Files\n\n| Path | Type | Part kinds | Section |\n|---|---|---|---|\n| talk.md | talk | | |\n",
            encoding="utf-8")
        (kit / "talk.md").write_text("# Talk\n\n## Replies\n\n- A report: at most {{caps.list_items}} items.\n", encoding="utf-8")
        with mock.patch.dict(os.environ, {subscriptions.GLOBAL_ENV: str(tmp / "global")}), \
                mock.patch.object(talk.user_values, "agent_kit_root", return_value=kit):
            refs = talk.rule_refs(subscriptions.discover(plugins=tmp / "none", global_folder=tmp / "global"))
        self.assertEqual((refs["long list"].set, refs["long list"].rel, refs["long list"].line),
                         ("agent-kit", "talk.md", 5))
        self.assertEqual(refs["dash"].rel, "CLAUDE.md")  # not moved yet: the fallback stays


class PacketTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        plugins_with_demo(self.tmp / "plugins")
        (self.tmp / "global").mkdir()
        (self.tmp / "global" / "CLAUDE.md").write_text(GLOBAL_RULES, encoding="utf-8")
        shutil.copy(PLUGIN / "templates" / "global-rules-subscription.md", self.tmp / "global" / "rules-subscription.md")
        patcher = mock.patch.dict(os.environ, {subscriptions.GLOBAL_ENV: str(self.tmp / "global")})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.registry = subscriptions.discover(plugins=self.tmp / "plugins", global_folder=self.tmp / "global")
        self.hooks = parts.HookIndex(self.tmp / "plugins")

    def session(self):
        return numbered([
            command("demo:lead"),                                                      # 1
            owner("Збери і задеплой."),                                                # 2
            said("Ready to deploy now? Рекомендую: так."),                             # 3: the set's own sign
            owner("не так, я ж казав спершу build"),                                   # 4: an owner correction
            use("b1", "Bash", {"command": "make build"}), done("b1", "make: build failed", True),  # 5, 6
            use("b2", "Bash", {"command": "make build"}), done("b2", "make: build failed", True),  # 7, 8
            use("b3", "Bash", {"command": "make build"}), done("b3", "make: build failed", True),  # 9, 10
        ])

    # protects: Bug
    # Broke: a tester's same clicks in the headless browser marked its part with a repeated call
    def test_headless_browser_steps_do_not_mark_a_part_but_the_same_read_does(self):
        def marked(name, tool_input):
            entries = numbered([owner("Перевір екран.")] + [use(f"c{n}", name, tool_input) for n in range(4)])
            return [sorted(m.general) for m in packets.mark(entries, parts.split(entries, hooks=self.hooks))]
        self.assertEqual(marked("mcp__plugin_web-kit_headless__browser_click", {"ref": "e5"}), [])
        self.assertEqual(marked("Read", {"file_path": "a.md"}), [["repeated call"]])

    # protects: Bug
    # Broke: the scan left out plan updates and calls written twice, the packets did not and marked parts for them
    def test_the_scan_and_the_packets_count_the_same_repeated_calls_and_errors(self):
        def signs(name, tool_input, times, error=False, copies=1):
            """(the scan's kinds, the packets' signs) of the call made `times` times, each entry written `copies` times."""
            made = [owner("Зроби.")]
            for n in range(times):
                for entry in (use(f"c{n}", name, tool_input), done(f"c{n}", "boom" if error else "ok", error)):
                    made += [entry] * copies
            entries = numbered(made)
            scan = {kind for kind, _ in retro.findings_of(retro.analyse([json.dumps(entry) for _, entry in entries]))}
            marks = packets.mark(entries, parts.split(entries, hooks=self.hooks))
            return scan & {"repeated call", "failed calls"}, {sign for m in marks for sign in m.general}
        for name, tool_input in (("mcp__ccd_turn__update_plan", {"items": ["a"]}),
                                 ("mcp__plugin_web-kit_headless__browser_click", {"ref": "e5"}),
                                 ("Bash", {"command": "make watch", "run_in_background": True}),
                                 ("Bash", {"command": "dev-kit-sessions check"})):
            with self.subTest(name=name, tool_input=tool_input):
                self.assertEqual(signs(name, tool_input, 4), (set(), set()))
        read = ("Read", {"file_path": "a.md"})
        self.assertEqual(signs(*read, 4), ({"repeated call"}, {"repeated call"}))
        self.assertEqual(signs(*read, 2, error=True, copies=2), (set(), set()))  # two calls, each written twice

    # protects: Flow
    def test_a_part_with_a_sign_gets_a_packet_with_its_excerpt_and_only_the_matching_process_rule_lines(self):
        entries = self.session()
        found = parts.split(entries, hooks=self.hooks)
        marked = packets.mark(entries, found, self.registry, "repo")
        self.assertEqual([(m.part.label(), sorted(m.general), m.own) for m in marked],
                         [("skill demo:lead", ["failed calls", "owner correction", "repeated call"],
                           {"demo": ["deploy asked"]})])  # the talk sign «зараз» is the talk check's, not a mark
        path, data = packets.write(self.tmp / "packets", self.tmp / "abcdef12-x.jsonl", "S (abcdef12)", entries,
                                   marked[0], self.registry, "repo")
        text = path.read_text(encoding="utf-8")
        self.assertEqual(path.name, "abcdef12-L1.md")
        self.assertEqual(data["candidates"], ["demo", "global", "repo"])
        self.assertIn("L4 owner: не так, я ж казав спершу build", text)
        self.assertIn("### demo | skills/lead/SKILL.md", text)
        self.assertIn("5: Ask the owner before a deploy of the build.", text)
        self.assertNotIn("skills/build/SKILL.md", text)  # a row of another skill of the set
        self.assertIn("22: Always run the build before you deploy the build.", text)  # the global set's process part
        self.assertNotIn("Ordinary reply", text)  # a talk-typed section is not a process rule

    # protects: Rule
    def test_an_owner_message_is_a_re_ask_by_strong_words_a_bare_short_one_or_a_repeated_question(self):
        earlier = ["Покажи звіт витрат за тиждень будь ласка", "Збери і задеплой.", "Ок."]
        rows = [
            ("?", [], True), ("???", [], True), ("що?", [], True), ("Шо?!", [], True), ("What", [], True),
            ("ще раз", [], True), ("Ще раз покажи звіт", [], True), ("Again, the same report", [], True),
            ("не так, я ж казав", [], True), ("Трохи не так", [], True), ("Не так!", [], True), ("ти не так зрозумів", [], True),
            ("тепер воно не так кидається в очі", [], False),  # a plain phrase, no complaint
            ("Що це за файл?", [], False),  # a real question that only starts with «що»
            ("Так, дякую", [], False), ("", [], False),
            ("Покажи звіт витрат за тиждень?", earlier, True),  # the same words as his earlier message
            ("Покажи звіт витрат за тиждень", earlier, False),  # no «?»: a statement
            ("Покажи звіт витрат за тиждень?", earlier[1:], False),  # nothing like it before
            ("Як це?", earlier, False),  # fewer than REPEAT_MIN_WORDS words of 3 letters
            ("Покажи звіт витрат за тиждень?", ["Покажи звіт витрат за тиждень будь ласка", "а", "б", "в"], False),  # older than the lookback
        ]
        for text, previous, expected in rows:
            self.assertEqual(packets.reask(text, previous) is not None, expected, text)

    # protects: Rule
    def test_a_bare_question_mark_marks_the_part_but_not_the_first_message_of_a_managers_session(self):
        def signs(entries, skip_first):
            found = parts.split(entries, hooks=self.hooks)
            return [sorted(marks.general) for marks in packets.mark(entries, found, None, None, skip_first)]

        entries = numbered([owner("Збери."), said("Готово."), owner("?")])
        self.assertEqual(signs(entries, False), [["owner correction"]])
        self.assertEqual(signs(numbered([owner("?"), said("Готово.")]), True), [])  # the task, not a reply
        self.assertEqual(signs(numbered([owner("?"), said("Готово."), owner("Збери.")]), False), [["owner correction"]])
        quoted = numbered([owner("Збери."), said("Готово."), owner("у файлі стоїть «що?» і більше нічого")])
        self.assertEqual(signs(quoted, False), [])  # a quoted word is not his own

    # protects: Rule
    def test_the_re_ask_pattern_is_the_same_in_rules_kit_and_spend_kit(self):
        path = PLUGIN.parent / "spend-kit" / "scripts" / "signals.py"
        if not path.is_file():
            self.skipTest(f"{path} does not exist yet: nothing to compare the re-ask pattern with")
        spec = importlib.util.spec_from_file_location("spend_kit_signals_copy", path)
        signals = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(signals)
        for name in ("REASK_STRONG", "REASK_SHORT", "REPEAT_MIN_WORDS", "REPEAT_LOOKBACK", "REPEAT_JACCARD"):
            self.assertEqual(getattr(packets, name), getattr(signals, name), name)
        self.assertEqual(packets.REASK_SHORT_RE.flags & (re.IGNORECASE | re.DOTALL), re.IGNORECASE | re.DOTALL)
        for text, previous in (("?", []), ("що?", []), ("ще раз", []), ("не так", []), ("не так кидається в очі", []), ("Привіт", []),
                               ("Покажи звіт витрат за тиждень?", ["Покажи звіт витрат за тиждень будь ласка"])):
            self.assertEqual(packets.reask(text, previous) is not None, signals.reask_kind(text, previous) is not None, text)

    # protects: Rule
    def test_failed_calls_mark_a_main_session_but_a_subagent_only_for_one_error_repeated(self):
        # A coder's tests failing while it works are normal: three different errors in a subagent are no sign.
        def errors(*texts):
            return numbered([entry for n, text in enumerate(texts) for entry in (
                use(f"t{n}", "Bash", {"command": f"pytest {n}"}), done(f"t{n}", text, True))])

        def signs(entries, kind):
            found = parts.split(entries, kind, "dev-kit:coder" if kind == "agent" else "")
            return [sorted(marks.general) for marks in packets.mark(entries, found)]

        different = errors("1 failed: test_a", "2 failed: test_b", "1 failed: test_c")
        self.assertEqual(signs(different, "session"), [["failed calls"]])
        self.assertEqual(signs(different, "agent"), [])
        same = errors("ImportError: no module x", "ImportError: no module x", "ImportError: no module x")
        self.assertEqual(signs(same, "agent"), [["failed calls"]])

    # protects: Edge
    def test_an_excerpt_over_its_cap_keeps_the_lines_around_the_signs(self):
        filler = [said(f"step {n} " + "x" * 300) for n in range(80)]
        entries = numbered(filler + [owner("я ж казав інакше")] + filler)
        part = parts.split(entries)[0]
        with mock.patch.object(packets, "EXCERPT_CHARS", 3000):
            text = packets.excerpt(entries, part, {81})
        self.assertLessEqual(len(text), 3000 + 400)
        self.assertIn("L81 owner: я ж казав інакше", text)
        self.assertIn("...", text)

    # protects: Rule
    def test_a_sign_gap_is_written_only_for_a_set_whose_own_signs_did_not_fire(self):
        data = {"part": "skill demo:lead", "session": "S (abcdef12)", "lines": [1, 10], "own_signs": {"demo": ["x"]},
                "general": [{"sign": "failed calls", "kind": "technical", "pattern": "make: build failed",
                             "evidence": "3 errors"}]}
        self.assertIsNone(packets.gap_line(data, "demo", "2026-11-24"))
        gap = packets.gap_line(data, "global", "2026-11-24")
        self.assertTrue(gap.startswith("- 2026-11-24 | from rules-kit | sign-gap | global: the part skill demo:lead"))
        self.assertIn("failed calls: «make: build failed»", gap)


class ScanPartsTestCase(RetroFixture):
    """The scan lays technical and talk findings to the sets of their parts; `parts` and `add --packet`."""

    def setUp(self):
        super().setUp()
        plugins_with_demo(self.tmp / "plugins")
        (self.tmp / "global").mkdir()
        (self.tmp / "global" / "CLAUDE.md").write_text(GLOBAL_RULES, encoding="utf-8")

    def new_lines(self, set_name):
        folder = self.set_folder(set_name) / "new"
        return [text for path in sorted(folder.glob("*.md")) for text in retro.read_lines(path)] if folder.is_dir() else []

    # protects: Flow
    def test_a_repeated_call_in_a_skill_goes_to_the_skills_set_and_a_hook_refusal_to_the_hooks_plugin_from_any_project(self):
        refusal = "PreToolUse:Bash hook error: Deploy guard (docs/deploy.md): ask the owner first"
        self.write("proj/s1.jsonl", [command("demo:build")] + [use(f"r{n}", "Read", {"file_path": "a.md"}) for n in range(3)])
        other = self.tmp / "other"
        other.mkdir()
        self.write("proj/s2.jsonl", [use("b1", "Bash", {"command": "deploy"}), done("b1", refusal, True),
                                     use("b2", "Bash", {"command": "deploy -f"}), done("b2", refusal, True)], cwd=other)
        self.run_cmd("scan", "--force")
        demo = self.new_lines("demo")
        self.assertTrue(any("| repeated call | Read x3" in text and "| part: skill demo:build | sets: demo, global, repo"
                            in text for text in demo), demo)
        self.assertTrue(any("| hook refusal | PreToolUse:Bash x2: Deploy guard" in text for text in demo), demo)
        self.assertFalse(any("repeated call" in text for text in self.new_lines("repo")))

    # protects: Flow
    def test_a_talk_breach_in_a_reply_to_the_owner_goes_to_the_global_set_with_its_rule_line_and_a_managers_brief_does_not(self):
        self.write("proj/s1.jsonl", [owner("Як справи?"), said("Готово — все зелене.")])
        self.write("proj/s2.jsonl", [line("custom-title", customTitle="M: Build"), owner("Brief: build."),
                                     said("Built — done.")])
        for name, title in (("s3", "C: Old build"), ("s4", "Discuss: Topic"), ("s5", "Обговорення: Topic")):
            # Edge: the old «C:» and «Обговорення:» titles are briefed by the lead too, like «M:» and «Discuss:»
            self.write(f"proj/{name}.jsonl", [line("custom-title", customTitle=title), owner("Brief: build."),
                                              said("Built — done.")])
        self.write("proj/s1/subagents/agent-a1.jsonl", [owner("Do it."), said("Done — ok.")])
        self.run_cmd("scan", "--force")
        talk_lines = [text for text in self.new_lines("global") if "| talk " in text]
        self.assertEqual(len(talk_lines), 1, talk_lines)
        self.assertIn("| s1 | talk dash | global: CLAUDE.md:16 (No em dash): x1; L2:", talk_lines[0])

    # protects: Rule
    def test_a_lost_owner_with_no_example_counts_only_in_a_discuss_session(self):
        for name, title in (("s1", "Discuss: Topic"), ("s2", "M: Build")):
            self.write(f"proj/{name}.jsonl", [line("custom-title", customTitle=title), owner("Brief."), said("Ок."),
                                              owner("Не зрозумів."), said("Це просто правило.")])
        self.run_cmd("scan", "--force")
        # The rule is agent-kit's now; agent-kit is no set of this fixture's registry, so the finding lands in the repo set.
        talk_lines = [text for text in self.new_lines("repo") if "| talk " in text]
        self.assertEqual(len(talk_lines), 1, talk_lines)
        self.assertIn("Discuss: Topic (s1) | talk no example | agent-kit: rules.md", talk_lines[0])
        self.assertIn("a hint, not a problem yet", talk_lines[0])

    # protects: Rule
    def test_parts_never_drops_a_re_ask_for_the_limit_and_the_limit_counts_only_the_other_packets(self):
        repeated = [use(f"r{n}", "Read", {"file_path": "a.md"}) for n in range(3)]
        for name, entries, age in (("aaaaaaaa-0", [owner("Збери."), said("Готово."), owner("?")], 3000),  # the oldest
                                   ("bbbbbbbb-0", repeated, 2000), ("cccccccc-0", repeated, 1000)):
            path = self.write(f"proj/{name}.jsonl", entries)
            os.utime(path, (time.time() - age, time.time() - age))
        out = self.run_cmd("parts", "--since", "2000-01-01", "--limit", "1")
        self.assertIn("aaaaaaaa", out)  # the re-ask is written although the limit is spent
        self.assertIn("signs: owner correction", out)
        self.assertIn("cccccccc", out)  # the newest of the other packets takes the one place of the limit
        self.assertNotIn("bbbbbbbb", out)
        self.assertIn("packets: 2 (1 more over the limit of 1)", out)

    # protects: Bug - BACKLOG retro defects: `parts` had no project filter, so a project's retro read every project
    def test_parts_with_a_project_reads_only_that_projects_sessions(self):
        other = make_repo(self.tmp / "other")
        self.write("proj/aaaaaaaa-0.jsonl", [owner("Збери."), said("Готово."), owner("?")])
        self.write("proj/bbbbbbbb-0.jsonl", [owner("Збери."), said("Готово."), owner("?")], cwd=other)
        out = self.run_cmd("parts", "--since", "2000-01-01", "--project", str(self.repo))
        self.assertIn("aaaaaaaa", out)
        self.assertNotIn("bbbbbbbb", out)
        self.assertIn("bbbbbbbb", self.run_cmd("parts", "--since", "2000-01-01"))  # no --project: every project

    # protects: Bug
    def test_line_numbers_go_on_across_scans_of_one_growing_transcript(self):
        self.write("proj/s1.jsonl", [said("a"), said("b")])
        self.run_cmd("scan", "--force")
        self.write("proj/s1.jsonl", [owner("Як?"), said("Добре — так.")], mode="a")
        self.run_cmd("scan", "--force")
        self.assertTrue(any("L4:" in text for text in self.new_lines("global") if "talk dash" in text))

    # protects: Flow
    def test_parts_writes_a_packet_per_part_with_a_sign_and_add_with_the_packet_records_a_sign_gap(self):
        self.write("proj/abcdef12-0000.jsonl", [
            command("demo:lead"), owner("я ж казав не так"), said("Виправляю.")])
        out = self.run_cmd("parts", "--since", "2000-01-01")
        packet = out.splitlines()[0].split(" | ")[0]
        self.assertIn("skill demo:lead lines 1-3 | signs: owner correction | sets: demo, global, repo", out)
        self.assertIn("parts: session 1, skill 1; packets: 1", out)
        added = self.run_cmd("add", "--set", "global", "--text", "part reader: CLAUDE.md:5 | asked twice", "--packet", packet)
        self.assertIn("sign gap recorded for global", added)
        self.assertTrue(any("| sign-gap | global: the part skill demo:lead" in text for text in self.new_lines("global")))


if __name__ == "__main__":
    unittest.main()
