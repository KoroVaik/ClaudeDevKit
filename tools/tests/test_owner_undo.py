import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_fixes import TODAY, FixLoopFixture, fixes, git  # noqa: E402

LINES = [f"line {number}" for number in range(1, 31)]


def text_with(**changed):
    """LINES with `l<number>="new text"` in place of some."""
    return "\n".join(changed.get(f"l{number}", line) for number, line in enumerate(LINES, 1)) + "\n"


def out_of_git(folder, *args):
    return subprocess.run(["git", *args], cwd=folder, capture_output=True, text=True).stdout.strip()


class OwnerUndoTests(FixLoopFixture):
    def setUp(self):
        super().setUp()
        self.work = self.enter_worktree()
        self.commit("CLAUDE.md", text_with(), "base", repo=self.work)

    def edit(self, text, *flags, more=()):
        """One recorded rule edit; its item key."""
        for rel in more:
            path = self.work / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("other\n", encoding="utf-8")
            git(self.work, "add", rel)
        commit = self.commit("CLAUDE.md", text, "rule", repo=self.work)
        self.project_cmd("change", "--file", "CLAUDE.md", "--commit", commit, "--change", "Відповіді коротші",
                         "--why", "забагато тексту", *flags)
        return f"edit-{TODAY}-{commit[:7]}"

    def rule(self):
        return (self.work / "CLAUDE.md").read_text(encoding="utf-8")

    # protects: Flow
    def test_the_undo_takes_out_only_that_edit_and_keeps_a_later_edit_of_the_same_file(self):
        key = self.edit(text_with(l3="at most 5 sentences"), "--asked", more=("app.py", "releases.json"))
        self.commit("CLAUDE.md", text_with(l3="at most 5 sentences", l25="a later rule"), "later", repo=self.work)
        diff = self.run_cmd("revert", "--item", key, "--owner", "--dry-run")
        self.assertIn("-at most 5 sentences", diff)
        self.assertEqual(self.status(key), "fixed")
        out = self.run_cmd("revert", "--item", key, "--owner")
        self.assertEqual(self.rule(), text_with(l25="a later rule"))
        self.assertTrue((self.work / "app.py").exists())
        self.assertIn("app.py", out)  # the rest of the commit is named, not undone
        self.assertEqual(self.status(key), "rejected")
        self.assertEqual(self.done_list()[-1]["text"], "Повернуто на твоє прохання: Відповіді коротші")
        self.assertNotIn("second try", self.project_cmd("due"))
        self.assertEqual(out_of_git(self.work, "log", "-1", "--format=%s"), f"rule-undo: repo/{key}")
        self.assertEqual(self.code("revert", "--item", key, "--owner")[0], 1)  # a second «поверни» does not put it back

    # protects: Flow
    def test_a_conflict_changes_nothing_and_an_undo_made_by_hand_is_recorded(self):
        key = self.edit(text_with(l3="at most 5 sentences"))
        later = text_with(l3="at most 5 short sentences, never a list")
        self.commit("CLAUDE.md", later, "later", repo=self.work)
        code, _, err = self.code("revert", "--item", key, "--owner")
        self.assertEqual(code, 4)
        self.assertIn("conflict", err)
        self.assertEqual(self.rule(), later)
        self.assertEqual(out_of_git(self.work, "status", "--porcelain"), "")
        self.assertEqual(self.status(key), "fixed")
        by_hand = self.commit("CLAUDE.md", text_with(l3="never a list"), f"rule-undo: repo/{key}", repo=self.work)
        self.run_cmd("revert", "--item", key, "--owner", "--commit", by_hand)
        self.assertEqual(self.status(key), "rejected")
        self.assertEqual(self.rule(), text_with(l3="never a list"))

    # protects: Rule
    def test_an_uncommitted_change_in_the_file_is_never_touched(self):
        key = self.edit(text_with(l3="new"))
        (self.work / "CLAUDE.md").write_text(text_with(l3="new", l9="mine"), encoding="utf-8")
        self.assertEqual(self.code("revert", "--item", key, "--owner")[0], 1)
        self.assertEqual(self.rule(), text_with(l3="new", l9="mine"))

    # protects: Rule
    def test_a_rule_file_the_edit_added_is_removed_and_one_it_deleted_comes_back(self):
        git(self.work, "rm", "-q", "CLAUDE.md")
        git(self.work, "commit", "-q", "-m", "gone")
        key = self.edit("new\n")
        self.run_cmd("revert", "--item", key, "--owner")
        self.assertFalse((self.work / "CLAUDE.md").exists())
        self.commit("CLAUDE.md", "old\n", repo=self.work)
        git(self.work, "rm", "-q", "CLAUDE.md")
        git(self.work, "commit", "-q", "-m", "drop the rule")
        head = out_of_git(self.work, "rev-parse", "HEAD")
        self.item("dropped", f"# x\n- status: fixed\n- fix: {TODAY} | repo | {head} | CLAUDE.md | session edit\n")
        self.run_cmd("revert", "--item", "dropped", "--owner")
        self.assertEqual(self.rule(), "old\n")

    # Bug - git named only the new path of a renamed file, so the undo deleted the whole rule file
    def test_an_edit_that_renamed_its_file_gives_the_old_file_back(self):
        git(self.work, "mv", "CLAUDE.md", "AGENTS.md")
        commit = self.commit("AGENTS.md", text_with(l3="new"), "rename", repo=self.work)
        self.item("renamed", f"# x\n- status: fixed\n- fix: {TODAY} | repo | {commit} | AGENTS.md | session edit\n")
        self.run_cmd("revert", "--item", "renamed", "--owner")
        self.assertEqual(self.rule(), text_with())
        self.assertFalse((self.work / "AGENTS.md").exists())

    # Bug - an undo in a branch without the edit said «gone», and the rule came into force later
    def test_an_edit_that_is_not_in_the_branch_is_refused_and_not_recorded(self):
        key = self.edit(text_with(l3="new"))
        git(self.work, "checkout", "-q", "-b", "older", "HEAD^")
        code, _, err = self.code("revert", "--item", key, "--owner")
        self.assertEqual((code, self.status(key)), (1, "fixed"))
        self.assertIn("not in the current branch", err)

    # Bug - a rule a later commit moved was reported as gone while it still stood
    def test_a_rule_moved_since_is_a_conflict_also_into_another_file(self):
        rule = "line 3\nnever more than five sentences"
        key = self.edit(text_with(l3=rule))
        self.commit("CLAUDE.md", text_with(l20="line 20\nnever more than five sentences"), "move", repo=self.work)
        code, _, err = self.code("revert", "--item", key, "--owner")
        self.assertEqual((code, self.status(key)), (4, "fixed"))
        self.assertIn("still stands in: CLAUDE.md", err)
        self.commit("CLAUDE.md", text_with(), "out", repo=self.work)
        self.commit("docs/style.md", "never more than five sentences\n", "in", repo=self.work)
        self.assertIn("still stands in: docs/style.md", self.code("revert", "--item", key, "--owner")[2])
        self.assertEqual(out_of_git(self.work, "status", "--porcelain"), "")

    # Bug - with a file of the same name in two plugins the undo took the first one, whatever set the item was of
    def test_files_of_the_same_name_are_undone_each_under_its_own_set(self):
        both = {name: f"plugins/{name}/slots.md" for name in ("a-kit", "b-kit")}
        for rel in both.values():
            self.commit(rel, "old\n", repo=self.work)
        for rel in both.values():
            (self.work / rel).write_text("new text\n", encoding="utf-8")
        git(self.work, "commit", "-q", "-am", "both")
        head = out_of_git(self.work, "rev-parse", "HEAD")

        def texts():
            return [(self.work / rel).read_text(encoding="utf-8") for rel in both.values()]
        fix = f"# x\n- status: fixed\n- fix: {TODAY} | b-kit | {head} | slots.md | session edit\n"
        self.item("one", fix, "b-kit")
        self.run_cmd("revert", "--item", "one", "--owner")
        self.assertEqual(texts(), ["new text\n", "old\n"])
        self.item("odd", fix, "c-kit")
        self.assertIn("by hand", self.code("revert", "--item", "odd", "--owner")[2])
        git(self.work, "reset", "-q", "--hard", head)
        for name in both:
            self.item("two", fix, name)
        self.run_cmd("revert", "--item", "two", "--set", "a-kit", "--owner")
        self.assertEqual(texts(), ["old\n", "old\n"])

    # protects: Flow
    def test_the_list_names_the_key_of_a_session_edit_until_it_is_undone(self):
        key = self.edit(text_with(l3="new"), "--asked")
        self.assertIn(f"Відповіді коротші ({key}, session edit)", self.run_cmd("list"))
        self.run_cmd("revert", "--item", key, "--owner")
        self.assertNotIn("session edit", self.run_cmd("list"))

    # protects: Rule
    def test_an_edit_in_two_sets_is_undone_in_both(self):
        key = self.edit(text_with(l3="new"))
        item = fixes.Item(self.set_folder("repo") / "items" / f"{key}.md", "repo")
        self.item(key, item.path.read_text(encoding="utf-8"), "other")
        self.run_cmd("revert", "--item", key, "--set", "repo", "--owner")
        self.assertEqual([self.status(key), self.status(key, "other")], ["rejected", "rejected"])


if __name__ == "__main__":
    unittest.main()
