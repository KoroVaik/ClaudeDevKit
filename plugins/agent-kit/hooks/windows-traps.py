"""PreToolUse hook for the Bash and PowerShell tools, Windows only (on another system it does nothing): refuses a command
with one of the known Windows shell traps and names the working form in one line; trap (a) it fixes instead of
refusing (docs/features/stop-the-known-windows-shell-traps.md in the plugins' repository).

(a) Python run without UTF-8 mode (plugins/dev-kit/claude-facts.md, "Python on Windows crashes printing Cyrillic,
    and `-I` ignores the UTF-8 variables"): not refused; the hook adds -X utf8 after each such launcher and returns the
    command as `updatedInput` with no permission decision, so the session's permission rules and prompts still apply
    (live check with claude 2.1.335, docs/features/stop-the-known-windows-shell-traps.md).
(b) A large heredoc: with a quoted delimiter (<<'EOF') the hook writes its body to a temporary file and feeds that file
    in instead, as in (a), in a bypassPermissions session only; refused in other modes, with an unquoted one, whose body
    the shell would expand, and when a shell runs the body, whose commands the permission rules must see (plugins/dev-kit/claude-facts.md, "A large heredoc in the shell fails with "unexpected EOF while looking for matching quote"").
    A smaller body with $$( or $${ or $$[ in it (JavaScript: $$('.x')) is moved the same way: Claude Code misreads such a
    command and, when an rm stands beside it, holds it for permission in any mode (plugins/dev-kit/claude-facts.md, "A
    heredoc body with `$$(` beside an rm is held for permission"). The rest of the command, its rm included, is still
    checked. Only a plain shape is moved for this sign (movable): the body goes into a file by cat or tee, or into python
    or node, and does not name rm; or it is the message of a git commit (-F - or -m "$(cat <<'EOF'), which git only stores,
    so it may name rm. Every rm beside it has literal targets. Anything else stays, so it is held as before.
(c) /tmp inside Python code (plugins/dev-kit/claude-facts.md, "Git Bash's `/tmp` and Python's `/tmp` are different
    folders").
(d) PowerShell tool only: a plugin bin command (dev-kit-app, rules-kit, ...). The bin files have no extension, so
    Windows opens the "Pick an app" window instead of running them (plugins/dev-kit/claude-facts.md, "Plugin `bin`
    commands run only in the Bash tool"). Checks (a)-(c) are for the Bash tool only.
(e) Bash and PowerShell: the timeout utility run as a command (timeout 170 cmd, timeout.exe /t 5). Once a
    GNU timeout expiry in Git Bash was followed within 10 s by the death of the Claude background service and every
    session on the PC (plugins/dev-kit/claude-facts.md, "The `timeout` utility's expiry may kill every Claude session
    on Windows"). The word in a flag (--timeout 30, -TimeoutSec), quoted text (in PowerShell, unless after &) or a hashtable key passes.
    In the Bash tool a leading one (only `cd` before it) that limits the whole rest of a foreground command is not
    refused: the hook takes it out and puts its time into the call's own timeout parameter, as in (a).
"""
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

# A heredoc opener (<<EOF, <<'EOF', <<-"EOF"), not a here-string (<<<); it counts only if its closing line exists.
HEREDOC = re.compile(r'(?<!<)<<(?!<)-?[ \t]*([\'"]?)([A-Za-z_][\w.-]*)\1')
# Any delimiter bash takes (<<\EOF, <<'END OF FILE', <<'---' too): only for adding -X utf8, which must never touch a
# heredoc. The refusals keep the narrow form above, so a body behind a rare delimiter is still checked.
ANY_HEREDOC = re.compile(r'(?<!<)<<(?!<)-?[ \t]*(?:\'([^\'\n]+)\'|"([^"\n]+)"|\\?([^\s\'"\\;&|<>()`]+))')
# A python launcher in command position: start, after ; & | ( { ! ` $( newline or a shell keyword, then optional
# prefixes such as env VAR=x, xargs, uv run (timeout 60 too, though trap (e) refuses that command first). A path before the name (/usr/bin/python3) is allowed; one with = in it is a variable assignment (P=/x/python.exe), not a launch.
PYTHON = re.compile(
    r'(?:^|[;&|(`{!\n]|\$\(|\b(?:then|do|else|elif|if|while|until)\b)[ \t]*'
    r'(?:(?:env|exec|time|nohup|xargs|sudo|winpty|uv[ \t]+run|poetry[ \t]+run|timeout(?:[ \t]+-\S+)*[ \t]+\S+'
    r'|[A-Za-z_]\w*=\S*)[ \t]+)*'
    r'(?:[^\s=]*[/\\])?(?:python(?:3(?:\.\d+)?)?|py)(?:\.exe)?(?=[ \t\n;&|)`]|$)',
    re.IGNORECASE)
