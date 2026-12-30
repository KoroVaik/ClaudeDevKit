import datetime
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PLUGIN = Path(__file__).resolve().parent.parent.parent / "plugins" / "dev-kit"
sys.path.insert(0, str(PLUGIN / "scripts"))
import dev_kit_state  # noqa: E402
import docs_weekly  # noqa: E402
import sessions  # noqa: E402
import slot_plugin  # noqa: E402


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd, check=True,
                   capture_output=True)


def make_repo(path, lead=True):
    """A git repository; a project with a lead has the `## project-lead` line in its dev-kit profile."""
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "-q", "-b", "main")
    git(path, "commit", "-q", "--allow-empty", "-m", "i")
    if lead:
        (path / ".claude").mkdir()
        (path / ".claude" / "dev-kit.md").write_text("# dev-kit profile\n\n## project-lead\n\n| a | b |\n",
                                                     encoding="utf-8")
    return path


def hours(value):
    """An ISO time `value` hours ago."""
    return (docs_weekly.now_utc() - datetime.timedelta(hours=value)).isoformat()


class DocsWeeklyTestCase(unittest.TestCase):
    """Temp state and rules-kit folders, one project `repo` with a lead; the retro's run file is written by hand."""

    def setUp(self):
        tmp = Path(os.path.realpath(tempfile.mkdtemp()))  # git reports real paths
        self.addCleanup(shutil.rmtree, tmp, True)
        self.tmp = tmp
        self.state = tmp / "state"
        self.rules = tmp / "rules-kit"
        self.repo = make_repo(tmp / "repo")
        self.name = dev_kit_state.folder_name(self.repo)
        self.docs = self.state / self.name  # the docs folder of the project
        patcher = mock.patch.dict(os.environ, {dev_kit_state.STATE_ENV: str(self.state),
                                               docs_weekly.RETRO_DATA_ENV: str(self.rules),
                                               docs_weekly.NO_START_ENV: "1",
                                               "RECORDS_DIR": str(tmp / "records")})  # never the real store
        patcher.start()
        os.environ.pop(docs_weekly.OLD_RETRO_ENV, None)  # restored with the patch: never the real `~/.claude`
        self.addCleanup(patcher.stop)

    def stamps(self, **values):
        """Replace `docs.json` of the project."""
        docs_weekly.write_json(self.docs / "docs.json", values)

    def read_stamps(self):
        return json.loads((self.docs / "docs.json").read_text(encoding="utf-8"))

    def run_file(self, **values):
        """Replace the retro's run file of the project (what `plugins/rules-kit/scripts/retro.py` writes)."""
        docs_weekly.write_json(self.rules / "runs" / f"{self.name}.json", values)

    def start(self, title="M: task", cwd=None, claude="fake-claude", memory=None):
        """hook_start with the spawn recorded; returns the recorded commands. `memory`: the argv of the pc-memory slot."""
        spawned = []
        with mock.patch.object(docs_weekly, "spawn", lambda argv, cwd=None: spawned.append((argv, cwd))), \
                mock.patch.object(slot_plugin, "command", return_value=memory), \
                mock.patch.object(sessions, "find_claude", return_value=claude), mock.patch.dict(os.environ):
            os.environ.pop(docs_weekly.NO_START_ENV, None)
            docs_weekly.hook_start({"cwd": str(cwd or self.repo), "session_id": "s-1", "session_title": title})
        return spawned

    def command(self):
        return ["fake-claude", "--bg", "--name", "Docs: repo", "--settings",
                str(docs_weekly.NO_REMOTE_CONTROL), "--model", "opus", "--effort", "medium", "--permission-mode",
                "bypassPermissions", "--", "/dev-kit:maintain-project-docs weekly"]

    def commit(self, *paths, message="work", age=0, repo=None, text="x\n"):
        """Commit a new text into these files, `age` hours ago; returns the commit."""
        repo = repo or self.repo
        for path in paths:
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            with open(repo / path, "a", encoding="utf-8", newline="") as handle:
                handle.write(text)
        git(repo, "add", "--", *paths)
        date = (docs_weekly.now_utc() - datetime.timedelta(hours=age)).strftime("%Y-%m-%dT%H:%M:%S+00:00")
        with mock.patch.dict(os.environ, {"GIT_COMMITTER_DATE": date, "GIT_AUTHOR_DATE": date}):
            git(repo, "commit", "-q", "-m", message)
        return docs_weekly.head_commit(repo)

    def due(self, commit, **values):
        """The last run ended over a week ago and started at `commit`; returns the stamps."""
        values = {"docs_done": hours(docs_weekly.DOCS_DAYS * 24 + 1), "docs_commit": commit, **values}
        self.stamps(**values)
        return values

    def scope(self):
        """`{part title: lines}` of `dev-kit-docs scope`, with the `Since:` value."""
        code, out, err = self.cli("scope", "--project", str(self.repo))
        self.assertEqual((code, err), (0, ""))
        since, *parts = out.rstrip("\n").split("\n\n## ")
        result = {"since": since.removeprefix("Since: ")}
        for part in parts:
            title, *lines = part.split("\n")
            name, count = title.rsplit(" ", 1)
            result[name] = [] if lines == ["(none)"] else lines
            self.assertEqual(count, f"({len(result[name])})")
        return result

    def cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch("sys.stdout", out), mock.patch("sys.stderr", err):
            code = docs_weekly.main(list(args))
        return code, out.getvalue(), err.getvalue()

    # protects: Flow
    def test_the_weekly_docs_session_starts_after_the_retro_or_on_its_own_when_due(self):
        started = [(self.command(), str(self.repo))]
        self.assertEqual(self.start(), started)  # never ran, no run file: on its own, in main
        self.assertIsNotNone(docs_weekly.parse_time(self.read_stamps()["docs_started"]))
        self.assertEqual(self.start(), [])  # started a moment ago
        self.assertEqual(self.cli("done", "--project", str(self.repo))[0], 0)
        self.assertEqual(self.start(), [])  # ran a moment ago
        week = docs_weekly.DOCS_DAYS * 24
        self.stamps(docs_done=hours(week - 1))
        self.assertEqual(self.start(), [])  # an hour short
        self.stamps(docs_done=hours(week + 1))
        self.assertEqual(self.start(), started)  # no retro ran
        self.stamps(docs_done=hours(week + 1))
        self.run_file(retro_started=hours(1), last_review=None, retro_branch=None, retro_due=False)
        self.assertEqual(self.start(), [])  # the retro session may still run
        self.run_file(retro_started=hours(docs_weekly.START_GUARD_HOURS + 1), last_review=None, retro_due=True)
        self.assertEqual(self.start(), [])  # findings wait: the retro session starts first
        self.run_file(retro_started=hours(2), last_review=hours(1), retro_branch=None, retro_due=False)
        self.assertEqual(self.start(title="Docs: repo"), [])  # the docs session starts nothing
        self.assertEqual(self.start(title="Retro: repo"), [])  # nor the retro session
        self.assertEqual(self.start(title="Документація: repo"), [])  # the old titles of both still count
        self.assertEqual(self.start(title="Ретро: repo"), [])
        self.assertEqual(self.start(), started)  # after the retro ended
        self.stamps(docs_started=hours(docs_weekly.DOCS_GUARD_HOURS - 1), docs_done=hours(week + 1))
        self.assertEqual(self.start(), [])  # a run with no `done` is retried once a day, not sooner
        self.stamps(docs_started=hours(docs_weekly.DOCS_GUARD_HOURS + 1), docs_done=hours(week + 1))
        self.assertEqual(self.start(), started)

    # protects: Rule
    def test_a_project_checked_eight_days_ago_waits_for_the_second_week(self):
        # Replays the real stamps: the docs check of a busy project ran about every 7 days until 2026-12-30 (1% a week).
        self.stamps(docs_done=hours(8 * 24))
        self.assertEqual([], self.start())
        self.stamps(docs_done=hours(14 * 24 + 1))
        self.assertEqual(1, len(self.start()))

    # protects: Contract
    def test_the_docs_session_goes_through_the_queue_for_the_pcs_memory(self):
        argv = self.start(memory=["py", "pc_memory.py"])[0][0]
        self.assertEqual(["py", "pc_memory.py", "session"], argv[:3])
        self.assertEqual("/dev-kit:maintain-project-docs weekly", argv[-1])
        self.assertIn(f"--arg={docs_weekly.NO_REMOTE_CONTROL}", argv)

    # protects: Rule
    def test_the_owners_full_stop_starts_no_docs_session_and_stamps_nothing(self):
        self.state.mkdir(exist_ok=True)
        stop = self.state / "autostart-stop.json"
        stop.write_text('{"since": 1, "until": null}', encoding="utf-8")
        self.assertEqual(self.start(), [])
        stop.unlink()
        self.assertEqual(len(self.start()), 1, "still due once the stop ended")

    # protects: Rule
    def test_the_docs_session_waits_for_the_merge_of_the_retro_branch_at_most_two_days(self):
        git(self.repo, "branch", "retro-x")
        git(self.repo, "checkout", "-q", "retro-x")
        git(self.repo, "commit", "-q", "--allow-empty", "-m", "fix")
        git(self.repo, "checkout", "-q", "main")
        self.run_file(retro_started=hours(2), last_review=hours(1), retro_branch="retro-x", retro_due=False)
        self.assertEqual(self.start(), [])  # the retro's fixes are not on main yet
        self.run_file(retro_started=hours(docs_weekly.DOCS_MERGE_WAIT_HOURS + 2),
                      last_review=hours(docs_weekly.DOCS_MERGE_WAIT_HOURS + 1), retro_branch="retro-x", retro_due=False)
        self.assertEqual(len(self.start()), 1)  # waited long enough: runs anyway
        self.stamps()
        self.run_file(retro_started=hours(2), last_review=hours(1), retro_branch="retro-x", retro_due=False)
        git(self.repo, "merge", "-q", "--ff-only", "retro-x")
        self.assertEqual(len(self.start()), 1)  # merged
        self.stamps()
        git(self.repo, "branch", "-q", "-D", "retro-x")
        self.assertEqual(len(self.start()), 1)  # deleted after its merge
        self.stamps()
        self.run_file(retro_started=hours(2), last_review=hours(1), retro_branch=None, retro_due=False)
        self.assertEqual(len(self.start()), 1)  # nothing to merge

    # protects: Edge
    def test_a_broken_run_file_or_no_lead_or_no_claude_starts_nothing_and_stamps_nothing(self):
        plain = make_repo(self.tmp / "plain", lead=False)
        self.assertEqual(self.start(cwd=plain), [])
        self.assertFalse(self.state.exists())  # not even a folder for a project with no lead
        self.assertEqual(self.start(claude=None), [])  # no claude command: no stamp, a later session retries
        self.assertFalse((self.docs / "docs.json").exists())
        (self.rules / "runs").mkdir(parents=True)
        (self.rules / "runs" / f"{self.name}.json").write_text("{nope", encoding="utf-8")
        self.assertEqual(len(self.start()), 1)  # an unreadable file means no retro to wait for

    # protects: Rule
    def test_only_a_changed_file_that_counts_starts_a_run(self):
        # Rule (docs/features/tidy-the-docs-once-a-week.md): no changes or only documents changed: no run at all; the
        # run's own fixes carry the trailer and never count, else the check would start itself every week.
        base = self.commit("src/a.py")
        stamps = self.due(base)
        self.assertEqual(self.start(), [])  # nothing changed
        self.commit("docs/a.md", "plans/p.md", "ideas-evidence/e.txt", "PROGRESS.md", "BACKLOG.md", "IDEAS.md",
                    "README.md", "CLAUDE.md", "src/CLAUDE.md", ".claude/rules/r.md", "lib/claude-facts.md")
        self.assertEqual(self.start(), [])  # documents and rule text only
        self.commit("src/a.py", message="fix\n\nDocs-run: 2026-12-23")
        self.assertEqual(self.start(), [])  # the docs run's own fix
        self.assertEqual(self.read_stamps(), stamps)  # nothing stamped, so the first real change starts the run
        head = self.commit("src/мій файл.py")
        self.assertEqual(len(self.start()), 1)
        self.assertEqual((self.read_stamps()["docs_commit"], self.read_stamps()["docs_start_commit"]), (base, head))

    # protects: Edge
    def test_a_missing_or_unknown_base_commit_is_replaced_by_the_last_commit_before_the_last_run(self):
        week = docs_weekly.DOCS_DAYS * 24
        self.commit("src/old.py", age=week + 9)
        stand_in = self.commit("docs/a.md", age=week + 5)
        for unknown in (None, "e" * 40, "--all"):
            with self.subTest(unknown=unknown):
                self.due(unknown, docs_started=hours(week + 2))
                self.assertEqual(self.start(), [])  # the code changed before the last run only
        self.commit("src/new.py", age=week)
        self.due("e" * 40, docs_started=hours(week + 2))
        self.assertEqual(len(self.start()), 1)
        self.assertEqual(self.read_stamps()["docs_commit"], stand_in)

    # protects: Edge
    def test_work_merged_after_the_last_run_counts_even_when_its_commit_is_older(self):
        week = docs_weekly.DOCS_DAYS * 24
        base = self.commit("src/a.py", age=week + 9)
        worktree = self.tmp / "wt"
        git(self.repo, "worktree", "add", "-q", "-b", "task", str(worktree))
        self.commit("src/b.py", age=week + 5, repo=worktree)  # made before the last run ...
        with mock.patch.dict(os.environ, {"GIT_COMMITTER_DATE": hours(week)}):
            git(self.repo, "merge", "-q", "--ff-only", "task")  # ... and merged after it
        self.due(None, docs_started=hours(week + 2))
        self.assertEqual(len(self.start()), 1)
        self.assertEqual(self.read_stamps()["docs_commit"], base)

    # protects: Edge
    def test_a_run_by_hand_keeps_what_came_after_its_scope(self):
        head = self.commit("src/a.py")
        self.scope()
        self.commit("src/b.py")
        self.assertEqual(self.cli("done", "--project", str(self.repo))[0], 0)
        self.assertEqual(self.read_stamps()["docs_commit"], head)

    # protects: Edge
    def test_a_failed_or_slow_git_call_starts_nothing_and_stamps_nothing(self):
        base = self.commit("src/a.py")
        self.commit("src/a.py")
        stamps = self.due(base)
        real = subprocess.run
        for call in ("HEAD^{commit}", base + "^{commit}", "log"):
            for failure in ("exit", "timeout"):
                def run(argv, *args, call=call, failure=failure, **kwargs):
                    if call in argv:
                        if failure == "timeout":
                            raise subprocess.TimeoutExpired(argv, 2)
                        return subprocess.CompletedProcess(argv, 128, b"", b"fatal")
                    return real(argv, *args, **kwargs)
                with self.subTest(call=call, failure=failure), mock.patch.object(subprocess, "run", run):
                    self.assertEqual(self.start(), [])
                    self.assertEqual(self.read_stamps(), stamps)
        self.assertEqual(len(self.start()), 1)  # git works again: the next session start

    # protects: Edge
    def test_a_crashed_run_is_retried_after_a_day_with_the_same_changes(self):
        week = docs_weekly.DOCS_DAYS * 24
        base = self.commit("src/a.py", age=week + 5)
        self.commit("src/a.py", age=30)
        for first in ({"docs_done": hours(week + 1)}, {}):  # the first run after the release; the first one ever
            with self.subTest(first=first):
                self.stamps(**first)
                self.assertEqual(len(self.start()), 1)
                stamps = self.read_stamps()
                self.assertEqual(stamps["docs_commit"], base if first else "")
                self.assertEqual(self.start(), [])  # a moment later
                self.stamps(**{**stamps, "docs_started": hours(docs_weekly.DOCS_GUARD_HOURS + 1)})
                self.assertEqual(len(self.start()), 1)

    # protects: Rule
    def test_done_moves_the_start_commit_and_a_run_by_hand_takes_the_commit_of_its_worktree(self):
        started = self.commit("src/a.py")
        self.assertEqual(len(self.start()), 1)
        branched = self.commit("src/a.py")
        worktree = self.tmp / "wt"
        git(self.repo, "worktree", "add", "-q", "-b", "docs-x", str(worktree))
        self.commit("docs/a.md", repo=worktree)
        head = self.commit("src/a.py")
        for project, commit in ((worktree, started), (worktree, branched), (self.repo, head)):
            self.assertEqual(self.cli("done", "--project", str(project))[0], 0)
            self.assertEqual(self.read_stamps()["docs_commit"], commit)
            self.assertNotIn("docs_start_commit", self.read_stamps())  # a leftover would give a later run a wrong base

    # protects: Flow
    def test_scope_names_the_docs_of_the_changes_and_five_old_ones_and_done_moves_the_old_part_on(self):
        self.commit("docs/features/built.md", text="# Built\r\n\r\n## Built in\r\n- `src/app`\r\n")
        self.commit("docs/tech/text.md", text="see [it](../../src/app/my%20файл.py)\n")
        self.commit("docs/tech/other.md", text="lib/src/app/my файл.py and src/app/my файл.pyc\n")
        self.commit(*(f"docs/tech/old{n}.md" for n in range(12)))
        self.commit("docs/README.md", "docs/standards/s.md", "CLAUDE.md", "BACKLOG.md", "plans/p.md")  # no docs of scope
        base = self.commit("docs/tech/gone.md")
        self.commit("src/app/my файл.py", "docs/tech/старий опис.md")
        self.commit("src/own.py", "docs/tech/old11.md", message="fix\n\nDocs-run: 2026-12-23")
        git(self.repo, "rm", "-q", "docs/tech/gone.md")
        git(self.repo, "commit", "-q", "-m", "drop")
        self.due(base, docs_checked={"docs/tech/gone.md": "2026-01-01", "docs/tech/old0.md": "2026-01-02"})
        first = self.scope()
        self.assertEqual(first["since"], base)
        self.assertEqual(first["Changed files"], ["src/app/my файл.py"])
        docs = ["docs/features/built.md | names src/app/my файл.py", "docs/tech/text.md | names src/app/my файл.py",
                "docs/tech/старий опис.md | changed"]
        self.assertEqual(first["Docs for the changes"], docs)
        self.assertEqual(first["Old docs"], [f"docs/tech/{name}.md | never checked"
                                             for name in ("old1", "old10", "old11", "old2", "old3")])
        old = [line.split(" | ")[0] for line in first["Old docs"]]
        new = [line.split(" | ")[0] for line in docs]
        code, out, _ = self.cli("done", "--project", str(self.repo), "--checked", old[0].replace("/", "\\"), *old[1:],
                                *new, "docs/none.md")
        self.assertEqual((code, out), (0, "docs run stamped\nnot a doc of this project, skipped: docs/none.md\n"))
        self.assertEqual(sorted(self.read_stamps()["docs_checked"]),
                         sorted([*old, *new, "docs/tech/old0.md"]))  # gone.md left the record
        second = self.scope()
        self.assertEqual((second["Changed files"], second["Docs for the changes"]), ([], []))
        self.assertFalse(set(old) & {line.split(" | ")[0] for line in second["Old docs"]})
        self.cli("done", "--project", str(self.repo), "--checked",
                 *(line.split(" | ")[0] for line in second["Old docs"]))
        self.assertIn("docs/tech/old0.md | checked 2026-01-02", self.scope()["Old docs"])  # after the never checked

    # protects: Rule
    def test_scope_with_no_earlier_run_gives_only_the_old_part(self):
        # Rule: the old docs are checked bit by bit, never all at once.
        self.commit("src/a.py", *(f"docs/tech/d{n}.md" for n in range(7)))
        result = self.scope()
        self.assertEqual((result["since"], result["Changed files"], result["Docs for the changes"]),
                         ("no earlier run known", [], []))
        self.assertEqual(len(result["Old docs"]), docs_weekly.OLD_DOCS)

    # protects: Rule
    def test_no_start_env_stamps_but_does_not_spawn(self):
        with mock.patch.object(docs_weekly, "spawn") as spawn, mock.patch.object(sessions, "find_claude",
                                                                                    return_value="c"):
            docs_weekly.hook_start({"cwd": str(self.repo), "session_id": "s", "session_title": "M: x"})  # env set by setUp
        spawn.assert_not_called()
        self.assertIn("docs_started", self.read_stamps())

    # protects: Flow
    def test_items_lists_the_docs_items_and_done_stamps_the_end(self):
        (self.docs / "docs-items").mkdir(parents=True)
        (self.docs / "docs-items" / "stale-epic.md").write_text("# stale epic\n- status: open\n", encoding="utf-8")
        (self.docs / "docs-items" / "product-rule.md").write_text("# product rule\n- status: owner\n", encoding="utf-8")
        (self.docs / "docs-items" / "no-status.md").write_text("# nothing\n", encoding="utf-8")
        code, out, _ = self.cli("items", "--project", str(self.repo))
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[0], str(self.docs))
        self.assertTrue(out.rstrip().endswith(
            "## Docs items\nno-status | ? | problem: status must be one of owner, open, fixed, rejected\n"
            "product-rule | owner\nstale-epic | open"))
        self.assertEqual(self.cli("done", "--project", str(self.repo))[:2], (0, "docs run stamped\n"))
        self.assertIsNotNone(docs_weekly.parse_time(self.read_stamps()["docs_done"]))
        plain = make_repo(self.tmp / "plain", lead=False)
        for command in ("items", "done"):
            self.assertEqual(self.cli(command, "--project", str(plain))[0], 2)  # not a project with a lead

    def item(self, key, *lines):
        (self.docs / "docs-items").mkdir(parents=True, exist_ok=True)
        (self.docs / "docs-items" / f"{key}.md").write_text("# x\n" + "".join(f"{line}\n" for line in lines),
                                                             encoding="utf-8")

    # protects: Rule
    def test_items_show_waiting_mark_old_unclosed_items_and_report_a_free_text_status(self):
        # Rule: docs items waited weeks with nothing raising them again (docs/features/tidy-the-docs-once-a-week.md):
        # the weekly run's ГОТОВО lists unclosed items first seen over 7 days ago, with their `waiting:` reason.
        today = datetime.date.today()
        old, recent = (today - datetime.timedelta(days=8)).isoformat(), (today - datetime.timedelta(days=7)).isoformat()
        self.item("parked", "- status: owner", f"- seen: {today} | a", f"- seen: {old} | b",
                  "- waiting: 2026-12-01 | owner question in PROGRESS.md")
        self.item("fresh", "- status: open", f"- seen: {recent} | a")
        self.item("done", "- status: fixed", f"- seen: {old} | a")
        self.item("free", "- status: rejected - not this session's file (main checkout)", f"- seen: {old} | a")
        code, out, _ = self.cli("items", "--project", str(self.repo))
        self.assertEqual(code, 0)
        lines = out.splitlines()
        self.assertIn("done | fixed", lines)
        self.assertIn("fresh | open", lines)
        self.assertIn(f"parked | owner | waiting: 2026-12-01 | owner question in PROGRESS.md | old: first seen {old}",
                      lines)
        self.assertIn(f"free | rejected - not this session's file (main checkout) | old: first seen {old} | problem: "
                      "status must be one of owner, open, fixed, rejected", lines)
        self.assertEqual(lines[-1], "Old items (not fixed or rejected, first seen over 7 days ago): free, parked")

    # protects: Rule
    def test_items_task_blocks_the_merge_while_a_listed_item_is_not_closed(self):
        # Rule: the Lead's merge check of `M: Docs <date>` refuses while an item its task file lists is still open
        # (docs/features/tidy-the-docs-once-a-week.md: the Manager sets `status:` when done).
        self.item("a", "- status: fixed")
        self.item("b", "- status: open")
        self.item("c", "- status: rejected")
        task = self.tmp / "task.md"
        task.write_text(f"Fix these:\n- {self.docs / 'docs-items' / 'a.md'}: set `status:` when done\n"
                        "- docs-items/b.md\n- docs-items/gone.md\n", encoding="utf-8")
        code, out, _ = self.cli("items", "--project", str(self.repo), "--task", str(task))
        self.assertEqual(code, 3)
        self.assertEqual(out.splitlines(), ["a | fixed", "b | open", "gone | missing",
                                            "not closed (set `status:` to fixed or rejected before the merge): b, gone"])
        task.write_text("- docs-items/a.md\n- docs-items/c.md\n", encoding="utf-8")
        self.assertEqual(self.cli("items", "--project", str(self.repo), "--task", str(task))[:2],
                         (0, "a | fixed\nc | rejected\nall items closed\n"))
        task.write_text("no items here\n", encoding="utf-8")
        self.assertEqual(self.cli("items", "--project", str(self.repo), "--task", str(task))[0], 2)
        self.assertEqual(self.cli("items", "--project", str(self.repo), "--task", str(self.tmp / "none.md"))[0], 2)

    # protects: Flow
    def test_the_docs_stamps_and_items_of_the_old_retro_folder_are_copied_once_and_stay(self):
        old = self.tmp / "old-retro"
        (old / self.name / "docs-items").mkdir(parents=True)
        (old / self.name / "state.json").write_text(
            json.dumps({"docs_done": hours(3), "docs_started": hours(4), "lead_session": "x"}), encoding="utf-8")
        (old / self.name / "docs-items" / "k.md").write_text("- status: owner\n", encoding="utf-8")
        with mock.patch.dict(os.environ, {docs_weekly.OLD_RETRO_ENV: str(old)}):
            self.assertEqual(self.start(), [])  # ran 3 hours ago, in the old folder: not due
            self.assertEqual(sorted(self.read_stamps()), ["docs_done", "docs_started"])  # no `lead_session`, no other key
            self.assertEqual((self.docs / "docs-items" / "k.md").read_text(encoding="utf-8"), "- status: owner\n")
            self.cli("done", "--project", str(self.repo))
            (old / self.name / "docs-items" / "k.md").write_text("- status: fixed\n", encoding="utf-8")
            self.cli("items", "--project", str(self.repo))
        self.assertEqual((self.docs / "docs-items" / "k.md").read_text(encoding="utf-8"), "- status: owner\n")  # not again
        self.assertIn("- status: fixed", (old / self.name / "docs-items" / "k.md").read_text(encoding="utf-8"))

    # protects: Edge
    def test_the_hook_script_exits_0_with_no_output_on_bad_input_and_starts_the_session_in_a_project_with_a_lead(self):
        fake = self.tmp / "bin"
        fake.mkdir()
        name = "claude.cmd" if os.name == "nt" else "claude"
        (fake / name).write_text("@exit 0\n" if os.name == "nt" else "#!/bin/sh\nexit 0\n", encoding="utf-8")
        (fake / name).chmod(0o755)
        env = {**os.environ, "PATH": str(fake) + os.pathsep + os.environ.get("PATH", "")}
        script = PLUGIN / "hooks" / "docs-start.py"
        payload = json.dumps({"cwd": str(self.repo), "session_id": "s-9", "session_title": "M: x"}).encode()
        for data in (b"not json", b"", b"[1]", b"\xff\xfe", b"{}", payload):
            result = subprocess.run([sys.executable, str(script)], input=data, env=env, capture_output=True)
            self.assertEqual((result.returncode, result.stdout), (0, b""), data)
        self.assertIn("docs_started", self.read_stamps())  # DEV_KIT_DOCS_NO_START=1: stamped, no session started


if __name__ == "__main__":
    unittest.main()
