import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "plugins" / "dev-kit" / "scripts"
SHIM = REPO / "plugins" / "dev-kit" / "bin" / "dev-kit-check-docs"
sys.path.insert(0, str(SCRIPTS))
import check_docs  # noqa: E402

HAS_GIT = shutil.which("git") is not None

PROFILE = """## documentation

| Setting | Value |
|---|---|
| scan | `src: .py` |
| code-root | `src 2` |
| area-alias | `pkg. -> src/pkg.` |
"""

FEATURE = """# Feature F

Epic: [E](../epics/e.md)

## Purpose

p

## Rules

r

## Acceptance criteria

a

## Built in

- `src/app.py`
"""

BASE = {
    "docs/product.md": "# Product\n\nПоточна ціль:\n\n## Epics\n\n- [E](epics/e.md)\n",
    "docs/epics/e.md": "# E\n\nPart of the [product](../product.md).\n\n## Features\n\n- [F](../features/f.md)\n",
    "docs/features/f.md": FEATURE,
    "docs/tech/map.md": "# Map\n\n- `src/` the code ([T](t.md)).\n",
    "docs/tech/t.md": "# T\n\nTech file for `src/app.py`.\n",
    "docs/standards/s.md": "# S\n\nStandard.\n",
    "docs/README.md": "# Index\n\n- [product](product.md)\n",
    "src/app.py": "x = 1\n",
    "src/sub/x.py": "y = 1\n",
    ".claude/dev-kit.md": PROFILE,
}


def feature(name="F", epic="[E](../epics/e.md)", sections=("Purpose", "Rules", "Acceptance criteria", "Built in"), built="- `src/app.py`", extra=""):
    lines = [f"# Feature {name}", ""]
    if epic is not None:
        lines += [f"Epic: {epic}", ""]
    for section in sections:
        lines += [f"## {section}", ""]
        lines += [built if section == "Built in" else "text", ""]
    return "\n".join(lines) + extra


class DocsTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "proj"
        for rel, text in BASE.items():
            self.write(rel, text)

    def write(self, rel, text, newline="\n", encoding="utf-8"):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.replace("\n", newline).encode(encoding))

    def append(self, rel, text):
        with open(self.root / rel, "ab") as handle:
            handle.write(text.encode("utf-8"))

    def run_main(self, *args):
        out = io.StringIO()
        err = io.StringIO()
        with redirect_stderr(err):
            code = check_docs.main(["--root", str(self.root), *args], out=out)
        return code, out.getvalue().splitlines(), err.getvalue()

    def check(self, *args):
        code, lines, _ = self.run_main(*args)
        return code, lines

    def errors(self, rule=None):
        """Error lines of the full check, optionally of one rule."""
        _, lines = self.check()
        found = [line for line in lines if ": error [" in line]
        return [line for line in found if f"[{rule}]" in line] if rule else found

    def assertHasError(self, rule, text, file=None):
        found = self.errors(rule)
        match = [line for line in found if text in line and (file is None or line.startswith(file + ":"))]
        self.assertTrue(match, f"no [{rule}] error with '{text}' in {found}")

    def assertNoErrors(self):
        self.assertEqual([], self.errors())

    def git(self, *args):
        subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *args],
            cwd=self.root, check=True, capture_output=True,
        )

    def init_git(self):
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "base")


class CleanTests(DocsTestCase):
    def test_clean_fixture_has_no_errors_and_exits_zero(self):
        code, lines = self.check()
        self.assertEqual(0, code)
        self.assertEqual(["docs check: 0 errors, 0 warnings"], lines)

    def test_exit_code_is_one_when_there_is_an_error(self):
        self.append("docs/README.md", "[x](nope.md)\n")
        code, lines = self.check()
        self.assertEqual(1, code)
        self.assertEqual("docs check: 1 errors (link=1), 0 warnings", lines[-1])

    def test_summary_lists_rules_in_alphabetical_order_with_counts(self):
        self.append("docs/README.md", "[x](nope.md) [y](nope2.md) docs/ghost.md\n")
        _, lines = self.check()
        self.assertEqual("docs check: 3 errors (docs-path=1, link=2), 0 warnings", lines[-1])

    def test_missing_docs_folder_is_not_a_crash(self):
        shutil.rmtree(self.root / "docs")
        code, lines = self.check()
        self.assertEqual((0, ["docs check: 0 errors, 0 warnings"]), (code, lines))


class LinkTests(DocsTestCase):
    def test_missing_link_target(self):
        self.append("docs/README.md", "[x](nope.md)\n")
        self.assertHasError("link", "link target does not exist: nope.md", "docs/README.md")

    def test_error_line_number(self):
        self.append("docs/README.md", "\n\n[x](nope.md)\n")
        self.assertIn("docs/README.md:6: error [link] link target does not exist: nope.md", self.errors())

    def test_existing_targets_pass(self):
        self.append("docs/README.md", "[a](product.md) [b](features/) [c](/docs/product.md) [d](product.md#product)\n")
        self.assertNoErrors()

    def test_angle_brackets_title_and_reference_style(self):
        self.append("docs/README.md", '[a](<no such.md>) [b](nope.md "title")\n\n[ref]: nope2.md\n')
        found = self.errors("link")
        self.assertEqual(3, len(found), found)

    def test_external_and_scheme_links_are_ignored(self):
        self.append("docs/README.md", "[a](https://x.y/z) [b](mailto:a@b.c) [c](//host/x) [d](C:/nope) [e](#)\n")
        self.assertNoErrors()

    def test_query_is_cut_and_percent_escapes_are_decoded(self):
        self.write("docs/with space.md", "# W\n")
        self.append("docs/README.md", "[a](product.md?x=1) [b](with%20space.md) [c](gone%20x.md)\n")
        found = self.errors("link")
        self.assertEqual(1, len(found), found)
        self.assertIn("gone%20x.md", found[0])

    def test_inline_code_and_fenced_code_are_ignored(self):
        self.append("docs/README.md", "`[a](nope.md)`\n\n```\n[b](nope.md)\n```\n\n~~~\n[c](nope.md)\n~~~\n")
        self.assertNoErrors()

    def test_longer_fence_closes_only_with_a_fence_at_least_as_long(self):
        self.append("docs/README.md", "````\n```\n[a](nope.md)\n```\n[b](nope2.md)\n````\n[c](nope3.md)\n")
        found = self.errors("link")
        self.assertEqual(1, len(found), found)
        self.assertIn("nope3.md", found[0])

    def test_nested_brackets_and_images(self):
        self.append("docs/README.md", "[a [b] c](nope.md) [![i](x.png)](nope2.md) ![p](nope3.png)\n")
        self.assertEqual(3, len(self.errors("link")))

    def test_links_are_checked_in_root_md_and_claude_and_scan_folders(self):
        self.write("ROOT.md", "[a](nope.md)\n")
        self.write(".claude/x.md", "[b](nope.md)\n")
        self.write("src/doc.md", "[c](nope.md)\n")
        self.write("other/doc.md", "[d](nope.md)\n")
        files = sorted(line.split(":")[0] for line in self.errors("link"))
        self.assertEqual(["ROOT.md"], files)

    def test_scan_setting_adds_a_folder_and_extensions(self):
        self.write(".claude/dev-kit.md", PROFILE + "| scan | `.claude: .md` |\n| scan | `src: .py .md` |\n")
        self.write("ROOT.md", "[a](nope.md)\n")
        self.write(".claude/x.md", "[b](nope.md)\n")
        self.write("src/doc.md", "[c](nope.md)\n")
        files = sorted(line.split(":")[0] for line in self.errors("link"))
        self.assertEqual([".claude/x.md", "ROOT.md", "src/doc.md"], files)

    # protects: Edge
    def test_scan_setting_names_one_file(self):
        # Edge: only the named file is read, not its neighbour; one a folder row or the root scan already covers is
        # reported once; a missing one is passed over like a missing folder
        self.write("lib/doc.md", "[a](nope.md)\n")
        self.write("lib/other.md", "[b](nope.md)\n")
        self.write("ROOT.md", "[c](nope.md)\n")
        self.assertEqual(["ROOT.md"], [line.split(":")[0] for line in self.errors("link")])
        rows = "| scan | `lib/doc.md` |\n| scan | `ROOT.md` |\n| scan | `lib/gone.md` |\n| scan | `gone: .md` |\n"
        self.write(".claude/dev-kit.md", PROFILE + rows)
        self.assertEqual(["lib/doc.md", "ROOT.md"], [line.split(":")[0] for line in self.errors()])
        self.write(".claude/dev-kit.md", PROFILE + rows + "| scan | `lib: .md` |\n")
        self.assertEqual(["lib/doc.md", "lib/other.md", "ROOT.md"], [line.split(":")[0] for line in self.errors()])

    def test_skip_dirs_and_skills_lock(self):
        self.write(".claude/dev-kit.md", PROFILE + "| scan | `.claude: .md` |\n")
        self.write("docs/node_modules/a.md", "[a](nope.md)\n")
        self.write("docs/bin/a.md", "[a](nope.md)\n")
        self.write("docs/data/a.md", "[a](nope.md)\n")
        self.write(".claude/skills/third/SKILL.md", "[a](nope.md)\n")
        self.write(".claude/skills/own/SKILL.md", "[a](nope.md)\n")
        self.write("skills-lock.json", '{"skills": {"third": {}}}')
        files = sorted(line.split(":")[0] for line in self.errors("link"))
        self.assertEqual([".claude/skills/own/SKILL.md", "docs/data/a.md"], files)
        self.write(".claude/dev-kit.md", PROFILE + "| scan | `.claude: .md` |\n| skip-dirs | `data` |\n| skills-lock | `none` |\n")
        files = sorted(line.split(":")[0] for line in self.errors("link"))
        self.assertEqual([".claude/skills/own/SKILL.md", ".claude/skills/third/SKILL.md"], files)


