"""The regular search for useful practice for each project that turns it on (docs/features/find-useful-practice.md).

    practice.py due [--project DIR]             the project's `## schedule` line runs it hourly: starts the background work when some is due, and
                                                prints one find when a push is allowed now (that wakes the Lead). Exit 1 when the work failed
                                                FAILS_TOLD (or ROUND_FAILS_TOLD) times in a row (the Watcher then tells the Lead once).
    practice.py work [--project DIR]            the background work itself (below)
    practice.py status [--project DIR]          what was read, what waits, which sources are muted
    practice.py list | show <n> [--project DIR]                         the finds
    practice.py answer <n> yes|no|later [--why TEXT] [--project DIR]    the owner's answer to a find
    practice.py source check <address>... | add <address> ... | tried <address> --why TEXT | off <address> --why TEXT
Also as `rules-kit practice ...`. The profile section and the source files: `practice_sources.py`.

`work`, one at a time on the PC (WORK_LOCK), no session anywhere:
1. The round, once a day for all projects together, no model: every source some project wants is read once; its posts of the last WINDOW_DAYS days
   go into `items`. A post already there by address or by title (a repost) only gets one more source. A day when over half of the sources fail
   counts as no network and is not marked.
2. When the project's term (`every days`) has come: its open question searched longest ago (web search, when the search is on), then the titles no
   call judged for it yet, in lots of about LOT to Sonnet with no tools. A lot is judged only after a valid answer; the rest waits for the next try.
3. At most OPENED picks, best first, are fetched by this script and checked against the project by one call that can only read files,
   those of the project and the fetched texts. Every verdict goes to the project's finds.
Before each model call: the owner's stop of everything automatic (all its modes) and the weekly limit (`held`). A failed term is tried again after RETRY_H hours.

Data, local (`<rules-kit folder>/practice/`): `practice.db` (TABLES) and `finds-<project>.json`, a list of the checked finds with the owner's answer;
`work-<project>.log`.
Tests set RULES_KIT_DIR; there nothing is started by itself."""
import argparse
import concurrent.futures
import contextlib
import json
import os
import re
import sqlite3
import sys
import time
import traceback
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I leaves the script's own folder out
import claude_ask  # noqa: E402
import claude_news  # noqa: E402
import practice_sources as sources  # noqa: E402
import record_events  # noqa: E402
import rules_dir  # noqa: E402
import slot_plugin  # noqa: E402
from autostart_stop import autostart_stopped  # noqa: E402

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"
WORK_LOCK = "work.lock"
WORK_STALE_S = 3 * 3600  # longer than the longest run
LOT, LOTS_AT_ONCE = 400, 4  # titles in a call
PICK_MODEL, PICK_WAIT_S = "sonnet", 400
CHECK_MODEL, CHECK_EFFORT, CHECK_WAIT_S = "opus", "medium", 1500
QUESTION_WAIT_S = 600
OPENED = 15  # the most articles one term opens
ARTICLE_CHARS = 20000
PUSH_DAYS, PUSH_HOURS = 7, (8, 23)  # a project's finds come at most one in PUSH_DAYS, at local hours from the first up to the second
PUSH_CHARS = 190  # the phone's line holds 200
DEAD_DAYS, SILENT_DAYS, MUTED_DAYS = 14, 90, 60  # days of failures, days with no post, days a muted source rests
NOISY_TITLES = 200  # titles judged for a project with none opened
RETRY_H = 20
FAILS_TOLD = 3  # model steps, tried once in RETRY_H
ROUND_FAILS_TOLD = 24  # rounds, tried hourly
HOLD_PCT, LAST_DAY_PCT = 90, 95  # the weekly limit, as the retro's hold in dev-kit's limits.md
ARXIV_GAP_S = 6
LOG_BYTES = 200_000
TABLES = """
CREATE TABLE IF NOT EXISTS items(id INTEGER PRIMARY KEY, url TEXT, title TEXT, text TEXT, day TEXT);
CREATE TABLE IF NOT EXISTS keys(key TEXT PRIMARY KEY, item INTEGER);
CREATE TABLE IF NOT EXISTS found(item INTEGER, address TEXT, PRIMARY KEY(item, address));
CREATE TABLE IF NOT EXISTS judged(project TEXT, item INTEGER, at REAL, state TEXT, score INTEGER, why TEXT, PRIMARY KEY(project, item));
CREATE TABLE IF NOT EXISTS sources(address TEXT PRIMARY KEY, failing REAL, newest TEXT, muted REAL, why TEXT);
CREATE TABLE IF NOT EXISTS noisy(project TEXT, address TEXT, muted REAL, PRIMARY KEY(project, address));
CREATE TABLE IF NOT EXISTS projects(name TEXT PRIMARY KEY, root TEXT, gathered TEXT, read_at REAL, tried_at REAL, fails INTEGER DEFAULT 0, why TEXT,
    round_fails INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS questions(project TEXT, question TEXT, at REAL, PRIMARY KEY(project, question));
"""  # judged.state: no | pick (waits for the check) | opened | left (a pick over OPENED)