SEPARATOR = re.compile(r'[;&|\n`]|\$\(')
UTF8_FLAG = re.compile(r'(?:^|\s)-X[ \t]*utf8\b')
UTF8_ENV = re.compile(r'\bPYTHONUTF8=1\b')
ISOLATED = re.compile(r'(?:^|\s)-[A-Za-z]*[IE][A-Za-z]*(?=\s|$)')
# /tmp at the start of a path: not .../jobs/<id>/tmp, not C:/tmp, not tmp_unused.
TMP = re.compile(r'(?:^|[\s\'"=(<>,;|&`])/tmp(?=/|[\s\'";|&)`]|$)')
# The job folder read from the environment inside Python code, plus the quoted suffix: os.environ['CLAUDE_JOB_DIR'] +
# '/tmp/x' is the job tmp folder, a correct path. Only the variable itself (a .replace() on it allowed) right before
# the +: a default value, os.path.join (which drops the folder before '/tmp') and any other name stay refused.
JOB_TMP = re.compile(r'''(?:environ\[|environ\.get\(|getenv\()\s*\\?['"]CLAUDE_JOB_DIR\\?['"]\s*[\])]'''
                     r'''(?:\.replace\((?:(?!/tmp)[^()\n])*\))*[ \t]*\+[ \t]*[rf]{0,2}\\?['"]/tmp(?=/|\\?['"])''', re.IGNORECASE)
# The code string of python ... -c '...' or -c "..." (only after a python launcher).
INLINE_CODE = re.compile(r'(?:python(?:3(?:\.\d+)?)?|py)(?:\.exe)?\b[^;&|\n]*?\s-c[ \t]+([\'"])(.*?)(?<!\\)\1',
                         re.DOTALL | re.IGNORECASE)
PY_FILE = re.compile(r'\.py\b')
# The py launcher's version argument (-3, -3.13, -3.13-64, -V:3.13), which must stay its first argument.
PY_VERSION = re.compile(r'[ \t]+-(?:\d[\w.-]*|V:\S+)(?=\s|$)')
PY_LAUNCHER = re.compile(r'(?<![\w.-])py(?:\.exe)?$', re.IGNORECASE)
# The py launcher's own options (--list, --list-paths, -0, -0p), which it answers without starting Python.
PY_OWN_OPTION = re.compile(r'[ \t]+-(?:-list\S*|0\S*)(?=\s|$)')
# Quoted text, left to right: '...' or "..." (with \ escapes); and the parts of "..." that run: $(...) and `...`.
ANY_QUOTED = re.compile(r"'[^']*'|\"(?:[^\"\\]|\\.)*\"", re.DOTALL)
SUBSTITUTION = re.compile(r'\$\([^()]*\)|`[^`]*`')
HEREDOC_LIMIT = 7000
# What makes Claude Code misread a quoted heredoc body (headless runs with claude 2.1.358: $$( $${ $$[ are held beside an
# rm; $$ before anything else, $( ${ and backticks are not).
MISREAD = re.compile(r'\$\$[({\[]')
NAMES_RM = re.compile(r'\b(?:rm|rmdir)\b', re.IGNORECASE)
# The simple command a misread body may leave: cat or tee into a file, or python or node reading the code. <> is the opener.
PLAIN_READER = re.compile(
    r'\s*(?:cat\s*(?:>>?\s*[^\s<>]+\s*<>|<>\s*>>?\s*[^\s<>]+)|tee\s+(?:-a\s+)?[^\s<>-][^\s<>]*\s*<>(?:\s*>\s*/dev/null)?'
    r'|(?:python3?|node)(?:\.exe)?(?:\s+-(?:[A-Za-z]+(?:\s+utf8)?)?)*\s*<>(?:\s*2?>\s*[^\s<>]+)*)\s*')
