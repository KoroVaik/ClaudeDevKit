"""Stub: this hook moved to plugins/agent-kit/hooks/noop-commands.py. A session started before the move still runs this
path (plugins/dev-kit/claude-facts.md, "A running session keeps its plugins' hook paths"); it reads the call and exits 0.
Remove once no session started before dev-kit 0.1.234 is running."""
import sys

try:
    sys.stdin.buffer.read()
except Exception:
    pass
sys.exit(0)