@unittest.skipUnless(HAS_GIT, "git is not installed")
class GitIgnoreTests(DocsTestCase):
    def test_ignored_docs_file_is_not_checked_and_tracked_one_is(self):
        # Flow: a local untracked draft listed in .gitignore must not produce errors
        self.write(".gitignore", "docs/plan.md\n")
        self.write("docs/plan.md", "[a](nope.md)\n")
        self.write("docs/README.md", "# Index\n\n[b](nope.md)\n")
        self.init_git()
        files = sorted(line.split(":")[0] for line in self.errors("link"))
        self.assertEqual(["docs/README.md"], files)

    def test_without_a_git_repo_the_ignore_file_changes_nothing(self):
        # Edge: not a git repository, so nothing is dropped
        self.write(".gitignore", "docs/plan.md\n")
        self.write("docs/plan.md", "[a](nope.md)\n")
        files = sorted(line.split(":")[0] for line in self.errors("link"))
        self.assertEqual(["docs/plan.md"], files)


@unittest.skipUnless(HAS_GIT, "git is not installed")
class FreshWorktreeTests(DocsTestCase):
    def setUp(self):
        super().setUp()
        self.write(".gitignore", "data/\n*.gen\n")
        self.append("docs/README.md", "\n[db](../data/app.db) [out](../data/) docs/x.gen docs/*.gen\n")

    def worktree(self):
        tree = Path(self.tmp.name) / "tree"
        self.git("worktree", "add", "-q", str(tree), "-b", "t")
        self.main, self.root = self.root, tree

    # protects: Bug
    def test_ignored_paths_of_the_main_checkout_are_no_errors_in_a_fresh_worktree(self):
        # Zhratva, 2026-12-17: a fresh worktree lacks gitignored files, so the pre-commit check refused every commit.
        for rel in ("data/app.db", "docs/x.gen"):
            self.write(rel, "x")
        self.init_git()
        self.assertNoErrors()
        self.worktree()
        self.assertFalse((self.root / "data").exists())
        self.assertNoErrors()

    # protects: Rule
    def test_a_path_missing_in_main_too_or_not_ignored_stays_an_error_in_a_worktree(self):
        self.init_git()
        self.worktree()
        (self.main / "docs" / "untracked.md").write_text("x", encoding="utf-8")  # in main only, but not ignored
        self.append("docs/README.md", "[u](untracked.md)\n")
        other = self.main / ".claude" / "worktrees" / "w" / "src"  # another worktree's copy is not a file of main
        other.mkdir(parents=True)
        (other / "gone.py").write_text("x", encoding="utf-8")
        (self.main / ".git" / "info" / "exclude").write_text(".claude/worktrees/\n", encoding="utf-8")
        self.assertFalse(check_docs.Checker(str(self.root)).glob_exists("**/gone.py"))
        self.assertEqual(3, len(self.errors("link")), self.errors())
        self.assertEqual(2, len(self.errors("docs-path")), self.errors())


class AnchorTests(DocsTestCase):
    def setUp(self):
        super().setUp()
        self.write("docs/target.md", "# Target\n\n## Тест Заголовок\n\n## Same\n\n## Same\n\n## Closed ##\n\n"
                   "## A `code` and *emph* and <b>html</b> [link](x.md)\n\n## What's (new)? - yes\n\n```\n## Fenced\n```\n")

    def anchor_errors(self, links):
        self.append("docs/README.md", links + "\n")
        return self.errors("anchor")

    def test_missing_anchor(self):
        found = self.anchor_errors("[a](target.md#nothing)")
        self.assertEqual(["docs/README.md:4: error [anchor] anchor #nothing not found in docs/target.md"], found)

    def test_unicode_slug_plain_upper_case_and_encoded(self):
        found = self.anchor_errors(
            "[a](target.md#тест-заголовок) [b](target.md#ТЕСТ-ЗАГОЛОВОК) "
            "[c](target.md#%D1%82%D0%B5%D1%81%D1%82-%D0%B7%D0%B0%D0%B3%D0%BE%D0%BB%D0%BE%D0%B2%D0%BE%D0%BA)"
        )
        self.assertEqual([], found)

    def test_duplicate_headings_get_numbered_slugs(self):
        found = self.anchor_errors("[a](target.md#same) [b](target.md#same-1) [c](target.md#same-2)")
        self.assertEqual(1, len(found))
        self.assertIn("#same-2", found[0])

    def test_closing_hashes_markup_and_punctuation_are_dropped(self):
        found = self.anchor_errors(
            "[a](target.md#closed) [b](target.md#a-code-and-emph-and-html-link) [c](target.md#whats-new---yes)"
        )
        self.assertEqual([], found)

    def test_heading_in_fenced_code_is_not_an_anchor(self):
        self.assertEqual(1, len(self.anchor_errors("[a](target.md#fenced)")))

    def test_self_anchor(self):
        found = self.anchor_errors("[a](#index) [b](#nothing)")
        self.assertEqual(1, len(found))
        self.assertIn("#nothing", found[0])

    def test_anchor_into_a_non_markdown_file_is_not_checked(self):
        self.assertEqual([], self.anchor_errors("[a](../src/app.py#L1)"))

    def test_missing_file_wins_over_anchor(self):
        before = len(self.errors("link"))
        self.append("docs/README.md", "[a](gone.md#x)\n")
        self.assertEqual(before + 1, len(self.errors("link")))
        self.assertEqual(0, len(self.errors("anchor")))

    def test_slug_function(self):
        self.assertEqual("пам'ять".replace("'", ""), check_docs.slug_of("Пам'ять"))
        self.assertEqual("under_score-dash", check_docs.slug_of("under_score dash"))
        self.assertEqual("-emoji-heading", check_docs.slug_of("😀 Emoji heading"))


