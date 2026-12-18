"""Documentation check: structure of epics and features, links, anchors, paths, and the on-demand
reverse index (code path -> features).

The docs layout is fixed by the documentation standard (docs/product.md, docs/epics, docs/features,
docs/tech with docs/tech/map.md, docs/standards, plans). Everything project-specific is read from the
profile `<root>/.claude/dev-kit.md`, section `## documentation`, a table `| Setting | Value |`.

Modes (precedence: structure, then open/defects, then who, then the check):
  --structure      the base files of the documentation standard that are missing: PROGRESS.md,
                   docs/product.md, an epic, a feature, docs/tech/map.md, a standard, and the profile
                   section "## All agents". One "missing:" line each, then a summary; exit 1 when any is
                   missing, else 0. Reads no settings, so a broken profile does not hide the answer.
  no flag          full check: prints errors and warnings, exit 1 when there is any error, else 0.
  --pre-commit     the check, then two advisory lists (never an error): features that list a staged code
                   file, and code folders (two levels) that no feature "Built in" and no map line mentions.
  --who PATH       the features whose "Built in" path, folder or glob matches PATH, longest prefix first.
  --open           every unchecked item of BACKLOG.md at the root, in queue order; two groups (tasks, defects).
  --defects        with or without --open: only the items starting with "Defect:".
  --root DIR       project root (default: git toplevel of the current folder).

Settings (rows of the profile table; every row is `name | value`):
  scan         `<folder>: <ext> <ext>`  also scan this folder, recursively, or `<file>`, this one file, named with
               its extension (repeatable); one that does not exist is passed over; the root *.md files and
               docs/**/*.md are always scanned
  code-root    `<folder> <depth>`       a code folder; depth = path segments of its code areas, e.g.
               `backend 3` gives backend/Api/Controllers (repeatable); none by default
  skip-dirs    `name, name`             folder names never entered; added to .git, node_modules, bin, obj, dist,
               __pycache__, .venv, venv, .idea, .vs
  skills-lock  `<file>` or `none`       JSON file whose "skills" keys are third-party skills under
               .claude/skills, skipped by the scan (default skills-lock.json)
  size-limit, map-limit  `N`            line limits for the size warnings (default 200 and 60)
Code roots drive the pre-commit advisories; without them the advisories are empty.

Errors: an epic missing from the product overview; a feature not linked from exactly one epic; a feature
without the "Epic:" line (linking to an existing epic) or without the four sections (Purpose, Rules,
Acceptance criteria, Built in); a Markdown link, a docs path mentioned in text or a #anchor that does not
resolve; a backticked path in a feature's "Built in" section or in the tech map that matches nothing.
Warnings never change the exit code: the structure problem of an "## Open" section in an epic, feature,
standard or tech file (its items belong in BACKLOG.md); a feature or tech file over the size limit (silenced by a
size-ok marker comment with a reason) and a tech map over the map limit. Warnings for the content kinds of the
documentation standard (dev-kit skill `documentation`, "Kinds of content" and "Where things go"), one rule each:
  open-question     an item of PROGRESS.md "## Open questions" (up to the first plain paragraph) without a date or
                    without a link into docs/features/
  top-priority      an item of PROGRESS.md "## Top priorities" without a link to BACKLOG.md
  backlog-format    a top-level item of BACKLOG.md not written `- [ ] <task>`, or ticked `[x]`
  defect-format     an open `Defect:` item without `; <where>` or without a link into docs/features/ or docs/tech/
  current-goal      docs/product.md without the line `Поточна ціль:` right under its title
  idea-size         an entry of IDEAS.md (a `##` section, or each top-level item of a section that lists ideas)
                    outside 2-4 lines
  mockup-link       a mockup (.html, .png and other images under docs/mockups; index and README skipped) whose file
                    name no feature mentions
  mockup-name       a mockup not named `<feature>` or `<feature>-<screen>` after a feature that mentions it
  evidence          a file under ideas-evidence/ whose path no scanned file mentions; a temp, tmp, scratch,
                    scratchpad or `.claude/jobs` path in IDEAS.md, BACKLOG.md, PROGRESS.md or docs/findings
  finding           a file of docs/findings with no date (YYYY-MM-DD)
  approved-design   a feature's "## Approved design" without a `Mockup:`, `User situation:` or `State:` line
  rule-heading      a `###` heading in a feature's "## Rules" that starts with a number or holds a date
  epic-format       an epic without the "Part of the [product]" line or the "## Features" heading
  glossary          a feature or epic whose title docs/glossary.md does not contain (only when the glossary exists)
  decisions-heading a heading "Decisions" (or "Decision log") in docs/ or a root *.md file
  dated-log         in docs/ a heading "Closed", "Archived", "Changelog" and the like, or a list item or heading that
                    starts with a date (docs/findings excepted)
  plan-in-docs      a file in docs/ named plan, plan-*, *-plan
A path that git ignores and that only the main checkout holds counts as present in another worktree of the repository
(a fresh worktree has no ignored files).
Skipped: the skip-dirs, files that git ignores (.gitignore; all files are read outside a git repository),
external links, fenced code in Markdown, third-party skills named in the skills lock. The docs-path mention rule is skipped for CHANGELOG.md and for a Markdown file containing
the comment docs-check: no-path-mentions. A date placeholder such as YYYY-MM-DD cuts a mentioned path.

Order of paths in the output follows the Windows PowerShell culture sort (case-insensitive, punctuation
before digits before letters; '-' and apostrophe are ignored at the first level); text outside ASCII
sorts by code point. Directory listings are read in upper-cased name order. Problems on one file and
line keep the order of the PowerShell sort (see ps_sort).
"""
import argparse
import bisect
import json
import os
import re
import subprocess
import sys
import unicodedata
from urllib.parse import unquote

