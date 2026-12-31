"""The sources of the regular search for useful practice (docs/features/find-useful-practice.md): the profile section that turns the
search on, the source files, and reading one source with no model. The runs are in `practice.py`.

Profile section `## useful-practice` of a project's `.claude/dev-kit.md`: a `| Setting | Value |` table with `every days` (how often
titles are read, 1-90), `topics` (comma separated, as in the source files), optional `question search` (`on` | `off`), `questions` and `sources`
(paths in the project, defaults below), and under the table free text, the project card: what the project is, what bothers it now, what
counts as a gain, what is set aside. `profile_errors` is what `tools/lint.py` checks.

Source files, tab-separated, one source a line, columns COLUMNS: the shared `practice-sources.tsv` of this plugin and a project's own
one. The address is the id. state: `on`; `tried` (looked at and not taken, `why` says why, so that no later hunt takes it up again); `off`. A line of the project's file wins
over the shared line of the same address. A line `# skip languages: ru, uk` in either file leaves out every source of those languages.

Kinds of address: `tg:<channel>` (the public page t.me/s/<channel>), a GitHub API query (through `gh`, its date moves), a Hacker News
search (JSON, its date moves), anything else as RSS/Atom. All of it is untrusted text; `open_url` takes only http(s) on public addresses."""
import html
import ipaddress
import json
import re
import socket
import subprocess
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ElementTree
from collections import namedtuple
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

SHARED = Path(__file__).resolve().parent.parent / "practice-sources.tsv"
SECTION = "useful-practice"
OWN_FILE = ".claude/practice-sources.tsv"
QUESTIONS_FILE = ".claude/practice-questions.md"
COLUMNS = ["state", "topics", "kind", "address", "title", "language", "grade", "added", "why"]
STATES = ("on", "off", "tried")
SETTINGS = {"every days", "topics", "question search", "questions", "sources"}
MAX_QUESTIONS = 5
WINDOW_DAYS = 30  # a post older than this is no news
FRESH_DAYS = 60  # a new source must have a post younger than this
TIMEOUT = 25
MAX_BYTES = 6_000_000
AGENT = "Mozilla/5.0 (compatible; feed-reader/1.0)"
SKIP_LANGUAGES = re.compile(r"^#\s*skip languages:\s*(.*)$", re.I)
CREATE_NO_WINDOW = 0x08000000

Source = namedtuple("Source", COLUMNS)
Post = namedtuple("Post", "when title text url")  # when: an aware datetime or None
Profile = namedtuple("Profile", "every topics question_search questions sources card")


# The profile and the files


def section_of(text):
    match = re.search(rf"^## {SECTION}[ \t]*$(.*?)(?=^## |\Z)", text.replace("\r\n", "\n"), re.M | re.S)
    return match.group(1) if match else None


def parse_profile(text):
    """(Profile | None, [errors]); None with no error when the project has no such section."""
    body = section_of(text)
    if body is None:
        return None, []
    rows, prose = {}, []
    for line in body.split("\n"):
        if not line.lstrip().startswith("|"):
            prose.append(line)
            continue
        cells = [cell.strip().strip("`") for cell in line.strip().strip("|").split("|")]
        if len(cells) == 2 and cells != ["Setting", "Value"] and not re.fullmatch(r"[:\- ]*", cells[0]):
            rows[cells[0]] = cells[1]
        elif len(cells) != 2:
            rows[line.strip()] = ""
    errors = [f"unknown setting '{name}'" for name in rows if name not in SETTINGS]
    every = rows.get("every days", "")
    if not (every.isdigit() and 1 <= int(every) <= 90):
        errors.append("'every days' must be a whole number from 1 to 90")
    topics = [topic.strip() for topic in rows.get("topics", "").split(",") if topic.strip()]
    if not topics:
        errors.append("'topics' is empty")
    search = rows.get("question search", "off")
    if search not in ("on", "off"):
        errors.append("'question search' must be on or off")
    card = "\n".join(prose).strip()
    if not card:
        errors.append("no project card (the text under the table)")
    if errors:
        return None, errors
    return Profile(int(every), topics, search == "on", rows.get("questions") or QUESTIONS_FILE, rows.get("sources") or OWN_FILE, card), []


