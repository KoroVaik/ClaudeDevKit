# agent-kit

Common rules for Claude Code agents in every project. It depends on no other plugin and works with no settings file.

## What it does

- At every session start (startup, resume, clear, compact) and at every helper (subagent) start it gives the agent one
  short line with the resolved settings: whether to commit and push by itself, ask first, or follow the session's git
  rules. While `commit` or `push` is not set, the session is asked to ask the user once and store the answers in the
  project's `.claude/agent-kit.json`; a helper never asks.
- Windows only: refuses the known shell traps (the `timeout` utility, large heredocs, `/tmp` inside Python code, plugin
  `bin` commands in PowerShell) and adds `-X utf8` to Python runs.
- Windows only: console steps for the user go as `.cmd` files in the scripts folder; a file left there is deleted a
  day later, unless the user changed it.
- Refuses commands that do nothing (`:`, `true`, a bare `echo`) and a recursive `rm` whose path starts with a variable.
- When the user replies with puzzled or heated marks (`!!!`, `????`), asks the agent to look for a process mistake.

## Install

```bash
claude plugin marketplace add <path to this repository>
claude plugin install agent-kit@korov-dev --scope user
```

## Settings

Optional JSON files, merged in this order (a later one wins): the defaults, `~/.claude/agent-kit.json` (the user's),
`<project>/.claude/agent-kit.json` (the project's). A file that does not parse is ignored.

| Key | Values | Default |
|---|---|---|
| `commit` | `"self"`, `"ask"`, `"rules"` (follow the session's git rules) | not set: the agent asks once |
| `push` | the same | not set: the agent asks once |
| `scripts_folder` | a folder path, `~` allowed (Windows only) | `~/Desktop/Claude` |
| `process_mistakes_doc` | a doc path the agent reads on puzzled marks | not set: a short note with no path |
