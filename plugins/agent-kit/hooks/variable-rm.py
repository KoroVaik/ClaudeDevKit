"""PreToolUse hook for the Bash tool: refuses at once a recursive rm whose target starts with a shell variable or a
command substitution, such as `rm -rf $J/$b`, an rmdir with such a target unless it is one variable alone, and any rm
whose target is two variables joined by a slash (`rm -f "$J/$b"`) or holds a glob, such as `rm -f shots/*`
(docs/features/stop-an-rm-the-safety-check-holds.md). `find <absolute dir> -maxdepth 1 -name '*.png' -delete` ran with
no prompt (seen 2026-12-18).

Claude Code's own check holds such commands in any permission mode, bypassPermissions included: it cannot rule out an
empty variable, which turns `$J/$b` into the root or its child (plugins/dev-kit/claude-facts.md, "An rm with a variable
path asks for permission even in bypassPermissions", which lists what it holds and what it lets run). A background
session then sits on a permission prompt nobody answers until it times out. This hook refuses first, in a second, and
names the working forms.

The whole text is checked, quoted strings included, save the body of a heredoc that cat or tee only writes to a file.
In doubt the hook refuses. Any error lets the command run, so a hook bug never stops the shell.
"""
import json
import re
import sys

# rm or rmdir in command position: start, after ; & | ( { ! ` $( a newline, a quote (the start of a quoted command
# string) or a shell keyword, then optional prefixes (sudo, xargs, VAR=value).
RM = re.compile(
    r'(?:^|[;&|(`{!\n\'"]|\$\(|\b(?:then|do|else|elif)\b)[ \t]*'
    r'(?:(?:sudo(?:[ \t]+-\S+(?:[ \t]+\w+)?)*|env|exec|command|nohup|time|timeout(?:[ \t]+-[ks][ \t]+\S+|[ \t]+-\S+)*[ \t]+\d\S*|xargs|[A-Za-z_]\w*=\S*)[ \t]+)*'
    r'(?:\S*/)?(rm|rmdir)(?:\.exe)?(?=[ \t])')
# The end of the rm's arguments.
END = re.compile(r'[;&|\n)]')
VARIABLE = re.compile(r'^(?:\./|~/)?[$`]')
# Two variables joined by a slash, quotes taken out ($J/$b, ${J}/${b}.txt, $J/$(basename $b)): held without -r too,
# since empty ones leave the root or its child. ${J:?} stops the shell instead, and Claude Code lets it run.
TWO_VARIABLES = re.compile(r'^\$(?:\w+|\{\w+\})/+[$`]')
GLOB = re.compile(r'[*?\[]')
# One variable and nothing else, quotes taken out.
ONE_VARIABLE = re.compile(r'^\$(?:\w+|\{\w+\})$')
# ${J:?} stops the shell when J is empty; its ? is no glob.
GUARDED = re.compile(r'\$\{\w+:\?\}')
REDIRECT = re.compile(r'^\d?>')
RECURSIVE = re.compile(r'^(?:-[A-Za-z]*[rR][A-Za-z]*|--recursive)$')

# cat or tee that only writes a heredoc to a named file: cat > f <<EOF, cat <<EOF > f, tee f <<EOF, with nothing after it
# on the line but a next command. Groups: the line before it, the file, the delimiter with its quotes.
FILE = r'(?P<file%d>"[^"`(]+"|\'[^\']+\'|[^\s<>|&;()\'"`]+)'
TAG = r'<<(?P<dash%d>-?)[ \t]*(?P<tag%d>\w+|\'\w+\'|"\w+")'
WRITES_FILE = re.compile(
    r'^(?P<before>(?:[^#]*(?:[;&|({]|\b(?:then|do|else)\b))?[ \t]*)'
    r'(?:cat[ \t]+>>?[ \t]*' + FILE % 1 + r'[ \t]+' + TAG % (1, 1)
    + r'|cat[ \t]+' + TAG % (2, 2) + r'[ \t]*>>?[ \t]*' + FILE % 2
    + r'|tee[ \t]+(?:-a[ \t]+)?' + FILE % 3 + r'[ \t]+' + TAG % (3, 3) + r'(?:[ \t]*>[ \t]*/dev/null)?)'
    r'[ \t]*(?P<after>(?:;|&&)(?!.*<<).*)?$')
# The only commands allowed beside such a heredoc: none of them runs a file. A list of what may run one (a shell, make,
# npm, a git hook, "$F") is never complete.
HARMLESS = re.compile(
    r'(?:(?:cd|echo|printf|ls|wc|cat|tee|head|tail|grep|mkdir|date|test|true)(?=\s|$)'
    r'|git[ \t]+(?:status|add|diff|log|show|commit)(?=\s|$)|(?!PATH=)[A-Za-z_]\w*=\S*$).*$')