def profile_errors(text):
    return parse_profile(text)[1]


def read_profile(root):
    """The project's Profile, or None when it has no good section."""
    try:
        return parse_profile((Path(root) / ".claude" / "dev-kit.md").read_text(encoding="utf-8-sig"))[0]
    except OSError:
        return None


def read_questions(path):
    """[(question, its whole block)] of a questions file: one `## <question>` heading each, at most MAX_QUESTIONS."""
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except OSError:
        return []
    blocks = re.split(r"^## +", text, flags=re.M)[1:]
    return [(block.split("\n")[0].strip(), block.strip()) for block in blocks if block.strip()][:MAX_QUESTIONS]


def read_file(path):
    """([Source], {languages left out}) of one source file; a missing file is empty, a malformed line raises ValueError."""
    try:
        lines = Path(path).read_text(encoding="utf-8-sig").splitlines()
    except FileNotFoundError:
        return [], set()
    found, skipped = [], set()
    for number, line in enumerate(lines, 1):
        skip = SKIP_LANGUAGES.match(line)
        if skip:
            skipped |= {part.strip() for part in skip.group(1).split(",") if part.strip()}
        if not line.strip() or line.startswith("#") or line.split("\t") == COLUMNS:
            continue
        cells = line.split("\t")
        if len(cells) != len(COLUMNS) or cells[0] not in STATES or not cells[3]:
            raise ValueError(f"{Path(path).name}:{number}: needs {len(COLUMNS)} tab-separated cells, the first one of {', '.join(STATES)}")
        found.append(Source(*cells))
    return found, skipped


def all_sources(root, own=OWN_FILE):
    """{address: Source} of the shared file and the project's own one, whatever their state."""
    shared, skipped = read_file(SHARED)
    mine, mine_skipped = read_file(Path(root) / own)
    found = {source.address: source for source in [*shared, *mine]}
    skipped |= mine_skipped
    return {address: source._replace(state="off") if source.language in skipped else source for address, source in found.items()}


def wanted(root, profile):
    """{address: Source} the project reads: switched on and of one of its topics."""
    return {address: source for address, source in all_sources(root, profile.sources).items()
            if source.state == "on" and set(profile.topics) & {topic.strip() for topic in source.topics.split(",")}}


def write_source(path, source):
    """Put the line of `source` into the file, in place of an older line of the same address."""
    path = Path(path)
    lines = path.read_text(encoding="utf-8-sig").splitlines() if path.exists() else ["\t".join(COLUMNS)]
    row = "\t".join(" ".join(str(cell).split()) for cell in source)
    kept = [line for line in lines if line.startswith("#") or line.split("\t")[3:4] != [source.address]]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join([*kept, row]) + "\n", encoding="utf-8", newline="\n")


# Reading a page


def public_address(url):
    """Raise ValueError unless `url` is http(s) and its host has only public addresses: an address comes from a stranger's page."""
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError("not an http address")
    for info in socket.getaddrinfo(parts.hostname, parts.port or 443, proto=socket.IPPROTO_TCP):
        if not ipaddress.ip_address(info[4][0].split("%")[0]).is_global:
            raise ValueError("not a public address")


class _Redirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        public_address(newurl)
        return super().redirect_request(request, fp, code, msg, headers, newurl)


def open_url(url):
    """(final address, content type, bytes) of a page."""
    url = urllib.parse.quote(url, safe="%/:=&?~#+!$,;'@()*[]")
    public_address(url)
    opener = urllib.request.build_opener(_Redirects)
    with opener.open(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=TIMEOUT) as response:
        parts, size, deadline = [], 0, time.monotonic() + 2 * TIMEOUT  # TIMEOUT alone is for each read: a slow server could hold a round
        while size < MAX_BYTES and (part := response.read1(65536)):
            parts.append(part)
            size += len(part)
            if time.monotonic() > deadline:
                raise TimeoutError("the page comes too slowly")
        return response.geturl(), response.headers.get_content_type(), b"".join(parts)