class DocsPathTests(DocsTestCase):
    def mention(self, text, rel="docs/README.md"):
        self.append(rel, text + "\n")
        return self.errors("docs-path")

    def test_missing_docs_path(self):
        found = self.mention("See docs/features/ghost.md for details.")
        self.assertEqual(["docs/README.md:4: error [docs-path] path does not exist: docs/features/ghost.md"], found)

    def test_existing_paths_globs_and_folders_pass(self):
        self.assertEqual([], self.mention("docs/features/f.md docs/standards/ docs/**/*.md docs/tech/map.md#map"))

    def test_glob_that_matches_nothing(self):
        found = self.mention("docs/nothing-*.md")
        self.assertIn("pattern matches nothing: docs/nothing-*.md", found[0])

    def test_anchor_in_path_mention(self):
        found = self.mention("docs/features/f.md#bad-anchor")
        self.assertIn("anchor #bad-anchor not found in docs/features/f.md", found[0])

    def test_trailing_punctuation_is_cut(self):
        found = self.mention("(docs/features/ghost.md), docs/features/ghost2.md.")
        self.assertEqual(2, len(found))
        self.assertTrue(any(line.endswith("docs/features/ghost.md") for line in found), found)
        self.assertTrue(any(line.endswith("docs/features/ghost2.md") for line in found), found)

    def test_date_placeholder_cuts_the_path(self):
        found = self.mention("docs/findings/YYYY-MM-DD.md")
        self.assertIn("path does not exist: docs/findings", found[0])

    def test_link_target_is_not_read_again_as_a_mention(self):
        self.append("docs/README.md", "[docs/features/ghost.md](product.md)\n[x](docs/ghost.md)\n")
        self.assertEqual(1, len(self.errors("link")))
        self.assertEqual(1, len(self.errors("docs-path")))

    def test_not_a_mention_when_part_of_a_longer_path_or_url(self):
        self.assertEqual([], self.mention("https://example.com/docs/ghost.md and mydocs/ghost.md and ./docs-ghost/x"))

    def test_code_files_are_scanned_and_are_not_fence_masked(self):
        self.write("src/note.py", "# docs/tech/ghost.md\n```\ndocs/tech/ghost2.md\n```\n")
        found = self.errors("docs-path")
        self.assertEqual(["src/note.py:1", "src/note.py:3"], sorted(line.split(": ")[0] for line in found))

    def test_fenced_code_and_inline_code_in_markdown(self):
        self.append("docs/README.md", "```\ndocs/ghost.md\n```\n")
        self.assertEqual(0, len(self.errors("docs-path")))
        self.append("docs/README.md", "`docs/ghost.md`\n")
        self.assertEqual(1, len(self.errors("docs-path")))

    def test_changelog_and_marker_files_skip_the_mention_rule_only(self):
        self.write("CHANGELOG.md", "docs/ghost.md [x](nope.md)\n")
        self.write("plans/p.md", "<!-- docs-check: no-path-mentions -->\ndocs/ghost.md [x](nope.md)\n")
        self.assertEqual(0, len(self.errors("docs-path")))
        self.assertEqual(1, len(self.errors("link")))

    def test_marker_does_not_apply_to_code_files(self):
        self.write("src/n.py", "# <!-- docs-check: no-path-mentions -->\n# docs/ghost.md\n")
        self.assertEqual(1, len(self.errors("docs-path")))

    def test_same_path_twice_in_one_line_counts_once(self):
        self.assertEqual(1, len(self.mention("docs/ghost.md and docs/ghost.md")))


class StructureTests(DocsTestCase):
    def test_epic_not_listed_in_product(self):
        self.write("docs/epics/orphan.md", "# Orphan\n")
        self.assertHasError("epic-listed", "epic is not linked from docs/product.md", "docs/epics/orphan.md")

    def test_feature_not_linked_from_any_epic(self):
        self.write("docs/features/g.md", feature("G"))
        self.assertHasError("feature-epic-link", "feature is not linked from any epic", "docs/features/g.md")

    def test_feature_linked_from_two_epics(self):
        self.write("docs/epics/e2.md", "# E2\n\n- [F](../features/f.md)\n")
        self.append("docs/product.md", "- [E2](epics/e2.md)\n")
        self.assertHasError(
            "feature-epic-link", "feature is linked from 2 epics, expected one: docs/epics/e.md, docs/epics/e2.md",
            "docs/features/f.md",
        )

    def test_feature_linked_twice_from_one_epic_is_fine(self):
        self.append("docs/epics/e.md", "- [F again](../features/f.md#purpose)\n")
        self.assertNoErrors()

    def test_missing_epic_line(self):
        self.write("docs/features/f.md", feature(epic=None))
        self.assertHasError("feature-epic-line", 'missing the "Epic:" line', "docs/features/f.md")

    def test_epic_line_without_link(self):
        self.write("docs/features/f.md", feature(epic="no link here"))
        self.assertHasError("feature-epic-line", 'the "Epic:" line has no link to an epic')

    def test_epic_line_pointing_outside_epics_folder(self):
        self.write("docs/features/f.md", feature(epic="[P](../product.md)"))
        self.assertHasError("feature-epic-line", 'the "Epic:" link does not point to a file in docs/epics')

    def test_epic_line_pointing_to_a_missing_epic(self):
        self.write("docs/features/f.md", feature(epic="[M](../epics/missing.md)"))
        self.assertHasError("feature-epic-line", "the \"Epic:\" link points to a missing epic: docs/epics/missing.md")

    def test_epic_line_inside_fenced_code_does_not_count(self):
        self.write("docs/features/f.md", feature(epic=None, extra="\n```\nEpic: [E](../epics/e.md)\n```\n"))
        self.assertHasError("feature-epic-line", 'missing the "Epic:" line')

    def test_missing_sections(self):
        self.write("docs/features/f.md", feature(sections=("Purpose",)))
        found = self.errors("feature-sections")
        self.assertEqual(
            ['docs/features/f.md:1: error [feature-sections] missing the section "## Rules"',
             'docs/features/f.md:1: error [feature-sections] missing the section "## Acceptance criteria"',
             'docs/features/f.md:1: error [feature-sections] missing the section "## Built in"'],
            sorted(found, key=lambda x: ("Rules" not in x, "Acceptance" not in x)),
        )

    def test_section_names_are_case_sensitive_h2_only_and_allow_closing_hashes(self):
        text = feature(sections=()).rstrip("\n") + (
            "\n\n## purpose\n\n### Rules\n\n## Acceptance criteria ##\n\n## Built in\n\n- `src/app.py`\n"
        )
        self.write("docs/features/f.md", text)
        found = sorted(line.split("missing the section ")[1] for line in self.errors("feature-sections"))
        self.assertEqual(['"## Purpose"', '"## Rules"'], found)

    def test_title_falls_back_to_file_name(self):
        self.write("docs/features/f.md", feature().replace("# Feature F", "No title"))
        _, lines = self.check("--who", "src/app.py")
        self.assertIn("docs/features/f.md  (f)  via src/app.py", lines)


class BaseFilesTests(DocsTestCase):
    """--structure: the base files of the documentation standard."""

    def complete(self):
        self.write("PROGRESS.md", "# Progress\n\n## Open questions\n")
        self.append(".claude/dev-kit.md", "\n## All agents\n\nRead CLAUDE.md.\n")

    def test_complete_project_exits_zero(self):
        self.complete()
        code, lines = self.check("--structure")
        self.assertEqual(0, code)
        self.assertEqual(["structure: complete"], lines)

    def test_bare_project_lists_every_base_file(self):
        bare = Path(self.tmp.name) / "bare"
        bare.mkdir()
        out = io.StringIO()
        code = check_docs.main(["--root", str(bare), "--structure"], out=out)
        self.assertEqual(1, code)
        self.assertEqual([
            "missing: PROGRESS.md",
            "missing: docs/product.md",
            "missing: docs/epics/ (an epic)",
            "missing: docs/features/ (a feature)",
            "missing: docs/tech/map.md",
            "missing: docs/standards/ (a standard)",
            'missing: .claude/dev-kit.md section "## All agents"',
            "structure: 7 missing",
        ], out.getvalue().splitlines())

    def test_empty_folder_and_fenced_heading_count_as_missing(self):
        self.complete()
        (self.root / "docs/standards/s.md").unlink()
        self.write(".claude/dev-kit.md", PROFILE + "\n```\n## All agents\n```\n")
        code, lines = self.check("--structure")
        self.assertEqual(1, code)
        self.assertIn("missing: docs/standards/ (a standard)", lines)
        self.assertIn('missing: .claude/dev-kit.md section "## All agents"', lines)

    def test_broken_profile_does_not_hide_the_answer(self):
        self.complete()
        self.append(".claude/dev-kit.md", "\n## documentation\n\n| Setting | Value |\n|---|---|\n| bogus | 1 |\n")
        code, lines = self.check("--structure")
        self.assertEqual(0, code)
        self.assertEqual(["structure: complete"], lines)