DOCS = "docs"
PRODUCT_REL = DOCS + "/product.md"
EPICS_REL = DOCS + "/epics"
FEATURES_REL = DOCS + "/features"
TECH_REL = DOCS + "/tech"
STANDARDS_REL = DOCS + "/standards"
MAP_REL = DOCS + "/tech/map.md"
BACKLOG_REL = "BACKLOG.md"
IDEAS_REL = "IDEAS.md"
GLOSSARY_REL = DOCS + "/glossary.md"
FINDINGS_REL = DOCS + "/findings"
MOCKUPS_REL = DOCS + "/mockups"
EVIDENCE_REL = "ideas-evidence"
MOCKUP_EXT = (".html", ".htm", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp")
GOAL_PREFIX = "Поточна ціль:"
IDEA_MIN_LINES, IDEA_MAX_LINES = 2, 4
DESIGN_FIELDS = ("Mockup:", "User situation:", "State:")
LIST_START_RX = re.compile(r"^(?:[-*+]|\d+[.)])[ \t]+(?P<t>.*)$")
DATE_RX = re.compile(r"(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)")
RULE_NUMBER_RX = re.compile(r"^(?:rule[ \t]*)?#?\d+(?:[.)]|\b)", re.I)
DATED_LINE_RX = re.compile(r"^[ \t]*(?:[-*+][ \t]+|#{1,6}[ \t]+)(?:\*\*|_)?\d{4}-\d{2}-\d{2}(?!\d)")  # a list item or
# heading that starts with a date; a wrapped sentence that starts with a date is not one
DECISIONS_RX = re.compile(r"^(?:key[ \t]+)?decisions?(?:[ \t]+log)?$", re.I)
ARCHIVE_RX = re.compile(r"^(?:archived|closed|closed[ \t]+items|done[ \t]+items|changelog|change[ \t]+log)$", re.I)  # not
# "Archive": a screen may have one
PLAN_NAME_RX = re.compile(r"^plan(?:[-_.]|$)|[-_]plan$", re.I)
TEMP_PATH_RX = re.compile(
    r"(?:[A-Za-z]:)?[\w.~%$-]*(?:[\\/][\w.~%$ -]+)*?[\\/](?:temp|tmp|scratchpad|scratch)[\\/][^\s)>`\"']*"
    r"|[\\/]\.claude[\\/]jobs[\\/][^\s)>`\"']*",
    re.I,
)
OPEN_SECTION_DIRS = (EPICS_REL, FEATURES_REL, STANDARDS_REL, TECH_REL)
OPEN_HEADING_RX = re.compile(r"^##[ \t]+Open[ \t]*\r?$", re.M | re.I)
DEFECT_RX = re.compile(r"^Defect:", re.I)
REQUIRED_SECTIONS = ("Purpose", "Rules", "Acceptance criteria", "Built in")
BUILTIN_SKIP_DIRS = (".git", "node_modules", "bin", "obj", "dist", "__pycache__", ".venv", "venv", ".idea", ".vs")
DEFAULT_SIZE_LIMIT = 200
DEFAULT_MAP_LIMIT = 60
DEFAULT_SKILLS_LOCK = "skills-lock.json"
PROFILE_REL = ".claude/dev-kit.md"
PROFILE_SECTION = "documentation"
ADVISORY_CAP = 30

# ---------------------------------------------------------------- settings

SETTING_NAMES = ("scan", "code-root", "skip-dirs", "skills-lock", "size-limit", "map-limit")
REMOVED_SETTINGS = ("area-alias", "file-ext")  # no effect; older profiles still carry them, so any value is accepted
REPEATABLE = {"scan", "code-root", "skip-dirs"}
EXT_RX = re.compile(r"^\.[\w.-]+$")


class Settings:
    """Project settings with the defaults that suit a project without code roots."""

    def __init__(self):
        self.scan = []  # (folder, [extensions]) or (file, None); root and docs are added by scan_plan
        self.code_roots = []  # (folder, depth)
        self.skip_dirs = set(BUILTIN_SKIP_DIRS)
        self.skills_lock = DEFAULT_SKILLS_LOCK
        self.size_limit = DEFAULT_SIZE_LIMIT
        self.map_limit = DEFAULT_MAP_LIMIT


def _split_list(value):
    return [part for part in re.split(r"[,\s]+", value.strip()) if part]


def _folder(value):
    return value.strip().replace("\\", "/").strip("/")


def _parse_extensions(value):
    exts = [e.lower() for e in _split_list(value)]
    if not exts:
        raise ValueError("no extension given")
    for ext in exts:
        if not EXT_RX.match(ext):
            raise ValueError(f"'{ext}' is not an extension like .cs")
    return exts


def _parse_scan(value):
    folder, sep, rest = value.partition(":")
    folder = _folder(folder)
    if re.match(r"^[A-Za-z]:[\\/]", value.strip()) or ".." in folder.split("/"):
        raise ValueError("folder or file must be relative to the project root")
    # a name without an extension is a folder row that lost its extensions, not a file
    is_file = not sep and os.path.splitext(folder)[1] != ""
    if not folder or not (sep or is_file):
        raise ValueError("expected '<folder>: <extensions>' or '<file>', e.g. 'backend: .cs' or 'backend/notes.md'")
    return folder, None if is_file else _parse_extensions(rest)


def _parse_code_root(value):
    match = re.match(r"^(\S+)\s+(\d+)$", value.strip())
    if not match or int(match.group(2)) < 1:
        raise ValueError("expected '<folder> <depth>' with a depth of 1 or more, e.g. 'backend 3'")
    folder = _folder(match.group(1))
    if not folder or ".." in folder.split("/") or re.match(r"^[A-Za-z]:", folder):
        raise ValueError("folder must be relative to the project root")
    return folder, int(match.group(2))


def _parse_skip_dirs(value):
    names = _split_list(value)
    if not names:
        raise ValueError("no folder name given")
    for name in names:
        if "/" in name or "\\" in name:
            raise ValueError(f"'{name}' must be a folder name, not a path")
    return names


def _parse_skills_lock(value):
    value = value.strip()
    if not value or re.search(r"\s", value):
        raise ValueError("expected a project-relative file path or 'none'")
    return value


def _parse_limit(value):
    if not re.match(r"^\d+$", value.strip()) or int(value) < 1:
        raise ValueError("expected a whole number of 1 or more")
    return int(value)


def parse_settings(rows):
    """Turn (name, value) rows into (Settings, [error text])."""
    settings = Settings()
    errors = []
    seen = set()
    for name, value in rows:
        if name in REMOVED_SETTINGS:
            continue
        if name not in SETTING_NAMES:
            errors.append(f"unknown setting '{name}' (known: {', '.join(SETTING_NAMES)})")
            continue
        if name not in REPEATABLE and name in seen:
            errors.append(f"setting '{name}' is set twice")
            continue
        seen.add(name)
        try:
            if name == "scan":
                settings.scan.append(_parse_scan(value))
            elif name == "code-root":
                settings.code_roots.append(_parse_code_root(value))
            elif name == "skip-dirs":
                settings.skip_dirs.update(_parse_skip_dirs(value))
            elif name == "skills-lock":
                settings.skills_lock = _parse_skills_lock(value)
            elif name == "size-limit":
                settings.size_limit = _parse_limit(value)
            elif name == "map-limit":
                settings.map_limit = _parse_limit(value)
        except ValueError as exc:
            errors.append(f"setting '{name}': {exc}")
    return settings, errors


def _strip_fences(text):
    lines = []
    inside = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            inside = not inside
            lines.append("")
        else:
            lines.append("" if inside else line)
    return lines


def _cells(line):
    return [cell.strip().replace("`", "").strip() for cell in line.strip().strip("|").split("|")]


def profile_table(text):
    """Return None when the profile has no `## documentation` section, else (header, rows) of its table.

    The heading is found without regard to case so that its rows are still checked; heading_problems
    reports the wrong case.

    header is None when the section holds no table with a `|---|` separator.
    """
    body = []
    inside = False
    found = False
    for line in _strip_fences(text):
        heading = re.match(r"^##\s+(.*?)\s*$", line)
        if heading:
            if inside:
                break
            inside = heading.group(1).lower() == PROFILE_SECTION
            found = found or inside
        elif inside:
            body.append(line)
    if not found:
        return None
    block = []
    for line in body:
        if line.lstrip().startswith("|"):
            block.append(line)
        elif block:
            break
    separator = re.compile(r"^\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?$")
    if len(block) < 2 or not separator.match(block[1].strip()):
        return None, []
    return _cells(block[0]), [_cells(line) for line in block[2:]]


def heading_problems(text):
    """Level-2 headings that name the section in the wrong case, e.g. `## Documentation`."""
    problems = []
    for line in _strip_fences(text):
        heading = re.match(r"^##\s+(.*?)\s*$", line)
        if heading and heading.group(1).lower() == PROFILE_SECTION and heading.group(1) != PROFILE_SECTION:
            problems.append(f"heading '## {heading.group(1)}' must be written '## {PROFILE_SECTION}'")
    return problems


def profile_errors(text):
    """Problems of the `## documentation` section of a profile text; [] when it has none.

    The check run fails on every one of these, so a typo never turns into silent defaults.
    """
    errors = heading_problems(text)
    table = profile_table(text)
    if table is None:
        return errors
    header, rows = table
    if header is None or header[:2] != ["Setting", "Value"]:
        return errors + ["documentation table with header '| Setting | Value |' and a |---| separator not found"]
    pairs = []
    for row in rows:
        if len(row) < 2 or not row[0] or not row[1]:
            errors.append(f"row '{' | '.join(row)}' needs a setting and a value")
            continue
        pairs.append((row[0], row[1]))
    errors.extend(parse_settings(pairs)[1])
    return errors


def load_settings(root):
    """Read the settings of the project at root; return (Settings, [error text]).

    With any error the settings are the defaults and the caller must not run the check.
    """
    path = os.path.join(root, *PROFILE_REL.split("/"))
    try:
        text = read_text(path)
    except OSError:
        return Settings(), []
    errors = profile_errors(text)
    if errors:
        return Settings(), [f"{PROFILE_REL}: {e}" for e in errors]
    table = profile_table(text)
    if table is None:
        return Settings(), []
    pairs = [(row[0], row[1]) for row in table[1]]
    return parse_settings(pairs)[0], []


# ---------------------------------------------------------------- text helpers

def read_text(path):
    """Read a file like .NET ReadAllText: BOM detected and dropped, bad bytes replaced."""
    with open(path, "rb") as handle:
        data = handle.read()
    if data.startswith(b"\xff\xfe"):
        return data[2:].decode("utf-16-le", errors="replace")
    if data.startswith(b"\xfe\xff"):
        return data[2:].decode("utf-16-be", errors="replace")
    return data.decode("utf-8-sig", errors="replace")


def _blank(match):
    return re.sub(r"[^\r\n]", " ", match.group(0))


FENCE_RX = re.compile(
    r"^[ \t]{0,3}(?P<f>`{3,}|~{3,})[^\r\n]*\r?\n.*?(?:^[ \t]{0,3}(?P=f)[`~]*[ \t]*\r?$|\Z)", re.M | re.S
)
INLINE_CODE_RX = re.compile(r"`[^`\r\n]+`")
LINK_RX = re.compile(
    r"!?\[(?:[^\]\r\n]|\[[^\]\r\n]*\])*\]\(\s*(?P<t1><[^>\r\n]+>|[^)\s]+)"
    r"(?:\s+(?:\"[^\"\r\n]*\"|'[^'\r\n]*'))?\s*\)"
    r"|^[ \t]{0,3}\[[^\]\r\n]+\]:[ \t]*(?P<t2>\S+)",
    re.M,
)
DOCS_PATH_RX = re.compile(r"(?<![\w./\\-])" + DOCS + r"/[\w./*#%-]*")
HEADING_RX = re.compile(r"^ {0,3}#{1,6}[ \t]+(?P<h>[^\r\n]*?)[ \t]*\r?$", re.M)
TITLE_RX = re.compile(r"^#[ \t]+(?P<h>[^\r\n]+?)[ \t]*\r?$", re.M)
EPIC_LINE_RX = re.compile(r"^Epic:[ \t]*(?P<v>[^\r\n]*)", re.M)
BACKTICK_RX = re.compile(r"`([^`\r\n]+)`")
SCHEME_RX = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
SIZE_OK_RX = re.compile(r"<!--\s*size-ok:\s*\S[^>]*-->", re.I)
NO_PATH_MARKER = "<!-- docs-check: no-path-mentions -->"
TRIM_PUNCT = ".,;:#"


def simple_lower(text):
    """Per-character lowercase that never changes the length (like ToLowerInvariant)."""
    out = []
    for char in text:
        lowered = char.lower()
        out.append(lowered if len(lowered) == 1 else char)
    return "".join(out)


def slug_of(heading):
    h = re.sub(r"[ \t]+#+[ \t]*$", "", heading)
    h = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", h)
    h = re.sub(r"<[^>]+>", "", h)
    h = simple_lower(h.replace("`", "").replace("*", ""))
    h = "".join(c for c in h if unicodedata.category(c)[0] in "LNM" or c.isspace() or c in "_-")
    return h.replace(" ", "-").replace("\t", "-")


_SYMBOLS = " !\"#$%&()*,./:;?@[\\]^_`{|}~+<=>"
_SYMBOL_ORDER = {c: i for i, c in enumerate(_SYMBOLS)}


def culture_key(text):
    """Sort key that follows the Windows PowerShell culture sort: letters by base letter first, then by
    accents, then by the placement of '-' and apostrophe (which the first level ignores)."""
    primary = []
    accents = []
    ignored = []
    position = 0
    for char in text:
        if char in "-'":
            ignored.append((0 if char == "'" else 1, position))
            continue
        position += 1
        if char in _SYMBOL_ORDER:
            primary.append((0, _SYMBOL_ORDER[char]))
        elif "0" <= char <= "9":
            primary.append((1, ord(char)))
        else:
            parts = unicodedata.normalize("NFD", char)
            base = simple_lower(parts[0])
            primary.append((2, ord(base)))
            for mark in parts[1:]:
                accents.append((position, ord(mark)))
    return primary, accents, ignored


def ps_sort(items, compare):
    """Sort like Windows PowerShell 5.1 Sort-Object: the .NET Framework quicksort, which is not stable.

    Problems on the same file and line come out in this order, not in the order they were found; the
    port keeps it so that its output stays identical to the PowerShell script it replaced.
    """
    keys = list(items)

    def swap_if_greater(a, b):
        if a != b and compare(keys[a], keys[b]) > 0:
            keys[a], keys[b] = keys[b], keys[a]

    def quick(left, right):
        while True:
            i, j = left, right
            middle = i + ((j - i) >> 1)
            swap_if_greater(i, middle)
            swap_if_greater(i, j)
            swap_if_greater(middle, j)
            pivot = keys[middle]
            while True:
                while compare(keys[i], pivot) < 0:
                    i += 1
                while compare(pivot, keys[j]) < 0:
                    j -= 1
                if i > j:
                    break
                if i < j:
                    keys[i], keys[j] = keys[j], keys[i]
                i += 1
                j -= 1
                if i > j:
                    break
            if j - left <= right - i:
                if left < j:
                    quick(left, j)
                left = i
            else:
                if i < right:
                    quick(i, right)
                right = j
            if left >= right:
                break

    if len(keys) > 1:
        quick(0, len(keys) - 1)
    return keys


def compare_problems(a, b):
    """Order by file (culture sort), then by line."""
    key_a, key_b = culture_key(a.file), culture_key(b.file)
    if key_a != key_b:
        return -1 if key_a < key_b else 1
    return (a.line > b.line) - (a.line < b.line)


def file_extension(name):
    index = name.rfind(".")
    return name[index:].lower() if 0 <= index < len(name) - 1 else ""


def literal_prefix(glob):
    positions = [i for i in (glob.find("*"), glob.find("?")) if i >= 0]
    return glob[: min(positions)] if positions else glob


def glob_regex(glob):
    parts = ["^"]
    i = 0
    while i < len(glob):
        c = glob[i]
        if c == "*":
            if i + 1 < len(glob) and glob[i + 1] == "*":
                if i + 2 < len(glob) and glob[i + 2] == "/":
                    parts.append("(?:.*/)?")
                    i += 3
                else:
                    parts.append(".*")
                    i += 2
            else:
                parts.append("[^/]*")
                i += 1
        elif c == "?":
            parts.append("[^/]")
            i += 1
        else:
            parts.append(re.escape(c))
            i += 1
    parts.append("$")
    return re.compile("".join(parts), re.I)


def unescape(text):
    try:
        return unquote(text, errors="strict")
    except UnicodeDecodeError:
        return text


class Doc:
    def __init__(self, full, rel, text):
        self.full = full
        self.rel = rel
        self.text = text
        self.is_md = full.lower().endswith(".md")
        self.masked = FENCE_RX.sub(_blank, text) if self.is_md else text
        self.newlines = [m.start() for m in re.finditer("\n", text)]
        self.links = None
        self.slugs = None

    def line_of(self, pos):
        return bisect.bisect_left(self.newlines, pos) + 1


class Link:
    def __init__(self, target, index, length):
        self.target = target
        self.index = index
        self.length = length


def links_in(text):
    code = INLINE_CODE_RX.sub(_blank, text)
    result = []
    for match in LINK_RX.finditer(code):
        group = "t1" if match.group("t1") is not None else "t2"
        result.append(Link(match.group(group), match.start(group), match.end(group) - match.start(group)))
    return result


class Entry:
    def __init__(self, token, line):
        path = token
        index = path.find("#")
        if index >= 0:
            path = path[:index]
        path = path.strip().rstrip("/")
        if path.startswith("./"):
            path = path[2:]
        path = path.lstrip("/")
        self.token = token
        self.path = path
        self.is_glob = "*" in path or "?" in path
        self.line = line
        self.prefix_len = len(literal_prefix(path))
        self.rx = glob_regex(path) if self.is_glob else None


def entry_match(entry, path):
    """Length of the matching prefix, or -1 when the entry does not cover the path."""
    if entry.path == "":
        return -1
    if not entry.is_glob:
        lowered = path.lower()
        own = entry.path.lower()
        if lowered == own or lowered.startswith(own + "/"):
            return len(entry.path)
        if own.startswith(lowered + "/"):
            return len(path)
        return -1
    current = path
    while current != "":
        if entry.rx.match(current):
            return entry.prefix_len
        cut = current.rfind("/")
        if cut < 0:
            break
        current = current[:cut]
    if literal_prefix(entry.path).lower().startswith(path.lower() + "/"):
        return len(path)
    return -1


class Feature:
    def __init__(self, doc, name, entries):
        self.doc = doc
        self.name = name
        self.entries = entries


class Problem:
    def __init__(self, rule, file, line, message):
        self.rule = rule
        self.file = file
        self.line = line
        self.message = message


class OpenItem:
    def __init__(self, line, text):
        self.line = line
        self.text = text


# ---------------------------------------------------------------- the checker

class Checker:
    def __init__(self, root, settings=None):
        self.root = os.path.abspath(root).rstrip("\\/")
        self.settings = settings or Settings()
        self.errors = []
        self.warnings = []
        self._seen_errors = set()
        self._seen_warnings = set()
        self._docs = {}
        self._features = None
        self._main = None  # the main checkout ("" for none), see _main_checkout
        self.skip_names = {name.lower() for name in self.settings.skip_dirs}
        self.skip_full = self._skill_dirs()

    # -- paths and files

    def _skill_dirs(self):
        lock = self.settings.skills_lock
        if not lock or lock.lower() == "none":
            return set()
        path = self.full(lock)
        if not os.path.isfile(path):
            return set()
        try:
            with open(path, "rb") as handle:
                data = json.loads(handle.read().decode("utf-8-sig"))
        except ValueError as exc:
            print(f"dev-kit-check-docs: {lock} is not valid JSON: {exc}", file=sys.stderr)
            sys.exit(2)
        skills = data.get("skills") if isinstance(data, dict) else None
        if not isinstance(skills, dict):
            return set()
        return {os.path.normcase(self.full(".claude/skills/" + name)) for name in skills}

    def full(self, rel):
        return os.path.abspath(self.root + "/" + rel)

    def rel(self, full):
        if len(full) <= len(self.root):
            return "."
        return full[len(self.root):].lstrip("\\/").replace("\\", "/")

    @staticmethod
    def _entries(directory):
        """Files and folders of a directory in upper-cased name order (the order NTFS lists them)."""
        try:
            with os.scandir(directory) as scan:
                found = sorted(scan, key=lambda e: e.name.upper())
        except OSError:
            return [], []
        files = []
        dirs = []
        for entry in found:
            try:
                is_dir = entry.is_dir()
            except OSError:
                is_dir = False
            (dirs if is_dir else files).append(os.path.join(directory, entry.name))
        return files, dirs

    def _skipped(self, directory):
        return (
            os.path.basename(directory).lower() in self.skip_names
            or os.path.normcase(directory) in self.skip_full
        )

    def files_in(self, directory, exts, recurse):
        result = []
        if not os.path.isdir(directory):
            return result
        stack = [directory]
        while stack:
            current = stack.pop()
            files, dirs = self._entries(current)
            result.extend(f for f in files if exts is None or file_extension(os.path.basename(f)) in exts)
            if recurse:
                stack.extend(d for d in dirs if not self._skipped(d))
        return self._without_ignored(result)

    def _main_checkout(self):
        """The repository's main checkout when the root is another worktree of it, else None."""
        if self._main is None:
            self._main = ""
            try:
                result = subprocess.run(
                    ["git", "-C", self.root, "rev-parse", "--path-format=absolute", "--show-toplevel", "--git-common-dir"],
                    capture_output=True, encoding="utf-8", errors="replace", check=False,
                )
                lines = result.stdout.splitlines() if result.returncode == 0 else []
            except OSError:
                lines = []
            if len(lines) == 2 and os.path.basename(lines[1]) == ".git":
                main = os.path.dirname(lines[1])
                top, root = (os.path.normcase(os.path.realpath(p)) for p in (lines[0], self.root))
                if top == root and os.path.normcase(os.path.realpath(main)) != root:
                    self._main = os.path.abspath(main)
        return self._main or None

    def _ignored_in_main(self, rels):
        """Whether git ignores one of these paths, which the main checkout holds: a fresh worktree lacks such files
        (data, build output), so there the check gives the verdict of the main checkout."""
        main = self._main_checkout()
        # the slash: a pattern `data/` matches a folder missing here only when it is named as one
        files = [self.full(rel) + ("/" if os.path.isdir(os.path.join(main, rel)) else "") for rel in rels]
        return len(self._without_ignored(files)) < len(files)

    def _without_ignored(self, files):
        """The files git does not ignore. Without git or outside a repository nothing is dropped."""
        if not files:
            return files
        try:
            result = subprocess.run(
                ["git", "-C", self.root, "check-ignore", "-z", "--stdin"],
                input="\0".join(files) + "\0", capture_output=True, encoding="utf-8", errors="replace", check=False,
            )
        except OSError:
            return files
        if result.returncode != 0:
            return files
        ignored = set(result.stdout.split("\0"))
        return [f for f in files if f not in ignored]

    def subdirs(self, directory):
        _, dirs = self._entries(directory)
        return [d for d in dirs if os.path.basename(d).lower() not in self.skip_names]

    def md_files(self, rel_dir):
        return self.files_in(self.full(rel_dir), (".md",), False)

    # -- problems

    def add_error(self, rule, file, line, message, key=None):
        key = key or f"{rule}|{file}|{line}|{message}"
        if key not in self._seen_errors:
            self._seen_errors.add(key)
            self.errors.append(Problem(rule, file, line, message))

    def add_warning(self, rule, file, line, message):
        key = f"{rule}|{file}|{line}|{message}"
        if key not in self._seen_warnings:
            self._seen_warnings.add(key)
            self.warnings.append(Problem(rule, file, line, message))

    # -- documents, links, anchors

    def doc(self, full):
        key = os.path.normcase(full)
        if key not in self._docs:
            self._docs[key] = Doc(full, self.rel(full), read_text(full))
        return self._docs[key]

    def links(self, doc):
        if doc.links is None:
            doc.links = links_in(doc.masked)
        return doc.links

    def slugs(self, doc):
        if doc.slugs is None:
            slugs = set()
            counts = {}
            for match in HEADING_RX.finditer(doc.masked):
                slug = slug_of(match.group("h"))
                if slug in counts:
                    counts[slug] += 1
                    slugs.add(f"{slug}-{counts[slug]}")
                else:
                    counts[slug] = 0
                    slugs.add(slug)
            doc.slugs = slugs
        return doc.slugs

    def test_anchor(self, full, anchor):
        return simple_lower(unescape(anchor)) in self.slugs(self.doc(full))

    def resolve_target(self, base_full, target):
        """None for an external or empty target, else (full path, anchor)."""
        t = target.strip()
        if t.startswith("<") and t.endswith(">") and len(t) >= 2:
            t = t[1:-1]
        if t == "" or t.startswith("//") or SCHEME_RX.match(t):
            return None
        anchor = None
        index = t.find("#")
        if index >= 0:
            anchor = t[index + 1:]
            t = t[:index]
        question = t.find("?")
        if question >= 0:
            t = t[:question]
        t = unescape(t)
        if t == "":
            full = base_full
        elif t.startswith("/"):
            full = self.full(t.lstrip("/"))
        else:
            full = os.path.abspath(os.path.dirname(base_full) + "/" + t)
        return full, anchor

    def exists(self, full):
        if os.path.exists(full):
            return True
        main = self._main_checkout()
        if not main or not os.path.normcase(full).startswith(os.path.normcase(self.root) + os.sep):
            return False
        rel = self.rel(full)
        if not os.path.exists(os.path.join(main, rel)):
            return False
        return self._ignored_in_main([rel])

    def anchor_missing(self, full, anchor):
        return bool(anchor) and os.path.isfile(full) and full.lower().endswith(".md") and not self.test_anchor(full, anchor)

    # -- paths in text

    def glob_exists(self, glob):
        if next(self._glob_matches(self.root, glob), None) is not None:
            return True
        main = self._main_checkout()
        # other worktrees kept inside the main checkout are ignored copies, not its files
        return bool(main) and self._ignored_in_main(
            [rel for rel in self._glob_matches(main, glob) if not rel.startswith(".claude/worktrees/")])

    def _glob_matches(self, root, glob):
        """The paths under `root`, relative to it, that match the pattern."""
        prefix = literal_prefix(glob)
        slash = prefix.rfind("/")
        base_rel = prefix[:slash] if slash >= 0 else ""
        base_full = os.path.abspath(root + "/" + base_rel)
        if not os.path.isdir(base_full):
            return
        rx = glob_regex(glob)
        if "**" in glob:
            max_depth = float("inf")
        else:
            max_depth = len(glob.split("/")) - len([s for s in base_rel.split("/") if s])
        stack = [(base_full, 1)]
        while stack:
            directory, depth = stack.pop()
            try:
                names = os.listdir(directory)
            except OSError:
                continue
            for name in names:
                entry = os.path.join(directory, name)
                rel = os.path.relpath(entry, root).replace("\\", "/")
                if rx.match(rel):
                    yield rel
                if depth < max_depth and os.path.isdir(entry) and name.lower() not in self.skip_names:
                    stack.append((entry, depth + 1))

    def test_path_token(self, path):
        """Error text for a repo-relative path (optionally with #anchor), or None."""
        anchor = None
        index = path.find("#")
        if index >= 0:
            anchor = path[index + 1:]
            path = path[:index]
        path = path.strip().rstrip("/")
        if path.startswith("./"):
            path = path[2:]
        if path == "":
            return None
        if "*" in path or "?" in path:
            if self.glob_exists(path):
                return None
            return f"pattern matches nothing: {path}"
        full = self.full(path)
        if not self.exists(full):
            return f"path does not exist: {path}"
        if self.anchor_missing(full, anchor):
            return f"anchor #{anchor} not found in {path}"
        return None

    # -- scan: links, anchors, docs paths

    def scan_plan(self):
        plan = {".": ((".md",), False), DOCS: ((".md",), True)}
        named = []
        for path, exts in self.settings.scan:
            if exts is None:
                named.append(self.full(path))
            else:
                plan[path] = (tuple(exts), path != ".")
        files = []
        for folder, (exts, recurse) in plan.items():
            directory = self.root if folder == "." else self.full(folder)
            files.extend(self.files_in(directory, exts, recurse))
        seen = {os.path.normcase(file) for file in files}
        single = {os.path.normcase(file): file for file in named if os.path.isfile(file)}
        files.extend(self._without_ignored([file for key, file in single.items() if key not in seen]))
        return files

    def scan_check(self):
        for file in self.scan_plan():
            doc = self.doc(file)
            path_text = doc.masked
            if doc.is_md:
                chars = list(doc.masked)
                for link in self.links(doc):
                    line = doc.line_of(link.index)
                    resolved = self.resolve_target(file, link.target)
                    if resolved is not None:
                        full, anchor = resolved
                        if not self.exists(full):
                            self.add_error("link", doc.rel, line, f"link target does not exist: {link.target}")
                        elif self.anchor_missing(full, anchor):
                            self.add_error("anchor", doc.rel, line, f"anchor #{anchor} not found in {self.rel(full)}")
                    chars[link.index:link.index + link.length] = " " * link.length
                path_text = "".join(chars)
            if DOCS + "/" not in path_text:
                continue
            if doc.is_md and (os.path.basename(file).lower() == "changelog.md" or NO_PATH_MARKER in doc.text):
                continue
            for match in DOCS_PATH_RX.finditer(path_text):
                path = match.group(0)
                cut = path.find("YYYY")
                if cut >= 0:
                    path = path[:cut]
                path = path.rstrip(TRIM_PUNCT)
                line = doc.line_of(match.start())
                problem = self.test_path_token(path)
                if problem:
                    self.add_error("docs-path", doc.rel, line, problem, f"path|{doc.rel}|{line}|{path}")

    # -- features, epics, map

    @staticmethod
    def section_text(doc, name):
        match = re.search(r"^##[ \t]+" + re.escape(name) + r"[ \t]*\r?$", doc.masked, re.M)
        if not match:
            return None
        start = match.end()
        following = re.compile(r"^#{1,2}[ \t]", re.M).search(doc.masked, start)
        end = following.start() if following else len(doc.masked)
        return start, doc.masked[start:end]

    @staticmethod
    def path_tokens(doc, text, offset):
        result = []
        for match in BACKTICK_RX.finditer(text):
            token = match.group(1).strip()
            if "/" not in token or re.search(r"\s", token) or "://" in token:
                continue
            result.append((token, doc.line_of(offset + match.start())))
        return result

    @staticmethod
    def title_of(doc, file):
        title = TITLE_RX.search(doc.masked)
        if title:
            return title.group("h")
        return os.path.splitext(os.path.basename(file))[0]

    def features(self):
        if self._features is None:
            result = []
            for file in self.md_files(FEATURES_REL):
                doc = self.doc(file)
                entries = []
                built = self.section_text(doc, "Built in")
                if built:
                    entries = [Entry(token, line) for token, line in self.path_tokens(doc, built[1], built[0])]
                result.append(Feature(doc, self.title_of(doc, file), entries))
            self._features = result
        return self._features

    @staticmethod
    def same(a, b):
        return a.lower() == b.lower()

    def structure_check(self):
        epics_dir = self.full(EPICS_REL)
        epics = self.md_files(EPICS_REL)
        features = self.features()

        product_full = self.full(PRODUCT_REL)
        if os.path.isfile(product_full) and epics:
            product = self.doc(product_full)
            linked = []
            for link in self.links(product):
                resolved = self.resolve_target(product_full, link.target)
                if resolved:
                    linked.append(resolved[0])
            for epic in epics:
                if not any(self.same(item, epic) for item in linked):
                    self.add_error("epic-listed", self.rel(epic), 1, f"epic is not linked from {PRODUCT_REL}")

        epic_targets = {}
        for epic in epics:
            targets = []
            for link in self.links(self.doc(epic)):
                resolved = self.resolve_target(epic, link.target)
                if resolved:
                    targets.append(resolved[0])
            epic_targets[epic] = targets

        for feature in features:
            doc = feature.doc
            owners = [e for e in epics if any(self.same(t, doc.full) for t in epic_targets[e])]
            if not owners:
                self.add_error("feature-epic-link", doc.rel, 1, "feature is not linked from any epic")
            elif len(owners) > 1:
                names = ", ".join(self.rel(o) for o in owners)
                self.add_error(
                    "feature-epic-link", doc.rel, 1, f"feature is linked from {len(owners)} epics, expected one: {names}"
                )

            epic_line = EPIC_LINE_RX.search(doc.masked)
            if not epic_line:
                self.add_error("feature-epic-line", doc.rel, 1, 'missing the "Epic:" line')
            else:
                line = doc.line_of(epic_line.start())
                targets = []
                for link in links_in(epic_line.group("v")):
                    resolved = self.resolve_target(doc.full, link.target)
                    if resolved:
                        targets.append(resolved)
                if not targets:
                    self.add_error("feature-epic-line", doc.rel, line, 'the "Epic:" line has no link to an epic')
                else:
                    target = targets[0][0]
                    is_epic = self.same(os.path.dirname(target), epics_dir) and target.lower().endswith(".md")
                    if os.path.isfile(target) and not is_epic:
                        self.add_error(
                            "feature-epic-line", doc.rel, line, f'the "Epic:" link does not point to a file in {EPICS_REL}'
                        )
                    elif not self.exists(target):
                        self.add_error(
                            "feature-epic-line", doc.rel, line, f'the "Epic:" link points to a missing epic: {self.rel(target)}'
                        )

            headings = [m.group(0).strip() for m in HEADING_RX.finditer(doc.masked)]
            for section in REQUIRED_SECTIONS:
                has = False
                for heading in headings:
                    if re.match(r"^##[ \t]+", heading) and not heading.startswith("###"):
                        title = re.sub(r"[ \t]+#+$", "", re.sub(r"^##[ \t]+", "", heading))
                        if title == section:
                            has = True
                            break
                if not has:
                    self.add_error("feature-sections", doc.rel, 1, f'missing the section "## {section}"')

            for entry in feature.entries:
                problem = self.test_path_token(entry.token)
                if problem:
                    key = f"path|{doc.rel}|{entry.line}|{entry.token.rstrip(TRIM_PUNCT)}"
                    self.add_error("built-in", doc.rel, entry.line, f"Built in: {problem}", key)

        for rel_dir in OPEN_SECTION_DIRS:
            for file in self.md_files(rel_dir):
                doc = self.doc(file)
                for match in OPEN_HEADING_RX.finditer(doc.masked):
                    self.add_warning(
                        "open-section", doc.rel, doc.line_of(match.start()),
                        f'structure problem: an "Open" section; move its items to {BACKLOG_REL} and delete the section',
                    )

        map_full = self.full(MAP_REL)
        if os.path.isfile(map_full):
            map_doc = self.doc(map_full)
            for token, line in self.path_tokens(map_doc, map_doc.masked, 0):
                problem = self.test_path_token(token)
                if problem:
                    self.add_error("map", map_doc.rel, line, f"map: {problem}", f"path|{map_doc.rel}|{line}|{token.rstrip(TRIM_PUNCT)}")

    def size_check(self):
        limit = self.settings.size_limit
        map_limit = self.settings.map_limit
        map_full = self.full(MAP_REL)
        for file in self.md_files(FEATURES_REL) + self.md_files(TECH_REL):
            doc = self.doc(file)
            lines = len(doc.newlines) + 1
            if doc.text.endswith("\n"):
                lines -= 1
            if lines > limit and not SIZE_OK_RX.search(doc.text):
                self.add_warning(
                    "size", doc.rel, 1,
                    f"{lines} lines (limit {limit}). Is this one feature, or can a part change without reading the "
                    "rest and own its acceptance criteria? Is everything here a business rule, or do executors, "
                    "formats and commands belong in tech? If both answers are yes, add <!-- size-ok: reason -->.",
                )
            if self.same(doc.full, map_full) and lines > map_limit:
                self.add_warning(
                    "map-size", doc.rel, 1,
                    f"map has {lines} lines (limit {map_limit}): keep only the top level, one line per process, "
                    "code folder and data store.",
                )

    # -- content kinds of the standard (warnings only)

    def top_items(self, doc, start, text, stop_at_paragraph=False):
        """Top-level list items of a section as [line, text]; wrapped lines join their item. A heading ends the item;
        with stop_at_paragraph a plain paragraph after a blank line ends the list."""
        items = []
        current = None
        pos = start
        for raw in text.split("\n"):
            here = pos
            pos += len(raw) + 1
            line = raw.rstrip("\r")
            if not line.strip():
                current = None
                continue
            if re.match(r"^ {0,3}#{1,6}[ \t]", line):
                current = None
                continue
            match = LIST_START_RX.match(line)
            if match:
                current = [doc.line_of(here), match.group("t").strip()]
                items.append(current)
            elif current is not None:
                current[1] = current[1] + " " + line.strip()
            elif stop_at_paragraph and items:
                break
        return items

    def links_into(self, doc, text, prefixes):
        """True when a link in text resolves to a path under one of the repo-relative prefixes (or to one of them)."""
        for link in links_in(text):
            resolved = self.resolve_target(doc.full, link.target)
            if resolved:
                rel = self.rel(resolved[0]).lower()
                if any(rel == p.rstrip("/").lower() or rel.startswith(p.lower()) for p in prefixes):
                    return True
        return False

    def lines_of(self, doc):
        """(line number, line) of the fence-masked text."""
        return [(index + 1, line.rstrip("\r")) for index, line in enumerate(doc.masked.split("\n"))]

    def content_check(self):
        """The content kinds of the documentation standard, "Kinds of content" and "Where things go"; each a warning."""
        self.progress_check()
        self.backlog_check()
        self.goal_check()
        self.ideas_check()
        self.mockup_check()
        self.evidence_check()
        self.feature_content_check()
        self.docs_state_check()

    def progress_check(self):
        full = self.full(PROGRESS_REL)
        if not os.path.isfile(full):
            return
        doc = self.doc(full)
        section = self.section_text(doc, "Open questions")
        if section:
            for line, text in self.top_items(doc, *section, stop_at_paragraph=True):
                if not DATE_RX.search(text):
                    self.add_warning("open-question", doc.rel, line, "open question without the date it was added")
                if not self.links_into(doc, text, (FEATURES_REL + "/",)):
                    self.add_warning("open-question", doc.rel, line, f"open question does not link its feature ({FEATURES_REL}/...)")
        section = self.section_text(doc, "Top priorities")
        if section:
            for line, text in self.top_items(doc, *section, stop_at_paragraph=True):
                if not self.links_into(doc, text, (BACKLOG_REL,)):
                    self.add_warning("top-priority", doc.rel, line, f"top priority does not link its item in {BACKLOG_REL}")

    def backlog_check(self):
        full = self.full(BACKLOG_REL)
        if not os.path.isfile(full):
            return
        doc = self.doc(full)
        for number, line in self.lines_of(doc):
            if not LIST_START_RX.match(line):
                continue
            if re.match(r"^[-*+][ \t]+\[[xX]\]", line):
                self.add_warning("backlog-format", doc.rel, number, "ticked item: a finished item is removed, not kept ticked")
            elif not re.match(r"^-[ \t]+\[ \][ \t]*\S", line):
                self.add_warning("backlog-format", doc.rel, number, "backlog item is not written as '- [ ] <task>'")
        for item in self.open_items(doc):
            if not DEFECT_RX.match(item.text):
                continue
            if ";" not in item.text:
                self.add_warning(
                    "defect-format", doc.rel, item.line, "defect is not 'Defect: <what goes wrong>; <where in code or screen>'"
                )
            if not self.links_into(doc, item.text, (FEATURES_REL + "/", TECH_REL + "/")):
                self.add_warning("defect-format", doc.rel, item.line, "defect does not link the feature or tech file of its code")

    def goal_check(self):
        full = self.full(PRODUCT_REL)
        if not os.path.isfile(full):
            return
        doc = self.doc(full)
        lines = self.lines_of(doc)
        title = next((i for i, (_, line) in enumerate(lines) if re.match(r"^#[ \t]", line)), None)
        after = [(n, line) for n, line in lines[(title + 1 if title is not None else 0):] if line.strip()]
        if not after or not after[0][1].startswith(GOAL_PREFIX):
            line = lines[title][0] if title is not None else 1
            self.add_warning("current-goal", doc.rel, line, f'the line "{GOAL_PREFIX} <goal>" must stand right under the title')

    def ideas_check(self):
        full = self.full(IDEAS_REL)
        if not os.path.isfile(full):
            return
        doc = self.doc(full)
        lines = self.lines_of(doc)
        entries = []  # [first line, count of lines]
        inside = False
        section = None
        listed = None
        for number, line in lines:
            if re.match(r"^#{1,2}[ \t]", line):
                inside = line.startswith("## ")
                section = [number, 0] if inside else None
                listed = None
                if inside:
                    entries.append(section)
                continue
            if not inside or not line.strip() or re.match(r"^#{3,6}[ \t]", line):
                continue
            if LIST_START_RX.match(line):
                if section in entries and section[1] == 0:
                    entries.remove(section)  # a section of listed ideas: each item is an entry
                listed = [number, 1]
                entries.append(listed)
            elif listed is not None and line[0] in " \t":
                listed[1] += 1
            else:
                listed = None
                if section is not None and section in entries:
                    section[1] += 1
        for number, count in entries:
            if not IDEA_MIN_LINES <= count <= IDEA_MAX_LINES:
                self.add_warning(
                    "idea-size", doc.rel, number,
                    f"idea entry has {count} lines; an idea is {IDEA_MIN_LINES}-{IDEA_MAX_LINES} lines: what, why, the cheapest test",
                )

    def mockup_check(self):
        mockups = [f for f in self.files_in(self.full(MOCKUPS_REL), MOCKUP_EXT, True)
                   if os.path.splitext(os.path.basename(f))[0].lower() not in ("index", "readme")]
        if not mockups:
            return
        features = self.features()
        for file in mockups:
            rel = self.rel(file)
            name = os.path.basename(file)
            stem = os.path.splitext(name)[0].lower()
            owners = [os.path.splitext(os.path.basename(f.doc.full))[0].lower() for f in features if name in f.doc.text]
            if not owners:
                self.add_warning("mockup-link", rel, 1, "no feature links this mockup: link it from its feature or delete it")
            elif not any(stem == s or stem.startswith(s + "-") for s in owners):
                self.add_warning(
                    "mockup-name", rel, 1, f"mockup is not named after the feature that links it: {owners[0]}-<screen>"
                )

    def evidence_check(self):
        copies = self.files_in(self.full(EVIDENCE_REL), None, True)
        if copies:
            texts = []
            for file in self.scan_plan():
                doc = self.doc(file)
                texts.append(doc.text)
                texts.append(unescape(doc.text))
            joined = "\n".join(texts).replace("\\", "/")
            for file in copies:
                rel = self.rel(file)
                if rel not in joined:
                    self.add_warning("evidence", rel, 1, "evidence copy nothing links to: delete it with its entry, or link it")
        places = [self.full(rel) for rel in (IDEAS_REL, BACKLOG_REL, PROGRESS_REL)]
        places += self.md_files(FINDINGS_REL)
        for full in places:
            if not os.path.isfile(full):
                continue
            doc = self.doc(full)
            for match in TEMP_PATH_RX.finditer(doc.masked):
                self.add_warning(
                    "evidence", doc.rel, doc.line_of(match.start()),
                    f"links a temp or scratch folder, which gets deleted: copy the file into {EVIDENCE_REL}/<topic>/ and link the copy",
                )
        for file in self.md_files(FINDINGS_REL):
            doc = self.doc(file)
            if not DATE_RX.search(doc.masked):
                self.add_warning("finding", doc.rel, 1, "finding has no evidence date (YYYY-MM-DD)")

    def feature_content_check(self):
        for feature in self.features():
            doc = feature.doc
            design = self.section_text(doc, "Approved design")
            if design:
                line = doc.line_of(design[0])
                for field in DESIGN_FIELDS:
                    if not re.search(r"^[ \t]*(?:[-*][ \t]+)?(?:\*\*)?" + re.escape(field), design[1], re.M):
                        self.add_warning("approved-design", doc.rel, line, f'"## Approved design" has no "{field}" line')
            rules = self.section_text(doc, "Rules")
            if rules:
                for match in re.finditer(r"^###[ \t]+(?P<h>[^\r\n]*)", rules[1], re.M):
                    heading = match.group("h").strip()
                    if RULE_NUMBER_RX.match(heading) or DATE_RX.search(heading):
                        self.add_warning(
                            "rule-heading", doc.rel, doc.line_of(rules[0] + match.start()),
                            "rule heading has a number or a date: name the rule by its meaning",
                        )
        epics = self.md_files(EPICS_REL)
        for file in epics:
            doc = self.doc(file)
            if not re.search(r"Part of the \[", doc.masked):
                self.add_warning("epic-format", doc.rel, 1, 'missing the "Part of the [product](...)" line')
            if not re.search(r"^##[ \t]+Features[ \t]*\r?$", doc.masked, re.M):
                self.add_warning("epic-format", doc.rel, 1, 'missing the "## Features" list of its features')
        glossary_full = self.full(GLOSSARY_REL)
        if os.path.isfile(glossary_full):
            glossary = simple_lower(self.doc(glossary_full).text)
            for doc in [f.doc for f in self.features()] + [self.doc(e) for e in epics]:
                title = TITLE_RX.search(doc.masked)
                name = title.group("h").replace("`", "").strip() if title else ""
                if name and not re.search(r"(?<!\w)" + re.escape(simple_lower(name)) + r"(?!\w)", glossary):
                    self.add_warning("glossary", doc.rel, doc.line_of(title.start()), f'name "{name}" is not in {GLOSSARY_REL}')

    def docs_state_check(self):
        docs = self.files_in(self.full(DOCS), (".md",), True)
        findings = self.full(FINDINGS_REL).lower() + os.sep
        for file in docs + self.md_files("."):
            doc = self.doc(file)
            in_docs = self.rel(file).lower().startswith(DOCS + "/")
            for number, line in self.lines_of(doc):
                heading = re.match(r"^ {0,3}#{1,6}[ \t]+(?P<h>.*?)[ \t#]*$", line)
                if heading and DECISIONS_RX.match(heading.group("h")):
                    self.add_warning("decisions-heading", doc.rel, number, "a Decisions section: put each reason as a Why: line next to its rule")
                if not in_docs:
                    continue
                if heading and ARCHIVE_RX.match(heading.group("h")):
                    self.add_warning("dated-log", doc.rel, number, "a closed or archived section: docs show only the current state")
                elif DATED_LINE_RX.match(line) and not file.lower().startswith(findings):
                    self.add_warning("dated-log", doc.rel, number, "line starts with a date: docs show the current state, git keeps the log")
        for file in docs:
            stem = os.path.splitext(os.path.basename(file))[0]
            if PLAN_NAME_RX.search(stem):
                self.add_warning("plan-in-docs", self.rel(file), 1, "a plan file in docs/: a plan lives in plans/<name>.md")

    def run_check(self):
        """Run the check; return the output lines."""
        self.scan_check()
        self.structure_check()
        self.size_check()
        self.content_check()
        out = []
        for problem in ps_sort(self.errors, compare_problems):
            out.append(f"{problem.file}:{problem.line}: error [{problem.rule}] {problem.message}")
        for problem in ps_sort(self.warnings, compare_problems):
            out.append(f"{problem.file}:{problem.line}: warning [{problem.rule}] {problem.message}")
        suffix = ""
        if self.errors:
            counts = {}
            for problem in self.errors:
                counts[problem.rule] = counts.get(problem.rule, 0) + 1
            suffix = " (" + ", ".join(f"{rule}={counts[rule]}" for rule in sorted(counts, key=culture_key)) + ")"
        out.append(f"docs check: {len(self.errors)} errors{suffix}, {len(self.warnings)} warnings")
        return out

    # -- reverse index

    def find_features(self, path):
        hits = []
        for feature in self.features():
            best = None
            for entry in feature.entries:
                length = entry_match(entry, path)
                if length >= 0 and (best is None or length > best[0]):
                    best = (length, entry.token)
            if best:
                hits.append((best[0], feature, best[1]))
        hits.sort(key=lambda h: (-h[0], culture_key(h[1].doc.rel)))
        return hits

    def to_repo_path(self, value):
        path = value.strip().replace("\\", "/")
        if re.match(r"^[A-Za-z]:/", path) or (path.startswith("/") and os.path.isabs(path)):
            full = os.path.abspath(path)
            lowered = full.lower()
            if lowered == self.root.lower() or lowered.startswith(self.root.lower() + os.sep):
                path = self.rel(full)
            else:
                path = full.replace("\\", "/")
        if path.startswith("./"):
            path = path[2:]
        return path.strip("/")

    def show_who(self, path):
        hits = self.find_features(path)
        if not hits:
            return [f"No feature lists {path}."]
        return [f"{feature.doc.rel}  ({feature.name})  via {token}" for _, feature, token in hits]

    def _code_prefixes(self):
        return [(folder + "/").lower() for folder, _ in self.settings.code_roots]

    def pre_commit_advice(self):
        roots = self.settings.code_roots
        if not roots:
            return []
        out = []
        try:
            result = subprocess.run(
                ["git", "-C", self.root, "-c", "core.quotepath=off", "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
                capture_output=True, encoding="utf-8", errors="replace", check=False,
            )
            staged = result.stdout.splitlines() if result.returncode == 0 else []
        except OSError:
            staged = []
        prefixes = self._code_prefixes()
        code = [p for p in staged if p.lower().startswith(tuple(prefixes))]
        lines = []
        for path in code:
            for _, feature, _ in self.find_features(path):
                lines.append(f"  {path} - feature {feature.doc.rel} lists this path: did its rules change?")
        if lines:
            out.append("Advisory: staged code listed by features")
            out.extend(lines[:ADVISORY_CAP])
            if len(lines) > ADVISORY_CAP:
                out.append(f"  ... and {len(lines) - ADVISORY_CAP} more")

        entries = [entry for feature in self.features() for entry in feature.entries]
        map_full = self.full(MAP_REL)
        if os.path.isfile(map_full):
            folders = "|".join(re.escape(folder) for folder, _ in roots)
            rx = re.compile(r"(?<![\w-])(?:" + folders + r")/[\w./*?-]*")
            for match in rx.finditer(self.doc(map_full).masked):
                entries.append(Entry(match.group(0).rstrip(".,;:"), 0))
        uncovered = []
        for folder, _ in roots:
            for level_one in self.subdirs(self.full(folder)):
                for directory in [level_one] + self.subdirs(level_one):
                    rel = self.rel(directory)
                    if not any(entry_match(entry, rel) >= 0 for entry in entries):
                        uncovered.append(rel)
        if uncovered:
            out.append(f"Advisory: {len(uncovered)} code folders that no feature 'Built in' and no map line mentions")
            out.extend(f"  {rel}" for rel in uncovered[:ADVISORY_CAP])
            if len(uncovered) > ADVISORY_CAP:
                out.append(f"  ... and {len(uncovered) - ADVISORY_CAP} more")
        return out

    # -- open items (the backlog)

    @staticmethod
    def open_items(doc):
        """Unchecked items of the whole file, in file order; a wrapped line joins its item."""
        lines = doc.masked.split("\n")
        items = []
        current = None
        for index, raw in enumerate(lines):
            line = raw.rstrip("\r")
            if re.match(r"^ {0,3}#{1,6}[ \t]", line):
                current = None
                continue
            match = re.match(r"^\s*[-*+][ \t]+\[ \][ \t]*(?P<t>.*)$", line)
            if match:
                current = OpenItem(index + 1, match.group("t").strip())
                items.append(current)
            elif line.strip() == "" or re.match(r"^\s*(?:[-*+]|\d+[.)])[ \t]", line):
                current = None
            elif current:
                current.text = (current.text + " " + line.strip()).strip()
        return items

    def backlog_items(self):
        full = self.full(BACKLOG_REL)
        if not os.path.isfile(full):
            return []
        return self.open_items(self.doc(full))

    def show_open(self, defects_only):
        items = self.backlog_items()
        tasks = [i for i in items if not DEFECT_RX.match(i.text)]
        defects = [i for i in items if DEFECT_RX.match(i.text)]
        task_count = len(tasks)
        defect_count = len(defects)
        out = []
        if not defects_only:
            out.append(f"Tasks ({task_count})")
            out.extend(f"  {BACKLOG_REL}:{item.line}  {item.text}" for item in tasks)
        out.append(f"Defects ({defect_count})")
        out.extend(f"  {BACKLOG_REL}:{item.line}  {item.text}" for item in defects)
        if defects_only:
            out.append(f"open defects: {defect_count}")
        else:
            out.append(f"open items: {task_count + defect_count} ({task_count} tasks, {defect_count} defects)")
        return out


# ---------------------------------------------------------------- structure

PROGRESS_REL = "PROGRESS.md"
ALL_AGENTS_RX = re.compile(r"^##\s+All agents\s*$", re.MULTILINE)


def _has_md(root, rel):
    folder = os.path.join(root, *rel.split("/"))
    try:
        return any(name.lower().endswith(".md") for name in os.listdir(folder))
    except OSError:
        return False


def structure_missing(root):
    """The base files of the documentation standard that the project at root lacks, in a fixed order."""
    missing = []
    for rel in (PROGRESS_REL, PRODUCT_REL):
        if not os.path.isfile(os.path.join(root, *rel.split("/"))):
            missing.append(rel)
    for rel, what in ((EPICS_REL, "an epic"), (FEATURES_REL, "a feature")):
        if not _has_md(root, rel):
            missing.append(f"{rel}/ ({what})")
    if not os.path.isfile(os.path.join(root, *MAP_REL.split("/"))):
        missing.append(MAP_REL)
    if not _has_md(root, STANDARDS_REL):
        missing.append(f"{STANDARDS_REL}/ (a standard)")
    try:
        profile = read_text(os.path.join(root, *PROFILE_REL.split("/")))
    except OSError:
        profile = ""
    if not ALL_AGENTS_RX.search("\n".join(_strip_fences(profile))):
        missing.append(f"{PROFILE_REL} section \"## All agents\"")
    return missing


def show_structure(root):
    missing = structure_missing(root)
    lines = [f"missing: {item}" for item in missing]
    lines.append(f"structure: {len(missing)} missing" if missing else "structure: complete")
    return lines, (1 if missing else 0)


# ---------------------------------------------------------------- command line

def git_toplevel():
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"], capture_output=True, encoding="utf-8", errors="replace", check=False
        )
    except OSError:
        return None
    return result.stdout.strip() if result.returncode == 0 and result.stdout.strip() else None


def build_parser():
    parser = argparse.ArgumentParser(
        prog="dev-kit-check-docs",
        description="Documentation check: structure, links, anchors, paths and the code-path-to-features index.",
    )
    parser.add_argument("--structure", action="store_true", help="list the missing base files of the docs standard")
    parser.add_argument("--pre-commit", action="store_true", help="after the check, print the advisory lists")
    parser.add_argument("--who", metavar="PATH", help="print the features that list PATH and exit 0")
    parser.add_argument("--open", action="store_true", help="print all open items (tasks, then defects) and exit 0")
    parser.add_argument("--defects", action="store_true", help="print only the open defects")
    parser.add_argument("--by-file", action="store_true", help=argparse.SUPPRESS)  # no effect; older callers pass it
    parser.add_argument("--root", metavar="DIR", help="project root (default: git toplevel of the current folder)")
    return parser


def main(argv=None, out=None):
    args = build_parser().parse_args(argv)
    out = out or sys.stdout
    root = args.root or git_toplevel()
    if not root:
        print("dev-kit-check-docs: not inside a git repository; pass --root DIR", file=sys.stderr)
        return 2
    if args.structure:
        lines, code = show_structure(os.path.abspath(root))
        for line in lines:
            print(line, file=out)
        return code
    settings, problems = load_settings(os.path.abspath(root))
    if problems:
        for problem in problems:
            print(f"dev-kit-check-docs: {problem}", file=sys.stderr)
        return 2
    checker = Checker(root, settings)
    if args.open or args.defects:
        lines = checker.show_open(args.defects)
        code = 0
    elif args.who:
        lines = checker.show_who(checker.to_repo_path(args.who))
        code = 0
    else:
        lines = checker.run_check()
        if args.pre_commit:
            lines.extend(checker.pre_commit_advice())
        code = 1 if checker.errors else 0
    for line in lines:
        print(line, file=out)
    return code


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