def gh_api(path):
    done = subprocess.run(["gh", "api", path], capture_output=True, timeout=60, creationflags=CREATE_NO_WINDOW if hasattr(subprocess, "STARTUPINFO") else 0)
    if done.returncode:
        raise ValueError(f"gh api failed: {done.stderr.decode('utf-8', 'replace')[:80]}")
    return done.stdout


def clean(text):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text or "")).split())


def parse_date(text):
    for read in (parsedate_to_datetime, lambda value: datetime.fromisoformat(value.strip().replace("Z", "+00:00"))):
        try:
            when = read(text)
            return when if when.tzinfo else when.replace(tzinfo=timezone.utc)
        except (ValueError, TypeError, IndexError, AttributeError):
            continue
    return None


def local_name(element):
    return element.tag.split("}")[-1] if isinstance(element.tag, str) else ""


def link_of(entry):
    links = [child for child in entry if local_name(child) == "link"]
    for child in links:
        if child.get("href") and child.get("rel", "alternate") == "alternate":
            return child.get("href")
    return next((child.text.strip() for child in links if child.text and child.text.strip()), "")


def absolute(base, link):
    try:
        return urllib.parse.urljoin(base, link) if link else ""
    except ValueError:  # a malformed link of one post
        return ""


def feed_posts(data, base=""):
    """(feed title, [Post]) of an RSS or Atom page; its relative links are resolved against `base`."""
    root = ElementTree.fromstring(data)
    title, posts = "", []
    for node in root.iter():
        name = local_name(node)
        if name in ("channel", "feed") and not title:
            title = clean(next((child.text for child in node if local_name(child) == "title"), ""))
        if name in ("item", "entry"):
            fields = {local_name(child): "".join(child.itertext()) for child in node}
            when = fields.get("published") or fields.get("pubDate") or fields.get("date") or fields.get("updated") or ""
            posts.append(Post(parse_date(when), clean(fields.get("title")),
                              clean(fields.get("description") or fields.get("summary") or fields.get("content") or fields.get("group"))[:300],
                              absolute(base, link_of(node))))
    return title, posts


def telegram_posts(channel, now, pages=4, get=open_url):
    """(channel title, [Post]) from the public page, back to WINDOW_DAYS or `pages` pages."""
    title, posts, before = "", [], ""
    for turn in range(pages):
        page = get(f"https://t.me/s/{channel}" + (f"?before={before}" if before else ""))[2].decode("utf-8", "replace")
        found = re.search(r'og:title" content="([^"]*)', page)
        title = title or clean(found.group(1) if found else "")
        parts = re.split(r'data-post="[^"/]+/(\d+)"', page)
        if len(parts) < 3:
            if not turn:  # closed, renamed, or the page changed: not a quiet channel
                raise ValueError("no posts on the public page")
            break
        old = False
        for number, body in zip(parts[1::2], parts[2::2]):
            when = re.search(r'<time[^>]*datetime="([^"]+)"', body)
            text = re.search(r"js-message_text[^>]*>(.*?)</div>", body, re.S)
            when = parse_date(when.group(1)) if when else None
            posts.append(Post(when, clean(text.group(1) if text else "")[:260], "", f"https://t.me/{channel}/{number}"))
            old = old or bool(when and now - when > timedelta(days=WINDOW_DAYS))
        before = min(int(number) for number in parts[1::2])
        if old:
            break
        time.sleep(0.5)
    return title, posts


