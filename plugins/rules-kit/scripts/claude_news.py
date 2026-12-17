"""The daily check of the official Claude news sources, with no model (docs/features/claude-updates-news.md).

The full `rules-kit scan` calls `check` once a day, when ClaudeDevKit is a known retro project. Each source is fetched,
turned into text (Markdown-like lines) and compared, line by line, with its saved copy; the copy is overwritten. The
lines that are new go to one added-text file per source and day, and `check` returns one finding line per changed
source, `- ClaudeDevKit | - | claude app | news <source>: <N> new line(s) in <added file>`; the scan routes it to the
set of the Claude app facts, so the ClaudeDevKit retro starts and hands only the added text to `dev-kit:facts-keeper`.
A source that cannot be fetched is skipped for the day (a `news <source>: fetch failed` line is printed, not routed);
a source seen for the first time stores its copy with no finding, so no first-day flood.

The news index (anthropic.com/news) is a list of posts: each new post is fetched and kept as its own copy
(`news-<slug>.md`), its whole text is the added text. The GitHub issues source keeps only bug issues of claude-code
with ISSUE_VOTES or more reactions, and the confirmed ones (label `oncall`: Anthropic staff took it), one line each
(the narrow filter; never the whole stream). The news index's category pages (NEWS_CATEGORIES) are not posts.

Folders (local, outside any repository): `<retro folder>/news/copies/<source>.md` (the copies), `.../news/added/
<day>-<source>.md` (the added text). `rules-kit news-copies --into <checkout>` copies the copies into
`docs/claude-news/` of that checkout (the retro's worktree), so git keeps every past version and a facts
entry can cite its copy file. Env RULES_KIT_NEWS: `off` skips the check; a folder path reads `<source>.txt` files
from it instead of the network (tests). With RULES_KIT_DIR set (a throwaway retro folder, as `record_events.THROWAWAY`)
and no RULES_KIT_NEWS, the check is skipped too, so no test reaches the network. No model call.
"""

import datetime
from collections import Counter
import html.parser
import json
import os
import re
import shutil
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ElementTree
from pathlib import Path

NEWS_ENV = "RULES_KIT_NEWS"
COPIES_INTO = Path("docs") / "claude-news"  # where `news-copies` puts them in a checkout (not in a plugin: the changelog alone is 1.7 MB)
ISSUE_VOTES = 50  # the reactions an open claude-code bug issue needs to count as a known defect
ADDED_MAX = 400  # the most added lines one source gives in a day (the rest is cut, with a note)
TIMEOUT = 30
AGENT = "Mozilla/5.0 (compatible; claude-news-check)"
NEWS_SITE = "https://www.anthropic.com"

# name -> (url, kind); kind: text (Markdown or plain), rss, news (the news index), issues (GitHub search JSON)
SOURCES = {
    "claude-code-changelog": ("https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md", "text"),
    "apps-changelog": ("https://claude.com/changelog/rss.xml", "rss"),
    "api-release-notes": ("https://platform.claude.com/docs/en/release-notes/overview.md", "text"),
    "anthropic-news": (NEWS_SITE + "/news", "news"),
    "models-overview": ("https://platform.claude.com/docs/en/about-claude/models/overview.md", "text"),
    "model-deprecations": ("https://platform.claude.com/docs/en/about-claude/model-deprecations.md", "text"),
    "status-incidents": ("https://status.claude.com/history.rss", "rss"),
    "claude-code-docs-index": ("https://code.claude.com/docs/llms.txt", "text"),
    "platform-docs-index": ("https://platform.claude.com/llms.txt", "text"),
    "claude-code-known-bugs": ("https://api.github.com/search/issues?q=" + urllib.parse.quote(
        f"repo:anthropics/claude-code is:issue is:open label:bug reactions:>={ISSUE_VOTES}")
        + "&sort=created&order=desc&per_page=100", "issues"),
    "claude-code-confirmed-bugs": ("https://api.github.com/search/issues?q=" + urllib.parse.quote(
        "repo:anthropics/claude-code is:issue is:open label:bug label:oncall")
        + "&sort=created&order=desc&per_page=100", "issues"),
}
NEWS_CATEGORIES = {"announcements", "features", "security", "policy", "partnerships", "product", "safeguards",
                   "societal-impacts", "economic-research", "research", "interpretability", "alignment"}


def fetch_url(url):
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return response.read().decode("utf-8", "replace")


def fixture_fetch(folder):
    """A fetch that reads `<folder>/<name>.txt`, the name being the source name or, for a news post, `news-<slug>`."""
    names = {url: name for name, (url, _) in SOURCES.items()}

    def fetch(url):
        name = names.get(url) or "news-" + url.rstrip("/").rsplit("/", 1)[-1]
        return (Path(folder) / f"{name}.txt").read_text(encoding="utf-8")
    return fetch


class _Text(html.parser.HTMLParser):
    """HTML to plain lines: no scripts, styles or page chrome; a block tag breaks the line."""
    SKIP = {"script", "style", "noscript", "svg", "head", "nav", "footer"}
    BLOCK = {"p", "div", "li", "br", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "section", "article", "time"}

    def __init__(self):
        super().__init__()
        self.parts, self.skip, self.links = [], 0, []

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        if tag in self.BLOCK:
            self.parts.append("\n")
        if tag == "a":
            self.links.append(dict(attrs).get("href") or "")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1
        if tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def html_text(page):
    parser = _Text()
    parser.feed(page)
    return "\n".join(line for line in (" ".join(raw.split()) for raw in "".join(parser.parts).split("\n")) if line)


def html_links(page):
    parser = _Text()
    parser.feed(page)
    return parser.links


