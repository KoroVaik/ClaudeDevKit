# agent-kit

Common rules for Claude Code agents in every project. It depends on no other plugin and works with no settings file.

## What it does

- At every session start (startup, resume, clear, compact) and at every helper (subagent) start it gives the agent one
  short line with the resolved settings: whether to commit and push by itself, ask first, or follow the session's git
  rules. While `commit` or `push` is not set, the session is asked to ask the user once and store the answers in the
  project's `.claude/agent-kit.json`; a helper never asks.
- Windows only: moves the body of a large quoted heredoc into a temporary file, refuses the known shell traps (the
  `timeout` utility, a large unquoted heredoc, `/tmp` inside Python code, plugin
  `bin` commands in PowerShell) and adds `-X utf8` to Python runs.
- Windows only: console steps for the user go as `.cmd` files in the scripts folder (a program or a file he starts or picks by hand as a copy or a shortcut); a file left there is deleted a
  day later, unless the user changed it.
- Refuses commands that do nothing (`:`, `true`, a bare `echo`), a recursive `rm` whose path starts
  with a variable and any `rm` with a glob.
- When the user replies with puzzled or heated marks (`!!!`, `????`), asks the agent to look for a process mistake.
- Sends back once a reply that admits a mistake without the mistake line, its cause and a line on what becomes of the rule (in a session that asks the user nothing: the line that its idea went to the lead).
- When a dictated user message reads like a question but has no `?`, reminds the agent to decide question or statement first.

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
| `process_mistakes_doc` | a doc path the agent reads on puzzled marks | not set: the plugin's `docs/process-mistakes.md` |
| `rules` | `false` gives only the settings line, not `rules.md` | `true` |
| `skip_title_prefixes` | session title prefixes the word caps check leaves out | `[]` |
| `no_user_title_prefixes` | title prefixes of sessions that report to a lead session and ask the user nothing: the mistake form and count line checks send their questions to the lead instead, and at the start it gets one short section in place of those on questions, the count line, news and launch lines | `[]` |
| `long_commands` | extra long commands: `[{"pattern": "<regex>", "why": "<text>"}]` | `[]` |
| `dated_quotes_check` | `true` refuses an edit that adds a dated owner quote (`Why: owner, <date>: «...»`) to a rule file | `false` |
| `narrow_helpers` | extra helper types that get only the settings line on start, not the rules, such as a project's own helper with a fixed output: `["<type>"]`; the plugin's own list is `NARROW` in `hooks/session-line.py` | `[]` |
| `values` | the reply values: `language`, `caps`, `labels`, `templates`, `texts.word_caps_hint`, `texts.word_caps_reasons` (see `values.json`; merged key by key); they also fill the placeholders of `rules.md` | `values.json` |

A list replaces the list of an earlier file. While the user file has no `values`, the user's values come from
`~/.claude/dev-kit/overrides.json`, where dev-kit kept them before.

## Rules

`rules.md` holds the common rules: checks before acting, reply style, questions, news lines, waits, helpers and models,
machine hygiene, and pointers to the on-demand docs in `docs/` (git, plans, process mistakes, browsers, Windows tools,
helpers on the costliest models). Numbers and labels in it are placeholders of `values.json`. At every session start
and helper start the settings-line hook gives the rules with the merged values filled in: a session gets every section,
a helper only the sections marked for all agents (a narrow one none: `narrow_helpers` above), and Windows-only sections are left out elsewhere. Set `rules` to
`false` to get only the settings line (for users who keep their own rules).

## Word caps and long commands

- After each reply the word caps hook counts the words, list items and sentences against `values.caps`; on a miss
  the next prompt gets one short hint. It never blocks a turn.
- A session that wrote step notes between its tool calls (a text right over its picture is none) gets a reminder with the user's next message, then a short one with each later message until its context is compacted; others get none.
- A picture sent with `SendUserFile` gets the call's caption printed on it; a picture with no caption, or with a sign that cannot be printed (✕, an emoji), is refused.
- A single picture with no text over it in its turn is refused once, before it is sent: the session writes one line over it. Sets of pictures go.
- A foreground command that waits 60 s or more, or matches `long_commands` (or a row of dev-kit's profile section
  `## long commands`), is refused with a hint to run it in the background.
