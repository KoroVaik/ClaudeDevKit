"""PreToolUse hook for the Agent, Bash and PowerShell tools: before a background launch it tells the session how long the
same kind of wait took in this project, so the time said to the owner is the measured one (plans/wait-estimates.md).

A shell call gets a hint only with run_in_background true, a helper launch unless it says false. The kind is the helper type (or "shell"), matched by the words of the
call's description (waits.py). The hook reads the store as it is, never imports, and gives up after about 2 s; then it
starts an import in a detached process, so the next hint is fresh. It never blocks or denies a call: any error, a slow store
or no past run of the kind means no output.
"""
import json
import os
import subprocess
import sys
import threading
from pathlib import Path

RECORDS = Path(__file__).resolve().parent.parent / 'scripts' / 'records'
LIMIT_SECONDS = 2.0
IMPORT_SECONDS = 120


def hint_for(project_dir, kind, label):
    """The hint line, or None when the store has none or does not answer within the limit."""
    found = []

    def ask():
        try:
            sys.path.insert(0, str(RECORDS))
            import records
            found.append(records.wait_hint(project_dir, kind, label))
        except Exception:
            pass
    worker = threading.Thread(target=ask, daemon=True)
    worker.start()
    worker.join(LIMIT_SECONDS)
    return found[0] if found else None


def start_import():
    """An import in its own process that outlives the hook, with no window; another running import makes it exit."""
    command = [sys.executable, '-X', 'utf8', str(RECORDS / 'records.py'), 'import', '--quiet', '--wait', '0',
               '--max-seconds', str(IMPORT_SECONDS)]
    options = {'stdin': subprocess.DEVNULL, 'stdout': subprocess.DEVNULL, 'stderr': subprocess.DEVNULL,
               'close_fds': True}
    if os.name == 'nt':
        options['creationflags'] = (subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
                                    | subprocess.CREATE_NO_WINDOW)
    else:
        options['start_new_session'] = True
    subprocess.Popen(command, **options)


def main():
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8')
        call = json.loads(sys.stdin.buffer.read().decode('utf-8-sig'))
        if not isinstance(call, dict):
            return
        sys.path.insert(0, str(RECORDS))
        import waits
        tool_input = call.get('tool_input')
        kind = waits.kind_of(call.get('tool_name'), tool_input)
        if kind is None:
            return
        project_dir = os.environ.get('CLAUDE_PROJECT_DIR') or call.get('cwd') or os.getcwd()
        line = hint_for(project_dir, kind, tool_input.get('description') or '')
        if line:
            json.dump({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'additionalContext': line}}, sys.stdout,
                      ensure_ascii=False)
            sys.stdout.flush()
        start_import()
    except Exception:
        pass


if __name__ == '__main__':
    try:
        main()
    finally:
        os._exit(0)  # a query thread still waiting on the store must not hold the call
