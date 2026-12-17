"""PreToolUse: refuse a headless browser_take_screenshot with a filename.

A named shot returns no picture, so the agent Reads the PNG back and every such image
stays in its context (browser-checks.md, "Two browsers").
"""
import json
import sys

REASON = ('Take the shot without `filename`: a named shot returns no picture, and reading the PNG back '
          'keeps the image in your context. The result shows the picture and links the PNG path under '
          '%TEMP%/web-kit-headless; report that path.')


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return
    if not str(data.get('tool_name', '')).endswith('browser_take_screenshot'):
        return
    if not (data.get('tool_input') or {}).get('filename'):
        return
    print(json.dumps({'hookSpecificOutput': {
        'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
        'permissionDecisionReason': REASON}}))


if __name__ == '__main__':
    main()