# git reading a commit message, nothing else on the line's command: git commit -F - <>, and git commit -m "$(cat <>.
GIT_COMMIT = r'\s*git(?:\s+-C\s+[^\s<>"\'$`]+)?\s+commit(?:\s+[^\s<>"\'$`]+)*'
COMMIT_READER = re.compile(GIT_COMMIT + r'\s+(?:-F\s*|--file[=\s])-(?:\s+[^\s<>"\'$`]+)*\s*<>(?:\s+[^\s<>"\'$`]+)*\s*')
COMMIT_TEXT = re.compile(r'(?:^|[;&|])' + GIT_COMMIT + r'\s+-[A-Za-z]*m\s*(?P<open>"\$\(cat\s*)$')
# Targets the command's text does not show: a variable, $(...), a glob, a file or a list read by xargs.
UNSEEN_TARGET = re.compile(r'[$`*?\[<]')
# A shell on the opener's line (bash <<'EOF', cat <<'EOF' | sh, . /dev/stdin <<'EOF'), or one that any line pipes into
# ({ cat <<'EOF' ... } | bash): the body is commands.
SHELL_NAME = r'(?:(?:ba|da|z|k)?sh|ssh|eval|source|pwsh|powershell|cmd|wsl)(?:\.exe)?(?=[\s;&|)<`"\']|$)'
RUNS_SHELL = re.compile(r'(?:^|[\s;&|(`/\\"\'])(?:' + SHELL_NAME + r'|\.(?=\s))', re.IGNORECASE)
PIPES_TO_SHELL = re.compile(r'\|&?\s*(?:[^\s|;&]+\s+)*?(?:[^\s|;&]*[/\\])?["\']?' + SHELL_NAME, re.IGNORECASE)
BODY_PREFIX, BODY_KEEP_S = 'heredoc-', 86400  # a moved body is deleted this long after, at the next move
SAFE_PATH = re.compile(r'[\w:/.~-]+')  # a path that needs no quotes, so it fits inside any quoting around the heredoc
# The timeout utility in Bash command position (the same places as PYTHON), after optional prefixes such as env, sudo
# or VAR=x, and with an optional folder before it. Checked on the masked command, so quoted text and heredoc bodies
# never count.
TIMEOUT = re.compile(
    r'(?:^|[;&|(`{!\n]|\$\(|\b(?:then|do|else|elif|if|while|until)\b)[ \t]*'
    r'(?:(?:env|exec|time|nohup|xargs|sudo|winpty|command|[A-Za-z_]\w*=\S*)[ \t]+)*'
    r'(?:\S*[/\\])?timeout(?:\.exe)?(?=[ \t\n;&|)`]|$)',
    re.IGNORECASE)
# A leading `timeout [options] N[smhd]`, with nothing but cd commands before it; checked on the masked command.
LEADING_TIMEOUT = re.compile(
    r'^\s*(?:cd[ \t]+[^\s;&|]+[ \t]*(?:&&|;|\n)\s*)*'
    r'(?P<timeout>(?:[^\s=;&|]*[/\\])?timeout(?:\.exe)?(?:[ \t]+-[ks][ \t]+\S+|[ \t]+-\S+)*'
    r'[ \t]+(?P<n>\d+(?:\.\d+)?)(?P<unit>[smhd]?)[ \t]+)(?=[^\s;&|])', re.IGNORECASE)
TIMEOUT_UNITS = {'': 1, 's': 1, 'm': 60, 'h': 3600, 'd': 86400}
MAX_TOOL_TIMEOUT = 600000  # ms, the Bash tool's own ceiling
REDIRECT = re.compile(r'\d*>&\d?-?|&>>?')  # 2>&1 and &>: their & is no separator
# The same in PowerShell command position (as PS_BIN, but after = only with a space before it, an assignment, so
# --grep=timeout passes), and not a hashtable key (@{ timeout = 5 }).
PS_TIMEOUT = re.compile(
    r'(?:^|[;|&({\n]|\s=)[ \t]*(?:&[ \t]*)?(?:[\'"][^\'"\n]*[/\\]|[\'"]?(?:[^\s\'";|&]*[/\\])?)timeout(?:\.exe)?'
    r'(?=[\'"]?(?:[ \t;|&)}\n]|$))(?![\'"]?[ \t]*=)',
    re.IGNORECASE)