def rss_text(page):
    """One block per item: `## <title>`, its date and link, its description as text."""
    root = ElementTree.fromstring(page)
    blocks = []
    for item in root.iter("item"):
        get = lambda tag: (item.findtext(tag) or "").strip()
        body = html_text(get("description"))
        blocks.append("\n".join(filter(None, [f"## {get('title')}", get("pubDate"), get("link"), body])))
    return "\n\n".join(blocks)


def issues_text(page):
    """One line per issue, oldest number first; no reaction counts (they change daily and would read as news)."""
    items = sorted(json.loads(page).get("items", []), key=lambda item: item["number"])
    return "\n".join(f"- #{item['number']} {item['title'].strip()} "
                     f"[{', '.join(sorted(label['name'] for label in item.get('labels', [])))}] {item['html_url']}"
                     for item in items)


def news_slugs(page):
    """The post slugs the news index links to, in page order, each once."""
    seen = []
    for href in html_links(page):
        match = re.match(r"^(?:https://www\.anthropic\.com)?/news/([a-z0-9][a-z0-9-]*)/?$", href)
        if match and match.group(1) not in seen and match.group(1) not in NEWS_CATEGORIES:
            seen.append(match.group(1))
    return seen


def to_text(kind, page):
    if kind == "rss":
        return rss_text(page)
    if kind == "issues":
        return issues_text(page)
    if kind == "news":
        return "\n".join(f"- {NEWS_SITE}/news/{slug}" for slug in news_slugs(page))
    return page


def added_lines(old, new):
    """The lines of `new` that `old` does not have (blank lines left out), in the order of `new`; a line `new` holds
    more times than `old` counts as added (a repeated "- Improved performance" in a new changelog entry)."""
    known = Counter(old.splitlines())
    added = []
    for line in new.splitlines():
        if known[line] > 0:
            known[line] -= 1
        elif line.strip():
            added.append(line)
    return added


def check(folder, day=None, fetch=None, out=None):
    """Fetch every source, overwrite its copy, write the added text; return the finding lines."""
    setting = os.environ.get(NEWS_ENV, "")
    if setting == "off" or not setting and os.environ.get("RULES_KIT_DIR"):
        return []  # off, or a throwaway retro folder (tests) with no fixture folder: never the network
    fetch = fetch or (fixture_fetch(setting) if setting else fetch_url)
    day = day or datetime.date.today().isoformat()
    copies, added_dir = Path(folder) / "news" / "copies", Path(folder) / "news" / "added"
    copies.mkdir(parents=True, exist_ok=True)
    lines = []

    def compare(name, text):
        """Overwrite the copy of `name`; return the added lines (None: a first copy, never news)."""
        path = copies / f"{name}.md"
        first = not path.exists()
        old = "" if first else path.read_text(encoding="utf-8")
        if text != old:
            path.write_text(text, encoding="utf-8")
        return None if first else added_lines(old, text)

    def report(name, new):
        if not new:
            return
        cut = len(new) - ADDED_MAX
        body = new[:ADDED_MAX] + ([f"... {cut} more line(s) cut; the whole page is in its copy"] if cut > 0 else [])
        added_dir.mkdir(parents=True, exist_ok=True)
        path = added_dir / f"{day}-{name}.md"
        url = SOURCES[name][0] if name in SOURCES else f"{NEWS_SITE}/news/{name[len('news-'):]}"
        if path.exists():  # a second run the same day: the earlier lines stay for the retro
            with open(path, "a", encoding="utf-8") as handle:
                handle.write("\n".join(body) + "\n")
            lines.append(f"- ClaudeDevKit | - | claude app | news {name}: {len(new)} new line(s) in {path.as_posix()}")
            return
        path.write_text(f"# {name}: new lines on {day}\n\nSource: {url}\nCopy: {COPIES_INTO.as_posix()}/{name}.md\n\n"
                        + "\n".join(body) + "\n", encoding="utf-8")
        lines.append(f"- ClaudeDevKit | - | claude app | news {name}: {len(new)} new line(s) in {path.as_posix()}")

    for name, (url, kind) in SOURCES.items():
        try:
            page = fetch(url)
            text = to_text(kind, page)
        except Exception as error:  # a failed source waits for tomorrow; the others go on
            print(f"news {name}: fetch failed: {str(error)[:120]}", file=out)
            continue
        first = not (copies / f"{name}.md").exists()
        new = compare(name, text)
        if kind != "news":
            report(name, new)
            continue
        for line in [] if first else new:  # a new post: its own copy, its whole text is the news
            slug = line.rsplit("/", 1)[-1]
            try:
                post = html_text(fetch(f"{NEWS_SITE}/news/{slug}"))
            except Exception as error:  # out of the index copy again, so tomorrow it is new once more
                print(f"news news-{slug}: fetch failed: {str(error)[:120]}", file=out)
                index = copies / f"{name}.md"
                index.write_text("\n".join(kept for kept in index.read_text(encoding="utf-8").splitlines()
                                           if kept != line), encoding="utf-8")
                continue
            (copies / f"news-{slug}.md").touch()  # a first copy of a post is still news: start from an empty copy
            report(f"news-{slug}", compare(f"news-{slug}", post))
    return lines


def copy_into(folder, checkout, out=None):
    """Copy the saved copies into `plugins/dev-kit/claude-news/` of `checkout`; print how many changed."""
    source = Path(folder) / "news" / "copies"
    target = Path(checkout) / COPIES_INTO
    target.mkdir(parents=True, exist_ok=True)
    changed = 0
    for path in sorted(source.glob("*.md")) if source.is_dir() else []:
        goal = target / path.name
        if not goal.exists() or goal.read_bytes() != path.read_bytes():
            shutil.copyfile(path, goal)
            changed += 1
    print(f"news copies: {changed} changed in {target.as_posix()}", file=out)
    return 0