class Held(Exception):
    """The owner's stop or the weekly limit holds the model calls: the work goes on another day, and nothing failed."""


# State


def folder():
    path = rules_dir.data_dir() / "practice"
    path.mkdir(parents=True, exist_ok=True)
    return path


@contextlib.contextmanager
def store():
    with contextlib.closing(sqlite3.connect(folder() / "practice.db", timeout=30)) as conn:
        conn.row_factory = sqlite3.Row
        conn.executescript(TABLES)
        with conn:
            yield conn


def finds_path(name):
    return folder() / f"finds-{name.lower()}.json"


def load_finds(name):
    try:
        return json.loads(finds_path(name).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []  # a broken file raises: a refused idea must not come back because its record was lost


def save_finds(name, finds):
    path = finds_path(name)
    tmp = path.with_name(f"{path.stem}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(finds, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


@contextlib.contextmanager
def finds_of(name):
    """The project's finds under a lock, saved at the end."""
    from retro import file_lock
    with file_lock(folder() / f"finds-{name.lower()}.lock", 15, 60) as held:
        if not held:
            raise OSError("the finds are locked by another command")
        finds = load_finds(name)
        yield finds
        save_finds(name, finds)


def limit_reading(now):
    """(per cent of the weekly limit used, epoch of its reset) from the status line's log, or None."""
    log = os.environ.get("DEV_KIT_USAGE_LOG")
    data = None if log else slot_plugin.data_dir("paid-api")
    path = Path(log) if log else data / "usage-log.jsonl" if data else None
    try:
        with open(path, "rb") as handle:
            handle.seek(max(0, os.path.getsize(path) - 200_000))
            lines = handle.read().decode("utf-8", "replace").splitlines()
    except (OSError, TypeError):
        return None
    for line in reversed(lines):
        with contextlib.suppress(ValueError, TypeError, KeyError, AttributeError):
            row = json.loads(line)
            if float(row["week_resets"]) > now:
                return float(row["week_pct"]), float(row["week_resets"])
    return None


def held(now=None):
    """Why no model call may start now, or ''."""
    now = now or time.time()
    if autostart_stopped():
        return "the owner stopped everything automatic"
    reading = limit_reading(now)
    if reading and reading[0] >= (LAST_DAY_PCT if reading[1] - now <= 86400 else HOLD_PCT):
        return f"the weekly limit is at {reading[0]:.0f}%"
    return ""


# The round


def url_key(url):
    try:
        parts = sources.urllib.parse.urlsplit(url.strip())
    except ValueError:  # a malformed link of one post must not stop the round
        return ""
    query = "&".join(part for part in parts.query.split("&") if part and not part.startswith(("utm_", "ref=", "source=")))
    return "u:" + (parts.netloc.lower().removeprefix("www.") + parts.path.rstrip("/") + ("?" + query if query else ""))


def title_key(title, source):
    """The key a repost shares; a release or a commit is one only inside its own source («v1.2»)."""
    key = re.sub(r"\W", "", title.lower())[:90]
    if source.kind in ("releases", "commits", "github"):
        return f"t:{source.address}:{key}"
    return f"t:{key}" if len(key) >= 12 else ""


def keep_post(conn, post, source):
    title = post.title if source.kind not in ("releases", "commits") else f"{source.title}: {post.title}"
    keys = [key for key in (url_key(post.url) if post.url else "", title_key(post.title, source)) if key]
    if not keys or not post.title:
        return
    marks = ",".join("?" * len(keys))
    known = conn.execute(f"SELECT item FROM keys WHERE key IN ({marks}) ORDER BY key DESC", keys).fetchone()  # the address (u:) before the title (t:)
    if known and len(keys) == 2 and not conn.execute("SELECT 1 FROM keys WHERE key=?", (keys[0],)).fetchone() \
            and conn.execute("SELECT 1 FROM found WHERE item=? AND address=?", (known["item"], source.address)).fetchone():
        known = None  # the next issue of a series with one title («Papers of the week»), not a repost
    item = known["item"] if known else conn.execute("INSERT INTO items(url, title, text, day) VALUES(?,?,?,?)", (
        post.url, title[:300], post.text[:200], post.when.date().isoformat())).lastrowid
    conn.executemany("INSERT OR IGNORE INTO keys VALUES(?,?)", [(key, item) for key in keys])
    conn.execute("INSERT OR IGNORE INTO found VALUES(?,?)", (item, source.address))


def note_source(conn, source, posts, error, now):
    """Keep how the source answered, and mute a dead or silent one for MUTED_DAYS."""
    row = conn.execute("SELECT * FROM sources WHERE address=?", (source.address,)).fetchone()
    failing, newest = (row["failing"], row["newest"]) if row else (None, None)
    why = ""
    if error:
        failing = failing or now
        if now - failing >= DEAD_DAYS * 86400:
            why = f"no answer for {DEAD_DAYS} days: {error}"
    else:
        failing = None
        newest = max([post.when.date().isoformat() for post in posts if post.when], default=newest)
        silent = newest and newest < (datetime.fromtimestamp(now) - timedelta(days=SILENT_DAYS)).date().isoformat()
        if silent and not sources.is_query(source.address):
            why = f"no post since {newest}"
    conn.execute("INSERT OR REPLACE INTO sources VALUES(?,?,?,?,?)", (source.address, failing, newest, now + MUTED_DAYS * 86400 if why else None, why))


def active_projects(conn):
    """[(name, root, Profile)] of the projects that ran `due` and still have the section."""
    found = []
    for row in conn.execute("SELECT name, root FROM projects ORDER BY name"):
        profile = sources.read_profile(row["root"])
        if profile:
            found.append((row["name"], row["root"], profile))
    return found


def gather(read=None, now=None, out=None):
    """The round of the day; True when it was made."""
    read = read or sources.read_source
    now = now or time.time()
    moment = datetime.fromtimestamp(now, timezone.utc)
    with store() as conn:
        projects = active_projects(conn)
        muted = {row["address"] for row in conn.execute("SELECT address FROM sources WHERE muted > ?", (now,))}
    wanted = {}
    for name, root, profile in projects:
        try:
            wanted.update(sources.wanted(root, profile))
        except ValueError as error:  # its own `due` tells its Lead; the others go on
            print(f"round: the sources of {name} are left out: {error}", file=out)
    todo = [source for address, source in wanted.items() if address not in muted]

    def one(source):
        try:
            return source, read(source.address, moment)[1], ""
        except Exception as error:  # one source never stops the round
            return source, [], str(error)[:100] or type(error).__name__
    slow = [source for source in todo if "arxiv.org" in source.address]
    with concurrent.futures.ThreadPoolExecutor(10) as pool:
        answers = list(pool.map(one, [source for source in todo if source not in slow]))
    for number, source in enumerate(slow):  # arXiv wants one call in some seconds
        if number and read is sources.read_source:
            time.sleep(ARXIV_GAP_S)
        answers.append(one(source))
    failed = [source.address for source, _, error in answers if error]
    if answers and len(failed) * 2 > len(answers):
        print(f"round: {len(failed)} of {len(answers)} sources failed: no network? not marked", file=out)
        return False
    oldest = moment - timedelta(days=sources.WINDOW_DAYS)
    with store() as conn:
        for source, posts, error in answers:
            note_source(conn, source, posts, error, now)
            for post in posts:
                if post.when and oldest <= post.when <= moment + timedelta(days=1):
                    keep_post(conn, post, source)
        for name, _, _ in projects:
            conn.execute("UPDATE projects SET gathered=?, round_fails=0 WHERE name=?", (date.fromtimestamp(now).isoformat(), name))
        conn.execute("UPDATE items SET text='' WHERE day < ?", ((moment - timedelta(days=90)).date().isoformat(),))
    print(f"round: {len(answers)} sources, {len(failed)} failed: {', '.join(failed[:10])}", file=out)
    return True


# The model steps


def asker(name, out):
    """`ask(step, system, text, **options)` for one project: the answer's JSON array, or None after two tries. Raises Held."""
    def ask(step, system, text, **options):
        """The last failure stays in `ask.trouble`."""
        for _ in range(2):
            why = held()
            if why:
                raise Held(why)
            try:
                answer, reply = claude_ask.ask(folder() / "calls" / f"{name.lower()}-{step}", system, text, **options)
            except Exception as error:
                ask.trouble = f"{step}: call failed: {str(error)[:160]}"
                print(ask.trouble, file=out)
                continue
            record_call(name, reply, options.get("model", ""))
            rows = json_array(answer)
            if rows is not None:
                return rows
            ask.trouble = f"{step}: no JSON array in the answer"
            print(ask.trouble, file=out)
        return None
    return ask


def json_array(answer):
    """The list of objects in a model's answer, or None."""
    match = re.search(r"\[.*\]", answer, re.S)
    try:
        rows = json.loads(match[0]) if match else None
    except ValueError:
        return None
    return rows if isinstance(rows, list) and all(isinstance(row, dict) for row in rows) else None


def record_call(name, reply, model):
    """The tokens of a call as a line of the store of records: it leaves no transcript to count."""
    usage = reply.get("usage") if isinstance(reply.get("usage"), dict) else {}
    made = usage.get("cache_creation") if isinstance(usage.get("cache_creation"), dict) else {}
    hour = made.get("ephemeral_1h_input_tokens") or 0
    models = reply.get("modelUsage") if isinstance(reply.get("modelUsage"), dict) else {}
    record_events.append("model_call", source="rules-kit", project=name, session=reply.get("session_id"), name=f"Practice: {name}",
                         model=next((full for full in models if model in full), model), input=usage.get("input_tokens") or 0,
                         output=usage.get("output_tokens") or 0, cache_read=usage.get("cache_read_input_tokens") or 0,
                         cache_write_5m=(usage.get("cache_creation_input_tokens") or 0) - hour, cache_write_1h=hour)


def score_of(row):
    try:
        return max(1, min(5, int(row.get("score") or 1)))
    except (TypeError, ValueError):
        return 1


def ideas_text(finds, all_of_them):
    """The ideas already looked at, one line each: for the titles only those that passed or that the owner answered."""
    lines = []
    for find in finds[-200:]:
        if not find["read"]:  # says nothing of its idea
            continue
        if all_of_them or find["verdict"] == "pass" or find.get("answer"):
            answer = f"; the owner: {find['answer']} {find.get('reason') or ''}".rstrip() if find.get("answer") else ""
            lines.append(f"{find['n']}. {find.get('claim') or find['title']} ({find['verdict']}{answer})")
    return "\n".join(lines) or "none"


def waiting_titles(conn, name, wanted, every, now):
    """[(item id, line for the model)] the project has not judged: young enough, from a source it wants and has not muted."""
    since = (datetime.fromtimestamp(now) - timedelta(days=max(sources.WINDOW_DAYS, every + 5))).date().isoformat()
    noisy = {row["address"] for row in conn.execute("SELECT address FROM noisy WHERE project=? AND muted > ?", (name, now))}
    lines = {}
    for row in conn.execute("SELECT i.id, i.title, i.text, i.day, f.address FROM items i JOIN found f ON f.item=i.id WHERE i.day >= ? AND NOT EXISTS "
                            "(SELECT 1 FROM judged j WHERE j.project=? AND j.item=i.id) ORDER BY i.id", (since, name)):
        source = wanted.get(row["address"])
        if source and row["address"] not in noisy and row["id"] not in lines:
            lines[row["id"]] = (source.grade, f"i{row['id']} [{source.grade} {source.title[:30]} {row['day'][5:]}] {row['title'][:260]}"
                                + (f" :: {row['text'][:140]}" if row["text"] else ""))
    return [(item, line) for item, (_, line) in sorted(lines.items(), key=lambda pair: pair[1])]


def read_titles(name, wanted, profile, ask, now, out=None):
    """Judge the waiting titles; True when every lot got a valid answer. A lot that was answered is kept also when the next one is held."""
    with store() as conn:
        titles = waiting_titles(conn, name, wanted, profile.every, now)
    if not titles:
        return True
    count = max(1, round(len(titles) / LOT))
    system = (TEMPLATES / "practice-pick.md").read_text(encoding="utf-8")
    head = f"PROJECT CARD\n{profile.card}\n\nIDEAS ALREADY LOOKED AT\n{ideas_text(load_finds(name), False)}\n\nTITLES\n"

    def one(number):
        lot = titles[number::count]
        rows = ask(f"titles-{number}", system, head + claude_ask.marked("\n".join(line for _, line in lot)), model=PICK_MODEL, wait=PICK_WAIT_S)
        if rows is None:
            return False
        picked = {"i" + str(row.get("id")).removeprefix("i"): row for row in rows}
        if picked and not picked.keys() & {f"i{item}" for item, _ in lot}:
            print(f"titles-{number}: no id of the answer is in the lot", file=out)
            return False
        with store() as conn:
            conn.executemany("INSERT OR IGNORE INTO judged VALUES(?,?,?,?,?,?)", [
                (name, item, now, "pick", score_of(picked[f"i{item}"]), str(picked[f"i{item}"].get("why") or "")[:300])
                if f"i{item}" in picked else (name, item, now, "no", None, None) for item, _ in lot])
        return True
    with concurrent.futures.ThreadPoolExecutor(LOTS_AT_ONCE) as pool:
        futures = [pool.submit(one, number) for number in range(count)]
        concurrent.futures.wait(futures)
    return all([future.result() for future in futures])  # raises Held after every lot had its say


def search_question(name, root, profile, ask, now):
    """Search the web for the project's open question asked longest ago; its pages join the picks. True when nothing failed."""
    questions = sources.read_questions(Path(root) / profile.questions)
    if not questions:
        return True
    with store() as conn:
        asked = {row["question"]: row["at"] for row in conn.execute("SELECT * FROM questions WHERE project=?", (name,))}
    if now - max(asked.values(), default=0) < profile.every * 86400 - 43200:  # searched in an earlier try of this term
        return True
    question, block = min(questions, key=lambda pair: asked.get(pair[0], 0))
    rows = ask("question", (TEMPLATES / "practice-question.md").read_text(encoding="utf-8"), block, model=CHECK_MODEL, effort="low",
               wait=QUESTION_WAIT_S, tools=("WebSearch",))
    if rows is None:
        return False
    source = sources.Source("on", "", "question", "question", "web search", "", "A", "", "")
    with store() as conn:
        for row in rows[:5]:
            url, title = str(row.get("url") or ""), sources.clean(str(row.get("title") or ""))
            if not url.startswith(("http://", "https://")) or not title:
                continue
            keep_post(conn, sources.Post(datetime.fromtimestamp(now, timezone.utc), title, "", url), source)
            item = conn.execute("SELECT item FROM keys WHERE key=?", (url_key(url),)).fetchone()["item"]
            conn.execute("INSERT INTO judged VALUES(?,?,?,'pick',6,?) ON CONFLICT(project, item) DO UPDATE SET state='pick', score=6, why=excluded.why "
                         "WHERE state IN ('no', 'left')", (name, item, now, f"for the question «{question}»: {str(row.get('why') or '')[:300]}"))
        conn.execute("INSERT OR REPLACE INTO questions VALUES(?,?,?)", (name, question, now))
    return True


def article_text(url, get=None):
    """The readable text of a page; raises when there is none."""
    get = get or sources.open_url
    post = re.match(r"https://t\.me/(\w+)/(\d+)$", url)
    _, kind, data = get(url + "?embed=1" if post else url)
    if not kind.startswith("text/") and "xml" not in kind and "json" not in kind:
        raise ValueError(f"not a text page ({kind})")
    page = data.decode("utf-8", "replace")
    video = re.search(r'"shortDescription":("(?:[^"\\]|\\.)*")', page) if re.match(r"https?://(www\.)?(youtube\.com|youtu\.be)/", url) else None
    text = json.loads(video[1]) if video else claude_news.html_text(page)
    if len(text) < 200 and not post:
        raise ValueError("the page holds almost no text")
    return text[:ARTICLE_CHARS]


def push_line(name, text):
    """The push of a find: one line, no link, short enough for the phone; '' when the model gave none."""
    text = " ".join(re.sub(r"\S*(?:https?://|www\.)\S*", " ", str(text or "")).replace("—", "-").replace("–", "-").split())
    if not text:
        return ""
    ending = "що думаєш?"
    if not text.lower().endswith(ending):
        text = f"{text.rstrip(' ?.,')}. {ending.capitalize()}"
    line = f"{name}: {text}"
    if len(line) > PUSH_CHARS:
        line = line[:PUSH_CHARS - len(ending) - 5].rsplit(" ", 1)[0].rstrip(" ,.") + f"... {ending.capitalize()}"
    return line


def check_picks(name, root, profile, ask, now, get=None, out=None):
    """Open the best picks and check them against the project; True when nothing failed."""
    with store() as conn:
        picks = conn.execute("SELECT j.item, j.score, j.why, i.url, i.title FROM judged j JOIN items i ON i.id=j.item WHERE j.project=? AND j.state='pick' "
                             "ORDER BY j.score DESC, j.item DESC", (name,)).fetchall()
    if not picks:
        return True
    work = folder() / "calls" / f"{name.lower()}-check"
    work.mkdir(parents=True, exist_ok=True)
    for old in work.glob("article-*.txt"):
        old.unlink()
    chosen, lines, unread = [], [], []
    for pick in picks[:2 * OPENED]:  # one that cannot be read gives its place to the next
        if len(chosen) == OPENED:
            break
        try:
            try:
                text = article_text(pick["url"], get)
            except (OSError, TimeoutError):  # one more try: a busy server
                text = article_text(pick["url"], get)
        except Exception as error:
            unread.append(pick["item"])
            print(f"not read: {pick['url']}: {str(error)[:80]}", file=out)
            continue
        (work / f"article-{pick['item']}.txt").write_text(text, encoding="utf-8")
        chosen.append(pick)
        lines.append(f"i{pick['item']} {pick['title'][:260]}\n   file: article-{pick['item']}.txt\n   picked because: {pick['why']}")
    kept = {pick["item"] for pick in chosen}
    if not chosen:
        rest(name, picks, kept)
        return True
    text = (f"PROJECT CARD\n{profile.card}\n\nPROJECT FOLDER\n{Path(root).as_posix()}\n\nIDEAS ALREADY LOOKED AT\n{ideas_text(load_finds(name), True)}\n\n"
            f"ARTICLES\n{claude_ask.marked(chr(10).join(lines))}")
    rows = ask("check", (TEMPLATES / "practice-check.md").read_text(encoding="utf-8"), text, model=CHECK_MODEL, effort=CHECK_EFFORT,
               wait=CHECK_WAIT_S, tools=("Read", "Grep", "Glob"), read=(root,))
    answers = {"i" + str(row.get("id")).removeprefix("i"): row for row in rows or []}
    if rows is None or not any(f"i{pick['item']}" in answers for pick in chosen):
        return False
    passed = 0
    with finds_of(name) as finds:
        for pick in sorted(chosen, key=lambda pick: -score_of(answers.get(f"i{pick['item']}", {}))):
            row = answers.get(f"i{pick['item']}")
            if not row or any(find["url"] == pick["url"] for find in finds):  # left out of the answer: it waits; or checked by another run
                continue
            verdict = row.get("verdict") if row.get("verdict") in ("pass", "known") else "no"
            push = push_line(name, row.get("push")) if verdict == "pass" and row.get("read") else ""
            if verdict == "pass" and (not push or passed == 3):
                verdict = "no"
            passed += verdict == "pass"
            finds.append({"n": max((find["n"] for find in finds), default=0) + 1, "day": date.fromtimestamp(now).isoformat(), "title": pick["title"],
                          "url": pick["url"], "read": bool(row.get("read")), "verdict": verdict, "score": score_of(row), "push": push if verdict == "pass" else "",
                          **{key: str(row.get(key) or "")[:600] for key in ("claim", "evidence", "why", "now", "change", "worse", "test")},
                          "pushed": None, "answer": None, "reason": ""})
    with store() as conn:
        conn.executemany("UPDATE judged SET state='opened' WHERE project=? AND item=?", [(name, pick["item"]) for pick in chosen if f"i{pick['item']}" in answers])
    rest(name, picks, kept)
    print(f"check: {len(chosen)} opened, {len(unread)} not readable, {passed} passed", file=out)
    return True


def rest(name, picks, kept):
    """The picks no check opened (over OPENED, or not readable) are done with."""
    with store() as conn:
        conn.executemany("UPDATE judged SET state='left' WHERE project=? AND item=?", [(name, pick["item"]) for pick in picks if pick["item"] not in kept])


def mute_noisy(name, now):
    """Rest for MUTED_DAYS, for this project, the sources with NOISY_TITLES titles judged since the last rest and none opened."""
    with store() as conn:
        rows = conn.execute("SELECT f.address, COUNT(*) AS titles, SUM(j.state IN ('opened', 'pick', 'left')) AS good FROM judged j JOIN found f ON f.item=j.item "
                            "LEFT JOIN noisy n ON n.project=j.project AND n.address=f.address WHERE j.project=? AND j.at > COALESCE(n.muted, 0) GROUP BY f.address",
                            (name,)).fetchall()
        conn.executemany("INSERT OR REPLACE INTO noisy VALUES(?,?,?)", [(name, row["address"], now + MUTED_DAYS * 86400) for row in rows
                                                                       if row["titles"] >= NOISY_TITLES and not row["good"]])


# The steps of a project


def project_row(name):
    with store() as conn:
        return dict(conn.execute("SELECT * FROM projects WHERE name=?", (name,)).fetchone() or {})


def round_due(row, now):
    return row.get("gathered") != date.fromtimestamp(now).isoformat()


def picks_wait(name):
    with store() as conn:
        return bool(conn.execute("SELECT 1 FROM judged WHERE project=? AND state='pick' LIMIT 1", (name,)).fetchone())


def reading_due(row, every, now):
    """Whether the project's term has come (half a day early counts, so that a weekly term does not drift) or a check waits; after a try that did
    not finish, only RETRY_H hours later."""
    if now - (row.get("tried_at") or 0) < RETRY_H * 3600:
        return False
    return now - (row.get("read_at") or 0) >= every * 86400 - 43200 or picks_wait(row["name"])


def read_project(name, root, profile, ask=None, now=None, get=None, out=None):
    """Steps 2 and 3 of `work` for one project. A try that failed or was held keeps the term open."""
    now = now or time.time()
    ask = ask or asker(name, out)
    row = project_row(name)
    try:
        good = True
        if now - (row.get("read_at") or 0) >= profile.every * 86400 - 43200:
            if profile.question_search:
                good = search_question(name, root, profile, ask, now)
            good = read_titles(name, sources.wanted(root, profile), profile, ask, now, out) and good
            if good:
                with store() as conn:
                    conn.execute("UPDATE projects SET read_at=? WHERE name=?", (now, name))
        good = check_picks(name, root, profile, ask, now, get, out) and good
    except Held as why:
        print(f"held: {why}", file=out)
        return False
    except Exception as error:  # counted like a failed call, so that the Lead hears of it
        ask_trouble = f"{type(error).__name__}: {str(error)[:200]}"
        print(f"failed: {ask_trouble}", file=out)
        good = False
    else:
        ask_trouble = getattr(ask, "trouble", "a model step failed")
    mute_noisy(name, now)
    with store() as conn:
        conn.execute("UPDATE projects SET tried_at=?, fails=?, why=? WHERE name=?", (None if good else now, 0 if good else (row.get("fails") or 0) + 1,
                                                                                    "" if good else ask_trouble, name))
    return good


def project_of(directory):
    """(name, root) of the main checkout that holds the folder."""
    where = Path(directory or Path.cwd()).resolve()
    done = claude_news.git(where, "rev-parse", "--path-format=absolute", "--git-common-dir")
    root = Path(done.stdout.strip()).parent if done.returncode == 0 and done.stdout.strip() else where
    return root.name, root


def work_command(directory, out):
    from retro import file_lock
    name, root = project_of(directory)
    with file_lock(folder() / WORK_LOCK, 0, WORK_STALE_S) as free:
        if not free:
            print("another run works", file=out)
            return 0
        profile = sources.read_profile(root)
        if not profile or held():
            return 0
        now = time.time()
        if round_due(project_row(name), now):
            try:
                made = gather(out=out)
            except Exception as error:  # a broken source file, a locked store: counted, tried again in an hour
                print(f"round failed: {type(error).__name__}: {str(error)[:200]}", file=out)
                made = False
            with store() as conn:
                conn.execute("UPDATE projects SET round_fails=round_fails + ? WHERE name=?", (0 if made else 1, name))
        if reading_due(project_row(name), profile.every, now) and not round_due(project_row(name), now):
            read_project(name, root, profile, out=out)
    return 0


def due_find(name, now):
    """The find to push now, marked as pushed, or None."""
    hour = datetime.fromtimestamp(now).hour
    if not PUSH_HOURS[0] <= hour < PUSH_HOURS[1]:
        return None
    waits = [find for find in load_finds(name) if find["verdict"] == "pass" and not find.get("pushed") and not find.get("answer")]
    if not waits:
        return None
    with finds_of(name) as finds:
        if any(find.get("pushed") and now - find["pushed"] < PUSH_DAYS * 86400 for find in finds):
            return None
        best = max((find for find in finds if find["verdict"] == "pass" and not find.get("pushed") and not find.get("answer")), key=lambda find: find["score"], default=None)
        if best:
            best["pushed"] = now
        return best


def log_path(name):
    return folder() / f"work-{name.lower()}.log"


def logged_work(directory):
    """`work` with all it prints, a crash included, added to the project's log."""
    path = log_path(project_of(directory)[0])
    if path.exists() and path.stat().st_size > LOG_BYTES:
        os.replace(path, path.with_suffix(".old.log"))
    with open(path, "a", encoding="utf-8", buffering=1) as log:
        print(f"{datetime.now():%Y-%m-%d %H:%M} work", file=log)
        try:
            return work_command(directory, log)
        except Exception:
            traceback.print_exc(file=log)
            return 1


def start_work(root):
    """The background work, outliving this command (the Watcher waits only seconds for it)."""
    if os.environ.get(rules_dir.DIR_ENV):
        return  # a throwaway run: tests call the steps themselves
    from retro import spawn
    spawn([sys.executable, "-X", "utf8", str(Path(__file__).resolve()), "work", "--log", "--project", str(root)], cwd=str(root))


def due_command(directory, out, now=None):
    now = now or time.time()
    if autostart_stopped():
        return 0
    name, root = project_of(directory)
    profile = sources.read_profile(root)
    if not profile:
        print(f"no good `## {sources.SECTION}` section in {root}", file=sys.stderr)
        return 1
    try:
        sources.wanted(root, profile)
    except ValueError as error:
        print(f"a broken source file: {error}", file=sys.stderr)
        return 1
    with store() as conn:
        conn.execute("INSERT INTO projects(name, root) VALUES(?,?) ON CONFLICT(name) DO UPDATE SET root=excluded.root", (name, str(root)))
    row = project_row(name)
    from retro import lock_age
    age = lock_age(folder() / WORK_LOCK)
    if (age is None or age > WORK_STALE_S) and not held(now) and (round_due(row, now) or reading_due(row, profile.every, now)):
        start_work(root)
    find = due_find(name, now)
    if find:
        print(f"find {find['n']}: {find['push']}", file=out)
    elif (row.get("fails") or 0) >= FAILS_TOLD or (row.get("round_fails") or 0) >= ROUND_FAILS_TOLD:
        print(f"the search of {name} keeps failing: {row.get('why')}; see {log_path(name)}", file=sys.stderr)
        return 1
    return 0


# Commands for sessions


def show_find(find, out):
    for key in ("title", "url", "day", "verdict", "score", "claim", "evidence", "why", "now", "change", "worse", "test", "push", "answer", "reason"):
        if find.get(key) not in (None, ""):
            print(f"{key}: {find[key]}", file=out)


def answer_command(name, number, answer, why, out):
    if answer == "no" and not why:
        print("a «no» needs his reason: --why (his words, or «no reason given»)", file=sys.stderr)
        return 2
    with finds_of(name) as finds:
        find = next((find for find in finds if find["n"] == number), None)
        if not find:
            print(f"no find {number}", file=sys.stderr)
            return 2
        if answer != "later":  # «later» is no answer: the question stays open
            find.update(answer=answer, reason=why or "", answered=date.today().isoformat())
    print(f"find {number}: {answer}", file=out)
    return 0


def status_command(name, root, out):
    row, now = project_row(name), time.time()
    profile = sources.read_profile(root)
    if not profile:
        print(f"{name}: no good `## {sources.SECTION}` section", file=out)
        return 1
    wanted, finds = sources.wanted(root, profile), load_finds(name)
    day = lambda stamp: datetime.fromtimestamp(stamp).strftime("%Y-%m-%d %H:%M") if stamp else "never"
    with store() as conn:
        titles = len(waiting_titles(conn, name, wanted, profile.every, now))
        muted = [f"{r['address']} ({r['why']})" for r in conn.execute("SELECT * FROM sources WHERE muted > ?", (now,)) if r["address"] in wanted]
        muted += [f"{r['address']} (noisy)" for r in conn.execute("SELECT * FROM noisy WHERE project=? AND muted > ?", (name, now))]
    print(f"{name}: read {day(row.get('read_at'))}, every {profile.every} days; round of {row.get('gathered') or 'never'}; fails {row.get('fails') or 0} {row.get('why') or ''}", file=out)
    print(f"sources {len(wanted)}, muted {len(muted)}; titles waiting {titles}; held: {held() or 'no'}", file=out)
    print(f"finds {len(finds)}: passed {sum(f['verdict'] == 'pass' for f in finds)}, pushed {sum(bool(f.get('pushed')) for f in finds)}, "
          f"answered {sum(bool(f.get('answer')) for f in finds)}", file=out)
    for line in muted:
        print(f"muted: {line}", file=out)
    return 0


def own_file(directory):
    """The source file a session of this folder writes: the shared one in a checkout of the plugins' repository, else the project's own."""
    where = Path(directory or Path.cwd()).resolve()
    top = next((path for path in (where, *where.parents) if (path / ".claude").is_dir() or (path / ".git").exists()), where)
    shared = top / "plugins" / "rules-kit" / sources.SHARED.name
    if shared.is_file():
        return top, shared
    profile = sources.read_profile(top)
    return top, top / (profile.sources if profile else sources.OWN_FILE)


def source_command(args, out):
    top, path = own_file(args.project)
    known = {source.address: source for source in [*sources.read_file(sources.SHARED)[0], *sources.read_file(path)[0]]}
    if args.action in ("tried", "off"):
        if not args.why:
            print("say why: --why", file=sys.stderr)
            return 2
        for address in args.address:
            old = known.get(address) or sources.Source("", "", "", address, "", "", "", sources.today_text(), "")
            sources.write_source(path, old._replace(state=args.action, why=args.why))
            print(f"{args.action}: {address}", file=out)
        return 0
    code = 0
    for address in args.address:
        found = sources.probe(address)
        old = known.get(address) or known.get(found["address"])
        if args.action == "check" or not found["ok"]:
            print(f"{'ok' if found['ok'] else 'NO'} | {found['address']} | {found['title']} | {found['why']}" + (f" | already here: {old.state}, {old.why}" if old else ""), file=out)
            for post in found["posts"] if args.action == "check" else []:
                print(f"   {post.when.date()} {post.title[:110]}", file=out)
            code = code or (0 if found["ok"] else 1)
            continue
        if (args.fits or 0) < 2 or not (args.topics and args.kind and args.language and args.grade and args.why):
            print("add needs --fits (at least 2 of the 20 newest titles), --topics, --kind, --language, --grade and --why", file=sys.stderr)
            return 2
        sources.write_source(path, sources.Source("on", args.topics.replace(" ", ""), args.kind, found["address"], found["title"][:70], args.language, args.grade,
                                                  sources.today_text(), args.why))
        print(f"added: {found['address']} to {path.relative_to(top).as_posix()}", file=out)
    return code


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(prog="rules-kit practice")
    sub = parser.add_subparsers(dest="command", required=True)
    commands = {name: sub.add_parser(name) for name in ("due", "work", "status", "list", "show", "answer", "source")}
    commands["work"].add_argument("--log", action="store_true", help="write to the project's log")
    for name in ("show", "answer"):
        commands[name].add_argument("number", type=int)
    commands["answer"].add_argument("answer", choices=("yes", "no", "later"))
    commands["answer"].add_argument("--why", default="")
    commands["source"].add_argument("action", choices=("check", "add", "tried", "off"))
    commands["source"].add_argument("address", nargs="+")
    commands["source"].add_argument("--fits", type=int, help="how many of the 20 newest titles fit the topics")
    for name in ("topics", "kind", "language", "grade", "why"):
        commands["source"].add_argument(f"--{name}", default="")
    for command in commands.values():
        command.add_argument("--project", help="any folder of the project (default: the current one)")
    args = parser.parse_args(argv)
    if args.command == "due":
        return due_command(args.project, sys.stdout)
    if args.command == "work":
        if not args.log:
            return work_command(args.project, sys.stdout)
        return logged_work(args.project)
    if args.command == "source":
        return source_command(args, sys.stdout)
    name, root = project_of(args.project)
    if args.command == "status":
        return status_command(name, root, sys.stdout)
    if args.command == "answer":
        return answer_command(name, args.number, args.answer, args.why, sys.stdout)
    for find in load_finds(name):
        if args.command == "show" and find["n"] == args.number:
            show_find(find, sys.stdout)
            return 0
        if args.command == "list":
            state = f"his answer: {find['answer']}" if find.get("answer") else "pushed" if find.get("pushed") else "waits" if find["verdict"] == "pass" else find["verdict"]
            print(f"{find['n']} | {find['day']} | {state} | {find['title'][:100]}")
    return 0 if args.command == "list" else 2


if __name__ == "__main__":
    sys.exit(main())
