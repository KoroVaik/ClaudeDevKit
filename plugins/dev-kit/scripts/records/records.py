"""One store of the records of all projects on this PC: sessions, wakes and moves, limits, spend, tool calls, problems.

    dev-kit-records sql "<SELECT ...>" [--json] [--limit 200] [--no-import] [--wait 30]
    dev-kit-records schema [<table or view> ...]
    dev-kit-records import [--max-seconds N] [--wait 30] [--quiet]
    dev-kit-records outcome --session <id> --outcome accepted|redone|cancelled [--task-id <plan or BACKLOG id>] [--reason <words>]
    dev-kit-records problem --kind <kind> --key <key> [--place-kind file|rule|skill|helper|tool] [--place <name>] ...
    dev-kit-records problem-update --key <key> [--cause ..] [--fix ..] [--status ..] [--item ..]
    dev-kit-records event --kind <kind> [--source ..] [--project ..] [--session ..] [--name ..] [--reason ..] [--data <JSON object>]
    dev-kit-records backup
    dev-kit-records wait-hint --project <dir> --kind <helper type|shell> [--label "<description>"] [--no-import]

`wait-hint` prints one line with the typical time and the range of the last runs of that kind in the project (`waits`
view, waits.py), or nothing when the store has no run of that kind.
`sql` first imports what is new (an import failure is shown above the answer and never stops it; another import that runs
longer than `--wait` seconds is a note, and the answer comes from what is stored), then runs the query on a read-only
connection that refuses anything but a read (INSERT, DROP, ATTACH, a changing PRAGMA). After the importers the store derives
its own rows (derive.py: model rates, the spend rollup, new problem kinds; quality.py: the test runs). `schema` prints every table and view with its
columns and an example query per view; with names it prints only those. `import` is what the watchdog's round runs: it
always exits 0. `--max-seconds` stops it between two files; the next run goes on. `outcome`, `problem`, `problem-update` and `event` append one live record (facts only: no
conversation text, no full command). Once a week an import also makes a copy of the store in `backups/` (the last 4 are
kept). Rows are never deleted.

Where the store is and how it is filled: db.py, schema.sql, views.sql, transcripts.py, sources.py in this folder."""
import argparse
import contextlib
import json
import os
import re
import sqlite3
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import db  # noqa: E402
import events  # noqa: E402
from kinds import PROBLEM_KINDS  # noqa: E402,F401  (also importable from here)

VIEWS = Path(__file__).with_name("views.sql")
BACKUP_DAYS = 7
BACKUPS_KEPT = 4


def make_views(conn):
    """Views are rebuilt only when views.sql changed (its hash is kept in PRAGMA user_version)."""
    text = VIEWS.read_text(encoding="utf-8")
    version = int(db.short_hash(text)[:7], 16)
    if conn.execute("PRAGMA user_version").fetchone()[0] == version:
        return
    for row in conn.execute("SELECT name FROM sqlite_master WHERE type='view'").fetchall():
        conn.execute(f'DROP VIEW IF EXISTS "{row[0]}"')
    conn.executescript(text)
    conn.execute(f"PRAGMA user_version={version}")
    conn.commit()


def run_import(max_seconds=None, wait=30.0):
    """Import what is new from every source; the list of failures as plain lines. Never raises."""
    problems, rows, started = [], 0, time.monotonic()
    deadline = started + max_seconds if max_seconds else None
    try:
        import sources
        import transcripts
        with db.import_lock(wait) as held:
            if not held:
                return ["another import is running; the answer may miss the newest records"]
            with contextlib.closing(db.connect()) as conn:
                make_views(conn)
                start = db.now()
                for step in (transcripts.import_all, sources.import_all):
                    try:
                        count, errors = step(conn, deadline)
                        rows += count
                        problems += errors
                    except Exception as exc:  # one broken importer must not stop the other
                        conn.rollback()
                        problems.append(f"{step.__module__}: {type(exc).__name__}: {exc}")
                try:
                    import derive
                    # Past the deadline some files were not read: the derive pointers stay, older rows may still come.
                    rows += derive.derive_problems(conn, advance=not (deadline and time.monotonic() > deadline),
                                                   changed=rows > 0)
                except Exception as exc:  # a derive failure is an import problem line, the import still counts
                    conn.rollback()
                    problems.append(f"derive: {type(exc).__name__}: {exc}")
                try:
                    import quality
                    rows += quality.fill_tests(conn, deadline)
                except Exception as exc:
                    conn.rollback()
                    problems.append(f"quality: {type(exc).__name__}: {exc}")
                if rows or problems:
                    conn.execute("INSERT INTO import_runs(started, seconds, rows, errors) VALUES(?,?,?,?)",
                                 (start, round(time.monotonic() - started, 2), rows, "\n".join(problems) or None))
                conn.commit()
            if not deadline or time.monotonic() < deadline:
                backup_if_due()
    except Exception as exc:
        problems.append(f"import: {type(exc).__name__}: {exc}")
    return problems