# A plugin bin command in PowerShell command position: start, after ; | & ( { = or a newline, or after the call
# operator &; optionally quoted and with a folder before it. The names are the extensionless files in plugins/*/bin.
PS_BIN = re.compile(
    r'(?:^|[;|&({=\n])[ \t]*(?:&[ \t]*)?[\'"]?(?:[^\s\'";|&]*[/\\])?'
    r'((?:dev-kit|spend-kit|rules-kit|web-kit|unity-kit)(?:-[a-z]+)*|pc-memory)(?=[\'"]?(?:[ \t;|&)}\n]|$))',
    re.IGNORECASE)
# A bash -c (or sh -c) call with its quoted script, anywhere in the raw PowerShell text, so one nested inside
# Invoke-Expression '...' counts too. PowerShell may find WSL's bash.exe first, which fails without a word
# (seen in a session, 2026-12: Invoke-Expression 'bash -c "dev-kit-sessions archive ..."' printed a WSL error).
PS_BASH_C = re.compile(r'(?:^|[\s;|&({=\'"])(?:\S*[/\\])?(?:ba)?sh(?:\.exe)?[\'"]?[ \t]+-c[ \t]+([\'"])(.*?)\1',
                       re.IGNORECASE | re.DOTALL)
# PowerShell quoted text: a here-string @'...'@ or @"..."@ (its closing line starts with '@ or "@), then '...' ('' inside)
# and "..." (` escapes).
PS_HERE = re.compile(r"@(['\"])[ \t]*\r?\n.*?\r?\n\1@", re.DOTALL)
PS_QUOTED = re.compile(r"'(?:[^']|'')*'|\"(?:[^\"`]|`.)*\"")

TMP_FIX = 'use the job tmp folder as a C:/ path ($CLAUDE_JOB_DIR/tmp), not /tmp: Python and the shell see different /tmp folders'
HEREDOC_FIX = ("quote the delimiter (<<'EOF') when the body needs no shell expansion and no shell runs it, or "
               'write the file with the Write tool (with no Write tool: in parts, cat >> file with heredocs under '
               f'{HEREDOC_LIMIT} characters each), then run it: a heredoc this large fails with '
               '"unexpected EOF while looking for matching quote"')
BIN_FIX = ('run {name} in the Bash tool, not PowerShell: plugin bin files have no extension, so Windows opens '
           'the "Pick an app" window instead of running them')
BASH_C_FIX = ('run {name} in the Bash tool, not through bash -c from PowerShell: PowerShell may find WSL bash '
              'instead of Git Bash, and the command then fails without running')
TIMEOUT_FIX = ('do not run the timeout utility: give the {tool} tool its own timeout parameter (milliseconds) instead, '
               'or run a long command in the background{wait}. On Windows its expiry may kill the Claude background '
               'service and every session')
BASH_TIMEOUT_FIX = TIMEOUT_FIX.format(tool='Bash', wait='')
PS_TIMEOUT_FIX = TIMEOUT_FIX.format(tool='PowerShell', wait='; for a short wait use Start-Sleep')


def heredocs(lines, form=HEREDOC):
    """Yield (opener line index, first body line index, closing line index) for each heredoc in the lines; the form's
    last matched group is the delimiter."""
    i = 0
    while i < len(lines):
        line, opener = lines[i], i
        i += 1
        for match in form.finditer(line):
            tag, strip_tabs = match.group(match.lastindex), line[match.start() + 2:match.start() + 3] == '-'
            end = i
            while end < len(lines) and (lines[end].lstrip('\t') if strip_tabs else lines[end]).rstrip('\r') != tag:
                end += 1
            if end == len(lines):
                continue  # no closing line: not a heredoc (e.g. $((1 << n)))
            yield opener, i, end
            i = end + 1


