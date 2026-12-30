# Keep common agent rules in agent-kit

Epic: [Run a task through the process](../epics/run-a-task.md)

## Purpose
One plugin, `agent-kit`, enabled for every project, carries the common agent rules (checks before acting, reply
style, questions, helpers, waits, git, browsers, Windows traps) and the hooks that enforce them. The owner's global
rules keep only what is personal to him: his language, his numbers and labels, his words, his PC notes.

## Rules

### The global rules are settings for the plugin
The plugin holds the talk style and its forms (the questions block with a recommendation, yes/no questions,
every open question shown again when a new one comes, a plain-text request to act, the launch line, the news line, «say where a rule edit goes»). The owner's global rules hold
his settings for it plus a few truly personal points; his numbers and labels live in his `agent-kit.json` and replace
the plugin's softer defaults.
Why: owner, 2026-12-11: «Що це просто налаштування до плагіна фактично».

### Self-contained
The plugin depends on no other plugin and works as soon as it is enabled; a settings file only tunes it. Other
plugins may rely on it, never the reverse: dev-kit reads its values and warns in its install check when it is off.
Why: owner, 2026-12-11: «без DevKit так точно».

### Open source and neutral
It lives in the public plugin repo and makes sense to anyone who forks it: no owner quotes, names or PC paths in it,
neutral rules with default numbers and English labels.
Why: owner, 2026-12-11: he wants it to look like open source others can fork.

### Settings in layers
The settings merge in order: the plugin's defaults, the user's file in the user's `.claude/` folder, then the
project's file in the project's `.claude/` folder; a later one wins and a file that does not parse is left out.

### One resolved line, no placeholders
At every session start (startup, resume, clear, compact) and every helper start the agent gets one short line with
the resolved settings, then the rules with the merged numbers and labels filled in. Every section meant for a session
reaches it at the start; a section that does not fit is named with the file to read. A helper, also after it compacts, gets only the sections
marked for all agents; Windows-only sections are left out on other systems. A session that asks the user nothing (its
title prefix is in `no_user_title_prefixes`) gets one short section in place of those on questions, the count line, news and
launch lines, since it never writes most of what they describe. The narrow helpers (fixed output, no talk
with the user), and those a project names in `narrow_helpers`, get only the settings line: the rules cost them input on
every turn, and runs without them showed no loss ([measured](../findings/model-choice-experiments.md)). A user who
keeps his own rules turns the rules text off and gets only the settings line.
Why: a default and an override with explanations fill the context.