def backups():
    return sorted((db.data_dir() / "backups").glob("records-*.sqlite"))


def backup():
    """Copy the store with the SQLite backup API; keep the last 4 copies."""
    folder = db.data_dir() / "backups"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"records-{db.now()[:10]}.sqlite"
    part = target.with_suffix(".part")
    part.unlink(missing_ok=True)
    with contextlib.closing(db.connect_read()) as source, contextlib.closing(sqlite3.connect(part)) as copy:
        source.backup(copy)
    os.replace(part, target)
    for old in backups()[:-BACKUPS_KEPT]:
        old.unlink(missing_ok=True)
    return target


def backup_if_due():
    last = backups()
    if not last or time.time() - last[-1].stat().st_mtime > BACKUP_DAYS * 86400:
        backup()


def cmd_import(args):
    for line in run_import(args.max_seconds, args.wait):
        if not args.quiet:
            print(f"import problem: {line}")
    return 0


def cell(value):
    return "" if value is None else str(value).replace("\n", " ").replace("\t", " ")


READ_ACTIONS = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}
READ_PRAGMAS = {"table_info", "table_xinfo", "index_list", "index_info", "foreign_key_list"}


def read_only(action, arg1, *_):
    """The authorizer of `sql`: a query may read and call functions; anything else (INSERT, DROP, ATTACH, a pragma that
    changes something) is refused, also where the connection itself would let it through."""
    if action in READ_ACTIONS or (action == sqlite3.SQLITE_PRAGMA and arg1 in READ_PRAGMAS):
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def cmd_sql(args):
    if not args.no_import:
        for line in run_import(wait=args.wait):
            print(f"import problem: {line}", file=sys.stderr if args.json else sys.stdout)
    try:
        with contextlib.closing(db.connect_read()) as conn:
            conn.set_authorizer(read_only)
            cursor = conn.execute(args.query)
            names = [column[0] for column in cursor.description or ()]
            rows = cursor.fetchmany(args.limit + 1)
    except sqlite3.Error as exc:
        print(f"dev-kit-records: {exc} (see `dev-kit-records schema`)", file=sys.stderr)
        return 2
    more = len(rows) > args.limit
    rows = rows[:args.limit]
    if args.json:
        print(json.dumps([dict(zip(names, row)) for row in rows], ensure_ascii=False))
    else:
        print("\t".join(names))
        for row in rows:
            print("\t".join(cell(value) for value in row))
        if not rows:
            print("(no rows)")
    if more:
        print(f"(cut at {args.limit} rows; use --limit)", file=sys.stderr)
    return 0


def view_docs(text=None):
    """[(name, what it answers, example query)] of every view in views.sql, in file order."""
    text = VIEWS.read_text(encoding="utf-8") if text is None else text
    found = []
    for block in re.split(r"\n(?=-- VIEW \w+:)", text)[1:]:
        head = re.match(r"-- VIEW (\w+): (.*)", block)
        example = re.search(r"^-- example: (.*)$", block, re.MULTILINE)
        found.append((head[1], head[2], example[1] if example else None))
    return found


def view_columns():
    """{view: [column names]} read from a throwaway in-memory store built from schema.sql and views.sql."""
    with contextlib.closing(sqlite3.connect(":memory:")) as conn:
        conn.executescript(db.SCHEMA.read_text(encoding="utf-8"))
        conn.executescript(VIEWS.read_text(encoding="utf-8"))
        return {name: [row[1] for row in conn.execute(f"PRAGMA table_info({name})")] for name, _, _ in view_docs()}


def cmd_schema(args):
    """The tables (schema.sql) and the views with their columns, what each answers and one example query (views.sql);
    its comments are the documentation. With names: only those."""
    schema, views = db.SCHEMA.read_text(encoding="utf-8"), VIEWS.read_text(encoding="utf-8")
    columns = view_columns()
    shown = []
    for block in re.split(r"\n(?=CREATE (?:TABLE|INDEX|VIEW) )", schema):
        named = re.match(r"CREATE TABLE IF NOT EXISTS (\w+)", block)
        if named:
            shown.append((named[1], block.strip()))
    for block in re.split(r"\n(?=-- VIEW \w+:)", views)[1:]:
        name = re.match(r"-- VIEW (\w+):", block)[1]
        shown.append((name, f"{block.strip()}\n-- columns: {', '.join(columns[name])}"))
    if not args.names:
        print(schema.strip() + "\n\n" + re.split(r"\n(?=-- VIEW \w+:)", views)[0].strip() + "\n")
    chosen = [text for name, text in shown if (not args.names and name in columns) or name in args.names]
    for text in chosen:
        print(text + "\n")
    if args.names and not chosen:
        print(f"dev-kit-records: no table or view named {', '.join(args.names)}", file=sys.stderr)
    return 0 if chosen else 2