class BuiltInAndMapTests(DocsTestCase):
    def built(self, *tokens):
        self.write("docs/features/f.md", feature(built="\n".join(f"- `{t}`" for t in tokens)))
        return self.errors("built-in")

    def test_missing_path(self):
        found = self.built("src/ghost.py")
        self.assertEqual(["docs/features/f.md:19: error [built-in] Built in: path does not exist: src/ghost.py"], found)

    def test_existing_file_folder_and_dot_slash(self):
        self.assertEqual([], self.built("src/app.py", "src/sub/", "./src/sub"))

    def test_glob_matching_and_not_matching(self):
        self.assertEqual([], self.built("src/*.py", "src/**/x.py", "**/x.py", "src/s?b/x.py", "src/**"))
        found = self.built("src/*.rs", "src/**/nothing.py", "**/Nope9.py", "src/*/app.py")
        self.assertEqual(4, len(found), found)
        self.assertIn("pattern matches nothing: src/*.rs", found[0])

    def test_single_star_does_not_cross_folders(self):
        self.assertEqual(1, len(self.built("src/*.py?")))
        self.assertEqual(1, len(self.built("src/*/*/x.py")))
        self.assertEqual([], self.built("src/*/x.py"))

    def test_anchor_in_path(self):
        self.write("src/doc.md", "# Doc\n")
        found = self.built("src/doc.md#nothing", "src/doc.md#doc", "src/app.py#x")
        self.assertEqual(1, len(found))
        self.assertIn("Built in: anchor #nothing not found in src/doc.md", found[0])

    def test_docs_path_in_built_in_is_reported_once_by_the_scan(self):
        self.built("docs/tech/map.md#nothing", "docs/tech/ghost.md")
        found = self.errors()
        self.assertEqual(2, len(found), found)
        self.assertTrue(all("[docs-path]" in line for line in found))

    def test_tokens_without_slash_with_space_or_url_are_not_paths(self):
        self.assertEqual([], self.built("ghost.py", "a b/c", "http://x/y"))

    def test_token_in_fenced_code_is_ignored(self):
        text = feature(built="- `src/app.py`\n```\n- `src/ghost.py`\n```")
        self.write("docs/features/f.md", text)
        self.assertEqual([], self.errors("built-in"))

    def test_section_ends_at_next_h1_or_h2_only(self):
        text = feature(built="- `src/app.py`\n\n### Sub\n\n- `src/ghost.py`\n\n## After\n\n- `src/ghost2.py`")
        self.write("docs/features/f.md", text)
        found = self.errors("built-in")
        self.assertEqual(1, len(found), found)
        self.assertIn("src/ghost.py", found[0])

    def test_same_missing_token_twice_on_a_line_is_one_error(self):
        self.write("docs/features/f.md", feature(built="- `src/ghost.py` and `src/ghost.py.`"))
        self.assertEqual(1, len(self.errors("built-in")))

    def test_map_checks_every_backticked_path(self):
        self.append("docs/tech/map.md", "- `src/ghost/` and `src/*.rs` and `src/app.py`\n")
        found = self.errors("map")
        self.assertEqual(2, len(found), found)
        self.assertTrue(any("map: path does not exist: src/ghost" in line for line in found))
        self.assertTrue(any("map: pattern matches nothing: src/*.rs" in line for line in found))

    def test_map_ignores_fenced_code(self):
        self.append("docs/tech/map.md", "```\n`src/ghost/`\n```\n")
        self.assertEqual([], self.errors("map"))


class SizeTests(DocsTestCase):
    def long_feature(self, lines, marker=""):
        return feature(extra="\n" + "\n".join(f"- row {i}" for i in range(lines)) + "\n" + marker)

    def warnings(self):
        _, lines = self.check()
        return [line for line in lines if ": warning [" in line]

    def test_feature_over_limit_warns_and_exit_stays_zero(self):
        self.write("docs/features/f.md", self.long_feature(210))
        found = self.warnings()
        self.assertEqual(1, len(found))
        self.assertTrue(found[0].startswith("docs/features/f.md:1: warning [size] "))
        self.assertIn("(limit 200)", found[0])
        self.assertEqual(0, self.check()[0])

    def test_size_ok_marker_with_reason_silences_it(self):
        self.write("docs/features/f.md", self.long_feature(210, "<!-- size-ok: one feature -->\n"))
        self.assertEqual([], self.warnings())

    def test_size_ok_without_reason_does_not(self):
        self.write("docs/features/f.md", self.long_feature(210, "<!-- size-ok: -->\n"))
        self.assertEqual(1, len(self.warnings()))

    def test_tech_file_is_checked_too_but_standards_are_not(self):
        self.write("docs/tech/t.md", "# T\n\n" + "- x\n" * 210)
        self.write("docs/standards/s.md", "# S\n\n" + "- x\n" * 210)
        found = self.warnings()
        self.assertEqual(1, len(found))
        self.assertTrue(found[0].startswith("docs/tech/t.md:"))

    def test_trailing_newline_is_not_a_line(self):
        self.write("docs/tech/t.md", "x\n" * 200)
        self.assertEqual([], self.warnings())
        self.write("docs/tech/t.md", "x\n" * 200 + "last")
        self.assertEqual(1, len(self.warnings()))

    def test_limits_come_from_settings(self):
        self.write(".claude/dev-kit.md", PROFILE + "| size-limit | `30` |\n| map-limit | `5` |\n")
        self.write("docs/tech/t.md", "# T\n\n" + "- x\n" * 40)
        self.write("docs/tech/map.md", "# Map\n\n- `src/` ([T](t.md))\n" + "\n" * 5)
        found = self.warnings()
        self.assertEqual(2, len(found), found)
        self.assertIn("[map-size] map has 8 lines (limit 5)", "\n".join(found))
        self.assertIn("(limit 30)", "\n".join(found))


class ReverseIndexTests(DocsTestCase):
    def setUp(self):
        super().setUp()
        self.write("docs/features/f.md", feature(built="- `src/` and `src/sub/x.py`"))
        self.write("docs/features/g.md", feature("G", built="- `src/sub/`, `src/*.py`"))
        self.append("docs/epics/e.md", "- [G](../features/g.md)\n")

    def who(self, path):
        _, lines = self.check("--who", path)
        return lines

    def test_longest_prefix_first(self):
        self.assertEqual(
            ["docs/features/f.md  (Feature F)  via src/sub/x.py", "docs/features/g.md  (Feature G)  via src/sub/"],
            self.who("src/sub/x.py"),
        )

    def test_folder_entry_covers_everything_below(self):
        self.assertEqual(["docs/features/f.md  (Feature F)  via src/"], self.who("src/other/deep/file.cs"))

    def test_glob_entry(self):
        self.assertEqual(
            ["docs/features/g.md  (Feature G)  via src/*.py", "docs/features/f.md  (Feature F)  via src/"],
            self.who("src/app.py"),
        )

    def test_path_above_an_entry_matches_with_its_own_length(self):
        _, lines = self.check("--who", "src")
        self.assertEqual(2, len(lines))

    def test_no_match(self):
        self.assertEqual(["No feature lists nowhere/x.cs."], self.who("nowhere/x.cs"))

    def test_backslashes_dot_slash_trailing_slash_and_case(self):
        expected = self.who("src/sub/x.py")
        self.assertEqual(expected, self.who("src\\sub\\x.py"))
        self.assertEqual(expected, self.who("./src/sub/x.py"))
        self.assertEqual(expected, self.who("SRC/SUB/X.PY"))
        self.assertEqual(self.who("src/sub"), self.who("src/sub/"))

    def test_absolute_path_inside_the_root(self):
        self.assertEqual(self.who("src/sub/x.py"), self.who(str(self.root / "src" / "sub" / "x.py")))

    def test_who_wins_over_the_check_and_exits_zero(self):
        self.append("docs/README.md", "[x](nope.md)\n")
        code, _ = self.check("--who", "src/app.py")
        self.assertEqual(0, code)

    def test_open_wins_over_who(self):
        _, lines = self.check("--who", "src/app.py", "--open")
        self.assertEqual("Tasks (0)", lines[0])


