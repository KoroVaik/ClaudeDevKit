"""The daily check of the official Claude news sources, with no model (docs/features/claude-updates-news.md).

The full `rules-kit scan` calls `check` once a day, when ClaudeDevKit is a known retro project. Each source is fetched,
turned into text (Markdown-like lines) and compared, line by line, with its saved copy; the copy is overwritten. The
lines that are new go to one added-text file per source and day, and `check` returns one finding line per changed
source, `- ClaudeDevKit | - | claude app | news <source>: <N> new line(s) in <added file>`; the scan routes it to the
set of the Claude app facts, so the ClaudeDevKit retro starts and hands only the added text to `dev-kit:facts-keeper`.
A source that cannot be fetched is skipped for the day (a `news <source>: fetch failed` line is printed, not routed);
a source seen for the first time stores its copy with no finding, so no first-day flood.

The news index (anthropic.com/news) is a list of posts: each new post is fetched and kept as its own copy
(`news-<slug>.md`), its whole text is the added text. The help center's Account management collection, where Anthropic
puts its promotions, is read the same way (`help-<id>-<slug>.md`). An index page with no link counts as a failed fetch. The GitHub issues source keeps only bug issues of claude-code
with ISSUE_VOTES or more reactions, and the confirmed ones (label `oncall`: Anthropic staff took it), one line each
(the narrow filter; never the whole stream). The news index's category pages (NEWS_CATEGORIES) are not posts.

Folders (local, outside any repository): `<retro folder>/news/copies/<source>.md` (the copies), `.../news/added/
<day>-<source>.md` (the added text), `.../news/versions/<day>/<source>.md` (the day's last text of each source that
changed that day, kept VERSION_DAYS). `rules-kit news-copies --into <checkout>` makes one commit per day of `versions`
not committed there yet (message `Claude news copies <day>`, found again in the checkout's log), oldest first, in
`docs/claude-news/` of that checkout (the retro's worktree), then writes the current copies, so git keeps the version
of every day, also when days passed between two retros, and a facts entry can cite its copy file. Env RULES_KIT_NEWS: `off` skips the check; a folder path reads `<source>.txt` files
from it instead of the network (tests). With RULES_KIT_DIR set (a throwaway retro folder, as `record_events.THROWAWAY`)
and no RULES_KIT_NEWS, the check is skipped too, so no test reaches the network. No model call here; the new texts of JUDGED sources go to `claude_benefits.run`, which asks a small
model whether they give the owner a temporary benefit and queues the phone pushes.
"""

import datetime
from collections import Counter
import html.parser
import json
import os
import re
import shutil
import subprocess
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ElementTree
from pathlib import Path

import claude_benefits

NEWS_ENV = "RULES_KIT_NEWS"
COPIES_INTO = Path("docs") / "claude-news"  # where `news-copies` puts them in a checkout (not in a plugin: the changelog alone is 1.7 MB)
ISSUE_VOTES = 50  # the reactions an open claude-code bug issue needs to count as a known defect
ADDED_MAX = 400  # the most added lines one source gives in a day (the rest is cut, with a note)
VERSION_DAYS = 30  # a day's versions are kept locally this long, so a retro that came late or was dropped loses none
COMMIT_TITLE = "Claude news copies"  # `<title> <day>`: the commit of one day's versions, and how a later run knows it
TIMEOUT = 30
AGENT = "Mozilla/5.0 (compatible; claude-news-check)"
NEWS_SITE = "https://www.anthropic.com"
HELP_ARTICLES = "https://support.claude.com/en/articles"

