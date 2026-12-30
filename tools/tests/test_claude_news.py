"""The daily check of the official Claude news sources (`plugins/rules-kit/scripts/claude_news.py`) and its place in
`rules-kit scan` (docs/features/claude-updates-news.md). No network: every page comes from a fixture folder."""

import io
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_retro import RetroFixture, make_repo  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins" / "rules-kit" / "scripts"))
import claude_news  # noqa: E402
import retro  # noqa: E402

RSS = """<?xml version="1.0"?><rss><channel>{}</channel></rss>"""
ITEM = "<item><title>{0}</title><pubDate>Wed, 16 Dec 2026</pubDate><link>https://claude.com/changelog/{0}</link>" \
       "<description>&lt;p&gt;About {0}.&lt;/p&gt;</description></item>"
ISSUES = '{{"items": [{}]}}'
ISSUE = '{{"number": {0}, "title": "Bug {0}", "labels": [{{"name": "bug"}}], ' \
        '"html_url": "https://github.com/anthropics/claude-code/issues/{0}"}}'
INDEX = '<html><body><nav><a href="/news/announcements">All</a></nav>{}</body></html>'


class NewsFixture(RetroFixture):
    """A fixture folder with every source; `pages(...)` rewrites it for the next day."""

    def setUp(self):
        super().setUp()
        self.pages_dir = self.tmp / "pages"
        self.pages_dir.mkdir()
        os.environ[claude_news.NEWS_ENV] = str(self.pages_dir)  # restored by the fixture's env patch

    def pages(self, changelog="# Changelog\n## 2.1.1\n- Fixed a", posts=("old-post",), items=("a",), issues=(1,)):
        for name, (_, kind) in claude_news.SOURCES.items():
            text = {"text": f"# {name}\nline one", "rss": RSS.format("".join(ITEM.format(i) for i in items)),
                    "issues": ISSUES.format(", ".join(ISSUE.format(n) for n in issues)),
                    "news": INDEX.format("".join(f'<a href="/news/{p}">{p}</a>' for p in posts)),
                    "help": '<a href="/en/articles/1-old">x</a>'}[kind]
            (self.pages_dir / f"{name}.txt").write_text(text, encoding="utf-8")
        (self.pages_dir / "claude-code-changelog.txt").write_text(changelog, encoding="utf-8")
        for post in posts:
            (self.pages_dir / f"news-{post}.txt").write_text(
                f"<html><script>x()</script><h1>{post}</h1><p>A new model, Claude Test.</p></html>", encoding="utf-8")

    def check(self, day):
        return claude_news.check(self.retro, day=day, out=io.StringIO())