class OpenItemsTests(DocsTestCase):
    def setUp(self):
        super().setUp()
        self.write("BACKLOG.md", """# Backlog

- [ ] Second in queue but first task
  that wraps.
- [ ] Defect: a defect with a wrapped
  second line.
- [x] Done item.
- [ ] defect: lower case marker.
- [ ] Defect : space before the colon.
- [ ] Parent:
  - [ ] nested
  1. [ ] numbered is not an item
* [ ] star
+ [ ] plus

```
- [ ] fenced
```

## Later

- [ ] under a heading
""")
        self.write("plans/p.md", "# P\n\n- [ ] Plan step\n")

    def lines(self, *args):
        code, lines = self.check(*args)
        self.assertEqual(0, code)
        return lines

    def test_counts_and_groups(self):
        # Flow: --open lists the backlog queue, tasks then defects.
        lines = self.lines("--open")
        self.assertEqual("Tasks (7)", lines[0])
        self.assertIn("Defects (2)", lines)
        self.assertEqual("open items: 9 (7 tasks, 2 defects)", lines[-1])

    def test_queue_order_and_wrapped_lines(self):
        # Rule: the top item is the next one, so the output keeps file order.
        lines = self.lines("--open")
        self.assertEqual("  BACKLOG.md:3  Second in queue but first task that wraps.", lines[1])
        self.assertLess(lines.index("  BACKLOG.md:13  star"), lines.index("  BACKLOG.md:22  under a heading"))

    def test_fence_done_items_and_plans_are_skipped(self):
        joined = "\n".join(self.lines("--open"))
        for skipped in ("fenced", "Done item", "Plan step"):
            self.assertNotIn(skipped, joined)

    def test_defects_only(self):
        lines = self.lines("--defects")
        self.assertEqual("Defects (2)", lines[0])
        self.assertEqual("open defects: 2", lines[-1])
        self.assertNotIn("Tasks", "\n".join(lines))
        self.assertEqual(lines, self.lines("--open", "--defects"))

    def test_defect_marker_is_case_insensitive_but_needs_the_colon(self):
        lines = "\n".join(self.lines("--defects"))
        self.assertIn("lower case marker", lines)
        self.assertNotIn("space before the colon", lines)

    def test_by_file_is_accepted_and_changes_nothing(self):
        self.assertEqual(self.lines("--open"), self.lines("--open", "--by-file"))

    def test_no_backlog_file_means_no_items(self):
        (self.root / "BACKLOG.md").unlink()
        self.assertEqual("open items: 0 (0 tasks, 0 defects)", self.lines("--open")[-1])


class OpenSectionTests(DocsTestCase):
    def flagged(self):
        _, lines = self.check()
        return [line for line in lines if "warning [open-section]" in line]

    def test_open_section_in_a_doc_is_a_warning(self):
        # Rule: agreed work lives only in BACKLOG.md; an "Open" section left in a doc is a warning,
        # so a project that has not applied migration 6 still commits.
        self.write("docs/tech/t.md", BASE["docs/tech/t.md"] + "\n## Open\n\n- [ ] Tech task.\n")
        self.write("docs/features/f.md", FEATURE + "\n## open\n\n- [ ] x\n")
        found = self.flagged()
        self.assertTrue(any(l.startswith("docs/tech/t.md:") and "BACKLOG.md" in l for l in found), found)
        self.assertTrue(any(l.startswith("docs/features/f.md:") for l in found), found)
        self.assertEqual([], self.errors("open-section"))

    def test_open_questions_and_h3_are_not_flagged(self):
        self.write("docs/standards/s.md", "# S\n\n## Open questions\n\n### Open\n\nx\n")
        self.assertEqual([], self.flagged())


