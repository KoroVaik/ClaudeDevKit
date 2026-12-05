# Keep paths that running sessions use working across a merge

Status: done 2026-12-05 (dev-kit 0.1.186). The `clean` mark from edit 2 was left out: `/clear` is not shown to reload hook paths (reviewer); stub removal waits until no session older than the stub release runs.
Spend: ~1% of the weekly limit, estimate; API: 0 USD

What happened (2026-12-05): the Lead merged c/pult-cut (`git mv plugins/pult plugins/pc-kit`). Plugins load in place
from the main checkout, so every running session still called `plugins/pult/hooks/owner-scripts.py` (PreToolUse on
Write|Bash|PowerShell); the file was gone, python exited 2, and every Bash, PowerShell and Write call in every
session on the PC was blocked until the owner copied the file back by hand.

Owner's yes (2026-12-05, «Так») to: «Не додавати в основну гілку зміну, що прибирає файли сесій, доки старі адреси не
працюють? (інакше команди зупиняться у всіх Lead-сесіях)». Owner on the incident: «То якого хера ти це не передбачив!?!?!?».

Cause (dev-kit:reviewer, read-only): no rule covers a merge that moves or deletes files a running session still uses:
project-lead/SKILL.md «Acceptance and merge» checks only the checkout state, dirty files and --ff-only;
`.claude/dev-kit.md` «clean» covers only names a Lead holds in context; claude-facts.md has only «Plugins load in place
from the repo folder» (doubtful), no fact that a running session keeps hook paths, nor that a missing hook file blocks.

Edits to make (through rules-kit:edit-rules, steps 1-2 and 5-6; the owner approved the idea):
1. `plugins/dev-kit/claude-facts.md`, «Plugins, hooks and MCP»: a new fact via `dev-kit:facts-keeper`: a running session
   keeps the hook paths of its loaded plugins (from the main checkout) until restart or `/reload-plugins`; a hook
   command whose file is gone exits 2 and blocks every matching tool call in every session. Workaround: keep the old
   path working (a stub that exits 0 or forwards to the new file) until every session restarted. Seen 2026-12-05.
2. `.claude/dev-kit.md` «All agents»: a change that moves, renames or deletes a file a running session may still use
   (a hook script named in a plugin's `hooks/hooks.json`, a `bin` command, a plugin folder) keeps the old path working
   until every session restarted (stub at the old path); the old entry or folder goes in a later release; the release
   is marked clean; the reviewer checks every path in the old `hooks/hooks.json` and `bin` against the branch tree and
   reports a missing one as critical.
3. `plugins/dev-kit/skills/project-lead/SKILL.md` «Acceptance and merge»: before the merge the Lead lists the files the
   branch deletes or renames (`git diff --name-status -M main...c/<slug>`, `D` and `R`); if any is a hook script, a
   `bin` command or a plugin folder and the branch keeps no stub at each old path, the Lead does not merge and sends it
   back.
Bump dev-kit with its release mark (`.claude/dev-kit.md`). Success: the three edits land, lint passes, the reviewer of
rules-kit:edit-rules finds no clash.