def strip_heredocs(command):
    """Return (command without heredoc bodies, list of (opener line, body))."""
    lines = command.split('\n')
    spans = list(heredocs(lines))
    body_lines = {n for _, start, end in spans for n in range(start, end)}
    kept = '\n'.join(line for n, line in enumerate(lines) if n not in body_lines)
    return kept, [(lines[opener], '\n'.join(lines[start:end])) for opener, start, end in spans]


def body_folder():
    """The folder for moved heredoc bodies: one in the job's tmp folder, else in the system's temp folder. Its own folder,
    so a command that clears the tmp folder's files does not delete its own body."""
    job = os.environ.get('CLAUDE_JOB_DIR')
    tmp = Path(job) / 'tmp' if job else None
    folder = tmp / 'heredocs' if tmp and tmp.is_dir() else Path(tempfile.gettempdir()) / 'claude-heredocs'
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def misread(body):
    """Whether Claude Code would misread this small body."""
    return bool(MISREAD.search(body))


def movable(lines, opener, match, shell, body):
    """Whether a misread body may leave the command (the module text, (b)). shell = the command without heredoc bodies."""
    head, after = lines[opener][:match.start()], lines[opener][match.end():].rstrip('\r').replace('2>&1', '')
    message = COMMIT_TEXT.search(head)
    before = strip_heredocs('\n'.join(lines[:opener] + [head[:message.start('open')] if message else head]))[0]
    if re.search(r'\\[\'"]', before) or before.count("'") % 2 or before.count('"') % 2:
        return False  # the opener may stand inside quoted text
    reader = re.split(SEPARATOR, head)[-1] + '<>' + re.split(SEPARATOR, after)[0]
    piped = re.match(r'[^;&|]*\|(?!\|)', after)
    commit = not after.strip() if message else COMMIT_READER.fullmatch(reader)
    if piped or not (commit or PLAIN_READER.fullmatch(reader) and not NAMES_RM.search(body)) or re.search(r'\b(?:xargs|eval)\b', shell):
        return False
    return not any(UNSEEN_TARGET.search(re.split(r'[;&|\n]', shell[m.end():], maxsplit=1)[0]) for m in NAMES_RM.finditer(shell))


def move_heredocs(command):
    """The command with each heredoc that is over HEREDOC_LIMIT or misread read from a file that now holds its body, or
    None when there is none or one over the limit cannot be moved (a misread one then stays as it is): an unquoted delimiter, a body a shell runs, an opener inside quoted text or on a line that goes
    on after a backslash (the body starts only after the joined line), two heredocs on one line, a folder that cannot be written or whose path needs quotes."""
    lines, masked = command.split('\n'), mask(command)
    spans = list(heredocs(lines))
    moves = []
    shell = strip_heredocs(command)[0]
    to_shell = PIPES_TO_SHELL.search(shell)
    # A heredoc text inside the body of another one, whose delimiter only the wide form knows, is not a heredoc.
    inner = {n for _, start, end in heredocs(lines, ANY_HEREDOC) for n in range(start, end)}
    for opener, start, end in spans:
        body = lines[start:end]
        large = len('\n'.join(body)) > HEREDOC_LIMIT
        if not large and not misread('\n'.join(body)):
            continue
        if opener in inner:
            if large:
                return None
            continue
        at = sum(len(line) + 1 for line in lines[:opener])  # the mask keeps offsets, not line breaks
        found = [m for m in HEREDOC.finditer(lines[opener]) if masked[at + m.start():at + m.start() + 2] == '<<']
        if len(found) != 1 or sum(1 for span in spans if span[0] == opener) != 1 or not found[0].group(1) \
                or to_shell or RUNS_SHELL.search(lines[opener]) or lines[opener].rstrip('\r').endswith('\\'):
            if large:
                return None
            continue
        if not large and not movable(lines, opener, found[0], shell, '\n'.join(body)):
            continue
        body = [line.rstrip('\r') for line in body]  # bash drops them too
        if found[0].group(0).startswith('<<-'):
            body = [line.lstrip('\t') for line in body]
        moves.append((opener, start, end, found[0], '\n'.join(body) + '\n'))
    if not moves:
        return None
    try:
        folder = body_folder()
        if not SAFE_PATH.fullmatch(folder.as_posix()):
            return None
        for old in folder.glob(BODY_PREFIX + '*.txt'):
            try:
                if time.time() - old.stat().st_mtime > BODY_KEEP_S:
                    old.unlink()
            except OSError:
                pass
        for opener, start, end, match, body in reversed(moves):
            handle, path = tempfile.mkstemp(prefix=BODY_PREFIX, suffix='.txt', dir=folder)
            with os.fdopen(handle, 'wb') as out:
                out.write(body.encode('utf-8'))
            line = lines[opener]
            lines[opener] = line[:match.start()] + '< ' + Path(path).as_posix() + line[match.end():]
            del lines[start:end + 1]
    except (OSError, UnicodeError):
        return None
    return '\n'.join(lines)


