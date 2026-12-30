"""The phone pushes about temporary Claude benefits and the weekly rumours (`plugins/rules-kit/scripts/claude_benefits.py`,
docs/features/claude-updates-news.md). No network and no model: pages come from a fixture folder, answers from the test."""

import datetime
import io
import json
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_claude_news import NewsFixture  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins" / "rules-kit" / "scripts"))
import claude_benefits as benefits  # noqa: E402
import claude_news  # noqa: E402

RESET = {"kind": "reset", "known": "", "given": "Claude дає безкоштовне скидання лімітів",
         "name": "Безкоштовне скидання лімітів Claude", "press": "Налаштування, Використання",
         "end_date": "2098-12-24", "end_time": "", "end_zone": ""}
DOUBLE = {"kind": "usage", "known": "", "given": "Claude дає вдвічі більше використання", "name": "Подвійне використання",
          "press": "", "end_date": "2099-01-04", "end_time": "", "end_zone": ""}


def at(text):
    return datetime.datetime.strptime(text, "%Y-%m-%d %H:%M").timestamp()


class BenefitsTest(NewsFixture):
    def setUp(self):
        super().setUp()
        os.environ["DEV_KIT_STATE_DIR"] = str(self.tmp / "devkit")  # restored by the fixture's env patch
        self.asked, self.answers = [], []
        self.answers = [{"benefits": []}] * 3
        self.world("2098-12-01", feed=("Old",))  # reads the listed article and post and the apps changelog once
        self.first, self.asked = self.asked, []

    def world(self, day, articles=("1-old",), text="Holiday offer.", feed=(), clock="09:00", ask=True):
        """One daily check with these help center articles (each page says `text`) and rumour titles."""
        self.pages()
        links = "".join(f'<a href="https://support.claude.com/en/articles/{a}">x</a>' for a in articles)
        (self.pages_dir / "help-account.txt").write_text(f"<html><body>{links}</body></html>", encoding="utf-8")
        for name in articles:
            (self.pages_dir / f"help-{name}.txt").write_text(
                f"<p>Updated yesterday</p><p>{text}</p><p>Did this answer your question?</p><p>Related</p>", encoding="utf-8")
        items = "".join(f"<item><title>{t}</title><link>https://t/{t}</link></item>" for t in feed)
        (self.pages_dir / "rumours.txt").write_text(f"<rss><channel>{items}</channel></rss>", encoding="utf-8")

        def answer(prompt, asked):
            self.asked.append((prompt, asked))
            reply = self.answers.pop(0)
            if isinstance(reply, Exception):
                raise reply
            return reply
        out = io.StringIO()
        claude_news.check(self.retro, day=day, out=out, now=at(f"{day} {clock}"), ask=answer if ask else None)
        return out.getvalue()

    def queued(self):
        found = [json.loads(f.read_text(encoding="utf-8")) for f in (self.tmp / "devkit" / "push-queue").glob("*.json")]
        return sorted(found, key=lambda p: (p["at"], p["id"]))

    def due(self, moment):
        """The texts the Watcher could send at a moment (the rules on `needs` left out)."""
        return [p["text"] for p in self.queued() if p["at"] <= at(moment) < p["expires"]]

    # protects: Flow
    def test_first_look_at_the_help_center_judges_what_is_listed_and_is_no_news(self):
        self.assertEqual(3, len(self.first))
        self.assertTrue([text for _, text in self.first if "Holiday offer." in text])
        self.assertEqual([], self.queued())
        self.assertFalse((self.retro / "news" / "added").exists(), "the facts keeper gets nothing from a first copy")

    # protects: Bug
    def test_an_article_listed_before_the_benefits_were_checked_is_judged_once(self):
        (self.retro / "news" / "copies" / "help-1-old.md").unlink()
        self.answers = [{"benefits": [RESET]}]
        self.world("2098-12-20")
        self.world("2098-12-21")
        self.assertEqual(1, len(self.asked))
        self.assertTrue(self.queued())
        self.assertFalse((self.retro / "news" / "added").exists())

    # protects: Flow
    def test_one_article_with_two_benefits_gives_two_pushes_and_reminders_of_one(self):
        self.answers = [{"benefits": [DOUBLE, RESET]}]
        self.world("2098-12-21", ("2-holiday", "1-old"))
        self.assertIn("Holiday offer.", self.asked[0][1])
        self.assertNotIn("Related", self.asked[0][1])
        self.assertEqual(["Claude дає вдвічі більше використання до 4 січня, натискати нічого не треба",
                          "Claude дає безкоштовне скидання лімітів до 24 грудня, натисни: Налаштування, Використання"],
                         sorted(self.due("2098-12-21 09:00"), key=lambda t: "вдвічі" not in t))
        reminder = "Безкоштовне скидання лімітів Claude згорить завтра, якщо ще не натиснув: Налаштування, Використання"
        self.assertNotIn(reminder, self.due("2098-12-23 22:59"))
        today = reminder.replace("завтра", "сьогодні")
        self.assertNotIn(today, self.due("2098-12-24 07:59"))
        self.assertIn(today, self.due("2098-12-24 08:00"))
        self.world("2098-12-22", ("2-holiday", "1-old"))
        self.assertEqual(1, len(self.asked), "an unchanged article is not judged again")
        self.assertTrue(all(len(p["text"]) < 200 for p in self.queued()))

    # protects: Rule
    def test_first_push_on_the_last_day_says_so_and_covers_the_reminder(self):
        self.answers = [{"benefits": [RESET]}]
        self.world("2098-12-23", ("2-holiday", "1-old"), clock="13:00")
        first = [p for p in self.queued() if not p["needs"]]
        self.assertEqual(["завтра", "сьогодні"], list(dict.fromkeys(
            w for p in first for w in ("завтра", "сьогодні") if w in p["text"])))
        covered = {(p["at"], p["id"]) for p in self.queued() if p["needs"]}
        self.assertTrue(covered)
        self.assertEqual(covered, {(p["at"], c) for p in first for c in p["covers"]})

    # protects: Rule
    def test_reminders_of_a_reset_come_closer_as_its_end_gets_near(self):
        def times(kind, end):
            return [datetime.datetime.fromtimestamp(t).strftime("%d %H:%M") for t in benefits.reminders(kind, at(end))]
        self.assertEqual(["24 08:00", "24 12:20", "24 15:53", "24 18:15", "24 19:50", "24 20:53", "24 21:35", "24 22:05",
                          "24 22:35", "25 08:00"], times("reset", "2098-12-25 08:59"))
        self.assertEqual("24 22:35", times("reset", "2098-12-25 08:20")[-1], "under 30 minutes are left at 08:00")
        self.assertEqual(["24 18:00", "25 08:00", "25 10:53", "25 13:15", "25 14:50", "25 15:53", "25 16:35", "25 17:05",
                          "25 17:35"], times("reset", "2098-12-25 18:00"))
        self.assertEqual(["24 12:00", "24 20:00"], times("usage", "2098-12-25 08:59"))
        self.assertEqual(["24 12:00", "24 20:00"], times("usage", "2098-12-25 15:00"))
        self.assertEqual(["25 12:00", "25 20:00"], times("credits", "2098-12-25 23:59"))

    # protects: Rule
    def test_a_late_watcher_finds_one_reminder_not_a_heap(self):
        pushes = benefits.pushes_of("k", {**RESET, "end": at("2098-12-25 08:59"), "timed": True}, at("2098-12-21 09:00"))
        for hour in range(8, 23):
            due = {p["id"] for p in pushes if "needs" in p
                   and p["at"] <= at(f"2098-12-24 {hour:02}:30") < p["expires"]}
            self.assertEqual(1, len(due), hour)

    # protects: Contract
    def test_the_alarm_list_holds_what_must_be_pressed_and_a_reset_pressed_before_is_marked(self):
        self.answers = [{"benefits": [DOUBLE, RESET]}]
        self.world("2098-12-21", ("2-holiday", "1-old"))
        alarms = self.tmp / "devkit" / "benefit-alarms.json"
        row, = json.loads(alarms.read_text(encoding="utf-8")).values()
        self.assertEqual(("reset", at("2098-12-24 08:00")), (row["kind"], row["from"]))
        url = "https://support.claude.com/en/articles/3-fable"
        (self.tmp / "devkit" / "benefit-pressed.json").write_text(
            json.dumps({url: {"at": 1, "end": at("2099-03-09 08:59")}}), encoding="utf-8")
        self.answers = [{"benefits": [{**RESET, "given": "Claude дає скидання Fable", "end_date": "2099-03-09"}]}]
        self.world("2098-12-22", ("3-fable", "2-holiday", "1-old"))
        fable, = [key for key, row in json.loads(alarms.read_text(encoding="utf-8")).items() if row["url"] == url]
        self.assertIn(fable, json.loads((self.tmp / "devkit" / "benefit-pressed.json").read_text(encoding="utf-8")))
        self.assertTrue([p for p in self.queued() if p["id"] == f"claude-{fable}"], "kept for a mark taken away")

    # protects: Bug
    def test_an_end_in_pacific_time_is_told_in_this_pcs_time(self):
        end, timed = benefits.end_of({"end_date": "2026-12-24", "end_time": "23:59", "end_zone": "PT"})
        self.assertEqual(datetime.datetime(2026, 12, 25, 7, 59, tzinfo=datetime.timezone.utc).timestamp(), end)
        self.assertTrue(timed)
        summer, _ = benefits.end_of({"end_date": "2026-07-01", "end_time": "12:00", "end_zone": "PT"})
        self.assertEqual(datetime.datetime(2026, 7, 1, 19, tzinfo=datetime.timezone.utc).timestamp(), summer)
        winter = datetime.date(2026, 12, 24)
        self.assertEqual([-8, -8, -8, -5, 0, 2, 5.5, None], [benefits.zone_hours(z, winter) for z in (
            "PT (Pacific Time)", "Pacific Time", "America/Los_Angeles", "EST", "UTC", "UTC+2", "+05:30", "Mars")])
        texts = [p["text"] for p in benefits.pushes_of("k", {**RESET, "end": at("2098-12-25 08:59"), "timed": True},
                                                       at("2098-12-21 09:00"))]
        self.assertIn("Безкоштовне скидання лімітів Claude згорить завтра о 08:59, якщо ще не натиснув: "
                      "Налаштування, Використання", texts)

    # protects: Rule
    def test_no_stated_end_gives_one_push_and_no_reminder(self):
        self.answers = [{"benefits": [{**RESET, "end_date": ""}]}]
        self.world("2098-12-21", ("2-holiday", "1-old"))
        self.assertEqual(1, len(self.queued()))
        self.assertIn("строк не вказано", self.queued()[0]["text"])

    # protects: Bug
    def test_a_failed_call_or_a_stop_keeps_the_article_for_the_next_day(self):
        self.answers = [ValueError("busy")]
        self.assertIn("failed: busy", self.world("2098-12-20", ("2-holiday", "1-old")))
        stop = self.tmp / "devkit" / "autostart-stop.json"
        stop.parent.mkdir(exist_ok=True)
        stop.write_text(json.dumps({"since": 1, "until": None}), encoding="utf-8")
        self.world("2098-12-21", ("2-holiday", "1-old"))
        self.assertEqual(1, len(self.asked), "no model call during a stop")
        stop.unlink()
        self.answers = [{"benefits": [DOUBLE]}]
        self.world("2098-12-22", ("2-holiday", "1-old"))
        self.assertEqual(1, len(self.queued()))

    # protects: Flow
    def test_a_changed_end_moves_the_reminder(self):
        self.answers = [{"benefits": [RESET]}]
        self.world("2098-12-20", ("2-holiday", "1-old"))
        key = next(iter(benefits.load(self.retro)["benefits"]))
        self.answers = [{"benefits": [{**RESET, "known": key, "end_date": "2098-12-28"}]}]
        self.world("2098-12-21", ("2-holiday", "1-old"), text="Holiday offer, longer.")
        self.assertIn(key, self.asked[1][0])
        self.assertFalse([t for t in self.due("2098-12-24 12:30") if "згорить" in t])
        self.assertTrue([t for t in self.due("2098-12-28 12:30") if "згорить сьогодні" in t])

    # protects: Rule
    def test_the_same_benefit_from_a_second_source_is_not_pushed_again(self):
        self.answers = [{"benefits": [DOUBLE]}, {"benefits": [{**DOUBLE, "known": "20981221-usage-1"}]}]
        self.world("2098-12-21", ("2-holiday", "3-same", "1-old"))
        self.assertIn("20981221-usage-1", self.asked[1][0])
        self.assertEqual(1, len(self.queued()))

    # protects: Bug
    def test_another_benefit_of_the_same_kind_and_end_gets_its_own_push(self):
        self.answers = [{"benefits": [DOUBLE]}, {"benefits": [{**DOUBLE, "given": "Claude дає інше"}]}]
        self.world("2098-12-21", ("2-holiday", "3-other", "1-old"))
        self.assertEqual(2, len(self.queued()))

    # protects: Bug
    def test_an_offer_given_again_after_its_end_is_pushed_again(self):
        self.answers = [{"benefits": [DOUBLE]}, {"benefits": [{**DOUBLE, "known": "20981221-usage-1", "end_date": "2099-01-20"}]}]
        self.world("2098-12-21", ("2-holiday", "1-old"))
        self.world("2099-01-10", ("3-again", "2-holiday", "1-old"))
        self.assertIn("Claude дає вдвічі більше використання до 20 січня, натискати нічого не треба", self.due("2099-01-10 09:00"))

    # protects: Bug
    def test_a_press_that_is_only_a_link_is_not_told_as_nothing_to_press(self):
        self.answers = [{"benefits": [{**RESET, "given": "Claude дає $100", "press": "https://claude.ai/offer"}]}]
        self.world("2098-12-20", ("2-holiday", "1-old"))
        self.assertEqual(["Claude дає $100 до 24 грудня, натисни: сторінка акції на сайті Claude"], self.due("2098-12-20 09:00"))

    # protects: Rule
    def test_rumours_come_as_one_push_on_sunday_noon(self):
        self.world("2098-12-17", feed=("Old",))
        self.world("2098-12-24", feed=("New model test", "Old"))
        self.assertEqual([], self.asked)
        self.answers = [{"rumours": ["чат і Code хочуть об'єднати", "тестують нову модель"]}]
        self.world("2098-12-28", feed=("New model test", "Old"))  # a Sunday
        self.assertEqual("New model test", self.asked[0][1])
        push, = self.queued()
        self.assertEqual("Чутки про Claude за тиждень: чат і Code хочуть об'єднати; тестують нову модель", push["text"])
        self.assertEqual((at("2098-12-28 12:00"), at("2098-12-30 12:00")), (push["at"], push["expires"]))
        self.world("2098-12-29", feed=("New model test", "Old"))
        self.assertEqual(1, len(self.asked), "one digest a week")

    # protects: Rule
    def test_an_empty_week_sends_nothing(self):
        self.world("2098-12-28", feed=("Old",))
        self.assertEqual(([], []), (self.asked, self.queued()))

    # protects: Bug
    def test_a_changed_index_layout_is_a_failed_fetch_not_twenty_new_articles(self):
        self.assertIn("news help-account: fetch failed", self.world("2098-12-21", ()))
        self.world("2098-12-22")
        self.world("2098-12-23", ("1-old",))
        self.assertEqual([], self.asked)
        self.answers = [{"benefits": []}]
        self.world("2098-12-24", ("2-new",))  # served in part: the old article is missing
        self.world("2098-12-25", ("2-new", "1-old"))
        self.assertEqual(1, len(self.asked), "an article back in the list is not new")

    # protects: Bug
    def test_a_run_with_a_throwaway_folder_never_calls_the_model(self):
        self.world("2098-12-21", ("2-holiday", "1-old"), ask=False)
        self.assertEqual(["help-2-holiday"], [i["name"] for i in benefits.load(self.retro)["unjudged"]])

    # protects: Bug
    def test_links_and_markup_never_reach_a_push(self):
        self.assertEqual("Тисни тут зараз", benefits.clean("Тисни тут\nзараз https://x.y/z", 90))
        self.assertNotRegex(benefits.clean("a <system> [x] `rm`", 90), r"[<>\[\]`]")


if __name__ == "__main__":
    unittest.main()