class ContentKindTests(DocsTestCase):
    """The content kinds of the documentation standard (dev-kit skill `documentation`); each finding is a warning,
    so a project that does not follow a kind yet still commits (docs/tech/repo-checks.md)."""

    def flagged(self, rule):
        code, lines = self.check()
        self.assertEqual(0, code)
        return [line for line in lines if f"warning [{rule}]" in line]

    def test_open_questions_need_a_date_and_a_feature_link(self):
        # Rule: an open question has the date it was added and links its feature.
        self.write("PROGRESS.md", "# Progress\n\n## Open questions\n\n"
                                  "- 2026-12-01 · Lead: ok? ([F](docs/features/f.md))\n"
                                  "- Lead: no date? ([F](docs/features/f.md))\n"
                                  "- 2026-12-02 · Lead: no link?\n\n### From the retro\n\n- 2026-12-03 · x\n\n"
                                  "Declined, do not ask again:\n\n- not a question\n")
        found = self.flagged("open-question")
        self.assertEqual(["PROGRESS.md:6: warning [open-question] open question without the date it was added",
                          "PROGRESS.md:7: warning [open-question] open question does not link its feature (docs/features/...)",
                          "PROGRESS.md:11: warning [open-question] open question does not link its feature (docs/features/...)"],
                         found)

    def test_top_priorities_link_their_backlog_item(self):
        # Rule: PROGRESS.md top priorities link to their backlog items.
        self.write("BACKLOG.md", "# Backlog\n")
        self.write("PROGRESS.md", "# Progress\n\n## Top priorities\n\n1. Linked\n   ([backlog](BACKLOG.md#backlog)).\n"
                                  "2. Not linked ([F](docs/features/f.md)).\n")
        self.assertEqual(["PROGRESS.md:7: warning [top-priority] top priority does not link its item in BACKLOG.md"],
                         self.flagged("top-priority"))

    def test_backlog_items_are_unticked_checkboxes(self):
        # Rule: BACKLOG.md items are `- [ ] <task>`; a finished item is removed, not left ticked.
        self.write("BACKLOG.md", "# Backlog\n\nIntro text.\n\n- [ ] Good task.\n  wrapped\n- [x] Done task.\n- Plain item.\n")
        found = self.flagged("backlog-format")
        self.assertEqual(2, len(found), found)
        self.assertTrue(found[0].startswith("BACKLOG.md:7:") and "ticked" in found[0], found)
        self.assertTrue(found[1].startswith("BACKLOG.md:8:") and "'- [ ] <task>'" in found[1], found)

    def test_defect_line_has_where_and_a_feature_or_tech_link(self):
        # Rule: `- [ ] Defect: <what>; <where>` linking the feature or tech file of that code.
        self.write("BACKLOG.md", "# Backlog\n\n- [ ] Defect: crash; `src/app.py` ([T](docs/tech/t.md))\n"
                                 "- [ ] Defect: crash with no where ([F](docs/features/f.md))\n"
                                 "- [ ] Defect: crash; `src/app.py`\n- [ ] A task with no link.\n")
        found = self.flagged("defect-format")
        self.assertEqual(["BACKLOG.md:4: warning [defect-format] defect is not 'Defect: <what goes wrong>; <where in code or screen>'",
                          "BACKLOG.md:5: warning [defect-format] defect does not link the feature or tech file of its code"],
                         found)

    def test_current_goal_stands_right_under_the_product_title(self):
        # Rule: docs/product.md has `Поточна ціль: <goal>` right under its title; the line may be empty.
        self.write("docs/product.md", "# Product\n\nIntro.\n\nПоточна ціль: x\n\n## Epics\n\n- [E](epics/e.md)\n")
        self.assertEqual(1, len(self.flagged("current-goal")))
        self.write("docs/product.md", "# Product\nПоточна ціль: x\n\n## Epics\n\n- [E](epics/e.md)\n")
        self.assertEqual([], self.flagged("current-goal"))

    def test_idea_entries_are_two_to_four_lines(self):
        # Rule: an idea is 2-4 lines (what, why, the cheapest test), a `##` section or a listed item.
        self.write("IDEAS.md", "# Ideas\n\nPreamble\nof any length\nis\nnot\nan entry.\n\n"
                               "## Good\n\nWhat: a\nWhy: b\nCheapest test: c\nVerdict: d\n\n"
                               "## Long\n\nWhat: a\nWhy: b\nCheapest test: c\nMore.\nMore.\n\n"
                               "## Listed\n- one item\n  wrapped once\n- one long\n  b\n  c\n  d\n  e\n")
        found = self.flagged("idea-size")
        self.assertEqual(["IDEAS.md:16: warning [idea-size] idea entry has 5 lines; an idea is 2-4 lines: what, why, "
                          "the cheapest test",
                          "IDEAS.md:27: warning [idea-size] idea entry has 5 lines; an idea is 2-4 lines: what, why, "
                          "the cheapest test"], found)

    def test_mockups_are_linked_and_named_after_their_feature(self):
        # Rule: a mockup is named `<feature>-<screen>` and linked from its feature; one nothing links to is flagged.
        self.write("docs/features/f.md", FEATURE + "\nMockups: [a](../mockups/f-main.html), [b](../mockups/lunch.html)\n")
        for name in ("f-main.html", "lunch.html", "orphan.png", "index.html", "style.css"):
            self.write(f"docs/mockups/{name}", "x")
        self.assertEqual(["docs/mockups/orphan.png:1: warning [mockup-link] no feature links this mockup: link it from "
                          "its feature or delete it"], self.flagged("mockup-link"))
        self.assertEqual(["docs/mockups/lunch.html:1: warning [mockup-name] mockup is not named after the feature that "
                          "links it: f-<screen>"], self.flagged("mockup-name"))

    def test_evidence_copies_are_linked_and_no_temp_folder_is_cited(self):
        # Rule: an `ideas-evidence/<topic>/` copy is linked by its entry; an entry never cites a temp or scratch
        # folder, which is deleted (owner, 2026-12-11: a Zhratva entry linked a screenshot in a deleted job folder).
        self.write("ideas-evidence/topic/shot.png", "x")
        self.write("ideas-evidence/topic/orphan.log", "x")
        self.write("IDEAS.md", "# Ideas\n\n## A\n\nWhat: see [shot](ideas-evidence/topic/shot.png)\n"
                               "Why: C:\\Users\\me\\AppData\\Local\\Temp\\run\\out.log and /tmp/x.png\n")
        self.assertEqual(
            ["IDEAS.md:6: warning [evidence] links a temp or scratch folder, which gets deleted: copy the file into "
             "ideas-evidence/<topic>/ and link the copy",
             "ideas-evidence/topic/orphan.log:1: warning [evidence] evidence copy nothing links to: delete it with its "
             "entry, or link it"],
            self.flagged("evidence"))

    def test_finding_has_an_evidence_date(self):
        # Rule: a finding states its evidence with a date.
        self.write("docs/findings/dated.md", "# Dated\n\nMeasured 2026-12-01: 3 ms.\n")
        self.write("docs/findings/undated.md", "# Undated\n\nIt is fast.\n")
        self.assertEqual(["docs/findings/undated.md:1: warning [finding] finding has no evidence date (YYYY-MM-DD)"],
                         self.flagged("finding"))

    def test_approved_design_fields_and_rule_headings(self):
        # Rule: "## Approved design" holds Mockup, User situation and State; a `###` rule has a name, no number or date.
        rules = "### 1. First rule\n\nx\n\n### Rule 2026-12-01\n\nx\n\n### Pick a dish in 2 taps\n\nx"
        text = feature(sections=("Purpose", "Rules", "Acceptance criteria", "Approved design", "Built in"))
        text = text.replace("## Rules\n\ntext", "## Rules\n\n" + rules)
        text = text.replace("## Approved design\n\ntext", "## Approved design\n\nMockup: [m](../mockups/f.html)\nState: built")
        self.write("docs/features/f.md", text)
        self.write("docs/mockups/f.html", "x")
        design = self.flagged("approved-design")
        self.assertEqual(1, len(design), design)
        self.assertIn('no "User situation:" line', design[0])
        headings = self.flagged("rule-heading")
        self.assertEqual(2, len(headings), headings)

    def test_epic_has_the_product_line_and_a_features_list(self):
        # Rule: an epic has a `Part of the [product]` line and a "Features" list.
        self.write("docs/epics/e.md", "# E\n\n- [F](../features/f.md)\n")
        found = self.flagged("epic-format")
        self.assertEqual(2, len(found), found)

    def test_glossary_names_every_feature_and_epic(self):
        # Rule: a feature or epic name enters the glossary when its file is written.
        self.write("docs/glossary.md", "# Glossary\n\n| Name | Meaning |\n|---|---|\n| feature f | the feature |\n")
        self.assertEqual(["docs/epics/e.md:1: warning [glossary] name \"E\" is not in docs/glossary.md"],
                         self.flagged("glossary"))

    def test_no_dated_log_closed_section_or_decisions_heading_in_docs(self):
        # Rule: docs show the current state only (no dated log, no closed or archived state) and have no
        # Decisions section; a wrapped sentence that starts with a date and a screen's "Archive" are fine.
        self.write("docs/tech/t.md", "# T\n\n## Decisions\n\nx\n\n## Closed\n\n- 2026-12-01: pass one\n\n"
                                     "### Archive\n\nWhy: owner,\n2026-12-01: words.\n")
        self.write("docs/findings/x.md", "# X\n\n- 2026-12-01: measured\n")
        self.assertEqual(["docs/tech/t.md:3: warning [decisions-heading] a Decisions section: put each reason as a "
                          "Why: line next to its rule"], self.flagged("decisions-heading"))
        found = self.flagged("dated-log")
        self.assertEqual(["docs/tech/t.md:7:", "docs/tech/t.md:9:"], [line.split(" ")[0] for line in found])

    def test_plan_file_in_docs(self):
        # Rule: a plan lives in plans/<name>.md, never in docs/.
        for rel in ("docs/plan.md", "docs/plan-unity-kit.md", "docs/x/move-plan.md", "docs/planet.md"):
            self.write(rel, "# P\n")
        found = [line.split(":")[0] for line in self.flagged("plan-in-docs")]
        self.assertEqual({"docs/plan.md", "docs/plan-unity-kit.md", "docs/x/move-plan.md"}, set(found))


