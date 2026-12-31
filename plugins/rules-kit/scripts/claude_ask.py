"""One headless Claude call on the owner's subscription with no rules loaded, and no tools unless asked for: the text goes in through
stdin, the answer comes back as text. Used by the scripts that need a small judgement with no session around it
(`claude_benefits.py`, `retro_daily.py`, `practice.py`)."""
import json
import os
import secrets
import subprocess
from pathlib import Path

import claude_path


def ask(work, system, text, model="haiku", wait=90, effort=None, tools=(), read=()):
    """`(answer text, the reply's JSON object with its usage)`. `work`: the folder of the call's files, its own so that no
    project's rules load there. `tools`: the built-in tools it may use, allowed with no question (it works alone); file tools reach only
    `work` and the folders of `read`. Raises when the call fails, is refused or takes longer than `wait` seconds."""
    claude = claude_path.find_claude()
    if not claude:
        raise OSError("no claude command found")
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    (work / "in.txt").write_text(text, encoding="utf-8")
    env = {name: value for name, value in os.environ.items() if name != "ANTHROPIC_API_KEY"}  # never a paid key
    if not tools:
        env["DISABLE_PROMPT_CACHING"] = "1"  # a single call reads no cache back, and writing one costs double
    command = [claude, "-p", "--no-session-persistence", "--model", model, "--safe-mode", "--tools", ",".join(tools),
               "--output-format", "json"]
    if "WebSearch" in tools:  # the file tools need no such line, and one would let them out of the folders
        command += ["--allowedTools", "WebSearch"]
    for folder in read:
        command += ["--add-dir", str(folder)]
    if effort:
        command += ["--effort", effort]
    if len(system) > 6000 or "\n" in system:  # claude.cmd loses line breaks, and a command line has a limited length
        (work / "system.txt").write_text(system, encoding="utf-8")
        command += ["--system-prompt-file", str(work / "system.txt")]
    else:
        command += ["--system-prompt", system]
    with open(work / "in.txt", "rb") as given, open(work / "out.json", "wb") as out, open(work / "err.txt", "wb") as err:
        process = subprocess.Popen(command, stdin=given, stdout=out, stderr=err, cwd=work, env=env,
                                   creationflags=0x08000000 if os.name == "nt" else 0)  # CREATE_NO_WINDOW
        try:
            process.wait(wait)
        except subprocess.TimeoutExpired:
            if os.name == "nt":  # claude.cmd: the real process is its child
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True,
                               creationflags=0x08000000, timeout=30)
            process.kill()
            raise
    reply = json.loads((work / "out.json").read_text(encoding="utf-8"))
    if process.returncode or reply.get("is_error"):
        raise ValueError(f"the call failed: {str(reply.get('result'))[:120]}")
    return str(reply.get("result") or ""), reply


def marked(text):
    """The text between two marks no text can hold by chance: the system prompt says that what stands there is data."""
    tag = secrets.token_hex(6)
    return f"BEGIN-{tag}\n{text}\nEND-{tag}\n"