# name -> (url, kind); kind: text (Markdown or plain), rss, news and help (an index of pages), issues (GitHub search JSON)
SOURCES = {
    "claude-code-changelog": ("https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md", "text"),
    "apps-changelog": ("https://claude.com/changelog/rss.xml", "rss"),
    "api-release-notes": ("https://platform.claude.com/docs/en/release-notes/overview.md", "text"),
    "anthropic-news": (NEWS_SITE + "/news", "news"),
    "help-account": ("https://support.claude.com/en/collections/9811145-account-management", "help"),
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
PAGES = {"news": NEWS_SITE + "/news/", "help": HELP_ARTICLES + "/"}  # index kind (its copies' prefix) -> its pages
JUDGED = {"apps-changelog", "anthropic-news", "help-account"}  # sources that may announce a temporary benefit
NEWS_CATEGORIES = {"announcements", "features", "security", "policy", "partnerships", "product", "safeguards",
                   "societal-impacts", "economic-research", "research", "interpretability", "alignment"}


def fetch_url(url):
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return response.read().decode("utf-8", "replace")


def fixture_fetch(folder):
    """A fetch that reads `<folder>/<name>.txt`, the name being the source name, `news-<slug>` or `help-<slug>`
    for a page of an index, or `rumours`."""
    names = {url: name for name, (url, _) in SOURCES.items()}
    names[claude_benefits.RUMOUR_FEED] = "rumours"

    def fetch(url):
        name = names.get(url) or page_name(url)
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


def help_slugs(page):
    """The `<id>-<slug>` of the articles a help center collection links to, in page order, each once."""
    found = (re.match(r"^(?:https://support\.claude\.com)?/en/articles/(\d+[a-z0-9-]*)/?$", href)
             for href in html_links(page))
    return list(dict.fromkeys(match.group(1) for match in found if match))


def page_name(url):
    """The copy name of a page of an index: `news-<slug>` or `help-<slug>`; None for another address."""
    for kind, start in PAGES.items():
        if url.startswith(start):
            return f"{kind}-{url[len(start):].strip('/')}"
    return None


def page_text(kind, page):
    """The text of a page of an index; a help article without what follows it (feedback, related articles)."""
    text = html_text(page)
    return text.split("\nDid this answer your question?")[0] if kind == "help" else text


def feed_titles(page):
    """[(link, title)] of an RSS feed."""
    return [((item.findtext("link") or "").strip(), (item.findtext("title") or "").strip())
            for item in ElementTree.fromstring(page).iter("item")]


def to_text(kind, page):
    if kind == "rss":
        return rss_text(page)
    if kind == "issues":
        return issues_text(page)
    if kind in PAGES:
        slugs = news_slugs(page) if kind == "news" else help_slugs(page)
        if not slugs:  # a changed layout: an empty copy would make every page new the next day
            raise ValueError("no page links in the index")
        return "\n".join(f"- {PAGES[kind]}{slug}" for slug in slugs)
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


def check(folder, day=None, fetch=None, out=None, ask=None, now=None):
    """Fetch every source, overwrite its copy, write the added text; return the finding lines. `ask`, `now`: for tests
    of the benefit pushes (`claude_benefits.run`)."""
    setting = os.environ.get(NEWS_ENV, "")
    if setting == "off" or not setting and os.environ.get("RULES_KIT_DIR"):
        return []  # off, or a throwaway retro folder (tests) with no fixture folder: never the network
    fetch = fetch or (fixture_fetch(setting) if setting else fetch_url)
    day = day or datetime.date.today().isoformat()
    copies, added_dir = Path(folder) / "news" / "copies", Path(folder) / "news" / "added"
    copies.mkdir(parents=True, exist_ok=True)
    versions = Path(folder) / "news" / "versions"
    for old_day in versions.iterdir() if versions.is_dir() else []:
        if old_day.name < (datetime.date.fromisoformat(day) - datetime.timedelta(days=VERSION_DAYS)).isoformat():
            shutil.rmtree(old_day, ignore_errors=True)
    lines, fresh = [], []

    def compare(name, text):
        """Overwrite the copy of `name`; return the added lines (None: a first copy, no news for the facts keeper)."""
        path = copies / f"{name}.md"
        first = not path.exists()
        old = "" if first else path.read_text(encoding="utf-8")
        if text != old:
            path.write_text(text, encoding="utf-8")
            (versions / day).mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, versions / day / path.name)
        return None if first else added_lines(old, text)

    def report(name, new):
        if not new:
            return
        cut = len(new) - ADDED_MAX
        body = new[:ADDED_MAX] + ([f"... {cut} more line(s) cut; the whole page is in its copy"] if cut > 0 else [])
        added_dir.mkdir(parents=True, exist_ok=True)
        path = added_dir / f"{day}-{name}.md"
        url = source_url(name)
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
            text = served = to_text(kind, page)
            index = copies / f"{name}.md"
            if kind == "help" and index.exists():  # an article once listed stays: a page served in part makes none new later
                text = "\n".join(dict.fromkeys(text.splitlines() + index.read_text(encoding="utf-8").splitlines()))
        except Exception as error:  # a failed source waits for tomorrow; the others go on
            print(f"news {name}: fetch failed: {str(error)[:120]}", file=out)
            continue
        first = not (copies / f"{name}.md").exists()
        new = compare(name, text)
        if kind not in PAGES:
            report(name, new)
            if (first or new) and name in JUDGED:  # a first copy may already hold a live benefit
                fresh.append({"name": f"{name} {day}", "url": url, "text": text if first else "\n".join(new)})
            continue
        # Pages listed before the benefits were checked are read once: all at a first look, later the help center's.
        for line in served.splitlines() if name in JUDGED and (first or kind == "help") else []:
            page_url = line[2:]
            copy = page_name(page_url)
            if (copies / f"{copy}.md").exists() or line in (new or []):
                continue
            try:
                post = page_text(kind, fetch(page_url))
            except Exception as error:  # with no copy it is tried again tomorrow
                print(f"news {copy}: fetch failed: {str(error)[:120]}", file=out)
                continue
            compare(copy, post)
            fresh.append({"name": copy, "url": page_url, "text": post, "whole": True})
        for line in [] if first else new:  # a new page: its own copy, its whole text is the news
            slug = line.rsplit("/", 1)[-1]
            page_url, copy = PAGES[kind] + slug, f"{kind}-{slug}"
            try:
                post = page_text(kind, fetch(page_url))
            except Exception as error:  # out of the index copy again, so tomorrow it is new once more
                print(f"news {copy}: fetch failed: {str(error)[:120]}", file=out)
                index = copies / f"{name}.md"
                index.write_text("\n".join(kept for kept in index.read_text(encoding="utf-8").splitlines()
                                           if kept != line), encoding="utf-8")
                continue
            (copies / f"{copy}.md").touch()  # a first copy of a page is still news: start from an empty copy
            new_lines = compare(copy, post)
            report(copy, new_lines)
            if new_lines and name in JUDGED:
                fresh.append({"name": copy, "url": page_url, "text": post, "whole": True})

    def read_page(url):
        kind = (page_name(url) or "").split("-")[0]
        return page_text(kind, fetch(url)) if kind else None

    try:
        claude_benefits.run(folder, day, fresh, read_page, lambda: feed_titles(fetch(claude_benefits.RUMOUR_FEED)),
                            ask=ask, now=now, out=out)
    except Exception as error:  # the pushes never cost the facts their news
        print(f"benefit check failed: {str(error)[:160]}", file=out)
    return lines