@unittest.skipUnless(HAS_GIT, "git is not installed")
class PreCommitTests(DocsTestCase):
    def test_without_staged_code_and_with_full_coverage_there_is_only_the_summary(self):
        self.init_git()
        code, lines = self.check("--pre-commit")
        self.assertEqual((0, ["docs check: 0 errors, 0 warnings"]), (code, lines))

    def test_staged_code_listed_by_a_feature(self):
        self.init_git()
        self.write("src/app.py", "x = 2\n")
        self.write("docs/README.md", "# Index\n")
        self.git("add", "-A")
        _, lines = self.check("--pre-commit")
        self.assertEqual(
            ["Advisory: staged code listed by features",
             "  src/app.py - feature docs/features/f.md lists this path: did its rules change?"],
            lines[1:],
        )

    def test_deleted_and_unstaged_files_are_not_listed(self):
        self.init_git()
        self.write("src/sub/x.py", "y = 2\n")
        self.git("rm", "-q", "src/app.py")
        _, lines = self.check("--pre-commit")
        self.assertEqual([], [line for line in lines if line.startswith("Advisory")])

    def test_staged_files_outside_code_roots_are_not_listed(self):
        self.init_git()
        self.write("other/a.txt", "a")
        self.git("add", "-A")
        _, lines = self.check("--pre-commit")
        self.assertEqual(1, len(lines))

    def test_uncovered_code_folders(self):
        self.write("docs/tech/map.md", "# Map\n\n- `src/sub` ([T](t.md)).\n")
        self.write("docs/features/f.md", feature(built="- `src/sub/x.py`"))
        self.write("src/new/deep/a.py", "a")
        self.write("src/other/b.py", "b")
        self.init_git()
        _, lines = self.check("--pre-commit")
        self.assertEqual(
            ["Advisory: 3 code folders that no feature 'Built in' and no map line mentions",
             "  src/new", "  src/new/deep", "  src/other"],
            lines[1:],
        )

    def test_a_map_line_naming_the_bare_root_covers_everything(self):
        self.write("src/new/a.py", "a")
        self.init_git()
        self.assertEqual(1, len(self.check("--pre-commit")[1]))

    def test_lists_are_capped_at_thirty(self):
        self.write("docs/tech/map.md", "# Map\n\n- `src/sub`\n")
        for i in range(35):
            self.write(f"src/f{i:02d}.py", "a")
            self.write(f"src/d{i:02d}/a.py", "a")
        self.write("docs/features/f.md", feature(built="- `src/*.py`"))
        self.init_git()
        for i in range(35):
            self.write(f"src/f{i:02d}.py", "b")
        self.git("add", "-A")
        _, lines = self.check("--pre-commit")
        self.assertEqual("Advisory: staged code listed by features", lines[1])
        self.assertEqual("  ... and 5 more", lines[32])
        self.assertTrue(lines[33].startswith("Advisory: 35 code folders"))
        self.assertEqual("  ... and 5 more", lines[-1])
        self.assertEqual(30, len([line for line in lines[2:32] if "lists this path" in line]))
        self.assertEqual(30, len([line for line in lines[34:-1] if line.startswith("  src/d")]))

    def test_no_code_roots_means_no_advisory(self):
        self.write(".claude/dev-kit.md", "## documentation\n\n| Setting | Value |\n|---|---|\n| size-limit | `200` |\n")
        self.init_git()
        self.write("src/app.py", "x = 2\n")
        self.git("add", "-A")
        self.assertEqual(["docs check: 0 errors, 0 warnings"], self.check("--pre-commit")[1])

    def test_advisory_does_not_change_the_exit_code_but_errors_do(self):
        self.init_git()
        self.append("docs/README.md", "[x](nope.md)\n")
        self.assertEqual(1, self.check("--pre-commit")[0])

    def test_not_a_git_repo_gives_no_staged_list(self):
        self.assertEqual(["docs check: 0 errors, 0 warnings"], self.check("--pre-commit")[1])


class OrderingTests(unittest.TestCase):
    def test_all_equal_keys_come_out_in_the_powershell_order(self):
        expected = {
            2: [1, 0], 3: [2, 1, 0], 4: [2, 3, 0, 1], 5: [3, 4, 2, 0, 1], 7: [4, 5, 6, 3, 0, 1, 2],
            8: [5, 4, 7, 6, 1, 0, 3, 2],
        }
        for size, order in expected.items():
            self.assertEqual(order, check_docs.ps_sort(range(size), lambda a, b: 0), size)

    def test_ps_sort_sorts(self):
        data = [5, 3, 9, 1, 1, 7, 2, 8, 0, 6, 4, 4, 3, 2, 10, 12, 11, 15, 14, 13, 20, 19, 18, 17, 16]
        self.assertEqual(sorted(data), check_docs.ps_sort(data, lambda a, b: (a > b) - (a < b)))

    def test_culture_key_ordering(self):
        shuffled = ["docs/f.md", "docs/B.md", "docs/_x.md", "docs/é.md", "docs/a.md", "docs/ab.md", "docs/b-a.md", "docs/a-b.md"]
        self.assertEqual(
            ["docs/_x.md", "docs/a.md", "docs/ab.md", "docs/a-b.md", "docs/B.md", "docs/b-a.md", "docs/é.md", "docs/f.md"],
            sorted(shuffled, key=check_docs.culture_key),
        )

    def test_punctuation_sorts_before_digits_before_letters(self):
        keys = sorted(["b", "1", ".", "a", "_", "/"], key=check_docs.culture_key)
        self.assertEqual([".", "/", "_", "1", "a", "b"], keys)

    def test_same_file_and_line_problems_keep_the_powershell_order(self):
        problems = [check_docs.Problem("r", "f.md", 1, str(i)) for i in range(4)]
        ordered = check_docs.ps_sort(problems, check_docs.compare_problems)
        self.assertEqual(["2", "3", "0", "1"], [p.message for p in ordered])


class SettingsTests(unittest.TestCase):
    def parse(self, *rows):
        return check_docs.parse_settings(list(rows))

    def test_defaults_suit_a_project_without_code_roots(self):
        settings, errors = self.parse()
        self.assertEqual([], errors)
        self.assertEqual([], settings.code_roots)
        self.assertEqual([], settings.scan)
        self.assertEqual((200, 60), (settings.size_limit, settings.map_limit))
        self.assertIn("node_modules", settings.skip_dirs)
        self.assertEqual("skills-lock.json", settings.skills_lock)

    def test_every_setting(self):
        settings, errors = self.parse(
            ("scan", "backend: .cs"), ("scan", "web/src: .TS, .tsx"), ("scan", "web/notes.md"), ("scan", "x: .cs"), ("code-root", "backend 3"), ("code-root", "web/src/ 2"),
            ("skip-dirs", "data, logs"), ("skip-dirs", ".run"), ("skills-lock", "none"), ("size-limit", "100"),
            ("map-limit", "20"),
        )
        self.assertEqual([], errors)
        self.assertEqual([("backend", [".cs"]), ("web/src", [".ts", ".tsx"]), ("web/notes.md", None), ("x", [".cs"])], settings.scan)
        self.assertEqual([("backend", 3), ("web/src", 2)], settings.code_roots)
        self.assertTrue({"data", "logs", ".run", ".git"} <= settings.skip_dirs)
        self.assertEqual(("none", 100, 20), (settings.skills_lock, settings.size_limit, settings.map_limit))

    def test_bad_values_are_reported(self):
        cases = {
            ("scan", "backend"): "setting 'scan': expected",
            ("scan", "backend: cs"): "is not an extension",
            ("scan", "../x: .cs"): "relative to the project root",
            ("scan", ".claude"): "setting 'scan': expected",
            ("scan", "../x.md"): "relative to the project root",
            ("scan", "C:/x.md"): "relative to the project root",
            ("code-root", "backend"): "setting 'code-root': expected",
            ("code-root", "backend 0"): "depth of 1 or more",
            ("skip-dirs", "a/b"): "must be a folder name",
            ("skills-lock", "a b"): "project-relative file path or 'none'",
            ("size-limit", "many"): "whole number",
            ("map-limit", "0"): "whole number",
            ("ghost", "x"): "unknown setting 'ghost'",
        }
        for row, message in cases.items():
            errors = self.parse(row)[1]
            self.assertTrue(any(message in e for e in errors), f"{row}: {errors}")

    # protects: Edge
    def test_removed_settings_are_accepted_with_any_value(self):
        # Edge: older profiles in other projects still carry area-alias and file-ext; a removed setting must not
        # make their run fail, even with a value the old parser refused.
        rows = [("area-alias", "src/"), ("area-alias", "a -> b"), ("file-ext", "cs"), ("file-ext", ".md")]
        self.assertEqual([], self.parse(*rows)[1])
        help_text = check_docs.build_parser().format_help()
        self.assertNotIn("--by-file", help_text)
        self.assertNotIn("area-alias", check_docs.__doc__)
        self.assertNotIn("file-ext", check_docs.__doc__)

    def test_single_settings_cannot_be_set_twice(self):
        errors = self.parse(("size-limit", "1"), ("size-limit", "2"))[1]
        self.assertEqual(["setting 'size-limit' is set twice"], errors)


