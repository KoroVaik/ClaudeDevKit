import json, subprocess, sys, pathlib
HOOK = pathlib.Path(__file__).parent.parent / 'hooks' / 'no-named-shot.py'
TOOL = 'mcp__plugin_web-kit_headless__browser_take_screenshot'

def run(inp):
    return subprocess.run([sys.executable, str(HOOK)], input=json.dumps({'tool_name': TOOL, 'tool_input': inp}),
                          capture_output=True, text=True).stdout

def test_named_denied():
    assert json.loads(run({'filename': 'a.png'}))['hookSpecificOutput']['permissionDecision'] == 'deny'

def test_unnamed_allowed():
    assert run({'fullPage': True}) == '' and run({'filename': ''}) == ''
