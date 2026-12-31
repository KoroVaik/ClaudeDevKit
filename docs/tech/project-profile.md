# Project profile

A project that enables the plugins keeps its facts in one file, `.claude/dev-kit.md`. The plugins hold no
project facts. Code: `plugins/dev-kit` (the profile is read by its skills, agents and scripts) and
`tools/lint.py` (which checks the profiles of the projects in `tools/projects.json`).

## Sections of dev-kit

- `## All agents` - orientation files, processes agents never touch, shared rules.
- `## Slots` - optional table `| Slot | Skill or command |` that overrides a slot for this project; only
  `run-app` and `stop-app` may have several rows (a list of commands).
- `## <agent or skill name>` - rules for one role, e.g. `## reviewer`; they override the plugin defaults.
- `## core-engineer` - optional: the core areas, what the engineer reads first and never does there; without it
  `dev-kit:core-engineer` is not used ([feature](../features/solve-a-hard-core-problem.md)).
- `## project-lead` - optional table `| Path | How |`: the git-ignored paths a fresh worktree needs, each
  `copy` or `link` (a junction to the main checkout's folder). A `| Setting | Value |` table there holds
  `migrations applied`: the last entry of `plugins/dev-kit/migrations.md` the project has applied (written
  by `dev-kit-migrations record`); `main deploys`: `yes` or `no`, only with `yes` does the push-approval hook guard a push
  to main ([feature](../features/push-to-main-after-the-owners-yes.md)); `hard bans`: when the deny lines were found present or
  added, a record only (what counts is `dev-kit-bans check`); `docs migration`: `offered <date>: yes` or `: no`, so the
  Lead offers it once. Free text there may add the project's own signs for stopping a session near a
  usage limit (`dev-kit:project-lead`, "Wake-up", the `ЛІМІТ:` lines), and its own push kinds and status
  sections built from a project command (`dev-kit:project-lead`, "Project push kinds and status sections").
- `## long commands` - optional table `| Pattern | Why |`: Python regexes of the project's long commands, refused in
  the foreground ([feature](../features/run-long-commands-in-the-background.md)).
- `## schedule` - optional, one line per duty: `- <session name> | daily HH:MM | word <text, {date} = YYYY-MM-DD> |
  check after <N> min | <wake text>`. The watcher wakes the named session every day at that local time, checks its
  transcript for the code word after the delay, and tells the project's Lead when the session is not running or the word
  is missing ([feature](../features/scheduled-wakes.md)). The wake text must not spell the code word. A second form,
  `- <session name> | every <N> min | run <command> | <wake text>` (N from 5, no `|` in the command, no shell), runs the command in the main folder and
  wakes the session only when it printed something, with the output after the wake text. A bad line is
  skipped by the watcher and reported by `tools/lint.py`.
- `## memory` - optional, read by pc-kit: the heavy programs agents of the project start, one row each: `| Program | Size MB | Processes | In use | Lower |
  Close |` ([feature](../features/share-pc-memory-between-projects.md)). Processes: names, comma separated; a process counts when its command line or
  path holds the checkout's folder. The last three are commands run in that folder, `-` for none. In use never starts the program: exit 0 not in use, 3 in use.
  Lower and Close: exit 0 done, 3 not now (unsaved work). A command that does not end in time or gives another exit counts as «in use» or «not done».
- `## What a compact keeps: <kind>` - optional, one section per session kind of the project's own (which sessions it
  covers, then 1-3 lines): what a session of that kind must also write into its handoff
  ([feature](../features/catch-wasted-work.md), "Moving by a custom compact").
- `## useful-practice` - optional, turns on the regular search for useful practice ([feature](../features/find-useful-practice.md)): a `| Setting | Value |` table with
  `every days` (1-90), `topics` (as in the source files), `question search` (`on` or `off`, the default), and, when they differ from the defaults, `questions`
  (`.claude/practice-questions.md`) and `sources` (`.claude/practice-sources.tsv`); under it the project card in free text, which the model that reads the titles
  gets: what the project is, its goal and pains now, what it has already, what counts as a gain, what was set aside. It needs a line in `## schedule` too
  (skill `rules-kit:useful-practice`, "Turn it on for a project").
- `## documentation` - table `| Setting | Value |` for the docs check (code folders, scanned folders and single files,
  size limits); the setting names are listed in `plugins/dev-kit/scripts/check_docs.py`.
- `## check-tests` - optional table `| Setting | Value |` with one setting, `skip-dirs`: folder names the tests check
  (`dev-kit-check-tests`) never enters.

agent-kit reads no section of the profile save `## long commands`: its settings are in `.claude/agent-kit.json`
(`plugins/agent-kit/README.md`, "Settings").

## Sections of web-kit

- `## e2e-check` - URLs, login, screenshot folder, folder of saved shot specs (optional), test-data marker; read by every browser skill and agent.
- `## ui-tester`.
- `## visual-check`.
- `## layout-checker` - sizes.
- `## design-screen` - mockups folder, palette, languages, sandbox URL, checks, shot window.
- `## user` - onboarding of the ordinary user: who you are, what the app is for, its sections.
- `## designer` - UI standard, mockup folders, report language.

## Sections of unity-kit

- `## unity-editor` - the bridge, its wrapper command, versions, scene, build targets, devices, Profiler.
- `## unity-operator`.
- `## user-check` - table `| Setting | Value |`: the bridge, recipe and report folders, scene, state command and
  "ready", click command, panel scale; the format is in `plugins/unity-kit/skills/user-check/SKILL.md`.
- `## game-view-check` - the screenshot command.
- `## game-clip` - the frame-recording command, where the frames and their time index land.
- `## scene-sketch` - subject, names, caption language.