def cmd_outcome(args):
    events.outcome(args.session, args.outcome, project=args.project, name=args.name, task_id=args.task_id, reason=args.reason)
    return 0


def cmd_problem(args):
    events.append("problem", source=args.source, session=args.session, project=args.project, problem_kind=args.kind, key=args.key,
                  place_kind=args.place_kind, place=args.place, cost_units=args.cost_units, cost_usd=args.cost_usd,
                  detail=args.detail, task=args.task, agent=args.agent)
    return 0


def cmd_problem_update(args):
    events.append("problem_update", key=args.key, cause=args.cause, fix=args.fix, status=args.status, item=args.item)
    return 0


def cmd_event(args):
    try:
        data = json.loads(args.data) if args.data else {}
        if not isinstance(data, dict):
            raise ValueError("not an object")
    except ValueError as exc:
        print(f"dev-kit-records: --data is not a JSON object: {exc}", file=sys.stderr)
        return 2
    fields = {"source": args.source, "project": args.project, "session": args.session, "name": args.name, "reason": args.reason}
    data.pop("kind", None)
    events.append(args.kind, **{**data, **{key: value for key, value in fields.items() if value is not None}})
    return 0


def cmd_backup(args):
    print(backup())
    return 0


def wait_hint(project_dir, kind, label):
    """The hint line for a kind of wait in a project, from the stored runs (no import), or None."""
    import waits
    with contextlib.closing(db.connect_read()) as conn:
        found = waits.hint(waits.past_runs(conn, db.project_name(project_dir), kind), label)
    return waits.hint_line(found) if found else None


def cmd_wait_hint(args):
    if not args.no_import:
        for line in run_import(wait=args.wait):
            print(f"import problem: {line}", file=sys.stderr)
    try:
        line = wait_hint(args.project, args.kind, args.label)
    except sqlite3.Error as exc:
        print(f"dev-kit-records: {exc}", file=sys.stderr)
        return 2
    if line:
        print(line)
    return 0


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(prog="dev-kit-records", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="action", required=True)
    sql = sub.add_parser("sql")
    sql.add_argument("query")
    sql.add_argument("--json", action="store_true")
    sql.add_argument("--limit", type=int, default=200)
    sql.add_argument("--no-import", action="store_true")
    sql.add_argument("--wait", type=float, default=30.0, help="seconds to wait for another import before answering without it")
    schema = sub.add_parser("schema")
    schema.add_argument("names", nargs="*")
    imp = sub.add_parser("import")
    imp.add_argument("--max-seconds", type=float)
    imp.add_argument("--wait", type=float, default=30.0)
    imp.add_argument("--quiet", action="store_true")
    outcome = sub.add_parser("outcome")
    outcome.add_argument("--session", required=True)
    outcome.add_argument("--outcome", required=True, choices=("accepted", "redone", "cancelled"))
    for name in ("--task-id", "--reason", "--project", "--name"):
        outcome.add_argument(name)
    problem = sub.add_parser("problem")
    problem.add_argument("--kind", required=True, choices=PROBLEM_KINDS)
    problem.add_argument("--key", required=True)
    for name in ("--source", "--session", "--project", "--place-kind", "--place", "--detail", "--task", "--agent"):
        problem.add_argument(name)
    problem.add_argument("--cost-units", type=int)
    problem.add_argument("--cost-usd", type=float)
    update = sub.add_parser("problem-update")
    update.add_argument("--key", required=True)
    for name in ("--cause", "--fix", "--status", "--item"):
        update.add_argument(name)
    event = sub.add_parser("event")
    event.add_argument("--kind", required=True)
    for name in ("--source", "--project", "--session", "--name", "--reason", "--data"):
        event.add_argument(name)
    sub.add_parser("backup")
    hint = sub.add_parser("wait-hint")
    hint.add_argument("--project", required=True, help="the project's folder (a worktree counts to its repository)")
    hint.add_argument("--kind", required=True, help="helper type, or 'shell' for a background shell command")
    hint.add_argument("--label", default="", help="the launch's description")
    hint.add_argument("--no-import", action="store_true")
    hint.add_argument("--wait", type=float, default=30.0)
    args = parser.parse_args(argv)
    return {"sql": cmd_sql, "schema": cmd_schema, "import": cmd_import, "outcome": cmd_outcome, "problem": cmd_problem,
            "problem-update": cmd_problem_update, "event": cmd_event, "backup": cmd_backup,
            "wait-hint": cmd_wait_hint}[args.action](args)


if __name__ == "__main__":
    sys.exit(main())
