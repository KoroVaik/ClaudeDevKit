"""The regular search for useful practice (`plugins/rules-kit/scripts/practice.py`, docs/features/find-useful-practice.md). No network and
no model: posts, pages and answers come from the test."""
import io
import json
import os
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "plugins" / "rules-kit" / "scripts"))
import practice  # noqa: E402
import practice_sources as sources  # noqa: E402

PROFILE = """# profile

## useful-practice

| Setting | Value |
|---|---|
| every days | 7 |
| topics | food, taste |
| question search | {search} |

A lunch app for two. GOAL NOW: learn taste from few answers.

## other
"""
NOON = datetime.now().replace(hour=12, minute=0, second=0, microsecond=0).timestamp()
DAY = 86400


def line(address, topics="food", kind="blog", language="en", state="on"):
    return "\t".join([state, topics, kind, address, f"Title of {address}", language, "A", "2026-12-31", "why"])


class PracticeTest(unittest.TestCase):
    def setUp(self):
        held = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(held.cleanup)
        self.tmp = Path(held.name)
        self.root = self.tmp / "Lunch"
        (self.root / ".claude").mkdir(parents=True)
        self.shared = self.tmp / "shared.tsv"
        self.write([line("https://a/feed"), line("https://b/feed"), line("https://u/feed", topics="unity")])
        self.profile("off")
        env = {"RULES_KIT_DIR": str(self.tmp / "data"), "DEV_KIT_STATE_DIR": str(self.tmp / "devkit"),
               "DEV_KIT_USAGE_LOG": str(self.tmp / "usage.jsonl")}
        for patch in (mock.patch.dict(os.environ, env), mock.patch.object(sources, "SHARED", self.shared)):
            patch.start()
            self.addCleanup(patch.stop)
        self.posts, self.asked, self.answers = {}, [], {}
        self.due(NOON)

    def write(self, rows, path=None):
        (path or self.shared).write_text("\n".join(["\t".join(sources.COLUMNS), *rows]) + "\n", encoding="utf-8")

    def profile(self, search):
        (self.root / ".claude" / "dev-kit.md").write_text(PROFILE.format(search=search), encoding="utf-8")

    def due(self, now):
        out = io.StringIO()
        self.code = practice.due_command(self.root, out, now)
        return out.getvalue().strip()

    def round(self, now=NOON):
        self.read = []

        def read(address, moment):
            self.read.append(address)
            posts = self.posts.get(address, [])
            if isinstance(posts, Exception):
                raise posts
            return "t", [sources.Post(datetime.fromtimestamp(now, timezone.utc) - timedelta(days=age), title, "", url) for title, url, age in posts]
        return practice.gather(read=read, now=now, out=io.StringIO())

    def ask(self, step, system, text, **options):
        self.asked.append((step, text))
        answer = self.answers.get(step.split("-")[0], [])
        if isinstance(answer, Exception):
            raise answer
        return answer(text) if callable(answer) else answer

    def term(self, now=NOON):
        self.asked = []
        page = lambda url: (url, "text/html", b"<p>" + b"a long article about taste. " * 20 + b"</p>")
        return practice.read_project("Lunch", self.root, sources.read_profile(self.root), ask=self.ask, now=now, get=page, out=io.StringIO())

    def picks(self, *words):
        def answer(text):
            ids = [row.split(" ")[0] for row in text.splitlines() if row.startswith("i") and any(word in row for word in words)]
            return [{"id": found, "score": 5, "why": "w"} for found in ids]
        return answer

    def verdict(self, verdict, push="Страви можна вчити разом, що думаєш?"):
        def answer(text):
            ids = [row.split(" ")[0] for row in text.splitlines() if row.startswith("i") and row[1:2].isdigit()]
            return [{"id": found, "read": True, "verdict": verdict, "score": 5, "claim": "spread a pick to similar dishes", "push": push} for found in ids]
        return answer

    def steps(self):
        return [step.split("-")[0] for step, _ in self.asked]

    # Titles

    def test_a_judged_title_is_not_judged_again_not_even_as_a_repost(self):
        self.posts["https://a/feed"] = [("Learning taste from few answers", "https://a/1", 1)]
        self.assertTrue(self.round())
        self.assertTrue(self.term())
        self.assertIn("Learning taste from few answers", self.asked[0][1])
        self.posts["https://b/feed"] = [("Learning Taste from Few Answers!", "https://b/9", 0), ("Another title altogether", "https://b/10", 0)]
        self.round(NOON + 7 * DAY)
        self.term(NOON + 7 * DAY)
        self.assertNotIn("aste from", self.asked[0][1].split("TITLES")[1])
        self.assertIn("Another title altogether", self.asked[0][1])

    def test_a_failed_reading_leaves_its_titles_for_the_next_try(self):
        self.posts["https://a/feed"] = [("Learning taste from few answers", "https://a/1", 1)]
        self.round()
        self.answers["titles"] = None
        self.assertFalse(self.term())
        self.assertFalse(practice.reading_due(practice.project_row("Lunch"), 7, NOON + 3600))
        self.assertTrue(practice.reading_due(practice.project_row("Lunch"), 7, NOON + DAY))
        self.answers["titles"] = []
        self.assertTrue(self.term(NOON + DAY))
        self.assertIn("Learning taste", self.asked[0][1])

    def test_only_the_projects_topics_are_read_and_its_own_file_wins(self):
        self.round()
        self.assertEqual(sorted(self.read), ["https://a/feed", "https://b/feed"])
        self.write([line("https://a/feed", state="off"), line("https://own/feed", topics="taste")], self.root / ".claude" / "practice-sources.tsv")
        self.round()
        self.assertEqual(sorted(self.read), ["https://b/feed", "https://own/feed"])

    def test_one_line_takes_a_language_out(self):
        self.write([line("https://a/feed"), line("https://ru/feed", language="ru")])
        self.shared.write_text("# skip languages: ru\n" + self.shared.read_text(encoding="utf-8"), encoding="utf-8")
        self.round()
        self.assertEqual(self.read, ["https://a/feed"])

    def test_each_issue_of_a_series_with_one_title_is_read(self):
        self.posts["https://a/feed"] = [("Top AI papers of the week", "https://a/1", 1)]
        self.round()
        self.term()
        self.posts["https://a/feed"].insert(0, ("Top AI papers of the week", "https://a/2", 0))
        self.round(NOON + 7 * DAY)
        self.term(NOON + 7 * DAY)
        self.assertEqual(self.asked[0][1].count("Top AI papers"), 1)
        self.round(NOON + 8 * DAY)
        with practice.store() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM items").fetchone()[0], 2)

    def test_a_malformed_link_or_a_broken_file_of_one_project_stops_nobody(self):
        self.posts["https://a/feed"] = [("A post with a broken link", "https://[link]/x", 0), ("A good post beside it", "https://a/2", 0)]
        with practice.store() as conn:
            other = self.tmp / "Other"
            (other / ".claude").mkdir(parents=True)
            (other / ".claude" / "dev-kit.md").write_text(PROFILE.format(search="off"), encoding="utf-8")
            (other / ".claude" / "practice-sources.tsv").write_text("<<<<<<< HEAD\n", encoding="utf-8")
            conn.execute("INSERT INTO projects(name, root) VALUES('Other', ?)", (str(other),))
        self.assertTrue(self.round())
        self.term()
        self.assertIn("A good post beside it", self.asked[0][1])
        with mock.patch("sys.stderr", io.StringIO()):
            self.assertEqual(practice.due_command(other, io.StringIO(), NOON), 1)

    def test_relative_links_are_resolved(self):
        page = b"<rss><channel><title>t</title><item><title>x</title><link>/blog/1</link></item></channel></rss>"
        self.assertEqual(sources.feed_posts(page, "https://site/feed.xml")[1][0].url, "https://site/blog/1")

    def test_an_unreadable_page_costs_no_call_and_leaves_no_find(self):
        self.posts["https://a/feed"] = [("Learning taste from few answers", "https://a/1", 0)]
        self.answers["titles"] = self.picks("Learning")
        self.round()

        def refuse(url):
            raise OSError("403")
        self.assertTrue(practice.read_project("Lunch", self.root, sources.read_profile(self.root), ask=self.ask, now=NOON, get=refuse, out=io.StringIO()))
        self.assertEqual(self.steps(), ["titles"])
        self.assertEqual(practice.load_finds("Lunch"), [])
        self.assertFalse(practice.picks_wait("Lunch"))

    def test_a_good_round_by_another_project_clears_the_failures(self):
        with practice.store() as conn:
            conn.execute("UPDATE projects SET round_fails=23")
        self.round()
        self.assertEqual(practice.project_row("Lunch")["round_fails"], 0)

    def test_no_network_marks_nothing(self):
        self.posts = {"https://a/feed": OSError("down"), "https://b/feed": OSError("down")}
        self.assertFalse(self.round())
        self.assertTrue(practice.round_due(practice.project_row("Lunch"), NOON))

    def test_a_dead_source_rests_and_is_tried_again(self):
        self.posts = {"https://a/feed": OSError("gone"), "https://b/feed": [("A title of the living one", "https://b/1", 0)]}
        self.round(NOON)
        self.round(NOON + 15 * DAY)
        self.round(NOON + 16 * DAY)
        self.assertEqual(self.read, ["https://b/feed"])
        self.round(NOON + 80 * DAY)
        self.assertIn("https://a/feed", self.read)

    def test_a_noisy_source_rests_for_the_project(self):
        self.posts["https://a/feed"] = [(f"Dull news number {number}", f"https://a/{number}", 1) for number in range(200)]
        self.posts["https://b/feed"] = [("Learning taste from few answers", "https://b/1", 1)]
        self.round()
        self.term()
        self.posts = {"https://a/feed": [("A brand new dull title", "https://a/new", 0)], "https://b/feed": [("A brand new good title", "https://b/new", 0)]}
        self.round(NOON + 7 * DAY)
        self.term(NOON + 7 * DAY)
        self.assertNotIn("new dull", self.asked[0][1])
        self.assertIn("new good", self.asked[0][1])

    # Finds

    def find(self, now=NOON, title="Learning taste from few answers", verdict="pass"):
        self.posts["https://a/feed"] = [(title, f"https://a/{len(title)}", 0)]
        self.answers = {"titles": self.picks(title), "check": self.verdict(verdict)}
        self.round(now)
        self.assertTrue(self.term(now))

    def test_no_pick_means_no_check_and_a_refused_check_no_push(self):
        self.posts["https://a/feed"] = [("Some dull title here", "https://a/1", 0)]
        self.round()
        self.term()
        self.assertEqual(self.steps(), ["titles"])
        self.find(NOON + 7 * DAY, verdict="no")
        self.assertEqual(self.steps(), ["titles", "check"])
        self.assertEqual(self.due(NOON + 7 * DAY), "")

    def test_one_push_a_find_and_the_second_one_waits_a_week(self):
        self.find()
        self.find(NOON + 7 * DAY, title="Two people who disagree on lunch")
        start = NOON + 7 * DAY
        self.assertEqual(self.due(start), "find 1: Lunch: Страви можна вчити разом, що думаєш?")
        self.assertEqual(self.due(start + 3600), "")
        self.assertEqual(self.due(start + 6 * DAY), "")
        self.assertTrue(self.due(start + 7 * DAY).startswith("find 2: "))
        self.assertEqual(self.due(start + 30 * DAY), "")

    def test_no_push_at_night(self):
        self.find()
        self.assertEqual(self.due(NOON + 11 * 3600), "")
        self.assertEqual(self.due(NOON + 19 * 3600), "")
        self.assertNotEqual(self.due(NOON + 21 * 3600), "")

    def test_his_no_is_given_to_the_next_reading_and_check(self):
        self.find()
        self.assertEqual(practice.answer_command("Lunch", 1, "no", "", io.StringIO()), 2)
        self.assertEqual(practice.answer_command("Lunch", 1, "no", "too slow", io.StringIO()), 0)
        self.assertEqual(self.due(NOON), "")
        self.find(NOON + 7 * DAY, title="Another author on spreading picks", verdict="known")
        self.assertEqual(self.steps(), ["titles", "check"])
        for _, text in self.asked:
            self.assertIn("spread a pick to similar dishes (pass; the owner: no too slow)", text)
        self.assertEqual(self.due(NOON + 7 * DAY), "")

    def test_a_failed_check_keeps_its_picks(self):
        self.posts["https://a/feed"] = [("Learning taste from few answers", "https://a/1", 0)]
        self.answers = {"titles": self.picks("Learning"), "check": None}
        self.round()
        self.assertFalse(self.term())
        self.answers["check"] = self.verdict("pass")
        self.assertTrue(practice.reading_due(practice.project_row("Lunch"), 7, NOON + DAY))
        self.assertTrue(self.term(NOON + DAY))
        self.assertEqual(self.steps(), ["check"])

    def test_three_failures_are_told(self):
        self.posts["https://a/feed"] = [("Learning taste from few answers", "https://a/1", 0)]
        self.answers["titles"] = None
        self.round()
        with mock.patch("sys.stderr", io.StringIO()):
            for turn, code in ((0, 0), (1, 0), (2, 1)):
                self.term(NOON + turn * DAY)
                self.due(NOON + turn * DAY)
                self.assertEqual(self.code, code)

    def test_the_push_line(self):
        self.assertEqual(practice.push_line("L", "Є нове https://x.y/z — добре"), "L: Є нове - добре. Що думаєш?")
        long = practice.push_line("L", "слово " * 80 + "що думаєш?")
        self.assertLessEqual(len(long), practice.PUSH_CHARS)
        self.assertTrue(long.endswith("Що думаєш?"))

    # The question

    def test_the_question_asked_longest_ago_once_a_term(self):
        self.profile("on")
        (self.root / ".claude" / "practice-questions.md").write_text("# Q\n\n## First?\nNow: a\n\n## Second?\nNow: b\n", encoding="utf-8")
        self.answers = {"question": [{"url": "https://paper/1", "title": "Yum-me", "why": "w"}], "check": self.verdict("no")}
        self.term()
        self.assertEqual(self.steps(), ["question", "check"])
        self.assertIn("First?", self.asked[0][1])
        self.answers["question"] = []
        self.term(NOON + 7 * DAY)
        self.assertIn("Second?", self.asked[0][1])

    # What holds it

    def test_the_owners_stop_and_the_weekly_limit_hold_the_calls(self):
        usage = self.tmp / "usage.jsonl"
        for pct, left, held in ((89, 3, False), (91, 3, True), (91, 0.5, False), (96, 0.5, True)):
            usage.write_text(json.dumps({"week_pct": pct, "week_resets": NOON + left * DAY}) + "\n", encoding="utf-8")
            self.assertEqual(bool(practice.held(NOON)), held, (pct, left))
        usage.unlink()
        self.find()
        (self.tmp / "devkit").mkdir()
        (self.tmp / "devkit" / "autostart-stop.json").write_text('{"until": null}', encoding="utf-8")
        self.assertTrue(practice.held(NOON))
        self.assertEqual(self.due(NOON), "")
        with self.assertRaises(practice.Held):
            practice.asker("Lunch", io.StringIO())("titles-0", "s", "t", model="sonnet")

    def test_a_held_reading_is_no_failure(self):
        self.posts["https://a/feed"] = [("Learning taste from few answers", "https://a/1", 0)]
        self.round()
        self.answers["titles"] = practice.Held("limit")
        self.assertFalse(self.term())
        row = practice.project_row("Lunch")
        self.assertEqual(row["fails"], 0)
        self.assertTrue(practice.reading_due(row, 7, NOON + 3600))

    # Sources

    def test_a_source_is_added_only_when_two_titles_fit(self):
        now = datetime.now(timezone.utc)
        found = {"address": "https://n/feed", "title": "New", "ok": True, "why": "", "posts": [sources.Post(now, "x", "", "u")]}
        add = ["source", "add", "https://n", "--project", str(self.root), "--topics", "food", "--kind", "blog", "--language", "en", "--grade", "A", "--why", "w"]
        with mock.patch.object(sources, "probe", return_value=found), mock.patch("sys.stdout", io.StringIO()), mock.patch("sys.stderr", io.StringIO()):
            self.assertEqual(practice.main([*add, "--fits", "1"]), 2)
            self.assertEqual(practice.main([*add, "--fits", "2"]), 0)
            self.assertIn("https://n/feed", sources.wanted(self.root, sources.read_profile(self.root)))
            self.assertEqual(practice.main(["source", "tried", "https://n/feed", "--why", "noise", "--project", str(self.root)]), 0)
        self.assertNotIn("https://n/feed", sources.wanted(self.root, sources.read_profile(self.root)))

    def test_no_address_inside_the_house_is_opened(self):
        for url in ("http://127.0.0.1/x", "http://localhost:8080/", "file:///c:/x", "http://192.168.1.1/"):
            with self.assertRaises(ValueError, msg=url):
                sources.public_address(url)

    def test_the_shared_file_and_the_profile_errors(self):
        rows, _ = sources.read_file(ROOT / "plugins" / "rules-kit" / "practice-sources.tsv")
        self.assertGreater(len(rows), 700)
        self.assertEqual(len(rows), len({row.address for row in rows}))
        self.assertEqual(sources.profile_errors(PROFILE.format(search="on")), [])
        self.assertEqual(sources.profile_errors("# none\n"), [])
        self.assertEqual(len(sources.profile_errors("## useful-practice\n\n| Setting | Value |\n|---|---|\n| topic | x |\n")), 4)


if __name__ == "__main__":
    unittest.main()