class ProfileTests(unittest.TestCase):
    def test_profile_without_the_section_has_no_errors(self):
        self.assertEqual([], check_docs.profile_errors("## coder\n\nx\n"))
        self.assertIsNone(check_docs.profile_table("## coder\n\nx\n"))

    def test_clean_table(self):
        self.assertEqual([], check_docs.profile_errors(PROFILE))

    def test_section_without_table_or_with_wrong_header(self):
        self.assertEqual(1, len(check_docs.profile_errors("## documentation\n\nNothing.\n")))
        self.assertEqual(1, len(check_docs.profile_errors("## documentation\n\n| Name | Value |\n|---|---|\n| a | b |\n")))

    def test_row_problems_are_reported(self):
        text = "## documentation\n\n| Setting | Value |\n|---|---|\n| ghost | x |\n| scan | |\n| code-root | `a 0` |\n"
        errors = check_docs.profile_errors(text)
        self.assertEqual(3, len(errors), errors)

    def test_extra_columns_are_allowed_and_fences_are_ignored(self):
        text = "```\n## documentation\n```\n\n## documentation\n\n| Setting | Value | Note |\n|---|---|---|\n| size-limit | `5` | why |\n"
        self.assertEqual([], check_docs.profile_errors(text))

    def test_bad_settings_stop_the_run_with_exit_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".claude").mkdir()
            (root / ".claude" / "dev-kit.md").write_text("## documentation\n\n| Setting | Value |\n|---|---|\n| ghost | x |\n", encoding="utf-8")
            err = io.StringIO()
            out = io.StringIO()
            with redirect_stderr(err):
                code = check_docs.main(["--root", str(root)], out=out)
            self.assertEqual(2, code)
            self.assertEqual("", out.getvalue())
            self.assertIn("unknown setting 'ghost'", err.getvalue())

    def test_default_root_outside_git_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            previous = os.getcwd()
            os.chdir(tmp)
            try:
                err = io.StringIO()
                with mock.patch.dict(os.environ, {"GIT_CEILING_DIRECTORIES": str(Path(tmp).parent)}):
                    with redirect_stderr(err):
                        code = check_docs.main([], out=io.StringIO())
            finally:
                os.chdir(previous)
            self.assertEqual(2, code)
            self.assertIn("not inside a git repository", err.getvalue())


class ShimTests(DocsTestCase):
    def test_shim_runs_the_script_and_prints_utf8_without_bom(self):
        self.write("docs/features/f.md", feature("Страва"))
        result = subprocess.run(
            [sys.executable, str(SHIM), "--root", str(self.root), "--who", "src/app.py"], capture_output=True, check=False,
        )
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertFalse(result.stdout.startswith(b"\xef\xbb\xbf"))
        self.assertIn("(Feature Страва)", result.stdout.decode("utf-8"))

    def test_shim_exit_code_follows_the_check(self):
        self.append("docs/README.md", "[x](nope.md)\n")
        result = subprocess.run([sys.executable, str(SHIM), "--root", str(self.root)], capture_output=True, check=False)
        self.assertEqual(1, result.returncode)
        self.assertIn("docs check: 1 errors (link=1), 0 warnings", result.stdout.decode("utf-8"))

    def test_shim_file_has_lf_endings_and_a_shebang(self):
        data = SHIM.read_bytes()
        self.assertTrue(data.startswith(b"#!/bin/sh\n"))
        self.assertNotIn(b"\r", data)

    @unittest.skipUnless(shutil.which("sh"), "needs sh")
    def test_shim_runs_from_sh_with_path_conversion_off(self):
        # Background sessions run Git Bash with path conversion off; the shim must still find its script.
        self.append("docs/README.md", "[x](nope.md)\n")
        env = dict(os.environ, MSYS_NO_PATHCONV="1")
        shim = SHIM.as_posix()
        if shutil.which("cygpath"):  # Git Bash: launch by the /c/... form PATH gives, which python cannot open
            shim = subprocess.run(["cygpath", "-u", str(SHIM)], capture_output=True, text=True, check=True).stdout.strip()
        result = subprocess.run([shutil.which("sh"), shim, "--root", str(self.root)], capture_output=True, check=False, env=env)
        self.assertEqual(1, result.returncode, result.stderr)
        self.assertIn("docs check: 1 errors (link=1), 0 warnings", result.stdout.decode("utf-8"))


BAD_PROFILES = {
    "empty value cell": ("## documentation\n\n| Setting | Value |\n|---|---|\n| size-limit | |\n", "needs a setting and a value"),
    "missing value cell": ("## documentation\n\n| Setting | Value |\n|---|---|\n| code-root |\n", "needs a setting and a value"),
    "empty setting cell": ("## documentation\n\n| Setting | Value |\n|---|---|\n| | `5` |\n", "needs a setting and a value"),
    "wrong-case heading": ("## Documentation\n\n| Setting | Value |\n|---|---|\n| size-limit | `5` |\n",
                           "heading '## Documentation' must be written '## documentation'"),
    "upper-case heading": ("## DOCUMENTATION\n", "must be written '## documentation'"),
    "no table": ("## documentation\n\nNothing.\n", "documentation table with header"),
    "unknown setting": ("## documentation\n\n| Setting | Value |\n|---|---|\n| ghost | x |\n", "unknown setting 'ghost'"),
}


class StrictSettingsTests(DocsTestCase):
    """A problem in the documentation table stops the run; it never falls back to defaults silently."""

    def run_shim(self, link=None):
        return subprocess.run([sys.executable, str(link or SHIM), "--root", str(self.root)], capture_output=True, check=False)

    def test_main_exits_two_for_every_problem(self):
        for name, (profile, message) in BAD_PROFILES.items():
            with self.subTest(name):
                self.write(".claude/dev-kit.md", profile)
                code, lines, err = self.run_main()
                self.assertEqual((2, []), (code, lines))
                self.assertIn(message, err)
                self.assertIn(".claude/dev-kit.md", err)

    def test_every_mode_stops(self):
        self.write(".claude/dev-kit.md", BAD_PROFILES["wrong-case heading"][0])
        for args in (["--pre-commit"], ["--who", "src/app.py"], ["--open"], ["--defects"], ["--open", "--by-file"]):
            with self.subTest(args):
                code, lines, _ = self.run_main(*args)
                self.assertEqual((2, []), (code, lines))

    def test_shim_exits_two_for_every_problem(self):
        for name, (profile, message) in BAD_PROFILES.items():
            with self.subTest(name):
                self.write(".claude/dev-kit.md", profile)
                result = self.run_shim()
                self.assertEqual(2, result.returncode)
                self.assertEqual(b"", result.stdout)
                self.assertIn(message, result.stderr.decode("utf-8", errors="replace"))

    def test_every_problem_is_reported_not_only_the_first(self):
        self.write(".claude/dev-kit.md", "## Documentation\n\n| Setting | Value |\n|---|---|\n| size-limit | |\n| ghost | x |\n")
        _, _, err = self.run_main()
        self.assertEqual(3, len(err.strip().splitlines()), err)

    def test_other_headings_and_a_missing_section_are_still_fine(self):
        self.write(".claude/dev-kit.md", "## coder\n\nText.\n\n## documentation notes\n\nText.\n")
        self.assertEqual(0, self.run_main()[0])
        (self.root / ".claude" / "dev-kit.md").unlink()
        self.assertEqual(0, self.run_main()[0])

    def test_wrong_case_heading_in_a_fence_is_ignored(self):
        self.write(".claude/dev-kit.md", "```\n## Documentation\n```\n")
        self.assertEqual(0, self.run_main()[0])

    def test_shim_runs_through_a_symlink(self):
        link = Path(self.tmp.name) / "linked-check-docs"
        try:
            link.symlink_to(SHIM)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks are not allowed here")
        result = self.run_shim(link)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual("docs check: 0 errors, 0 warnings", result.stdout.decode("utf-8").strip())


class EncodingTests(DocsTestCase):
    def test_bom_utf16_crlf_and_bad_bytes(self):
        self.write("docs/a.md", "# A\n\n[x](nope.md)\n", newline="\r\n", encoding="utf-8-sig")
        self.write("docs/b.md", "# B\n\n[x](nope.md)\n", encoding="utf-16")
        (self.root / "docs" / "c.md").write_bytes(b"# C\n\n\xff\xfe bad\n[x](nope.md)\n")
        found = sorted(line.split(": ")[0] for line in self.errors("link"))
        self.assertEqual(["docs/a.md:3", "docs/b.md:3", "docs/c.md:4"], found)


if __name__ == "__main__":
    unittest.main()