### Commits and pushes are asked once
By default the plugin does not commit or push on its own. While a project has no answer, the session's line asks the
agent to ask the user once (commit by itself, ask first, or follow the session's git rules; the same for push) and
store the answers in the project's settings file; a helper never asks. Only commits and pushes are asked; the scripts
folder on the desktop has a default and is not asked about. A browser with the user's sign-ins needs the user's yes in each
task, naming the page. Style and cost choices (language, reply length, models) are not asked: they have neutral
defaults, and chat follows the user's language. Project files (docs, commits) are in English by default and the
language is never asked; the user changes it himself.
Why: owner, 2026-12-11: «А хтось встановить, і воно само почне комітити все підряд... Краще нехай по дефолту в
плагіні буде заглушка».
Why: owner, 2026-12-11: «цей же принцип треба до інших моментів застосовувати»; on language «немає сенсу... питати
мову файлів проєкту. Хай воно буде, як є, англійською. А якщо людина схоче, то хай міняє сама».

### Project rules drop the repeats
Project rules lose the repeats the plugin covers (for example «commit finished work yourself»); their contradictions
with the plugin are settled on the way. Edits in other repos go through their own leads or rules.
Why: owner, 2026-12-11: «Так».

### Rules change without asking you
A session changes a rule by itself: another agent, the approver, reads the edit and says yes or no, and a doubt is a no. You see one line once the
rule is in force: `**Правило змінено:** відповіді коротші. Не подобається - напиши «поверни».` It holds in every session and
for every reason of an edit: a mistake you point out, one the session notices, an idea in a talk, a request from another project. When you pointed the
problem out and the edit was turned down, you see why in one line, `**Правило не змінено:** <причина>`.
You are still asked, in the old form with «Записати правило, що ...?», about money, a loosened guard or ban (the approver's own rules too), work you do by
hand and a step that is hard to undo; the rest of such an edit does not wait for you.
Why: owner, 2026-12-30: «це печально, що мене всюди воно питає про ці правила, бо я все рівно все це опрулю і особо не заморачуюсь», then «Так» to
«невдала правка може прожити кілька днів, поки її помітиш ти або ретро. Записати правило, що правки правил схвалює окремий помічник, а не ти?».

### «поверни» takes one change back
«поверни», in any session, takes back that one rule change and nothing else, also when the same file was edited later. With no name it means the change that
session showed last, else the latest one shown. The session never asks which: its answer names it, `**Повернуто:** <що>`. That change is not tried again.

### Windows-only parts switch themselves off
The shell trap checks and the scripts folder work only on Windows and do nothing elsewhere.

### Guards against wasted or risky commands
A known long command in the foreground, a command that does nothing or only waits, and an `rm` that Claude's own safety
check would hold (a path of variables, a glob) are refused with the working form named. A command with a known Windows
shell trap is refused the same way, or corrected and run when the fix is safe. Their own features: [Stop
the known Windows shell traps](stop-the-known-windows-shell-traps.md), [Run long commands in the
background](run-long-commands-in-the-background.md), [Stop an rm the safety check
holds](stop-an-rm-the-safety-check-holds.md).

### Replies keep the word caps
The word caps check runs at the end of each turn ([Keep replies within the word
caps](keep-replies-within-the-word-caps.md)). The caps live in one place, the plugin's values with the user's
overrides.

### The scripts folder
A console step for the user is a ready `.cmd` file in the scripts folder (default `Desktop/Claude`, a setting), deleted
after the user confirms it, and the agent closes the console window the script left open ([Clean up scripts made for the owner](clean-up-scripts-made-for-the-owner.md)).
Whatever else you start or pick by hand (a game build, a program, a file to upload) waits there too, as a copy or a shortcut, so you never search
the disk for it; it goes away when you say you are done with it.

### An opinion gets a checked verdict
You ask what a session thinks of your idea: it checks the idea first, then says «так», «ні» or «це смак», never a bare
«згоден». It names what is really wrong now (or that nothing is), what is only taste, and what the change makes worse. A check it gives
a helper does not name the answer it hopes for, and the helper's doubts reach you with the advice. A plain request is still
done at once.
Why: owner, 2026-12-25: «потрібно дуже добре проаналізувати правила, щоб ти критичніше мислив, часто бачу що агенти
погоджуються не подумавши добре».

### Reactions of the user
A user message with puzzled or heated marks (`!!!`, `????`) asks the agent to look for a process mistake first. A
dictated message that reads like a question but has no `?` reminds the agent to decide question or statement first.

### History stays in git
A rule keeps one short reason sentence; the dated owner quote goes to the commit message. With the setting
`dated_quotes_check` on, an edit that adds a dated owner quote to a rule file (`CLAUDE.md`, skills, agents,
`.claude/` rule docs, the user's global docs) is refused with «put the quote in the commit message»; plans, notes and
feature files are never refused. The check is off by default.
Why: owner, 2026-12-11: «Все, що записується в гіті, нехай лишається в історії гіта».

Known limits: dev-kit and pc-kit do not declare `agent-kit` as a required plugin; dev-kit only warns in its install
check.

## Acceptance criteria
- Asked «Гадаю застосунок не повинен бути таким широким, як гадаєш?», a session opens with a verdict, says what is measured
  wrong or that nothing is, and names what a narrower page makes worse ("An opinion gets a checked verdict").
- In a project with no settings file, a new session gets the line asking to ask about commits and pushes; after the
  answers are stored, the next session gets the resolved line only ("One resolved line", "Commits and pushes are
  asked once").
- A helper's start text holds the settings line and only the sections marked for all agents; a narrow helper gets the
  settings line alone ("One resolved line").
- A session titled with a prefix of `no_user_title_prefixes` starts with no count line section; a talk session gets it
  ("One resolved line").
- With the user's `agent-kit.json` values set, the rules text shows his numbers and labels, not the defaults
  ("Settings in layers").
- On Windows, `echo a; timeout 5 cmd` in the shell is refused, and a foreground `timeout 5 cmd` in the Bash tool runs as
  `cmd` with the tool's own 5-second limit; on another system both run as written ("Windows-only parts switch
  themselves off").
- With `dated_quotes_check` on, adding a `Why: owner, <date>: «...»` line to a skill is refused, and the same line in
  a feature file passes ("History stays in git").

- After «знову забагато тексту» a session names the mistake and its cause and asks nothing; once the approver said yes and the rule is on main it writes
  one line «**Правило змінено:** ...». A reply with that line, or with the grey line of the running edit, passes the check of the mistake form.
- «поверни» takes out the lines of that edit only: a later edit of the same file stays, and with a later edit of the same lines nothing changes until the
  session took it out by hand.
- An edit that loosens a guard, or changes the approver's own file, comes back from the approver with «ask the owner».

## Built in
- `plugins/rules-kit/agents/approver.md`
- `plugins/rules-kit/skills/edit-rules/SKILL.md`
- `plugins/rules-kit/scripts/owner_undo.py`
- `plugins/agent-kit/rules.md`
- `plugins/agent-kit/values.json`
- `plugins/agent-kit/hooks/`
- `plugins/agent-kit/scripts/`
- `plugins/agent-kit/docs/`
- `plugins/agent-kit/README.md`
- Tech: [Hooks](../tech/hooks.md)
