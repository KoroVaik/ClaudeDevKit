"""PreToolUse hook for the Bash and PowerShell tools: refuses a known long command run in the foreground, so the
user can still talk to the session while it runs (docs/features/run-long-commands-in-the-background.md).

A command passes when the call sets run_in_background. Known long commands:
- a wait of 60 s or more: sleep, Start-Sleep, timeout /t (the waits in one command are added up);
- a wait of any length together with a read of a background task's output file (tasks/<id>.output): a poll in short
  pauses, which the host's notification on the task's end makes needless;
- an entry of the setting `long_commands` (agent-kit.json, a list of {"pattern": <regex>, "why": <text>});
- a line of dev-kit's project profile, section "## long commands": `| `<regex>` | <why> |` (read as before the move
  from dev-kit, so a profile needs no change).
Any error lets the command run, so a hook bug never stops the shell.
"""
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import agent_kit_settings  # noqa: E402

# A heredoc opener (<<EOF, <<'EOF', <<-"EOF"), not a here-string (<<<); it counts only if its closing line exists.
# The same reader as the windows-traps hook's, kept here so each hook stays one file.
HEREDOC = re.compile(r'(?<!<)<<(?!<)-?[ \t]*([\'"]?)([A-Za-z_][\w.-]*)\1')

LIMIT_SECONDS = 60
UNITS = {'': 1, 's': 1, 'm': 60, 'h': 3600, 'd': 86400}
# A command position: start, after ; & | ( { newline, $( or a shell keyword.
START = r'(?:^|[;&|({\n]|\$\(|\b(?:then|do|else)\b)[ \t]*'
SLEEP = re.compile(START + r'sleep((?:[ \t]+\d+(?:\.\d+)?[smhd]?)+)(?=[ \t]*(?:[;&|)}\n]|$))', re.IGNORECASE)
SLEEP_ARG = re.compile(r'(\d+(?:\.\d+)?)([smhd]?)', re.IGNORECASE)
START_SLEEP = re.compile(
    START + r'Start-Sleep(?:[ \t]+-(?P<unit>Seconds|Milliseconds|s|ms)\b)?[ \t]+(?P<n>\d+(?:\.\d+)?)'
    r'(?:[ \t]+-(?P<unit2>Seconds|Milliseconds|s|ms)\b)?',
    re.IGNORECASE)
TIMEOUT_T = re.compile(START + r'timeout(?:\.exe)?[ \t]+/t[ \t]+(\d+)', re.IGNORECASE)
# A background task's output file, as the host names it: .../tasks/<id>.output (either slash).
TASK_OUTPUT = re.compile(r'tasks[\\/][\w.-]+\.output\b', re.IGNORECASE)
POLL_FIX = ('do not poll a background task in short pauses: end the turn and wait for its notification, or watch a '
            'condition with Monitor and an until-loop')
PROFILE_ROW = re.compile(r'^\|\s*`([^`]+)`\s*\|\s*(.*?)\s*\|\s*$')

FIX = ('run it with run_in_background: true, so the user can talk to the session while it runs; keep its time limit '
       'yourself (check it once the limit passes), never with the timeout utility')


def wait_seconds(command):
    """Seconds the command spends in sleep, Start-Sleep and timeout /t, added up."""
    total = 0.0
    for match in SLEEP.finditer(command):
        for number, unit in SLEEP_ARG.findall(match.group(1)):
            total += float(number) * UNITS[unit.lower()]
    for match in START_SLEEP.finditer(command):
        unit = (match.group('unit') or match.group('unit2') or 's').lower()
        total += float(match.group('n')) / (1000 if unit in ('ms', 'milliseconds') else 1)
    for match in TIMEOUT_T.finditer(command):
        total += float(match.group(1))
    return total


def setting_patterns(cwd=None):
    """(regex, why) of the setting `long_commands`; a bad regex is skipped."""
    rows = []
    for row in agent_kit_settings.load(cwd)['long_commands']:
        try:
            rows.append((re.compile(row['pattern']), row['why']))
        except re.error:
            pass
    return rows


def profile_patterns(project_dir):
    """(regex, why) rows of the profile's "## long commands" section; a bad regex is skipped."""
    try:
        text = (Path(project_dir) / '.claude' / 'dev-kit.md').read_text(encoding='utf-8')
    except OSError:
        return []
    rows, inside = [], False
    for line in text.splitlines():
        if line.startswith('## '):
            inside = line[3:].strip().lower() == 'long commands'
            continue
        match = PROFILE_ROW.match(line.strip()) if inside else None
        if match:
            try:
                rows.append((re.compile(match.group(1)), match.group(2)))
            except re.error:
                pass
    return rows


def strip_heredocs(command):
    """The command with heredoc bodies cut out: they are text, not commands."""
    lines = command.split('\n')
    body, i = set(), 0
    while i < len(lines):
        line = lines[i]
        i += 1
        for match in HEREDOC.finditer(line):
            tag, strip_tabs = match.group(2), line[match.start() + 2:match.start() + 3] == '-'
            end = i
            while end < len(lines) and (lines[end].lstrip('\t') if strip_tabs else lines[end]).rstrip('\r') != tag:
                end += 1
            if end == len(lines):
                continue  # no closing line: not a heredoc (e.g. $((1 << n)))
            body.update(range(i, end))
            i = end + 1
    return '\n'.join(line for n, line in enumerate(lines) if n not in body)


def reason(command, patterns):
    """Why the command is long, or None."""
    command = strip_heredocs(command)
    seconds = wait_seconds(command)
    if seconds and TASK_OUTPUT.search(command):
        return 'poll'
    if seconds >= LIMIT_SECONDS:
        return 'it waits %d s' % seconds
    for pattern, why in patterns:
        if pattern.search(command):
            return why or 'the project lists it as long (`%s`)' % pattern.pattern
    return None


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        call = json.loads(sys.stdin.buffer.read().decode('utf-8-sig'))
    except ValueError:
        return
    tool_input = call.get('tool_input') if isinstance(call, dict) else None
    if not isinstance(tool_input, dict) or tool_input.get('run_in_background') is True:
        return
    command = tool_input.get('command')
    if not isinstance(command, str):
        return
    project_dir = os.environ.get('CLAUDE_PROJECT_DIR') or call.get('cwd') or os.getcwd()
    try:
        patterns = setting_patterns(call.get('cwd'))
    except Exception:
        patterns = []
    why = reason(command, patterns + profile_patterns(project_dir))
    if why == 'poll':
        json.dump({'hookSpecificOutput': {
            'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
            'permissionDecisionReason': 'A wait with a read of a background task\'s output: %s.' % POLL_FIX}},
            sys.stdout)
    elif why:
        json.dump({'hookSpecificOutput': {
            'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
            'permissionDecisionReason': 'Long command in the foreground (%s): %s.' % (why, FIX)}}, sys.stdout)


if __name__ == '__main__':
    main()