def github_posts(address, now, gh=gh_api):
    since = (now - timedelta(days=WINDOW_DAYS)).date().isoformat()
    path = re.sub(r"(created|pushed)(?::|%3A)(?:>|%3E)=?\d{4}-\d\d-\d\d", lambda m: f"{m[1]}:>{since}", address.split("api.github.com/")[1])
    data = json.loads(gh(path.replace(" ", "+")))
    posts = []
    for row in data.get("items", []) if isinstance(data, dict) else data:
        if "full_name" in row:
            posts.append(Post(parse_date(row["created_at"]), row["full_name"], f"stars {row['stargazers_count']}; {clean(row.get('description'))}"[:300], row["html_url"]))
        elif "commit" in row:
            posts.append(Post(parse_date(row["commit"]["author"]["date"]), row["commit"]["message"].split("\n")[0], "", row["html_url"]))
        else:
            posts.append(Post(parse_date(row.get("published_at") or row.get("created_at") or ""), row.get("name") or row.get("title") or row.get("tag_name") or "",
                              clean(row.get("body"))[:300], row.get("html_url", "")))
    return "GitHub search", posts


def hacker_news_posts(address, now, get=open_url):
    since = int((now - timedelta(days=WINDOW_DAYS)).timestamp())
    page = get(re.sub(r"created_at_i(?:>|%3E)=?\d+", f"created_at_i%3E{since}", address))[2]
    return "Hacker News search", [Post(parse_date(hit["created_at"]), clean(hit.get("title")), f"points {hit.get('points')}",
                                       hit.get("url") or f"https://news.ycombinator.com/item?id={hit['objectID']}")
                                  for hit in json.loads(page)["hits"]]


def is_query(address):
    """A search: no hit in a month is an answer, not a dead source."""
    return any(part in address for part in ("api.github.com", "hn.algolia.com", "hnrss.org", "arxiv.org/api", "/search"))


def read_source(address, now=None):
    """(title, [Post]) of a source; raises when it cannot be read."""
    now = now or datetime.now(timezone.utc)
    if address.startswith("tg:"):
        return telegram_posts(address[3:], now)
    if "api.github.com/" in address:
        return github_posts(address, now)
    if "hn.algolia.com" in address:
        return hacker_news_posts(address, now)
    final, _, data = open_url(address)
    return feed_posts(data, final)


def find_feed(address):
    """The readable address behind what a session gives: itself, or the feed its page names."""
    if address.startswith("tg:") or "api.github.com/" in address or "hn.algolia.com" in address:
        return address
    channel = re.match(r"https?://t\.me/(?:s/)?(\w+)/?$", address)
    if channel:
        return f"tg:{channel.group(1)}"
    final, _, data = open_url(address)
    try:
        feed_posts(data)
        return address
    except ElementTree.ParseError:
        page = data.decode("utf-8", "replace")
    links = [re.search(r'href="?([^" >]+)', tag) for tag in re.findall(r"<link[^>]+>", page) if re.search(r"application/(rss|atom)\+xml", tag)]
    guesses = [html.unescape(link.group(1)) for link in links if link] + ["/feed", "/rss.xml", "/feed.xml", "/atom.xml", "/index.xml", "/rss"]
    for guess in guesses:
        candidate = urllib.parse.urljoin(final, guess)
        try:
            if feed_posts(open_url(candidate)[2])[1]:
                return candidate
        except Exception:  # the next guess
            continue
    raise ValueError("no feed found")


def probe(address, now=None):
    """The one check of a new source: {"address", "title", "ok", "why", "posts": the 20 newest}."""
    now = now or datetime.now(timezone.utc)
    try:
        address = find_feed(address)
        title, posts = read_source(address, now)
    except Exception as error:  # any failure is the answer: a script cannot read it
        return {"address": address, "title": "", "ok": False, "why": f"not readable: {str(error)[:100]}", "posts": []}
    dated = sorted((post for post in posts if post.when and post.title), key=lambda post: post.when, reverse=True)
    why = "" if dated else "no dated posts"
    if dated and now - dated[0].when > timedelta(days=FRESH_DAYS):
        why = f"the newest post is of {dated[0].when.date()}"
    return {"address": address, "title": title, "ok": not why, "why": why, "posts": dated[:20]}


def today_text():
    return date.today().isoformat()
