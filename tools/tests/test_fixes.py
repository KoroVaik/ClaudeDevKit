import datetime
import io
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
from test_parts import command, owner, plugins_with_demo, said  # noqa: E402
from test_retro import RetroFixture, git, make_repo  # noqa: E402

PLUGIN = TESTS.parent.parent / "plugins" / "rules-kit"
sys.path.insert(0, str(PLUGIN / "scripts"))
import fixes  # noqa: E402
import retro  # noqa: E402

TODAY = datetime.date.today()


def days_ago(count):
    return (TODAY - datetime.timedelta(days=count)).isoformat()


class FixLoopFixture(RetroFixture):
    """Helpers for the fix loop's commands on the project's own set `repo` (its root is the temp git repository)."""

    def setUp(self):
        super().setUp()
        start = Path.cwd()
        self.addCleanup(os.chdir, start)
        os.chdir(self.repo)  # `fixed` and `revert` work in the current folder, the retro's worktree
        patcher = mock.patch.dict(os.environ, {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                                               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"})
        patcher.start()  # `git revert` commits: a machine with no git identity must not fail
        self.addCleanup(patcher.stop)

    def item(self, key, text, set_name="repo"):
        path = self.set_folder(set_name) / "items" / f"{key}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def commit(self, rel, text, message="retro-fix", repo=None):
        repo = repo or self.repo
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        git(repo, "add", rel)
        git(repo, "commit", "-q", "-m", message)
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip()

    def enter_worktree(self):
        """The retro's worktree of the project (a revert runs only there): made from main, and the current folder."""
        work = self.tmp / "retro-worktree"
        git(self.repo, "worktree", "add", "-q", "-b", "retro-wt", str(work))
        os.chdir(work)
        return work

    def done_list(self):
        path = self.retro / fixes.DONE_FILE
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []

    def status(self, key, set_name="repo"):
        return fixes.Item(self.set_folder(set_name) / "items" / f"{key}.md", set_name).status

    def code(self, *args):
        """`(exit code, stdout, stderr)` of a retro command."""
        out, err = io.StringIO(), io.StringIO()
        with mock.patch("sys.stdout", out), mock.patch("sys.stderr", err):
            return retro.main(list(args)), out.getvalue(), err.getvalue()


class FixLoopTestCase(FixLoopFixture):
    """The fix loop's commands."""

    # protects: Rule
    def test_a_one_off_unseen_for_14_days_expires_and_others_stay(self):
        self.item("old-one", f"# Старе\n- status: waiting\n- seen: {days_ago(14)} | S (abcdef12) | x\n")
        self.item("young-one", f"# Нове\n- status: waiting\n- seen: {days_ago(13)} | S (abcdef12) | x\n")
        self.item("twice", f"# Двічі\n- status: waiting\n- seen: {days_ago(20)} | a\n- seen: {days_ago(19)} | b\n")
        self.item("fixed-one", f"# Виправлене\n- status: fixed\n- seen: {days_ago(30)} | a\n")
        out = self.project_cmd("items")
        self.assertIn("expired: repo/old-one", out)
        self.assertEqual([self.status(key) for key in ("old-one", "young-one", "twice", "fixed-one")],
                         ["expired", "waiting", "waiting", "fixed"])
        self.assertEqual([(entry["key"], entry["action"]) for entry in self.done_list()], [("old-one", "expired")])
        self.assertIn("Старе", self.done_list()[0]["text"])

    # protects: Flow
    def test_a_fix_is_recorded_reverted_once_then_parked_on_the_second_failed_try_with_a_question_to_the_owner(self):
        self.item("vague-step", "# Нечіткий крок\n- status: waiting\n- kind: no rule\n- seen: 2026-11-20 | S (abcdef12) | x\n"
                                "\nБуло: ...\n")
        retro.save_project(self.pfolder, {"root": str(self.repo)})  # a known retro project: it gets the question
        work = self.enter_worktree()
        first = self.commit("CLAUDE.md", "rule v1\n", repo=work)
        out = self.run_cmd("fixed", "--item", "vague-step", "--commit", first, "--what", "merged two lines")
        self.assertIn("landed in the last 7 days: 1 of 5", out)
        text = (self.set_folder("repo") / "items" / "vague-step.md").read_text(encoding="utf-8")
        self.assertIn(f"- fix: {TODAY} | repo | {first} | CLAUDE.md | merged two lines\n\nБуло:", text)
        self.assertEqual(self.status("vague-step"), "fixed")
        self.assertIn("reverted", self.run_cmd("revert", "--item", "vague-step"))
        self.assertFalse((work / "CLAUDE.md").exists())  # the revert commit undid the fix
        self.assertEqual(self.status("vague-step"), "reverted")
        second = self.commit("CLAUDE.md", "rule v2\n", repo=work)
        self.run_cmd("fixed", "--item", "vague-step", "--commit", second)
        self.assertNotIn("questions", retro.load_project(self.pfolder))  # the first revert asks nothing
        self.run_cmd("revert", "--item", "vague-step")
        self.assertEqual(self.status("vague-step"), "parked")
        why = "Зміна «Нечіткий крок» двічі не спрацювала і відкладена: вирішити, що з нею робити"
        self.assertIn(f"| question | repo/vague-step: {why}\n", self.project_cmd("due"))  # the Lead's status shows it
        self.assertEqual([entry["action"] for entry in self.done_list()],
                         ["fixed", "reverted", "fixed", "reverted", "parked"])
        listing = self.run_cmd("list", "--days", "7")
        self.assertEqual(len(listing.splitlines()), 5)
        self.assertTrue(listing.startswith(f"{TODAY} | repo | Виправлено правило (CLAUDE.md): Нечіткий крок (vague-step, fixed)"))

    # protects: Flow
    def test_a_revert_request_shows_in_items_and_the_revert_clears_it(self):
        self.item("bad-fix", "# Погана зміна\n- status: fixed\n")
        work = self.enter_worktree()
        commit = self.commit("CLAUDE.md", "rule\n", repo=work)
        self.run_cmd("fixed", "--item", "bad-fix", "--commit", commit)
        self.assertIn("revert requested: repo/bad-fix", self.run_cmd("revert-request", "bad-fix"))
        self.assertIn("## Revert requests\nrepo | bad-fix\n", self.project_cmd("items"))
        self.run_cmd("revert", "--item", "bad-fix")
        self.assertIn("## Revert requests\n(none)\n", self.project_cmd("items"))
        with mock.patch("sys.stderr", io.StringIO()) as err:
            self.assertEqual(retro.main(["revert-request", "no-such-key"]), 2)
        self.assertIn("no item no-such-key", err.getvalue())

    # protects: Flow
    def test_the_check_waits_for_main_then_lists_only_sessions_started_after_the_fix_reached_it(self):
        self.item("late", "# Пізно\n- status: fixed\n")
        git(self.repo, "checkout", "-q", "-b", "retro-x")
        commit = self.commit("CLAUDE.md", "rule\n")
        self.run_cmd("fixed", "--item", "late", "--commit", commit)
        self.assertIn("not in main yet", self.project_cmd("check"))
        git(self.repo, "checkout", "-q", "main")
        git(self.repo, "merge", "-q", "--ff-only", "retro-x")
        after = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)).isoformat()
        self.write("proj/aaaa1111-0.jsonl", [{"type": "user", "timestamp": "2020-01-01T00:00:00Z", "message": {"content": "x"}}])
        self.write("proj/bbbb2222-0.jsonl", [{"type": "user", "timestamp": after, "message": {"content": "y"}}])
        out = self.project_cmd("check")
        self.assertIn("in main since", out)
        self.assertIn("sessions after: 1", out)
        self.assertIn("(bbbb2222)", out)
        self.assertNotIn("aaaa1111", out)

    # protects: Bug - BACKLOG retro-noise: the check listed the same sessions under every item
    def test_the_check_lists_one_session_list_once_and_points_later_items_at_it(self):
        commit = self.commit("CLAUDE.md", "rule\n")
        for key in ("one", "two"):
            self.item(key, f"# {key}\n- status: fixed\n")
            self.run_cmd("fixed", "--item", key, "--commit", commit)
        after = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)).isoformat()
        self.write("proj/bbbb2222-0.jsonl", [{"type": "user", "timestamp": after, "message": {"content": "y"}}])
        out = self.project_cmd("check")
        self.assertEqual(out.count("(bbbb2222)"), 1)
        self.assertIn("the same sessions as repo/", out)

    # protects: Bug - items with overlapping session lists printed the same start and path lines again and again
    def test_the_check_prints_each_transcript_path_once_in_a_table_after_the_items(self):
        fix = self.commit("CLAUDE.md", "fix")
        now = retro.now_utc()
        for name, minutes in (("aaaa1111", 5), ("bbbb2222", 6)):
            self.write(f"proj/{name}-0.jsonl", [{"type": "user", "message": {"content": "y"},
                                                 "timestamp": (now + datetime.timedelta(minutes=minutes)).isoformat()}])
        for key in ("one", "two"):
            self.item(key, f"# {key}\n- status: fixed\n- fix: {days_ago(0)} | repo | {fix} | CLAUDE.md\n")
        real = fixes.check_detail

        def detail(item, *args, **kwargs):  # item two sees one session fewer, so the lists differ
            text, found, moment = real(item, *args, **kwargs)
            return text, found[1:] if item.key == "two" else found, moment
        with mock.patch.object(fixes, "check_detail", detail):
            items, _, table = self.project_cmd("check").partition("## Sessions")
        self.assertEqual(items.count("(aaaa1111)"), 2)
        self.assertNotIn(".jsonl", items)
        self.assertEqual((table.count("aaaa1111-0.jsonl"), table.count("bbbb2222-0.jsonl")), (1, 1), table)

    # protects: Bug - BACKLOG retro defects: another project's sessions and a Lead made by a custom compact started
    # empty retros ("check waits") for a project's own set
    def test_the_check_of_a_projects_own_set_counts_only_its_real_work_sessions(self):
        self.item("late", "# Пізно\n- status: fixed\n")
        self.run_cmd("fixed", "--item", "late", "--commit", self.commit("CLAUDE.md", "rule\n"))
        retro.save_project(self.pfolder, {"root": str(self.repo), "last_review": retro.now_utc().isoformat()})
        after = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)).isoformat()
        other = make_repo(self.tmp / "other")
        compact = [{"type": "user", "timestamp": after,
                    "message": {"content": "<command-name>/dev-kit:project-lead</command-name>"}}]
        self.write("proj/aaaa1111-0.jsonl", [{"type": "custom-title", "customTitle": "L: repo"}] + compact)
        self.write("proj/bbbb2222-0.jsonl", [{"type": "user", "timestamp": after, "origin": {"kind": "human"},
                                             "message": {"content": "y"}}], cwd=other)
        out = self.project_cmd("check")
        self.assertIn("sessions after: 0", out)
        self.assertNotIn("check waits", self.project_cmd("due"))
        self.write("proj/cccc3333-0.jsonl", compact + [{"type": "user", "timestamp": after, "origin": {"kind": "human"},
                                                        "message": {"content": "do it"}}])
        out = self.project_cmd("check")
        self.assertIn("sessions after: 1", out)
        self.assertIn("(cccc3333)", out)  # a slash command, then the owner: real work
        self.assertEqual(["check waits repo/late"], retro.waiting_checks(list(fixes.items_of(self.retro / "sets", ["repo"])),
                                                                         retro.load_project(self.pfolder),
                                                                         retro.load_registry(roots=[self.repo])))

    # protects: Flow
    def test_fixed_with_a_change_writes_the_change_line_the_report_reads(self):
        self.item("coder", "# Кодер\n- status: waiting\n")
        commit = self.commit("CLAUDE.md", "rule\n")
        self.run_cmd("fixed", "--item", "coder", "--commit", commit, "--change", "Кодер тепер на Sonnet | не Opus",
                     "--why", "коштував утричі дорожче", "--saves", "3")
        self.run_cmd("fixed", "--item", "coder", "--commit", commit, "--change", "Без перепитування",
                     "--why", "питала двічі", "--effect", "розмову з Lead", "--visible", "--title", "Зайві питання",
                     "--where", "Lead", "--case", "a | b\nв\u2028г", "--details", "довше", "--what-fixed", "скіл")
        self.run_cmd("fixed", "--item", "coder", "--commit", commit, "--change", "Крапка", "--why", "-", "--saves", "0.5")
        self.run_cmd("fixed", "--item", "coder", "--commit", commit)  # no --change: no change line
        item = fixes.Item(self.set_folder("repo") / "items" / "coder.md", "repo")
        line = re.compile(rf"- change: {TODAY} \d\d:\d\d \| retro \| yes \| 3 \| Кодер тепер на Sonnet / не Opus \| "
                          r"коштував утричі дорожче \| -$")  # today's line carries the time of day
        self.assertTrue(any(line.match(text) for text in item.lines), item.lines)
        self.assertEqual([(change.interesting, change.saves, change.change, change.effect) for change in item.changes()],
                         [(True, 3.0, "Кодер тепер на Sonnet / не Opus", ""),
                          (True, None, "Без перепитування", "розмову з Lead"),
                          (False, 0.5, "Крапка", "")])
        # Edge - a `|` or a line break in a text must not split the line
        self.assertEqual([[getattr(change, name) for name in fixes.TEXTS] for change in item.changes()],
                         [[""] * 5, ["Зайві питання", "Lead", "a | b\nв\nг", "довше", "скіл"], [""] * 5])
        self.assertEqual(len(item.fixes()), 4)

    # protects: Flow
    def test_describe_fills_rewrites_and_clears_the_texts_of_an_old_change_and_keeps_the_rest_of_its_line(self):
        path = self.item("old", "# Старе\n- status: worked\n- change: 2026-12-10 09:15 | retro | yes | 3 | Було | x | механіка\n"
                                "- mark: 2026-12-11 | worked | -\n\nТекст\n")
        self.assertIn("described: repo/old", self.run_cmd("describe", "--item", "old", "--title", "Заголовок", "--case", "a | b"))
        self.run_cmd("describe", "--item", "old", "--change", "Стало", "--why", "причина", "--case", "", "--where", "Lead")
        self.assertEqual(path.read_text(encoding="utf-8"), (
            "# Старе\n- status: worked\n- change: 2026-12-10 09:15 | retro | yes | 3 | Стало | причина | механіка | "
            '{"title": "Заголовок", "where": "Lead"}\n- mark: 2026-12-11 | worked | -\n\nТекст\n'))
        for args in ((), ("--change", " "), ("--title", "x", "--at", "2026-12-12")):  # nothing, an empty change, no such line
            self.assertEqual(self.code("describe", "--item", "old", *args)[0], 2)

    # protects: Rule
    def test_describe_rewrites_every_copy_of_a_change_in_the_other_sets_so_the_report_shows_it_once(self):
        stamp = f"{days_ago(1)} 10:00"
        line = f"- change: {stamp} | retro | yes | - | Спільна | x | -\n"
        self.item("a", f"# А\n- status: fixed\n{line}")
        copy = self.item("b", f"# Б\n- status: fixed\n{line.replace('Спільна', 'спільна.')}", "alpha")
        other = self.item("c", f"# В\n- status: fixed\n{line.replace('10:00', '11:00')}", "alpha")  # another moment
        untouched = other.read_text(encoding="utf-8")
        out = self.run_cmd("describe", "--item", "a", "--change", "Нова", "--title", "Заголовок")
        self.assertEqual(sorted(out.split()), ["alpha/b", "described:", "described:", "repo/a"])
        self.assertIn('| Нова | x | - | {"title": "Заголовок"}', copy.read_text(encoding="utf-8"))
        self.assertEqual(other.read_text(encoding="utf-8"), untouched)
        since = datetime.datetime.now().astimezone() - datetime.timedelta(days=3)
        found = retro.report_changes(["alpha", "repo"], (since, since + datetime.timedelta(days=3)))
        self.assertEqual([change.change for change in found], ["Нова", "Спільна"])

    # protects: Rule
    def test_describe_needs_the_moment_when_the_item_holds_several_changes(self):
        rows = (("09:00", "Перша"), ("10:00", "Друга"), ("10:00", "Третя"))  # `link` writes a few in one minute
        path = self.item("many", "# Багато\n- status: fixed\n" + "".join(
            f"- change: 2026-12-10 {clock} | handed | no | - | {text} | - | -\n" for clock, text in rows))
        before = path.read_text(encoding="utf-8")
        code, _, err = self.code("describe", "--item", "many", "--title", "x")
        self.assertEqual(code, 2)
        for shown in ("2026-12-10 09:00 | Перша", "2026-12-10 10:00 #1 | Друга", "2026-12-10 10:00 #2 | Третя"):
            self.assertIn(shown, err)
        self.assertEqual(path.read_text(encoding="utf-8"), before)
        self.run_cmd("describe", "--item", "many", "--title", "один", "--at", "2026-12-10 09:00")
        self.run_cmd("describe", "--item", "many", "--title", "три", "--at", "2026-12-10 10:00 #2")
        self.assertEqual([change.title for change in fixes.Item(path, "repo").changes()], ["один", "", "три"])

    # protects: Flow
    def test_a_docs_run_finding_becomes_a_waiting_retro_item_and_reopens_only_on_a_changed_passage(self):
        args = ("docs-finding", "--file", "CLAUDE.md", "--change", "Злити два рядки")
        out = self.project_cmd(*args, "--passage", "Rule A | twice", "--key", "rule-a")
        self.assertIn("docs item: repo/rule-a", out)
        item = fixes.Item(self.set_folder("repo") / "items" / "rule-a.md", "repo")
        self.assertEqual(item.status, "waiting")
        self.assertTrue(item.docs_run)
        self.assertIn(f"- seen: {TODAY} | docs run | CLAUDE.md | Rule A / twice", item.lines)
        self.assertIn(f"- from: {self.repo.name}", item.lines)
        self.assertIn("Пропозиція: Злити два рядки", item.lines)
        self.project_cmd(*args, "--passage", "Rule A | twice", "--key", "rule-a")  # a known key: one more sighting
        self.assertEqual(len(fixes.Item(item.path, "repo").seen()), 2)
        self.run_cmd("mark", "--item", "rule-a", "--status", "rejected")
        self.assertIn("known: repo/rule-a", self.project_cmd(*args, "--passage", "Rule A | twice", "--key", "rule-a"))
        self.assertEqual(self.status("rule-a"), "rejected")
        self.project_cmd(*args, "--passage", "Rule A changed", "--key", "rule-a")
        self.assertEqual(self.status("rule-a"), "waiting")
        self.assertIn("no set: notes.txt", self.project_cmd("docs-finding", "--file", "notes.txt", "--passage", "x",
                                                            "--change", "y"))
        self.assertIn("docs item: repo/docs-claude-the-lead-asks-first",
                      self.project_cmd("docs-finding", "--file", "CLAUDE.md", "--passage", "The lead asks first, then",
                                       "--change", "y"))

    # protects: Rule
    def test_a_docs_run_item_never_expires_lists_first_and_its_fix_is_left_out_of_the_weekly_cap(self):
        self.item("docs-old", f"# Д\n- status: waiting\n- kind: docs run\n- seen: {days_ago(30)} | docs run | CLAUDE.md | x\n")
        self.item("costly", f"# К\n- status: waiting\n- seen: {days_ago(1)} | S | ~5% of the weekly limit\n")
        out = self.project_cmd("items")
        self.assertNotIn("expired: repo/docs-old", out)
        self.assertEqual(self.status("docs-old"), "waiting")
        rows = out.split("## Items", 1)[1]
        self.assertLess(rows.index("docs-old | waiting | docs run"), rows.index("costly |"))
        work = self.enter_worktree()
        commit = self.commit("CLAUDE.md", "rule\n", repo=work)
        self.assertIn("landed in the last 7 days: 0 of 5", self.run_cmd("fixed", "--item", "docs-old", "--commit", commit))
        self.assertEqual(self.done_list()[-1]["kind"], "docs run")

    # protects: Rule
    def test_a_repeat_fix_is_settled_and_no_later_check_reads_it_while_an_ordinary_fix_is_checked(self):
        out = self.project_cmd("docs-finding", "--repeat", "--file", "CLAUDE.md", "--passage", "Ask the lead first",
                               "--change", "Лишити одне місце")
        self.assertIn("docs item: repo/repeat-claude-ask-the-lead-first", out)
        key = "repeat-claude-ask-the-lead-first"
        self.item("ordinary", f"# О\n- status: waiting\n- seen: {TODAY} | S | x\n")
        self.assertLess(*(self.project_cmd("items").index(f"{name} | waiting") for name in ("ordinary", key)))
        for name in (key, "ordinary"):
            commit = self.commit("CLAUDE.md", f"{name}\n", message=f"retro-fix: repo {name}")
            out = self.run_cmd("fixed", "--item", name, "--commit", commit)
        self.assertIn("landed in the last 7 days: 1 of 5", out)  # the repeat is left out of the cap
        self.assertEqual((self.status(key), self.status("ordinary")), ("settled", "fixed"))
        self.project_cmd("sweep")
        checked = self.project_cmd("check")
        self.assertIn("repo | ordinary |", checked)
        self.assertNotIn(key, checked)
        self.assertEqual([found[1] for found in fixes.recent_fixes(self.retro / "sets", ["repo"])], ["ordinary"])
        again = ("docs-finding", "--repeat", "--file", "CLAUDE.md", "--change", "y", "--key", key, "--passage")
        self.assertIn("known: ", self.project_cmd(*again, "Ask the lead first"))
        self.project_cmd(*again, "Ask the lead twice")
        self.assertEqual(self.status(key), "waiting")
        keys = {self.project_cmd("docs-finding", "--repeat", "--file", f".claude/skills/{name}/SKILL.md", "--passage", "Same words",
                                 "--change", "y").strip() for name in ("a", "b")}
        self.assertEqual(len(keys), 2)  # the same words in two files are two repeats

    # protects: Rule
    def test_a_repeat_another_session_built_is_settled_and_a_reverted_one_gets_no_second_try(self):
        self.item("repeat-x", f"# П\n- status: handed\n- kind: repeat\n- seen: {TODAY} | repeat | CLAUDE.md | x\n")
        commit = self.commit("CLAUDE.md", "one\n", message="Merge the rule")
        self.project_cmd("change", "--file", "CLAUDE.md", "--commit", commit, "--change", "Одне правило", "--why", "Дубль",
                         "--item", "repeat-x")
        self.assertEqual(self.status("repeat-x"), "settled")
        self.enter_worktree()
        self.assertIn("status rejected", self.run_cmd("revert", "--item", "repeat-x"))
        self.assertEqual(self.status("repeat-x"), "rejected")

    # protects: Rule
    def test_rule_files_gives_the_files_unchecked_for_the_longest_and_the_next_run_gets_others(self):
        for number in range(7):
            self.commit(f"docs/standards/s{number}.md", "rule\n")
        (self.repo / "docs" / "other.md").write_text("no rule file\n", encoding="utf-8")

        def given():
            lines = self.project_cmd("rule-files").splitlines()
            return [Path(line.split(" | ")[0]) for line in lines if " | " in line]
        first = given()
        self.assertEqual(len(first), 5)
        out = self.project_cmd("rule-files", "--checked", *map(str, first), "docs/other.md")
        self.assertIn("skipped: docs/other.md", out)
        second = given()
        every = {path.resolve() for path in (self.repo / "docs" / "standards").glob("*.md")}
        rest = every - {path.resolve() for path in first}
        self.assertEqual({path.resolve() for path in second[:len(rest)]} & rest, rest)  # the unchecked come first
        self.assertNotIn("other.md", {path.name for path in first + second})

    # protects: Flow
    def test_from_item_moves_an_open_docs_item_on_rule_text_and_keeps_closed_or_unowned_ones(self):
        docs = self.tmp / "docs-items"
        docs.mkdir()
        open_item = docs / "two-homes.md"
        open_item.write_text("# Правило у двох місцях\n- status: owner\n- seen: 2026-12-06 | CLAUDE.md:3-5; notes.txt\n"
                             "Було: Правило двічі.\nЦе проблема, бо: дубль.\nВиправлення: Лишити одне.\n"
                             "Стане: Одне правило.\n", encoding="utf-8")
        (docs / "closed.md").write_text("# З\n- status: fixed\n- seen: 2026-12-06 | CLAUDE.md:1\n", encoding="utf-8")
        (docs / "other.md").write_text("# І\n- status: open\n- seen: 2026-12-06 | notes.txt:1\n", encoding="utf-8")
        out = self.project_cmd("docs-finding", "--from-item", str(open_item))
        self.assertIn(f"moved: {open_item} -> repo/two-homes", out)
        item = fixes.Item(self.set_folder("repo") / "items" / "two-homes.md", "repo")
        self.assertEqual((item.title, item.status, item.docs_run), ("Правило у двох місцях", "waiting", True))
        self.assertIn(f"- seen: {TODAY} | docs run | CLAUDE.md | Правило двічі.", item.lines)
        self.assertIn("Пропозиція: Лишити одне.; стане: Одне правило.", item.lines)
        self.assertIn("- status: owner", open_item.read_text(encoding="utf-8"))  # the caller closes it
        self.assertIn("kept: ", self.project_cmd("docs-finding", "--from-item", str(docs / "closed.md")))
        self.assertIn("(no set owns", self.project_cmd("docs-finding", "--from-item", str(docs / "other.md")))

    # protects: Flow
    def test_a_sessions_rule_edit_in_a_worktree_becomes_a_check_item_that_does_not_count_to_the_cap(self):
        work = self.enter_worktree()
        commit = self.commit("CLAUDE.md", "rule\n", repo=work)
        out = self.project_cmd("change", "--file", "CLAUDE.md", "--file", "notes.txt", "--commit", commit,
                               "--change", "Коротші відповіді", "--why", "забагато тексту", "--where", "усі сесії")
        key = f"edit-{TODAY}-{commit[:7]}"
        self.assertIn(f"edit item: repo/{key} | CLAUDE.md", out)
        self.assertIn("no set: notes.txt", out)
        item = fixes.Item(self.set_folder("repo") / "items" / f"{key}.md", "repo")
        self.assertEqual((item.status, item.fixes()[-1][2], item.fixes()[-1][3]), ("fixed", commit, ["CLAUDE.md"]))
        self.assertEqual([(change.source, change.change, change.where) for change in item.changes()],
                         [("session", "Коротші відповіді", "усі сесії")])
        self.assertEqual(fixes.landed(self.retro, "repo"), 0)
        self.assertNotIn(f"repo | {key} |", self.project_cmd("check"))  # no problem recorded with it: only a weekly draw takes it
        self.item("handed-one", "# Передане\n- status: handed\n")
        self.project_cmd("change", "--file", "CLAUDE.md", "--commit", commit, "--change", "Збудовано", "--why", "x",
                         "--item", "handed-one")
        self.assertEqual(self.status("handed-one"), "fixed")
        handed = fixes.Item(self.set_folder("repo") / "items" / "handed-one.md", "repo")
        self.assertEqual([change.source for change in handed.changes()], ["handed"])
        asked = ("change", "--project", str(self.repo), "--file", "CLAUDE.md", "--change", "Прохання", "--why", "x", "--asked")
        self.assertEqual(self.code(*asked, "--commit", commit, "--item", "handed-one")[0], 2)  # the retro found it
        second = self.commit("CLAUDE.md", "rule 2\n", repo=work)
        self.run_cmd(*asked, "--commit", second)
        his = fixes.Item(self.set_folder("repo") / "items" / f"edit-{TODAY}-{second[:7]}.md", "repo")
        self.assertEqual([change.source for change in his.changes()], ["owner"])
        self.assertTrue(his.others_edit)

    # protects: Bug - every session edit made `due` read every project's sessions for its item, and `due` got slow
    def test_only_the_retros_own_fixes_make_a_check_due_other_sessions_edits_wait_for_the_run(self):
        self.item("late", "# Пізно\n- status: fixed\n")
        self.run_cmd("fixed", "--item", "late", "--commit", self.commit("CLAUDE.md", "rule\n"))
        edit = self.commit("CLAUDE.md", "rule 2\n", message="session edit")
        self.project_cmd("change", "--file", "CLAUDE.md", "--commit", edit, "--change", "Правка", "--why", "x")
        self.item("handed-one", f"# Передане\n- status: fixed\n- fix: {TODAY} | repo | {edit} | CLAUDE.md | handed edit\n")
        retro.save_project(self.pfolder, {"root": str(self.repo), "last_review": retro.now_utc().isoformat()})
        after = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)).isoformat()
        self.write("proj/cccc3333-0.jsonl", [{"type": "user", "timestamp": after, "origin": {"kind": "human"},
                                             "message": {"content": "do it"}}])
        due = self.project_cmd("due")
        self.assertEqual("", "".join(line for line in due.splitlines() if "| retro |" in line), "a check alone starts nothing")
        items_now = list(fixes.items_of(self.retro / "sets", ["repo"]))
        due = "\n".join(retro.waiting_checks(items_now, {}, retro.load_registry(roots=[self.repo])))
        self.assertIn("check waits repo/late", due)
        self.assertNotIn("check waits repo/edit-", due)
        self.assertNotIn("check waits repo/handed-one", due)
        # Edge - no --commit for a file in git would make the key `edit-<date>-`
        self.assertEqual(self.code("change", "--project", str(self.repo), "--file", "CLAUDE.md", "--change", "x",
                                   "--why", "y")[0], 2)

    # protects: Rule
    def test_the_sweep_makes_one_item_per_new_rule_commit_and_skips_the_retros_own_and_known_ones(self):
        mine = self.commit("CLAUDE.md", "a\n", message="dev-kit: shorter replies")
        self.commit("CLAUDE.md", "b\n", message="retro-fix: repo x")
        known = self.commit("CLAUDE.md", "c\n", message="known edit")
        self.commit("src/app.py", "x\n", message="code only")
        self.item("old", f"# Old\n- status: fixed\n- fix: {TODAY} | repo | {known} | CLAUDE.md | -\n")
        out = self.project_cmd("sweep")
        self.assertIn(f"sweep item: repo/check-{mine[:7]} | dev-kit: shorter replies", out)
        self.assertIn("sweep: 1 new item(s)", out)
        item = fixes.Item(self.set_folder("repo") / "items" / f"check-{mine[:7]}.md", "repo")
        self.assertEqual([(change.source, change.change, change.why) for change in item.changes()],
                         [("sweep", "dev-kit: shorter replies", "-")])
        self.assertIn("sweep: 0 new item(s)", self.project_cmd("sweep"))  # run again: nothing twice

    # protects: Flow
    def test_a_needless_edit_is_reverted_and_stays_needless_with_its_own_done_line(self):
        work = self.enter_worktree()
        (work / "app.py").write_text("code = 1\n", encoding="utf-8")
        git(work, "add", "app.py")
        commit = self.commit("CLAUDE.md", "rule\n", repo=work)  # one commit: the rule and some code
        self.project_cmd("change", "--file", "CLAUDE.md", "--commit", commit, "--change", "Нове правило", "--why", "x")
        key = f"edit-{TODAY}-{commit[:7]}"
        self.run_cmd("mark", "--item", key, "--status", "needless", "--note", "never met in a month")
        diff = self.run_cmd("revert", "--item", key, "--dry-run")  # what the approver reads; nothing changes
        self.assertIn("CLAUDE.md", diff)
        self.assertNotIn("app.py", diff)
        self.assertTrue((work / "CLAUDE.md").exists())
        self.assertEqual(self.status(key), "needless")
        out = self.run_cmd("revert", "--item", key, "--change", "Прибрано зайве правило", "--why", "повторювало інше")
        self.assertIn("status needless", out)
        self.assertFalse((work / "CLAUDE.md").exists())
        # Bug - `git revert` of the whole commit also took away the code the session committed with the rule
        self.assertTrue((work / "app.py").exists())
        subject = subprocess.run(["git", "log", "-1", "--format=%s"], cwd=work, capture_output=True, text=True).stdout
        self.assertTrue(subject.startswith("retro-revert: repo "), subject)
        self.assertEqual(self.status(key), "needless")  # not `reverted`: no second try
        self.assertEqual([entry["action"] for entry in self.done_list()], ["needless"])
        self.assertIn("Прибрано зайве правило: Нове правило", self.done_list()[0]["text"])
        item = fixes.Item(self.set_folder("repo") / "items" / f"{key}.md", "repo")
        self.assertEqual([change.source for change in item.changes()], ["session", "retro"])
        self.assertNotIn("second try", self.project_cmd("due"))

    # protects: Rule
    def test_self_fixes_are_one_a_week_wait_for_a_verdict_never_touch_the_gates_and_owner_pointed_ones_are_free(self):
        skill, reader = "plugins/rules-kit/skills/retro/SKILL.md", "plugins/rules-kit/agents/talk-reader.md"
        for key in ("a", "b", "e"):
            self.item(key, f"# {key}\n- status: waiting\n")
        self.item("c", "# c\n- status: waiting\n- seen: 2026-12-01 | S | x | owner-pointed: yes\n")
        self.item("d", "# d\n- status: waiting\n- owner-pointed: yes\n")
        self.assertEqual(self.code("fixed", "--item", "a", "--commit", self.commit(skill, "1\n"))[0], 0)
        code, _, text = self.code("fixed", "--item", "b", "--commit", self.commit(reader, "1\n"))
        self.assertEqual(code, 3)
        self.assertIn("another self-fix (repo/a)", text)
        self.assertEqual(self.code("fixed", "--item", "c", "--commit", self.commit(skill, "2\n"))[0], 0)  # owner-pointed
        code, _, text = self.code("fixed", "--item", "d", "--commit", self.commit("plugins/rules-kit/agents/approver.md", "1\n"))
        self.assertEqual(code, 3)  # the gates: never, owner-pointed or not
        self.assertIn("own gates", text)
        path = self.set_folder("repo") / "items" / "a.md"
        path.write_text(path.read_text(encoding="utf-8").replace(f"- fix: {TODAY}", f"- fix: {days_ago(10)}"),
                        encoding="utf-8")
        code, _, text = self.code("fixed", "--item", "e", "--commit", self.commit(skill, "3\n"))
        self.assertEqual(code, 3)  # a week passed, but a's fix of the same file has no verdict yet
        self.assertIn("repo/a of skills/retro/SKILL.md has no check verdict", text)
        self.assertEqual(self.code("self-check", "--item", "e", "--file", skill)[0], 3)  # the same rule, before the edit
        self.assertEqual(self.code("self-check", "--item", "e", "--file", "CLAUDE.md")[:2], (0, "ok\n"))
        self.run_cmd("mark", "--item", "a", "--status", "worked")
        self.assertEqual(self.code("self-check", "--item", "e", "--file", skill)[:2], (0, "ok\n"))
        self.assertEqual(self.code("self-check", "--item", "d", "--file", "plugins/rules-kit/agents/replayer.md")[0], 3)
        self.assertEqual(self.code("fixed", "--item", "e", "--commit", self.commit(skill, "4\n"))[0], 0)
        self.assertEqual(self.status("b"), "waiting")  # a refused fix records nothing

    # protects: Bug - in a ClaudeDevKit worktree `changed_files` gives repository paths for the set `rules-kit`, and
    # the limits never fired
    def test_a_self_fix_of_the_rules_kit_set_made_in_a_worktree_is_still_limited(self):
        worktree_path = "plugins/rules-kit/skills/retro/SKILL.md"
        self.assertEqual(fixes.self_files("rules-kit", [worktree_path, "skills/retro/SKILL.md"]), ["skills/retro/SKILL.md"])
        self.assertEqual(fixes.self_files("rules-kit", ["plugins/rules-kit/agents/approver.md"], fixes.GATE_FILES),
                         ["agents/approver.md"])
        for key in ("a", "b"):
            self.item(key, f"# {key}\n- status: waiting\n", set_name="rules-kit")
        first = fixes.Item(self.set_folder("rules-kit") / "items" / "a.md", "rules-kit")
        fixes.fixed(first, self.retro, "rules-kit", "abcdef12", [worktree_path])
        second = fixes.Item(self.set_folder("rules-kit") / "items" / "b.md", "rules-kit")
        refusal = fixes.self_fix_refusal(second, "rules-kit", ["plugins/rules-kit/agents/part-reader.md"],
                                         self.retro / retro.SETS_FOLDER)
        self.assertIn("another self-fix (rules-kit/a)", refusal)

    # protects: Edge
    def test_the_check_reads_a_master_repo_from_its_master_branch_not_the_current_work_branch(self):
        git(self.repo, "branch", "-q", "-m", "main", "master")
        self.item("late", "# Пізно\n- status: fixed\n")
        git(self.repo, "checkout", "-q", "-b", "retro-x")
        commit = self.commit("CLAUDE.md", "rule\n")
        self.run_cmd("fixed", "--item", "late", "--commit", commit)
        self.assertEqual(fixes.main_branch(self.repo), "master")
        self.assertIn("not in master yet", self.project_cmd("check"))
        git(self.repo, "checkout", "-q", "master")
        git(self.repo, "merge", "-q", "--ff-only", "retro-x")
        git(self.repo, "checkout", "-q", "retro-x")
        self.assertIn("in master since", self.project_cmd("check"))

    # protects: Edge
    def test_a_new_finding_in_a_file_of_a_recent_fix_is_linked_to_it(self):
        self.item("recent", f"# Свіже\n- status: fixed\n- fix: {days_ago(3)} | repo | abc1234 | .claude/rules.md | -\n")
        self.item("old", f"# Давнє\n- status: fixed\n- fix: {days_ago(30)} | repo | abc5678 | CLAUDE.md | -\n")
        new = self.set_folder("repo") / "new" / "scan.md"
        new.parent.mkdir(parents=True)
        new.write_text("- repo | S (abcdef12) | part reader: .claude/rules.md:4 | wrong order\n"
                       "- repo | S (abcdef12) | part reader: CLAUDE.md:2 | other\n", encoding="utf-8")
        out = self.project_cmd("items")
        self.assertIn(".claude/rules.md:4 | wrong order | possible breakage: recent\n", out)
        self.assertIn("CLAUDE.md:2 | other\n", out)  # the fix of that file is older than 14 days

    # protects: Rule
    def test_the_spend_cap_is_two_percent_of_the_weekly_limit(self):
        def run(stdout, code=0):
            return mock.patch.object(fixes.slot_plugin, "run", return_value=None if stdout is None else
                                     subprocess.CompletedProcess([], code, stdout, ""))
        for stdout, word in (("~2.3% of the weekly limit, estimate\nmain 1%", "over"),
                             ("~1.9% of the weekly limit, estimate", "under"), (None, "unknown")):
            with run(stdout):
                self.assertTrue(self.run_cmd("budget", "--session-id", "s1").startswith(word + ":"), stdout)


    # protects: Rule
    def test_a_revert_runs_only_in_a_worktree_never_in_a_main_checkout_and_in_place_in_the_global_folder(self):
        self.item("risky", "# Ризик\n- status: fixed\n")
        commit = self.commit("CLAUDE.md", "rule\n")  # on main, in the main checkout (the current folder)
        self.run_cmd("fixed", "--item", "risky", "--commit", commit)
        code, _, err = self.code("revert", "--item", "risky")
        self.assertEqual(code, 1)
        self.assertIn("main checkout", err)
        self.assertTrue((self.repo / "CLAUDE.md").exists())  # nothing was reverted on main
        self.assertEqual(self.status("risky"), "fixed")
        self.assertEqual(len(subprocess.run(["git", "log", "--oneline"], cwd=self.repo, capture_output=True,
                                            text=True).stdout.splitlines()), 2, "no revert commit on main")
        self.assertIsNone(fixes.revert_refusal(self.repo, self.repo), "the global folder reverts in place")
        work = self.enter_worktree()
        self.assertIsNone(fixes.revert_refusal(work, self.tmp / "global"))

    # protects: Rule
    def test_the_old_retros_fix_lines_give_their_commit_or_a_date_only_fix_that_cannot_be_reverted(self):
        self.item("old-a", f"# Старе\n- status: trivial-fixed\n- fix: {days_ago(3)} | CLAUDE.md:3, docs/a.md (commit abc1234) | nothing removed | owner\n")
        self.item("old-b", f"# Інше\n- status: fixed\n- fix: {days_ago(3)} | CLAUDE.md (6e087bd, e5902ba) | plugin commit | owner\n")
        self.item("old-c", f"# Без коміту\n- status: fixed\n- fix: {days_ago(3)} | plugins/x/SKILL.md:11 | merged | trivial\n")
        item = lambda key: fixes.Item(self.set_folder("repo") / "items" / f"{key}.md", "repo")  # noqa: E731
        self.assertEqual(item("old-a").status, "fixed")
        self.assertEqual(item("old-a").fixes()[0][2:], ("abc1234", ["CLAUDE.md:3", "docs/a.md"]))
        self.assertEqual(item("old-b").fixes()[0][2], "e5902ba")  # the last hash of the list
        self.assertIsNone(item("old-c").fixes()[0][2])
        self.assertEqual(item("old-c").fixes()[0][3], ["plugins/x/SKILL.md:11"])
        text, sessions = fixes.check(item("old-c"), None, self.projects)
        self.assertIn("date-only fix", text)
        self.assertEqual(sessions, [])
        self.write("proj/dddd4444-0.jsonl", [{"type": "user", "timestamp": retro.now_utc().isoformat(),
                                                "message": {"content": "z"}}])
        self.assertEqual(len(fixes.check(item("old-c"), None, self.projects)[1]), 1)  # sessions after its date
        code, _, err = self.code("revert", "--item", "old-c")
        self.assertEqual(code, 1)
        self.assertIn("nothing to revert", err)
        self.assertEqual(self.status("old-c"), "fixed")

    # protects: Rule
    def test_a_fix_counts_from_its_last_unbroken_stay_in_main_also_after_a_reset_dropped_it(self):
        def at(stamp, *args):
            with mock.patch.dict(os.environ, {"GIT_COMMITTER_DATE": f"{stamp} +0000"}):
                git(self.repo, *args)
        self.commit("CLAUDE.md", "one")
        at(2000000000, "commit", "-q", "--allow-empty", "-m", "the fix")
        fix = fixes.git(self.repo, "rev-parse", "HEAD")[1]
        at(2000000100, "reset", "-q", "--hard", "HEAD~1")
        self.assertIsNone(fixes.reached(self.repo, fix)[1])  # dropped from main, only the reflog holds it
        at(2000000200, "merge", "-q", "--ff-only", fix)
        at(2000000300, "commit", "-q", "--allow-empty", "-m", "later")
        self.assertEqual(fixes.reached(self.repo, fix[:8])[1].timestamp(), 2000000200)
        self.assertIsNone(fixes.reached(self.repo, "0123456789")[1])

    # protects: Incident
    def test_the_check_of_many_items_reads_each_transcript_and_the_reflog_once(self):
        fix = self.commit("CLAUDE.md", "fix")
        for number in range(4):
            self.item(f"many-{number}", f"# Правка\n- status: fixed\n- fix: {days_ago(0)} | repo | {fix} | CLAUDE.md\n")
        later = (retro.now_utc() + datetime.timedelta(minutes=5)).isoformat()
        self.write("proj/dddd4444-0.jsonl", [{"type": "user", "timestamp": later, "cwd": str(self.repo),
                                              "message": {"content": "z"}}])
        with mock.patch.object(fixes.parts, "read_file", wraps=fixes.parts.read_file) as read, \
                mock.patch.object(fixes, "git", wraps=fixes.git) as calls:
            code, out, _ = self.code("check")
        self.assertEqual((code, out.count("| sessions after: 1")), (0, 4), out)
        self.assertEqual(read.call_count, 1)
        self.assertEqual(sum("reflog" in call.args for call in calls.call_args_list), 1)
        self.assertFalse([call for call in calls.call_args_list if "merge-base" in call.args])

    # protects: Rule
    def test_the_global_folder_is_edited_only_when_clean_and_only_its_own_files_are_committed_or_restored(self):
        folder = self.tmp / "global"
        folder.mkdir(parents=True, exist_ok=True)
        for args in (["init", "-q", "-b", "main"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
            subprocess.run(["git", "-C", str(folder), *args], check=True, capture_output=True)
        (folder / "docs").mkdir()
        for name in ("a.md", "b.md"):
            (folder / "docs" / name).write_text("v1\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(folder), "add", "."], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(folder), "commit", "-q", "-m", "i"], check=True, capture_output=True)
        self.assertEqual(self.code("global", "check", "--file", "docs/a.md")[:2], (0, "clean\n"))
        (folder / "docs" / "b.md").write_text("the owner is editing\n", encoding="utf-8")  # another file: not our business
        self.assertEqual(self.code("global", "check", "--file", "docs/a.md")[0], 0)
        (folder / "docs" / "a.md").write_text("the owner is editing this too\n", encoding="utf-8")
        code, _, err = self.code("global", "check", "--file", "docs/a.md")
        self.assertEqual(code, 1)
        self.assertIn("docs/a.md", err)
        (folder / "docs" / "a.md").write_text("v1\n", encoding="utf-8")  # clean again; now the retro's own edit
        subprocess.run(["git", "-C", str(folder), "checkout", "--", "docs/a.md"], check=True, capture_output=True)
        (folder / "docs" / "a.md").write_text("v2 by the retro\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(folder), "add", "docs/b.md"], check=True, capture_output=True)  # staged by the owner
        code, out, _ = self.code("global", "commit", "--file", "docs/a.md", "--message", "retro-fix: global k")
        self.assertEqual(code, 0)
        files = subprocess.run(["git", "-C", str(folder), "show", "--name-only", "--format=", out.strip()],
                               capture_output=True, text=True).stdout.split()
        self.assertEqual(files, ["docs/a.md"], "the owner's staged b.md stays out of the fix commit")
        self.assertEqual((folder / "docs" / "b.md").read_text(encoding="utf-8"), "the owner is editing\n")
        (folder / "docs" / "a.md").write_text("v3 rejected\n", encoding="utf-8")
        self.assertEqual(self.code("global", "restore", "--file", "docs/a.md")[0], 0)
        self.assertEqual((folder / "docs" / "a.md").read_text(encoding="utf-8"), "v2 by the retro\n")
        self.assertEqual((folder / "docs" / "b.md").read_text(encoding="utf-8"), "the owner is editing\n")

    # protects: Rule
    def test_an_unknown_spend_stops_the_run_like_an_over_one(self):
        def run(stdout):
            return mock.patch.object(fixes.slot_plugin, "run", return_value=None if stdout is None else
                                     subprocess.CompletedProcess([], 0, stdout, ""))
        for stdout, code in (("~1.9% of the weekly limit, estimate", 0), ("~2.3% of the weekly limit, estimate", 1),
                             (None, 1)):
            with run(stdout):
                self.assertEqual(self.code("budget", "--session-id", "s1")[0], code, stdout)

    # protects: Rule
    def test_a_parked_item_shows_its_own_reason_in_the_done_list(self):
        self.item("owner-only", "# Питання власнику\n- status: waiting\n")
        self.run_cmd("mark", "--item", "owner-only", "--status", "parked", "--note", "owner-only questions of the facts keeper")
        entry = self.done_list()[-1]
        self.assertEqual(entry["action"], "parked")
        self.assertIn("owner-only questions of the facts keeper", entry["text"])
        self.assertNotIn("двох невдалих", entry["text"])


class ReplayTestCase(RetroFixture):
    """`replay`: the item's problem parts from its sightings, and good parts of the same skill with no sign."""

    def setUp(self):
        super().setUp()
        plugins_with_demo(self.tmp / "plugins")

    # protects: Flow
    def test_replay_writes_the_problem_part_and_good_parts_of_the_same_skill_without_a_sign(self):
        title = {"type": "custom-title", "customTitle": "S"}
        self.write("proj/abcdef12-0000.jsonl", [command("demo:lead"), owner("я ж казав не так"), said("Виправляю."), title])
        self.write("proj/11112222-0000.jsonl", [command("demo:lead"), owner("Збери."), said("Зібрав."), title])
        self.write("proj/33334444-0000.jsonl", [command("demo:lead"), owner("не так!"), said("Ок."), title])  # a sign
        self.write("proj/55556666-0000.jsonl", [command("demo:build"), owner("Збери."), said("Ок."), title])  # other skill
        item = self.set_folder("demo") / "items" / "lead-order.md"
        item.parent.mkdir(parents=True)
        item.write_text("# Порядок\n- status: waiting\n"
                        "- seen: 2026-11-20 | S (abcdef12) | part reader: skills/lead/SKILL.md:5 | x | skill demo:lead "
                        "lines 1-3\n", encoding="utf-8")
        out = self.run_cmd("replay", "--item", "lead-order")
        self.assertIn("problem parts 1, good parts 1", out)
        lines = out.splitlines()
        self.assertTrue(lines[0].startswith("problem | ") and "(abcdef12) | skill demo:lead lines 1-" in lines[0], out)
        self.assertTrue(lines[1].startswith("good | ") and "(11112222)" in lines[1], out)
        packet = Path(lines[0].split(" | ")[1])
        self.assertEqual(packet.parent.name, "replay-lead-order")
        self.assertIn("я ж казав не так", packet.read_text(encoding="utf-8"))

    # protects: Edge
    def test_replay_takes_no_bare_root_and_finds_the_part_by_its_line_or_short_name(self):
        title = {"type": "custom-title", "customTitle": "S"}
        self.write("proj/abcdef12-0000.jsonl", [owner("Привіт."), said("Привіт."), command("demo:lead"),
                                                owner("Збери."), said("Зібрав."), title])
        item = self.set_folder("demo") / "items" / "lead-name.md"
        item.parent.mkdir(parents=True)
        for seen in ("lead found only by the general sign", "owner: «x», L4"):
            item.write_text(f"# Н\n- status: waiting\n- seen: 2026-11-20 | S (abcdef12) | {seen}\n", encoding="utf-8")
            out = self.run_cmd("replay", "--item", "lead-name")
            self.assertIn("problem parts 1,", out)
            self.assertIn("(abcdef12) | skill demo:lead lines 3-", out.splitlines()[0], out)
        item.write_text("# Н\n- status: waiting\n- seen: 2026-11-20 | S (abcdef12) | nothing named\n", encoding="utf-8")
        self.assertIn("problem parts 0,", self.run_cmd("replay", "--item", "lead-name"))

    # protects: Bug
    # Broke: a finding about a helper's own calls got the parent session's part, with none of those calls in it
    def test_replay_of_a_helper_finding_reads_the_helpers_own_transcript(self):
        launch = {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "a1", "name": "Agent", "input": {
            "subagent_type": "demo:worker", "description": "d", "prompt": "count"}}]}}
        self.write("proj/abcdef12-0000.jsonl", [owner("Порахуй."), launch, said("Порахував."), said("Ще."), said("Все.")])
        base = "proj/abcdef12-0000/subagents/"
        for name, words in ((f"{base}agent-aaaa1111aaaa1111", "перший виклик"),
                            (f"{base}workflows/wf_1/agent-bbbb2222bbbb2222", "другий виклик")):
            path = self.write(f"{name}.jsonl", [owner("count"), said(words), said("кінець")])
            path.with_suffix(".meta.json").write_text(json.dumps({"agentType": "demo:worker"}), encoding="utf-8")
        refused = [line for n in range(4) for line in (
            {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": f"r{n}", "name": "Read",
                                                           "input": {"file_path": "a.py"}}]}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": f"r{n}", "is_error": True,
                                                      "content": "refused"}]}})]
        path = self.write(f"{base}agent-cccc3333cccc3333.jsonl", [owner("count"), said("третій виклик"), *refused])
        path.with_suffix(".meta.json").write_text(json.dumps({"agentType": "demo:worker"}), encoding="utf-8")
        item = self.set_folder("demo") / "items" / "worker-calls.md"
        item.parent.mkdir(parents=True)
        for seen, words in (("subagent worker: 13 refused calls", "третій виклик"),
                            ("agent-aaaa1111aaaa1111 did it one by one", "перший виклик"),
                            ("125 refusals, e.g. wf_1/agent-bbbb2222bbbb2222.jsonl L2", "другий виклик")):
            item.write_text(f"# Н\n- status: waiting\n- seen: 2026-11-20 | S (abcdef12) | {seen}\n", encoding="utf-8")
            out = self.run_cmd("replay", "--item", "worker-calls")
            self.assertIn("problem parts 1,", out)
            packets = list((self.retro / "packets" / "replay-worker-calls").glob("*.md"))
            self.assertTrue(any(words in packet.read_text(encoding="utf-8") for packet in packets), out)

    # protects: Rule
    def test_replay_of_a_docs_run_item_writes_good_parts_only_and_says_so(self):
        title = {"type": "custom-title", "customTitle": "S"}
        self.write("proj/abcdef12-0000.jsonl", [command("demo:lead"), owner("Збери."), said("Зібрав."), title])
        item = self.set_folder("demo") / "items" / "docs-lead.md"
        item.parent.mkdir(parents=True)
        item.write_text("# Д\n- status: waiting\n- kind: docs run\n"
                        "- seen: 2026-12-13 | docs run | skills/lead/SKILL.md | abcdef12 skill demo:lead\n",
                        encoding="utf-8")
        out = self.run_cmd("replay", "--item", "docs-lead")
        self.assertIn("docs run: good parts only", out)
        self.assertIn("problem parts 0, good parts 1", out)


if __name__ == "__main__":
    unittest.main()
