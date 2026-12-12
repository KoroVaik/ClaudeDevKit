"""PreToolUse hook for the Bash tool: refuses at once a recursive rm (or any rmdir) whose target starts with a shell
variable or a command substitution, such as `rm -rf $J/$b` (docs/features/stop-an-rm-the-safety-check-holds.md).

Claude Code's own check never lets such a command run unasked, in any permission mode, bypassPermissions included: it
cannot rule out an empty variable, which turns `$J/$b` into a direct child of the root (plugins/dev-kit/claude-facts.md,
"An rm with a variable path asks for permission even in bypassPermissions"). It reads the command text, so the same rm
inside a quoted string (a `claude -p` prompt) trips it too. A background session then sits on a permission prompt
nobody answers until it times out. This hook refuses first, in a second, and names the working forms.

The whole text is checked, quoted strings and heredoc bodies included, as Claude Code's check does. Any error lets the
command run, so a hook bug never stops the shell.
"""
import json
import re
import sys

# rm or rmdir in command position: start, after ; & | ( { ! ` $( a newline, a quote (the start of a quoted command
# string) or a shell keyword, then optional prefixes (sudo, xargs, VAR=value).
RM = re.compile(
    r'(?:^|[;&|(`{!\n\'"]|\$\(|\b(?:then|do|else|elif)\b)[ \t]*'
    r'(?:(?:sudo(?:[ \t]+-\S+(?:[ \t]+\w+)?)*|env|exec|command|nohup|time|xargs|[A-Za-z_]\w*=\S*)[ \t]+)*'
    r'(?:\S*/)?(rm|rmdir)(?:\.exe)?(?=[ \t])')
# The end of the rm's arguments.
END = re.compile(r'[;&|\n)]')
VARIABLE = re.compile(r'^(?:\./|~/)?[$`]')
RECURSIVE = re.compile(r'^(?:-[A-Za-z]*[rR][A-Za-z]*|--recursive)$')

FIX = ("Claude Code's own safety check never lets an rm with a variable or $(...) path run unasked, in any permission "
       "mode, a quoted string or a claude -p prompt included; a background session then hangs on a permission prompt "
       "nobody sees. Write each target as a literal absolute path (one rm per path, no loop variable), or delete in "
       "Python: shutil.rmtree on a Path you first check is inside the expected folder")


def variable_rm(command):
    """The first `rm ...` text with a recursive flag (or rmdir) and a target that starts with $ or `, or None."""
    for match in RM.finditer(command):
        end = END.search(command, match.end())
        args = command[match.end():end.start() if end else len(command)].split()
        recursive = match.group(1) == 'rmdir' or any(RECURSIVE.match(a) for a in args)
        targets = [a.lstrip('"\'') for a in args if not a.startswith('-')]
        # ./$x and ~/$x count too: an empty x leaves the working folder or home.
        if recursive and any(VARIABLE.match(t) for t in targets):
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
            'permissionDecisionReason': 'An rm with a variable path (`%s`): %s.' % (found, FIX)}},
            sys.stdout, ensure_ascii=False)


if __name__ == '__main__':
    main()
