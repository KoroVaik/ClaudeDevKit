import contextlib
import datetime
import json
import os
import sqlite3
import sys
import unittest
from pathlib import Path
from unittest import mock

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
import test_fixes  # noqa: E402  its module, not its classes: a class imported here would run its tests again
from test_fixes import TODAY, days_ago  # noqa: E402


class FixLoopTestCase(test_fixes.RetroFixture):
    """The helpers of `test_fixes.FixLoopTestCase` with none of its tests."""

    def setUp(self):
        super().setUp()
        start = Path.cwd()
        self.addCleanup(os.chdir, start)
        os.chdir(self.repo)
        patcher = mock.patch.dict(os.environ, {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                                               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"})
        patcher.start()
        self.addCleanup(patcher.stop)

    item = test_fixes.FixLoopTestCase.item
    commit = test_fixes.FixLoopTestCase.commit
    status = test_fixes.FixLoopTestCase.status
import fixes  # noqa: E402

RECORDS = TESTS.parent.parent / "plugins" / "dev-kit" / "scripts" / "records"
PLACE = ("tool_denied", "tool", "Bash")


def utc(hours):
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=hours)).strftime(
        "%Y-%m-%dT%H:%M:%S.000Z")


class FixImpactTestCase(FixLoopTestCase):
    """`rules-kit link` and the `returns:` / `figure:` lines of `rules-kit check`, on a store built from dev-kit's schema."""

    def setUp(self):
        super().setUp()
        folder = self.tmp / "records"
        folder.mkdir()
        self.store = folder / fixes.STORE_FILE
        with self.db() as conn:
            conn.executescript((RECORDS / "schema.sql").read_text(encoding="utf-8"))
            conn.executescript((RECORDS / "views.sql").read_text(encoding="utf-8"))
        patcher = mock.patch.dict(os.environ, {"RECORDS_DIR": str(folder)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.number = 0

    @contextlib.contextmanager
    def db(self):
        """A connection that commits and closes (a left open one keeps the file locked on Windows)."""
        conn = sqlite3.connect(self.store)
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def problem(self, session, ts, place=PLACE, item=None, project="repo"):
        self.number += 1
        with self.db() as conn:
            conn.execute("INSERT INTO problems (key, ts, kind, place_kind, place, session_id, item, project) "
                         "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (f"p{self.number}", ts, *place, session, item, project))

    def call(self, key, session, ts, text=None, target="python", kind="tool_denied"):
        """A Bash problem at `ts` with its tool call in the store: refused with `text` (its line in a transcript, whose
        path is returned), or with no `text` a plain call of the program `target`."""
        path = self.tmp / f"{key}.jsonl"
        block = {"type": "tool_result", "tool_use_id": key, "is_error": True, "content": text}
        head = json.dumps({"type": "other"}) + "\n"
        path.write_bytes((head + json.dumps({"type": "user", "message": {"content": [block]}}) + "\n").encode("utf-8"))
        with self.db() as conn:
            file_id = conn.execute("INSERT INTO files (path, kind) VALUES (?, 'main')", (str(path),)).lastrowid
            conn.execute("INSERT INTO tool_calls (file_id, call_id, session_id, ts, tool, target, is_error, denial,"
                         " result_chars, result_pos) VALUES (?, ?, ?, ?, 'Bash', ?, ?, ?, ?, ?)",
                         (file_id, key, session, ts, target, int(text is not None),
                          "permission-rule" if text else None, len(text or ""), len(head)))
            conn.execute("INSERT INTO problems (key, ts, kind, place_kind, place, session_id, project) VALUES (?, ?, ?, 'tool', "
                         "'Bash', ?, 'repo')", (f"{kind}:{key}", ts, kind, session))
        return path

    def link(self, key, item="denials"):
        """Make the problem `key` the only one linked to the item."""
        with self.db() as conn:
            conn.execute("DELETE FROM problems WHERE item LIKE ?", (f"%{item}%",))
            conn.execute("UPDATE problems SET item = ? WHERE key = ?", (f"repo/{item}", key))

    def session(self, name, hours, units):
        """A main transcript started `hours` from now and its cost in the store; returns its session id."""
        stamp = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=hours)).isoformat()
        self.write(f"proj/{name}.jsonl", [{"type": "user", "timestamp": stamp, "message": {"content": "do it"}}])
        with self.db() as conn:
            conn.execute("INSERT INTO sessions (session_id) VALUES (?)", (name,))
            conn.execute("INSERT INTO spend_rollup (day, session_id, file_id, helper_run, units) VALUES (?, ?, 0, 0, ?)",
                         (TODAY.isoformat(), name, units))
        return name

    def fixed_item(self, *options, key="denials"):
        self.item(key, f"# Відмови\n- status: waiting\n")
        self.run_cmd("fixed", "--item", key, "--commit", self.commit("CLAUDE.md", f"rule {key}\n"), *options)
        self.problem("old-session", "2020-01-01T00:00:00.000Z", item=str(self.set_folder("repo") / "items" / f"{key}.md"))

    def sides(self, before_problems, after_problems, before_units, after_units, after_count=10):
        for index in range(10):
            name = self.session(f"b{index:07d}-0", -48 - index, before_units)
            if index < before_problems:
                self.problem(name, utc(-48 - index))
        for index in range(after_count):
            name = self.session(f"a{index:07d}-0", 1 + index, after_units)
            if index < after_problems:
                self.problem(name, utc(1 + index))

    # protects: Flow - a handed build reaches its item through the commit trailer, with no `change --item` call
    def test_link_records_a_trailer_commit_once_and_lists_stale_handed_items_once_with_flag(self):
        self.item("built", "# Збудоване\n- status: handed\n")
        commit = self.commit("src/app.py", "x\n", message="Build the hook\n\nRetro-Item: repo/built")
        out = self.project_cmd("link")
        self.assertIn(f"linked: repo/built | {commit[:8]} | Build the hook", out)
        self.assertIn("link: 1 new link(s)", out)
        item = fixes.Item(self.set_folder("repo") / "items" / "built.md", "repo")
        self.assertEqual((item.status, item.fixes()[-1][2]), ("fixed", commit))
        self.assertEqual([(change.source, change.change) for change in item.changes()], [("handed", "Build the hook")])
        self.assertIn("link: 0 new link(s)", self.project_cmd("link"))  # Edge: run again, nothing twice
        self.assertEqual(len(fixes.Item(item.path, "repo").fixes()), 1)
        self.item("old", f"# Старе\n- status: handed\n- mark: {days_ago(10)} | handed | task: build X\n")
        self.item("young", f"# Нове\n- status: handed\n- mark: {days_ago(3)} | handed | task: build Y\n")
        out = self.project_cmd("link", "--flag")
        self.assertIn("stale handed: repo/old | 10 | task: build X", out)
        self.assertNotIn("repo/young", out)
        self.assertEqual(self.status("old"), "handed")
        self.assertNotIn("stale handed", self.project_cmd("link"))  # flagged once

    # protects: Bug
    # Broke: each command found the main branch its own way, so in a `master` repo unmerged work counted as merged
    def test_sweep_and_link_take_no_unmerged_commit_of_a_master_repo(self):
        test_fixes.git(self.repo, "branch", "-q", "-m", "main", "master")
        self.item("built", "# Збудоване\n- status: handed\n")
        test_fixes.git(self.repo, "checkout", "-q", "-b", "work")
        self.commit("CLAUDE.md", "rule\n", message="New rule\n\nRetro-Item: repo/built")
        self.assertIn("sweep: 0 new item(s)", self.project_cmd("sweep"))
        self.assertIn("link: 0 new link(s)", self.project_cmd("link"))
        test_fixes.git(self.repo, "checkout", "-q", "master")
        test_fixes.git(self.repo, "merge", "-q", "--ff-only", "work")
        test_fixes.git(self.repo, "checkout", "-q", "-b", "next")
        self.assertIn("sweep: 1 new item(s)", self.project_cmd("sweep"))
        self.assertIn("link: 1 new link(s)", self.project_cmd("link"))

    # protects: Rule - a problem that comes back after its item's fix is counted against the fix
    def test_check_counts_problems_of_the_linked_place_that_came_back_after_the_fix(self):
        self.fixed_item()
        self.problem("x", utc(1))
        self.problem("y", utc(2))
        self.problem("z", utc(3), place=("compaction", "session", "-"))
        self.item("plain", "# Без зв'язку\n- status: waiting\n")
        self.run_cmd("fixed", "--item", "plain", "--commit", self.commit("CLAUDE.md", "rule plain\n"))
        out = self.project_cmd("check")
        self.assertIn("returns: 2 problems after the fix", out)
        self.assertIn("returns: no linked problems", out)

    # protects: Bug
    # Broke: other projects' problems counted as returns of a project's own item (48 counted, 0 of them its own)
    def test_a_projects_own_item_counts_only_its_own_projects_returns(self):
        self.fixed_item()
        self.problem("x", utc(1), project="elsewhere")
        self.assertIn("returns: 0 problems after the fix", self.project_cmd("check"))
        with self.db() as conn:
            conn.executemany("INSERT INTO sessions (session_id, project) VALUES (?, ?)", [("y", "repo"), ("x", "elsewhere")])
        self.problem("y", utc(2), project="src")  # Edge: a call in a subfolder of the project
        self.assertIn("returns: 1 problems after the fix", self.project_cmd("check"))
        self.run_cmd("mark", "--item", "denials", "--status", "worked")
        self.problem("z", utc(3), project="elsewhere")
        with self.db() as conn:
            conn.execute("DELETE FROM problems WHERE session_id = 'y'")
        self.assertIn("no fixed items to check", self.project_cmd("check"))
        with self.db() as conn:  # Edge: an item of a set every project uses counts them all
            item = fixes.Item(self.set_folder("repo") / "items" / "denials.md", "repo")
            moment = datetime.datetime.now(datetime.timezone.utc)
            self.assertEqual((fixes.returned_count(conn, item, moment), fixes.returned_count(conn, item, moment, "Repo")),
                             (2, 0))
        self.assertEqual((fixes.store_project(Path.home()), fixes.store_project(self.repo)), ("~", "repo"))

    # protects: Bug
    # Broke: any Bash refusal after the fix counted as a return of the fixed one, so a working fix read `not better`
    def test_a_refusal_for_another_reason_is_no_return_of_the_fixed_one(self):
        self.fixed_item()
        hook = "PreToolUse:Bash hook error: [python x.py]: Windows trap: "
        self.call("old", "s0", "2020-01-01T00:00:00.000Z", hook + "do not run the timeout utility (waits 60 s)")
        self.link("tool_denied:old")
        for index in range(10):
            before, after = f"b{index:07d}-0", f"a{index:07d}-0"
            self.session(before, -48 - index, 1e6)
            self.session(after, 1 + index, 1e6)
            self.call(f"tb{index}", before, utc(-48 - index), hook + "do not run the timeout utility (waits 9 s)", "cp")
            self.call(f"ta{index}", after, utc(1 + index), hook + "write the file with the Write tool")
        out = self.project_cmd("check")
        self.assertIn("returns: 0 problems after the fix", out)
        self.assertIn("figure: before 10/10 (1.00M units), after 0/10 (1.00M units); better", out)
        again = self.call("again", "a0000000-0", utc(3), hook + "do not run the timeout utility (waits 50 s)", "ls")
        self.assertIn("returns: 1 problems after the fix", self.project_cmd("check"))
        again.unlink()  # Edge: its transcript is gone, the length of the text still matches
        self.assertIn("returns: 1 problems after the fix", self.project_cmd("check"))

    # protects: Bug
    # Broke: any repeated Bash call after the fix counted as a return of the fixed one
    def test_a_repeated_bash_call_returns_only_with_the_same_program(self):
        self.fixed_item()
        self.call("old", "s0", "2020-01-01T00:00:00.000Z", target="dev-timer", kind="repeated_call")
        self.link("repeated_call:old")
        self.call("other", "s1", utc(1), target="git", kind="repeated_call")
        self.call("same", "s1", utc(2), target="dev-timer", kind="repeated_call")
        self.assertIn("returns: 1 problems after the fix", self.project_cmd("check"))

    # protects: Bug
    # Broke: `check` skipped every `worked` item, so a problem that came back after the verdict was never seen
    def test_check_lists_a_worked_item_again_only_when_its_problem_came_back_after_the_verdict(self):
        self.fixed_item()
        self.problem("before", utc(-48))
        self.run_cmd("mark", "--item", "denials", "--status", "worked")
        self.problem("other", utc(1), place=("compaction", "session", "-"))
        self.assertIn("no fixed items to check", self.project_cmd("check"))
        self.problem("x", utc(1))
        out = self.project_cmd("check")
        self.assertIn("repo | denials |", out)
        self.assertIn("returned after worked: 1 problems since", out)
        self.assertEqual(self.status("denials"), "worked")

    # protects: Rule - no verdict before FIGURE_MIN sessions met the fix
    def test_the_figure_waits_for_ten_sessions_after_the_fix(self):
        self.fixed_item()
        self.sides(3, 0, 1e6, 1e6, after_count=2)
        out = self.project_cmd("check")
        self.assertIn("figure: before 2/2 (1.00M units), after 0/2 (1.00M units); not met yet (2/10)", out)

    # protects: Rule - plainly better only when problems per session dropped and the cost did not rise over 10%
    def test_the_figure_is_better_only_with_fewer_problems_and_no_cost_rise(self):
        self.fixed_item()
        self.sides(5, 1, 1e6, 1.05e6)
        self.assertIn("after 1/10 (1.05M units); better", self.project_cmd("check"))

    # protects: Bug
    # Broke: a rise of the whole sessions' cost, which the change may not have touched, read `not better`: a revert
    def test_a_cost_rise_alone_asks_for_a_check_by_hand(self):
        self.fixed_item()
        self.sides(5, 1, 1e6, 1.2e6)
        out = self.project_cmd("check")
        self.assertIn("after 1/10 (1.20M units); better, but the cost per session rose: check by hand\n", out)
        self.assertRegex(out, r"before sessions: .*b0000000-0\.jsonl")

    # protects: Rule - a change meant to save tokens is not better when the cost rose
    def test_a_cost_rise_after_a_saving_change_is_not_better(self):
        self.fixed_item("--change", "Менше витрат", "--why", "Дорого", "--saves", "2")
        self.sides(5, 1, 1e6, 1.2e6)
        self.assertIn("after 1/10 (1.20M units); not better\n", self.project_cmd("check") + "\n")

    # protects: Rule - as many or more problems after the fix are not better
    def test_no_fewer_problems_is_not_better(self):
        self.fixed_item()
        self.sides(2, 2, 1e6, 1e6)
        self.assertIn("after 2/10 (1.00M units); not better\n", self.project_cmd("check") + "\n")

    # protects: Bug
    # Broke: 0 problems on both sides, which shows nothing, read `not better`: a revert
    def test_no_problems_on_either_side_is_nothing_to_compare_unless_the_quality_fell(self):
        self.fixed_item()
        self.sides(0, 0, 1e6, 1e6)
        self.assertIn("before 0/10 (1.00M units), after 0/10 (1.00M units); nothing to compare\n",
                      self.project_cmd("check") + "\n")
        self.quality("b", 0)
        self.quality("a", 3)
        self.assertIn("; not better (worse: failed test runs)", self.project_cmd("check"))

    # protects: Bug
    # Broke: an item with no linked problems was judged by all problems of all sessions and read `not better`
    def test_an_item_with_no_linked_problems_gets_no_figure(self):
        self.item("plain", "# Без зв'язку\n- status: waiting\n")
        self.run_cmd("fixed", "--item", "plain", "--commit", self.commit("CLAUDE.md", "rule plain\n"))
        self.sides(1, 5, 1e6, 1e6)
        out = self.project_cmd("check")
        self.assertIn("returns: no linked problems", out)
        self.assertNotIn("figure:", out)

    # protects: Edge - a missing store never breaks the check
    def test_the_figure_says_the_store_is_unreadable_when_it_is_missing(self):
        self.fixed_item()
        self.store.unlink()
        self.assertIn("figure: store unreadable", self.project_cmd("check"))

    def quality(self, side, bad, total=4, count=10):
        """A `test_run` sign of the first `count` sessions of a side (`b` or `a`)."""
        with self.db() as conn:
            for index in range(count):
                conn.execute("INSERT INTO quality_signals (key, kind, session_id, bad, total) VALUES (?, 'test_run', ?, ?, ?)",
                             (f"{side}{index}", f"{side}{index:07d}-0", bad, total))

    # protects: Rule - a change that made the work worse is not better, however few problems and tokens it left
    def test_a_worse_quality_sign_turns_better_into_not_better(self):
        self.fixed_item()
        self.sides(5, 1, 1e6, 1e6)
        self.quality("b", 0)
        self.quality("a", 3)
        out = self.project_cmd("check")
        self.assertIn("; not better (worse: failed test runs)", out)
        self.assertIn("quality: failed test runs 0/40 in 10 sessions -> 30/40 in 10 sessions", out)

    # protects: Rule - too few sessions with a sign never speak against a fix
    def test_a_quality_sign_of_few_sessions_is_shown_and_moves_nothing(self):
        self.fixed_item()
        self.sides(5, 1, 1e6, 1e6)
        self.quality("b", 0, count=4)
        self.quality("a", 3)
        out = self.project_cmd("check")
        self.assertIn("(1.00M units); better", out)
        self.assertIn("quality: failed test runs 0/16 in 4 sessions ->", out)

    # protects: Rule - one session's long bug hunt is chance, not a loss of quality
    def test_a_rise_in_one_session_is_not_worse(self):
        self.assertFalse(fixes.got_worse([(0, 4)] * 10, [(0, 4)] * 9 + [(30, 30)]))
        self.assertTrue(fixes.got_worse([(0, 4)] * 10, [(2, 4)] * 10))
        self.assertFalse(fixes.got_worse([(2, 4)] * 10, [(0, 4)] * 10))

    # protects: Edge - a store made before the quality signs existed gives the same figure as before
    def test_an_old_store_with_no_quality_table_still_gives_the_figure(self):
        self.fixed_item()
        self.sides(5, 1, 1e6, 1e6)
        with self.db() as conn:
            conn.execute("DROP VIEW session_quality")
            conn.execute("DROP TABLE quality_signals")
        out = self.project_cmd("check")
        self.assertIn("after 1/10 (1.00M units); better", out)
        self.assertNotIn("quality:", out)
        self.assertIn("link: 0 new link(s)", self.project_cmd("link"))

    def merged_task(self, name, rel, text, message, accepted=True):
        """A task session that wrote `rel` in its worktree branch, merged into main by a fast-forward."""
        test_fixes.git(self.repo, "checkout", "-q", "-b", f"c/{name}")
        commit = self.commit(rel, text, message=message)
        test_fixes.git(self.repo, "checkout", "-q", "main")
        test_fixes.git(self.repo, "merge", "-q", "--ff-only", f"c/{name}")
        with self.db() as conn:
            conn.execute("INSERT INTO registry (session_id, project_dir, project, name, worktree, started) VALUES"
                         " (?, 'x', 'repo', ?, ?, ?)", (name, f"M: {name}", f"{self.repo}/.claude/worktrees/{name}", utc(-1)))
            if accepted:
                conn.execute("INSERT INTO task_outcomes (ts, project, session_id, name, outcome) VALUES (?, 'repo', ?, ?,"
                             " 'accepted')", (utc(-0.01), name, f"M: {name}"))
        return commit

    def bug_lines(self):
        live = self.store.parent / "live.jsonl"
        rows = [json.loads(line) for line in live.read_text(encoding="utf-8").splitlines()] if live.exists() else []
        return [row for row in rows if row["kind"] == "quality"]

    # protects: Flow - a bug fixed in an accepted task's lines is recorded against the session of that task
    def test_link_records_a_bug_found_after_acceptance(self):
        made = self.merged_task("one", "src/app.py", "a = 1\nb = 2\nc = 3\n", "Add the app")
        self.merged_task("two", "src/other.py", "z = 1\n", "Add another part")
        fix = self.commit("src/app.py", "a = 1\nb = 20\nc = 3\n", message="Fix: b was wrong")
        self.assertIn("bugs after acceptance: 1 new", self.project_cmd("link"))
        [line] = self.bug_lines()
        self.assertEqual((line["signal"], line["session"], line["place"], line["bad"], line["total"]),
                         ("bug_after_accept", "one", "src/app.py", 1, 1))
        self.assertEqual(line["detail"], {"fix": fix[:8], "made_by": made[:8], "lines": 1, "of": 1})
        with self.db() as conn:  # the store took the line: the next run records nothing
            conn.execute("INSERT INTO quality_signals (key, kind, session_id, bad, total) VALUES (?, ?, 'one', 1, 1)",
                         (line["key"], line["signal"]))
        self.assertIn("bugs after acceptance: 0 new", self.project_cmd("link"))

    # protects: Rule - only a bug fix that changed lines of an accepted task counts, never the same file alone
    def test_link_records_no_bug_without_proof(self):
        self.merged_task("one", "src/app.py", "a = 1\nb = 2\n", "Add the app")
        self.merged_task("open", "src/open.py", "a = 1\n", "Add the open part", accepted=False)
        self.commit("src/app.py", "a = 1\nb = 2\nc = 3\n", message="Fix: c was missing")  # only adds a line
        self.commit("src/app.py", "a = 5\nb = 2\nc = 3\n", message="Change a")  # no bug fix
        self.commit("src/open.py", "a = 2\n", message="Fix: a was wrong")  # its task was never accepted
        self.assertIn("bugs after acceptance: 0 new", self.project_cmd("link"))
        self.assertEqual(self.bug_lines(), [])


if __name__ == "__main__":
    unittest.main()