def segment(shell, start, end):
    """The simple command around shell[start:end]: from the previous separator to the next one."""
    before = [m.end() for m in SEPARATOR.finditer(shell, 0, start)]
    after = SEPARATOR.search(shell, end)
    return shell[before[-1] if before else 0:after.start() if after else len(shell)]


def mask(command, form=HEREDOC):
    """The command with heredoc bodies and their closing lines (a line `PY` is no launch) blanked to spaces and quoted text to underscores (so a quoted env value stays one
    word: FOO="a b" python), same length, so offsets match the command. A $(...) or `...` inside double quotes is kept:
    it runs."""
    lines = command.split('\n')
    blank = {n for _, start, end in heredocs(lines, form) for n in range(start, end + 1)}
    text = '\n'.join(' ' * len(line) if n in blank else line for n, line in enumerate(lines))

    def fill(match):
        quoted = match.group(0)
        if quoted[0] == "'":
            return "'" + '_' * (len(quoted) - 2) + "'"
        kept = SUBSTITUTION.finditer(quoted)
        out, at = [], 1
        for sub in kept:
            out += ['_' * (sub.start() - at), sub.group(0)]
            at = sub.end()
        return '"' + ''.join(out) + '_' * (len(quoted) - 1 - at) + '"'
    return ANY_QUOTED.sub(fill, text)


def utf8_offsets(text):
    """Offsets in the masked text where -X utf8 goes: after each python launcher that runs without UTF-8 mode (for the
    py launcher, after its version argument, which must stay first)."""
    exported = bool(re.search(r'\bexport[ \t]+PYTHONUTF8=1\b', text))
    offsets = []
    for match in PYTHON.finditer(text):
        part = segment(text, match.end(), match.end())
        stop = SEPARATOR.search(text, match.end())
        args = text[match.end():stop.start() if stop else len(text)]
        if UTF8_FLAG.search(args):
            continue
        if (exported or UTF8_ENV.search(part)) and not ISOLATED.search(args):
            continue
        at = match.end()
        if PY_LAUNCHER.search(match.group(0)):
            if PY_OWN_OPTION.match(text, at):
                continue  # py --list: the launcher answers itself, Python never starts
            version = PY_VERSION.match(text, at)
            at = version.end() if version else at
        offsets.append(at)
    return offsets


def with_utf8(command):
    """The command with -X utf8 added after each python launcher that lacks UTF-8 mode, or None if none lacks it."""
    offsets = utf8_offsets(mask(command, ANY_HEREDOC))
    for at in reversed(offsets):
        command = command[:at] + ' -X utf8' + command[at:]
    return command if offsets else None


def without_timeout(tool_input):
    """The tool_input with a leading timeout utility moved into the tool's timeout parameter, or None when it does not
    cover the whole rest of the command (the parameter limits all of it), is over the tool's ceiling, or the call runs in
    the background, where the parameter limits nothing."""
    command = tool_input['command']
    text = mask(command)
    found = LEADING_TIMEOUT.match(text)
    if not found or tool_input.get('run_in_background') is True:
        return None
    rest = REDIRECT.sub(' ', text[found.end():]).rstrip()
    if re.search(r'[;&\n]|\|\|', rest):
        return None
    limit = int(float(found.group('n')) * TIMEOUT_UNITS[found.group('unit').lower()] * 1000)
    if not 0 < limit <= MAX_TOOL_TIMEOUT:
        return None
    given = tool_input.get('timeout')
    if isinstance(given, (int, float)) and not isinstance(given, bool) and 0 < given < limit:
        limit = given
    return dict(tool_input, command=command[:found.start('timeout')] + command[found.end():], timeout=limit)