GIT_HOOK = re.compile(r'hook|husky|pre-commit|\.git/', re.IGNORECASE)
QUOTED = re.compile(r'"[^"]*"|\'[^\']*\'')

FIX = ("Claude Code's own safety check may hold an rm with a variable, $(...) or glob path in any permission mode; "
       "a background session then hangs on a permission prompt nobody sees. Write each target as a literal absolute path (one rm per path, no loop "
       "variable, no glob); for many files use find <absolute dir> -maxdepth 1 -name '<pattern>' -delete, or delete "
       "in Python: shutil.rmtree on a Path you first check is inside the expected folder")


def only_harmless(shell):
    """True when every command in the text is one that runs no file and no other command."""
    if '\\' in shell or '$(' in shell or '`' in shell or '<(' in shell or '>(' in shell or '<<' in shell:
        return False
    shell = re.sub(r'\d?>&\d', '', QUOTED.sub('_', shell))
    return all(HARMLESS.match(part.strip()) for part in re.split(r'[;&|\n]', shell) if part.strip())


def without_written_heredocs(command):
    """The command with the bodies of heredocs that only go to a file blanked; a body the shell may run stays."""
    lines = command.split('\n')
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        i += 1
        match = WRITES_FILE.match(line)
        if not match:
            continue
        groups = match.groupdict()
        n = next(k for k in '123' if groups['tag' + k])
        raw, file = groups['tag' + n], groups['file' + n].strip('"\'')
        tag, quoted_tag = raw.strip('"\''), raw[0] in '"\''
        close = next((k for k in range(i, len(lines))
                      if (lines[k].lstrip('\t') if groups['dash' + n] else lines[k]) == tag), None)
        if close is None:
            continue
        body = '\n'.join(lines[i:close])
        earlier = '\n'.join(out[:-1] + [groups['before']])
        beside = '\n'.join([earlier, groups['after'] or ''] + lines[close + 1:])
        # An open quote or an escaped one before it: this may be no heredoc at all.
        unsure = earlier.count('"') % 2 or earlier.count("'") % 2 or '\\' in earlier
        expands = not quoted_tag and ('$(' in body or '`' in body)
        if (unsure or expands or file.startswith(('/dev/', '/proc/')) or GIT_HOOK.search(file + '\n' + beside)
                or not only_harmless(beside)):
            continue
        out += [''] * (close - i)
        i = close
    return '\n'.join(out)


def variable_rm(command):
    """The first `rm ...` text with a glob or $a/$b target, or recursive (or rmdir) with one that starts with $ or `; or
    None."""
    command = without_written_heredocs(command).replace('\\\n', ' ')
    for match in RM.finditer(command):
        end = END.search(command, match.end())
        args = command[match.end():end.start() if end else len(command)].split()
        recursive = match.group(1) == 'rmdir' or any(RECURSIVE.match(a.strip('"\'')) for a in args)
        targets = [a.lstrip('"\'') for a in args if not a.startswith('-')]
        # A variable counts with a recursive flag (or rmdir); ./$x and ~/$x count too: an empty x leaves the working
        # folder or home. A glob or $a/$b counts with any flags, but not right
        # after a quote: that is mostly prose (a commit message, a grep pattern), not a quoted command string.
        quoted = match.group(0).lstrip()[:1] in '"\''
        bare = [a.replace('"', '').replace("'", '') for a in args if not REDIRECT.match(a)]
        if match.group(1) == 'rmdir' and not quoted and len(bare) == 1 and ONE_VARIABLE.match(bare[0]):
            continue  # rmdir "$d": it removes only an empty folder
        if not recursive:
            # When every variable of the call is guarded, the guards' ? is no glob.
            plain = [GUARDED.sub('x', t) for t in targets]
            if not any(c in p for p in plain for c in '$`\\'):
                targets = plain
        if any((recursive and VARIABLE.match(t))
               or (not quoted and (GLOB.search(t) or TWO_VARIABLES.match(t.replace('"', '').replace("'", ''))))
               for t in targets):
            return (match.group(1) + ' ' + ' '.join(args)).strip()
    return None


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        call = json.loads(sys.stdin.buffer.read().decode('utf-8-sig'))
    except ValueError:
        return
    tool_input = call.get('tool_input') if isinstance(call, dict) else None
    command = tool_input.get('command') if isinstance(tool_input, dict) else None
    if not isinstance(command, str):
        return
    found = variable_rm(command)
    if found:
        json.dump({'hookSpecificOutput': {
            'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
            'permissionDecisionReason': 'An rm with a variable or glob path (`%s`): %s.' % (found, FIX)}},
            sys.stdout, ensure_ascii=False)


if __name__ == '__main__':
    main()
