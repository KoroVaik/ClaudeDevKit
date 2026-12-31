# Slots

Fixed steps of the development process. An extension fills a slot in its own `slots.md`; a project
may override a slot in the `## Slots` section of its `.claude/dev-kit.md`. The manager reads these
tables, never skill descriptions, to find who does a step.

| Slot | What it must do |
|---|---|
| run-tests | Run the automated tests the change affects and report the real result |
| run-app | Start or restart the application so a change can be checked in it |
| stop-app | Stop what the run-app step started, when the owner says the work is done or at a handoff |
| check-ui | Check that a user scenario works in the running application |
| check-usability | Let an ordinary user go after a goal in the running application and report what got in the way |
| check-look | Check how screens look against a mockup or at the agreed screen sizes |
| check-docs | Check the project's docs against the documentation standard |
| show-idea | Show an idea or a screen's design visually: a sketch while brainstorming, a feature's mockup the owner approves, the polish of a built screen |
| edit-rules | Edit rule text (a `CLAUDE.md`, `.claude/` rules, the profile, a skill, an agent file, `slots.md`, a rule doc, the user's global rules) with one home per rule, no clash, and its review |
| retro | Review the problems logged from a project's sessions and fix the rules behind them; take reports of Claude app quirks and the rule-text findings of the docs run (its section «Findings from the docs run») |
| find-practice | Find useful practice for a project in outside sources by a script and bring the owner a rare checked find: turn it on, keep its sources and questions, handle a find (its section «The Lead's part») |
| paid-api | Make every paid Claude API call through one logged command, tell the credit left, say whether to advise paying for work from the weekly limit or from the API, state a session's share of the weekly limit, and tell the limit's size in units on a given day |
| sandbox-start | Start the project's fixed design sandbox copy (its app on a copy of the owner's data) for a «Design:» session |
| sandbox-stop | Stop what sandbox-start started, at the end of a «Design:» session or before its handoff |
| sandbox-reset | Bring the sandbox copy up to main and give it a fresh copy of the owner's data, with the app states it needs |
| sandbox-link | Print the one fixed link the owner opens the sandbox page with on his phone |
| watcher | Keep the owner's sessions and servers running: start and restart leads, wake sessions, log the servers |
| pc-memory | Decide who gets the PC's memory: start a session or a heavy program now, or keep it in one queue |

An extension's table may carry two more columns, `| Slot | Skill | Command | Data |`: the plugin-relative script that
runs its command for that slot in backticks, and the folder name of its state under `~/.claude/`, each `-` when none
(a row may then have Skill `-`). dev-kit's scripts find the plugin, its command and its data by slot through
`scripts/slot_plugin.py`.

`run-app` and `stop-app` may each hold several rows in the profile, one command in backticks per row, both written
in start order. `dev-kit-app start` runs the run-app rows in order and stops at the first failure; `dev-kit-app stop`
runs the stop-app rows in reverse and goes on after a failure; `dev-kit-app list` shows both. A project that fills
run-app with a skill or prose follows it by hand, and its teardown too. What a command may stop - the owner's own
processes, a service another launcher started - is decided by the project's helpers, never by the plugin. Every
skill that ran run-app runs stop-app when the owner says the work is done, or before a handoff or the end of the session, so the next session can start.
Only one worktree at a time runs the app: `dev-kit-app start` waits in a queue (up to 15 minutes) while another worktree holds it, so run it in the background (it costs nothing while waiting and avoids the shell tool's 2-minute limit); on a queue timeout (exit 3) report yourself stuck, naming the holder. `dev-kit-app stop` from a worktree that does not hold the app stops nothing, and a linked worktree stops nothing while no worktree holds it. While the owner's work on the change continues, the app and its test data keep running between replies and checks, a failed check included; the end of a reply or of one check is not "done".

## Screen parts by rank

Every show-idea or check-look step that draws or judges a look, whatever its brief narrows, first names the parts
of each screen and of each component on it (a card, a list item, a dialog, a form). It ranks them: main, secondary,
supplement. A supplement (a detail, a source quote, a note needed only sometimes) stays inside its component, never
outside it. Inside, it is set visibly apart from the main part by its own section, a divider or a clear gap;
its own fold line or caption alone is no such mark. It is
folded by default when it is needed only sometimes. A check names as a defect a supplement drawn flush with the main
part, or open by default with no reason. Why: a fact card showed its folded details right under the main statement
with nothing between them, and the designer missed it in several runs.