class NewsCheck(NewsFixture):
    # protects: Flow
    def test_the_first_day_stores_copies_and_reports_nothing(self):
        self.pages()
        self.assertEqual(self.check("2099-01-01"), [])
        copies = self.retro / "news" / "copies"
        self.assertEqual({f.stem for f in copies.glob("*.md")}, {*claude_news.SOURCES, "news-old-post"})

    # protects: Flow
    def test_a_day_with_no_change_gives_no_line(self):
        self.pages()
        self.check("2099-01-01")
        self.assertEqual(self.check("2099-01-02"), [])

    # protects: Flow
    def test_only_the_added_lines_reach_the_added_file_and_the_copy_is_overwritten(self):
        self.pages()
        self.check("2099-01-01")
        self.pages(changelog="# Changelog\n## 2.1.2\n- Added b\n## 2.1.1\n- Fixed a")
        lines = self.check("2099-01-02")
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].startswith("- ClaudeDevKit | - | claude app | news claude-code-changelog: 2 new"))
        added = (self.retro / "news" / "added" / "2099-01-02-claude-code-changelog.md").read_text(encoding="utf-8")
        self.assertIn("- Added b", added)
        self.assertNotIn("- Fixed a", added)
        self.assertIn("Source: https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md", added)
        copy = (self.retro / "news" / "copies" / "claude-code-changelog.md").read_text(encoding="utf-8")
        self.assertIn("2.1.2", copy)

    # protects: Flow
    def test_a_new_news_post_gets_its_own_copy_with_its_whole_text(self):
        self.pages()
        self.check("2099-01-01")
        self.pages(posts=("new-model", "old-post"))
        lines = self.check("2099-01-02")
        self.assertTrue(any("news news-new-model:" in line for line in lines))
        copy = (self.retro / "news" / "copies" / "news-new-model.md").read_text(encoding="utf-8")
        self.assertIn("A new model, Claude Test.", copy)
        self.assertNotIn("x()", copy)  # no scripts
        self.assertFalse((self.retro / "news" / "copies" / "news-announcements.md").exists())  # a category

    # protects: Flow
    def test_rss_and_issues_are_one_line_set_each(self):
        self.pages()
        self.check("2099-01-01")
        self.pages(items=("b", "a"), issues=(1, 2))
        text = "\n".join(self.check("2099-01-02"))
        self.assertIn("news apps-changelog:", text)
        self.assertIn("news claude-code-known-bugs: 1 new", text)

    # protects: Bug
    def test_a_failed_source_is_skipped_and_the_others_go_on(self):
        self.pages()
        self.check("2099-01-01")
        (self.pages_dir / "models-overview.txt").unlink()
        self.pages_dir.joinpath("claude-code-changelog.txt").write_text("# Changelog\n- New", encoding="utf-8")
        out = io.StringIO()
        lines = claude_news.check(self.retro, day="2099-01-02", out=out)
        self.assertIn("news models-overview: fetch failed", out.getvalue())
        self.assertEqual(len(lines), 1)

    # protects: Bug
    def test_a_post_that_fails_to_fetch_is_tried_again_next_day(self):
        self.pages()
        self.check("2099-01-01")
        self.pages(posts=("late-post", "old-post"))
        (self.pages_dir / "news-late-post.txt").unlink()
        self.assertFalse(any("late-post" in line for line in self.check("2099-01-02")))
        self.pages(posts=("late-post", "old-post"))
        self.assertTrue(any("news news-late-post:" in line for line in self.check("2099-01-03")))

    # protects: Bug
    def test_a_repeated_line_in_a_new_entry_counts_as_added(self):
        self.assertEqual(claude_news.added_lines("- Fixed x\n- Same", "- Same\n- Fixed x\n- Same"), ["- Same"])

    # protects: Bug
    def test_a_throwaway_retro_folder_never_reaches_the_network(self):
        os.environ.pop(claude_news.NEWS_ENV)
        with mock.patch.object(claude_news, "fetch_url", side_effect=AssertionError("network")):
            self.assertEqual(claude_news.check(self.retro, day="2099-01-01"), [])

    # protects: Flow
    def test_the_scan_routes_a_news_line_to_claudedevkit(self):
        _, devkit = self.devkit_project()
        self.write("proj/s1.jsonl", [{"type": "system", "version": "2.1.330"}])
        self.pages()
        with mock.patch.object(retro, "today", return_value="2099-01-01"):
            self.run_cmd("scan", "--force")
        self.pages(changelog="# Changelog\n- Added c")
        with mock.patch.object(retro, "today", return_value="2099-01-02"):
            self.run_cmd("scan", "--force")
        self.assertIn("- ClaudeDevKit | - | claude app | news claude-code-changelog: 1 new", self.new_text(devkit))

    # protects: Flow
    def test_news_copies_puts_the_copies_into_the_checkout(self):
        self.pages()
        self.check("2099-01-01")
        checkout = self.tmp / "checkout"
        self.assertIn(f"{len(claude_news.SOURCES) + 1} changed", self.run_cmd("news-copies", "--into", str(checkout)))
        self.assertTrue((checkout / "docs" / "claude-news" / "models-overview.md").exists())
        self.assertIn("0 changed", self.run_cmd("news-copies", "--into", str(checkout)))

    # protects: Bug
    def test_news_copies_commits_every_day_between_two_retros_once(self):
        checkout = make_repo(self.tmp / "checkout")
        for key, value in (("user.name", "t"), ("user.email", "t@t")):
            subprocess.run(["git", "-C", str(checkout), "config", key, value], check=True)
        subprocess.run(["git", "-C", str(checkout), "commit", "-q", "--allow-empty", "-m",
                        f"{claude_news.COMMIT_TITLE} 2098-12-31: the first source pages"], check=True)
        for day, text in enumerate(("one", "two", "three"), 1):
            self.pages(changelog=text)
            self.check(f"2099-01-0{day}")
        self.run_cmd("news-copies", "--into", str(checkout))

        def log(*args):
            return subprocess.run(["git", "-C", str(checkout), "log", *args], capture_output=True, text=True).stdout
        days = [line for line in log("--format=%s").splitlines() if line.startswith(claude_news.COMMIT_TITLE) and ":" not in line]
        self.assertEqual(days, [f"{claude_news.COMMIT_TITLE} 2099-01-0{day}" for day in (3, 2, 1)])
        self.assertIn("+two", log("-p", "--", "docs/claude-news/claude-code-changelog.md"))
        self.assertIn("Source: " + claude_news.SOURCES["claude-code-changelog"][0], log("-1", "--format=%b"))
        self.run_cmd("news-copies", "--into", str(checkout))
        self.assertEqual(log("--format=%s").count(claude_news.COMMIT_TITLE), 4)

    # protects: Flow
    def test_versions_older_than_the_limit_are_dropped(self):
        self.pages()
        self.check("2099-01-01")
        self.check("2099-03-01")
        self.assertFalse((self.retro / "news" / "versions" / "2099-01-01").exists())

    # protects: Flow
    def test_one_news_line_makes_the_news_run_due_not_the_retro(self):
        folder = self.set_folder("ClaudeDevKit") / "new"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "a.md").write_text("- ClaudeDevKit | - | claude app | SendMessage: not delivered\n", encoding="utf-8")
        self.assertEqual(retro.news_waits(["ClaudeDevKit"]), 0)
        (folder / "b.md").write_text("- ClaudeDevKit | - | claude app | news x: 1 new line(s) in y\n", encoding="utf-8")
        self.assertEqual(retro.news_waits(["ClaudeDevKit"]), 1)
        self.assertEqual(retro.retro_reasons(["ClaudeDevKit"], {}), [], "the news have their own run")


if __name__ == "__main__":
    unittest.main()