def slash_tmp(code):
    """Whether Python code names a path in /tmp, the job tmp folder (JOB_TMP) left out."""
    return bool(TMP.search(JOB_TMP.sub('JOB_TMP', code)))


def trap(command):
    """The fix line for the first trap that is refused, or None. Python without UTF-8 mode is not refused: main() adds
    -X utf8 (with_utf8); on HEREDOC_FIX main() first tries to move the body into a file (move_heredocs)."""
    if TIMEOUT.search(mask(command)):
        return BASH_TIMEOUT_FIX
    shell, bodies = strip_heredocs(command)
    # The shell maps /tmp in a command argument to its own folder for every program, Python included; /tmp breaks
    # only inside Python code: a heredoc fed to python or written to a .py file, or a python -c string.
    if any(slash_tmp(body) for opener, body in bodies if PYTHON.search(opener) or PY_FILE.search(opener)) \
            or any(slash_tmp(m.group(2)) for m in INLINE_CODE.finditer(shell)):
        return TMP_FIX
    if any(len(body) > HEREDOC_LIMIT for _, body in bodies):
        return HEREDOC_FIX
    return None


def powershell_trap(command):
    """The fix line if the PowerShell command runs the timeout utility or a plugin bin command, or None. Quoted text is
    blanked unless the call operator & stands before it (& 'C:/x/timeout.exe'): PowerShell runs a quoted name only
    through &, and elsewhere it is a value, so a word in a message or a bare "TIMEOUT" output line is not a launch."""
    for wrapped in PS_BASH_C.finditer(command):
        found = PS_BIN.search(wrapped.group(2))
        if found:
            return BASH_C_FIX.format(name=found.group(1))
    text = PS_HERE.sub("''", command)

    def blank(match):
        before = text[:match.start()].rstrip(' \t')
        return match.group(0) if before.endswith('&') and not before.endswith('>&') else "''"
    text = PS_QUOTED.sub(blank, text)
    if PS_TIMEOUT.search(text):
        return PS_TIMEOUT_FIX
    found = PS_BIN.search(text)
    return BIN_FIX.format(name=found.group(1)) if found else None


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        call = json.loads(sys.stdin.buffer.read().decode('utf-8-sig'))
    except ValueError:
        return
    tool_input = call.get('tool_input') if isinstance(call, dict) else None
    command = tool_input.get('command') if isinstance(tool_input, dict) else None
    if not isinstance(command, str) or sys.platform != 'win32':
        return
    if call.get('tool_name') == 'PowerShell':
        fix, changed = powershell_trap(command), None
    else:
        changed = without_timeout(tool_input)
        command = changed['command'] if changed else command
        fix = trap(command)
        # HEREDOC_FIX is the last check of trap(): no other trap stands in this command. Only where nobody judges the
        # command's text: a permission prompt or the auto mode would see the file's name, not the code.
        if call.get('permission_mode') == 'bypassPermissions' and (
                fix == HEREDOC_FIX or not fix and any(misread(body) for _, body in strip_heredocs(command)[1])):
            moved = move_heredocs(command)
            if moved is not None:
                command, fix, changed = moved, None, dict(changed or tool_input, command=moved)
        with_mode = None if fix else with_utf8(command)
        if with_mode:
            changed = dict(changed or tool_input, command=with_mode)
    if fix:
        json.dump({'hookSpecificOutput': {
            'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
            'permissionDecisionReason': ('Windows trap: ' if fix in (BASH_TIMEOUT_FIX, PS_TIMEOUT_FIX)
                                         else 'Windows trap: ') + fix}}, sys.stdout)
    elif changed:
        # No permissionDecision: the changed command still goes through the session's permission rules and prompts.
        json.dump({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'updatedInput': changed}},
                  sys.stdout, ensure_ascii=False)


if __name__ == '__main__':
    main()
