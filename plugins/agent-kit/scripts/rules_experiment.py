"""Experiment: narrow helpers get only the settings line on SubagentStart (plans/agent-start-rules-weight.md).

A narrow helper (NARROW: fixed-format output, never talks to the user, works from its brief) gets one of two
variants, picked by a stable hash of its agent id so each launch has one variant in all five hook slots:
`full` (the line and the helper rules, as before) or `line` (the settings line only). Slot 0 logs the pick to
LOG, one JSON line: time, agent id, type, variant, the rules chars left out.

`python rules_experiment.py report [--days N]` joins the log with the helpers' transcripts
(`~/.claude/projects/*/*/subagents/agent-<id>.jsonl`) and prints per variant: launches, assistant turns and input
tokens per launch (fresh + cache read + cache write), in all and per helper type (the types differ in size),
so the saving and any change in work length show side by side.
Setting `rules_experiment` false in agent-kit.json gives every helper the full text again; `narrow_helpers` there
adds a project's own narrow helpers to NARROW."""
import glob
import hashlib
import json
import os
import sys
import time
from pathlib import Path

NARROW = {
    "dev-kit:overlap-checker", "dev-kit:question-reader", "dev-kit:records-reader", "dev-kit:mechanical-editor",
    "rules-kit:part-reader", "rules-kit:message-reader", "rules-kit:replayer", "rules-kit:talk-reader",
    "spend-kit:run-reader", "spend-kit:console-reader",
    "dev-kit:reviewer",
}
VARIANTS = ("full", "line")


def log_path():
    return Path.home() / ".claude" / "agent-kit" / "rules-experiment.jsonl"


def variant(agent_type, agent_id, extra=()):
    """`full` or `line` for a narrow helper (NARROW or `extra`, the setting `narrow_helpers`), None for any other
    launch."""
    if (agent_type not in NARROW and agent_type not in extra) or not agent_id:
        return None
    return VARIANTS[hashlib.sha256(agent_id.encode("utf-8")).digest()[0] % 2]


def log(agent_type, agent_id, picked, saved_chars):
    try:
        path = log_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        row = {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "agent": agent_id, "type": agent_type,
               "variant": picked, "saved_chars": saved_chars}
        with path.open("a", encoding="utf-8") as out:
            out.write(json.dumps(row) + "\n")
    except Exception:
        pass


def usage(transcript):
    turns = tokens = 0
    seen = set()
    with open(transcript, encoding="utf-8") as rows:
        for row in rows:
            if '"assistant"' not in row:
                continue
            data = json.loads(row)
            if data.get("type") != "assistant":
                continue
            message = data.get("message") or {}
            if message.get("id") in seen:
                continue  # one reply is written as several rows, one per content block, with the same usage
            seen.add(message.get("id"))
            used = message.get("usage") or {}
            turns += 1
            tokens += sum(used.get(k, 0) for k in
                          ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
    return turns, tokens


def report(days=30, home=None):
    home = Path(home) if home else Path.home()
    cut = time.time() - days * 86400
    files = {Path(p).stem[len("agent-"):]: p
             for p in glob.glob(str(home / ".claude" / "projects" / "*" / "*" / "subagents" / "agent-*.jsonl"))}
    tally = {}  # (type, variant) -> launches, turns, tokens; type "" is the total
    path = home / ".claude" / "agent-kit" / "rules-experiment.jsonl"
    if path.exists():
        for row in path.read_text(encoding="utf-8").splitlines():
            try:
                pick = json.loads(row)
                found = files.get(pick["agent"])
                if not found or os.path.getmtime(found) < cut or pick["variant"] not in VARIANTS:
                    continue
                turns, tokens = usage(found)
            except Exception:
                continue
            for kind in ("", pick.get("type") or "?"):
                sums = tally.setdefault((kind, pick["variant"]), [0, 0, 0])
                for i, n in enumerate((1, turns, tokens)):
                    sums[i] += n
    lines = []
    for kind in [""] + sorted({k for k, _ in tally if k}):
        for name in VARIANTS:
            runs, turns, tokens = tally.get((kind, name), (0, 0, 0))
            per = f"{turns / runs:.1f} turns, {tokens / runs:,.0f} input tokens per launch" if runs else "no runs"
            lines.append(f"{kind + ' ' if kind else ''}{name}: {runs} launches, {per}")
    return "\n".join(lines)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "report":
        n = int(sys.argv[sys.argv.index("--days") + 1]) if "--days" in sys.argv else 30
        print(report(n))
    else:
        print(__doc__)