def source_url(name):
    """The page of a copy file name (without `.md`)."""
    if name in SOURCES:
        return SOURCES[name][0]
    kind, _, slug = name.partition("-")
    return PAGES[kind] + slug


def git(checkout, *args):
    return subprocess.run(["git", "-C", str(checkout), *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=120)


def put(paths, target):
    """Copy the files whose content differs into `target`; return how many."""
    changed = 0
    for path in paths:
        goal = target / path.name
        if not goal.exists() or goal.read_bytes() != path.read_bytes():
            shutil.copyfile(path, goal)
            changed += 1
    return changed


def copy_into(folder, checkout, out=None):
    """Bring the copies into `docs/claude-news/` of `checkout`: one commit per day of versions its log does not hold
    yet, then the current copies, left for the caller to commit; print how many files changed. In a folder with no
    git only the current copies are written. 1 when a commit fails (that day waits for the next run)."""
    news = Path(folder) / "news"
    target = Path(checkout) / COPIES_INTO
    target.mkdir(parents=True, exist_ok=True)
    days = sorted(path for path in (news / "versions").iterdir() if path.is_dir()) if (news / "versions").is_dir() else []
    log = git(checkout, "log", "--format=%s", f"--grep=^{COMMIT_TITLE} ") if days else None
    if log is not None and log.returncode == 0:
        done = {title for title in log.stdout.splitlines()  # a hand-written title with more words is not a day's copy
                if re.fullmatch(re.escape(COMMIT_TITLE) + r" \d{4}-\d{2}-\d{2}", title)}
        newest = max((title.rsplit(" ", 1)[-1] for title in done), default="")
        for day in days:
            title = f"{COMMIT_TITLE} {day.name}"
            if title in done or day.name < newest:  # an older day after a newer one would put old text back
                continue
            files = sorted(day.glob("*.md"))
            if not put(files, target):
                continue
            names = [(COPIES_INTO / path.name).as_posix() for path in files]
            body = "\n".join(f"Source: {source_url(path.stem)}" for path in files)
            added = git(checkout, "add", "--", *names)
            if added.returncode == 0 and git(checkout, "diff", "--cached", "--quiet", "--", *names).returncode == 0:
                continue  # the same text but for line ends
            made = git(checkout, "commit", "-m", title, "-m", body, "--", *names) if added.returncode == 0 else added
            if made.returncode:
                print(f"news copies: the commit of {day.name} failed: {(made.stderr or made.stdout).strip()[:200]}", file=out)
                return 1
            print(f"news copies: committed {day.name}, {len(files)} file(s)", file=out)
    copies = news / "copies"
    changed = put(sorted(copies.glob("*.md")) if copies.is_dir() else [], target)
    print(f"news copies: {changed} changed in {target.as_posix()}", file=out)
    return 0
