---
name: retro
description: Use when a background session named «Retro: <project>» starts (the project's Lead starts it with `rules-kit start`, which runs "/rules-kit:retro") to review the problems logged from this project's sessions, fix the rules behind them through an approver and a replay, check earlier fixes and revert the ones that did not work, and merge repeats in old rule text, all with no owner ask; or, started with the argument `news`, to bring the official Claude news into the Claude facts file. Also for a project lead at its start and on a `retro due` line («The Lead's part»).
---

# Retro of session problems

The session runs in the background with no owner, in the main checkout of one project with a lead. It asks the owner
nothing and never uses `AskUserQuestion`: an approver agent and a replay on past sessions replace his yes, and the Lead shows what it did
on the owner's ask (`rules-kit list`). It sends its Lead, `L: <project>`, one message at the end:
`ГОТОВО` through the mailbox (dev-kit's `messages.md`, «How it is sent»), plus any message the owner asks for if he writes in its chat (that file, "On the
owner's ask"). Its chat is in English until the owner types there himself (that file, "The chat of a session that works
alone"). Every `rules-kit` command runs in the Bash tool (in PowerShell it prints
nothing); where Bash cannot run it, use `python -X utf8 <this plugin>/scripts/retro.py` with the same arguments. The
folders, the commands and the item lines: the docstrings of `scripts/retro.py` and `scripts/fixes.py`.

This session is a helper session the owner is not in, so `rules-kit start` starts it on Sonnet; the approver of step 4 runs on
Opus, another model than the one that wrote the fix.

Three kinds of work, each started only when it is needed (when: the docstring of `scripts/retro_due.py`):
- the daily read, by a script with no session (`scripts/retro_daily.py`): the owner's messages, the cause of each new
  finding, the script's verdicts on other sessions' edits. This session never runs it;
- a fixing run: steps 1-6 without the parts marked «Weekly reading»;
- the weekly reading: those parts, inside a fixing run or in a run of its own. The first line of `rules-kit messages` says whether
  this run does it (`weekly reading: yes`); a run started only for it still fixes only what step 3 says to fix now.
With the argument `news` this session does only "The news run" below. Why: most of the cost was runs with little to fix
(`docs/features/fix-agent-problems-in-the-retro.md` of the plugin repo).

Spend cap: before step 1 and before each fix run `rules-kit budget --session-id <this session's id>` (env
`CLAUDE_CODE_SESSION_ID`); on `over` or `unknown` (the paid-api slot's plugin missing or failing: the command fails closed and exits 1
for both) go to step 6 at once and leave the rest for the next run.

Worktree: at the start of any run that has a fix, a revert or a revert request (`items` lists them), call
`EnterWorktree` (name `retro-<YYYY-MM-DD>`) before the first edit or revert: writes into the main checkout are blocked,
and `rules-kit revert` refuses to run in a main checkout. Only the owner's global folder is edited and reverted in place.

dev-kit names this skill only as the `retro` slot's skill (`slots.md` of this plugin). The way to report a Claude app
quirk that `dev-kit`'s `claude-facts.md` asks for: `rules-kit add --project ClaudeDevKit --text "claude app: <app>:
<what happened>; workaround: <what you did>"` (in Bash; where `rules-kit` is not found, `python -X utf8 <this
plugin>/scripts/retro.py` with the same arguments).

Process notes: the user's global rules ask every session to append one line per owner correction or wrong order of
steps to "the user's process notes file"; that file is `~/.claude/rules-kit/notes.md` (line format: the user's global
process-mistakes rule). The retro reads it together with the scan's findings (`scripts/retro.py`).

## Scope

The retro catches every problem of agent work in this project, and only that. It checks every interaction that spends
tokens, with no exceptions: messages between sessions, progress reports and the wakes they cause included. Estimates
of task time count too: `estimate_misses` of the records store (dev-kit `records.md`) lists each task whose estimate
missed its real active time by 2 times or more; such a miss is a finding on the estimate rules. The findings of «Retro:» and «Docs:»
sessions go to the rules-kit and dev-kit sets (reviewed by ClaudeDevKit), read by the next run, never by their own:
- A cause in the files of a rule set this project reviews (`rules-kit items` lists them) is fixed here.
- A bug in the project's code (a flaky test, a crash) is recorded as a defect where the project's
  `dev-kit:documentation` says ("Where things go"), with the mark `(retro)` after its text: a Lead holds such a defect near
  the weekly limit; the item gets `status: handed`.
- A cause in a set another project reviews (`reviewed by` in its `rules-subscription.md`) is moved there with
  `rules-kit add --set <set> --text "<item line>" --from <project>`; the item gets `status: handed`.
- A file with a special editor (`special editor` in the subscription) is never edited here: its findings go to it.

Spend findings (`long session`, `opus coder`, token spend and waste, `rework`, `model mismatch`, `cheap step redone`,
`duplicate work`) are ordinary items, with the numbers as evidence. When they show that runs of `dev-kit:investigator`,
`dev-kit:reviewer` or `rules-kit:rule-reviewer` led to rework, the fix is that agent file's `model:` / `effort:` lines
back to Sonnet high. Why: owner, 2026-11-27 (`docs/features/catch-wasted-work.md` of the plugin repo).

Other record kinds:
- `owner correction`, `needless message` and `session without result` are ordinary items. A `needless message` whose detail
  says `unclear order`, `missing fact` or `reversed order` is a badly given order (to a session or to a helper): look for
  the rule that let the sender give it so; `misread report`: for the rule on taking a helper's report. A `needless
  action` or `costly action` is automatic work: look for the rule, timer or hook that starts it. What a script or a flag could have
  done with no model (a mechanical ping, a `needless action`) is fixed by a `task:` line, like `ignored rule`.
- `spend sign`: find one concrete saving on the biggest consumer it names and test it with the existing two-variant
  experiments (`<spend> experiment`, below), never by a plain rule edit.
- `weak code spot`: no rule fix; a `task:` line for the closing `ГОТОВО` (the Lead starts a Manager for it), then
  `rules-kit mark --item <key> --status handed --note "<task>"`.
Why: owner, 2026-11-29 (`docs/features/fix-agent-problems-in-the-retro.md` of the plugin repo).

There are no out-of-turn runs: a critical line is the Lead's (`rules-kit due`: `critical`). A critical line this run
finds still waiting (`experiment alarm`, `move refusal`, a token line marked critical, or a line of a `...-critical.md` file) is done first, then the rest
as usual (`<spend>` is the name of the plugin that fills the paid-api slot: its agents' prefix and its command):
- `experiment alarm`: one `<spend>:run-reader` (model haiku) gets the packet path the line names as its whole brief.
  `obvious: <why>` -> `<spend> experiment stop --type <type> --variant <variant> --reason "<why>"` the same day, then an
  item `experiment-<type>-<variant>` marked `rules-kit mark --item <key> --status no-fix --note "Експеримент: <variant>
  зупинено, <why>"`; `unclear` -> no item, the count goes on to 10 runs per variant.
- `experiment result` (10 runs per variant): the variant with fewer units per run wins unless its signs per run are
  higher; `<spend> experiment decide --type <type> --variant <winner> --reason "<numbers>"`, then the agent file's
  `model:` / `effort:` lines get the winner as a fix through step 4 (a Manager variant: the Lead's start command).
- `move refusal`: the reviewer of step 1 says whether the reason was critical (work or a decision the handoff could not
  carry); a reason that was not is an item for the rule that let the session refuse.
Why: owner, 2026-11-27 (`docs/features/catch-wasted-work.md` of the plugin repo).

## 1. Check every finding

First the store of records (`records.md` of the dev-kit plugin) counts the problem points by kind, place and cause, for this
project (the main repository's folder name), in other sessions or on other days:

    dev-kit-records sql "SELECT kind, place_kind, place, COALESCE(cause, '') AS cause, COUNT(*) AS n,
      COUNT(DISTINCT session_id) AS sessions, COUNT(DISTINCT substr(ts, 1, 10)) AS days FROM problems
      WHERE project = '<project>' AND status IN ('new', 'known') GROUP BY kind, place_kind, place, COALESCE(cause, '')
      HAVING sessions > 1 OR days > 1 ORDER BY n DESC"

Only these repeats go to the reviewer below as
patterns to find the cause of, beside the new findings; a single point is never taken for a pattern. `dev-kit-records sql`
is also how any other count, session or spend is looked up in this run. Without the store (the command is not found or
refuses) go on with the findings alone and note it in the closing `ГОТОВО`.

Run `rules-kit messages --project .`: it writes the messages between sessions added since the last run into batch files, all of them, and the owner's messages the daily
read could not read (mostly none). In a weekly reading it adds a capped sample of the talks of sessions with their helpers
(sent-back ones and random ones); then also run `rules-kit auto-picks --project .`: it prints each kind of work no
message of the owner opened with its count and cost, and writes a few random actions of each into one more batch. For
each batch path they print, one `rules-kit:message-reader` gets that path as its whole brief (model haiku for an owner
batch, opus for any other); every batch is read, none skipped. Why the random ones: looking only where a sign shows
misses every loss that gave no sign. Put all their answer lines into one file and run `rules-kit message-finds --project
. --file <that file>`; it records each find and prints a packet path per find. One `rules-kit:part-reader` (model haiku) gets up to 5 of these
paths, one per line, as its whole brief. Each answer `<set> | <file>:<line> | <why>` is recorded with `rules-kit add --set <set> --text "part
reader: <file>:<line> | <why> | <session and part from the printed line>" --packet <packet path>`; `not a rule` is
dropped.

Weekly reading: `rules-kit talk-scores --project .` scores each conversation by the levels the daily read kept, keeps the history and prints at most one `pick` per session kind (the lowest score). For each pick one
`rules-kit:talk-reader` (model sonnet) gets the packet path as its whole brief; each `missed` or `improve` line it
returns is recorded with `rules-kit add --set <set> --text "talk reader: <what> | <file>:<line> | <ref> | <why>"
--packet <packet path>`; a `fix held` or `fix broken` line is a `check` verdict (`worked` or `did not work`) for its
item key in step 3. Its
items are never urgent: a change needs the same rule line behind a loss in a second conversation (another pick, or a
`message-finds` find of any conversation). The `average` lines go into the closing `ГОТОВО`. Why: the
retro improves what exists, with no invented improvements where nothing was lost. Why: the owner's own messages show most problems, sessions write to each other more than needed,
and missing nothing matters more (`docs/features/fix-agent-problems-in-the-retro.md` of the plugin repo).

Weekly reading, whole sessions: `rules-kit pick --project .` picks 3 sessions for each of four kinds, two by a cheap count among
those with many owner messages or a high spend, and one calm session at random (`ask`:
needless questions or decisions taken alone; `write`: too much text, or a table, list or picture would read better;
`misread`: misread the owner or a fact stated unchecked; `work`: a helper or session where a script would do), plus
every part where a rule was edited in its own session, under a token cap it keeps itself. For each packet it prints,
one `rules-kit:talk-reader` (model sonnet) gets that path as its whole brief; its lines are recorded as above, always
with `--packet <that packet>`, and go the usual way (item, a fix through the gates of step 4). On `pick: not this
run` there is nothing to read. Then `rules-kit deep-cost --project .`: the standing check whether this analysis pays
off against its cost. When its findings that landed do not justify the cost over the last runs, run it rarer with
`rules-kit deep-cost --project . --every <N> --why "<the numbers in plain words>" --saves <pct>` (and the other texts of a
change, `rules-kit:edit-rules` step 7); that line is a change of the report; run it more often again the same way when a rarer run misses what pays.

Weekly reading, spend outside the talks with the owner (wakes, hooks' per-turn context, context moves, «Retro:» and «Docs:» sessions, paid
API calls): `rules-kit spend-table --project .`. Two things go to the reviewer below, which looks for one saving in
each: its `top` consumer and the largest cause of its line `без повідомлення власника`; a saving becomes an item like a `spend sign`. What
runs with no message of the owner gets more attention, since he does not see it: an `automatic session move`
sign is worked before the other spend signs.

Weekly reading: `rules-kit parts --project .`; its packets are read and recorded like those of `message-finds`.

In every run then `rules-kit sweep --project .` (a check item for each rule commit made since the last review
that has none, step 3), `rules-kit items` (it also expires one-offs, lists revert requests and marks `possible breakage`; the end `| cause: <key>` of a line is the daily read's guess, an item's key
or a new one), `rules-kit link --project . --flag` (links each handed item to the commits on main whose `Retro-Item: <set>/<key>`
trailer names it, lists `stale handed` items with no build after 7 days, each once: they go into the closing
`ГОТОВО` as `unbuilt: <set>/<key> | <task>` lines, and stores the bugs found in accepted tasks) and `rules-kit check` (the fixed items, whether each reached main, the sessions started after that; of the edits other sessions made only those whose recorded problem came back and, in a weekly
reading, 10 random ones with no recorded problem: the script closes the others itself, `scripts/retro_checks.py`; and per item `returns:`, the problems of its kind and place after the fix, and `figure:`, problems and
cost per session before and after the fix, judged from 10 sessions, with a `quality:` line of the same sessions (failed
test runs, owner corrections, bugs after acceptance) where the store has these signs; a `worked` item whose problem came back since that
verdict is listed again with a `returned after worked:` line and gets a new verdict like a fixed one).

One `rules-kit:rule-reviewer` (model sonnet) checks the new findings and the `check` output; brief it to stop and report after 30
minutes. Give it both outputs, the transcripts folder (`~/.claude/projects/<project folder>/`, a session's file is
`<id>.jsonl`, the 8 hex characters in brackets after a title start the id, subagent files are in
`<id>/subagents/`), this project's main checkout, the plugin folder and the owner's global rules folder. Per finding:
- noise, already fixed (with the `file:line` of the fix) or real, with the transcript lines it read (a watcher an
  older lead re-armed by design, an expected failed test, an owner who was away, are noise);
- the cause key: the line's `| cause:` key when it is right, an existing key when the cause is the same, else a new short kebab-case key;
- the cause kind: `no rule`, `ignored rule` (with the rule's `file:line`), `one-off`, `code bug`, `sign-gap` or
  `other set`;
- the fix: one plain line, the exact edit with `file:line`, steps 1-2 of `rules-kit:edit-rules` done on it, and what
  it removes or merges so the rules do not grow; for `ignored rule` another means (a hook, a check, a script);
- urgent or not: lost work, a critical token problem, blocked work, or one cause repeated the same day;
- per item of `check`: `worked`, `did not work`, `not met yet` or `needless` (its situation never met in a month since it landed, or it repeats another rule, with that rule's `file:line`), from the listed sessions only; for an
  edit of the global or a plugin set, also whether it clashes with this project's own rules (a clash is a new
  finding); per
  `possible breakage: <key>` line: whether fix `<key>` caused it.

A line it marks unsure goes to a second reviewer before it counts.

Weekly reading, repeats in old rules, also in a run with no findings: after a `budget` that is `under`, run `rules-kit rule-files
--project .`: the few rule files no run has searched for the longest. One `rules-kit:rule-reviewer` (model sonnet)
(stop and report after 30 minutes) gets those paths, the roots of the other sets (`rules-kit sets`) and steps 1-2 of
`rules-kit:edit-rules`. For each rule in the files it searches the whole rule set for the same instruction written
again and for a rule that disagrees with it, and returns per find both places with `file:line`, which one is the home
(step 2 "Home", "Readers"), every detail only one of them holds (of two that disagree: also which side is wrong), who
reads the other place, and, for two that disagree, the text that shows which side is right, or `side unknown`. A short
hint that points to the home is no repeat. Each find is recorded with `rules-kit docs-finding --repeat --project .
--file <the file that loses its copy> --passage "<short passage>" --change "<the home, the details it takes over, the
link line that stays>"` (no `--key`; `known:` means it was settled or rejected before: leave it). `side unknown` is
never guessed: no item, one `question:` line of the closing `ГОТОВО`. Then `rules-kit rule-files --project . --checked
<each file the reviewer finished>`, so the next run takes others.

## 2. Write the items

One file per cause, `items/<cause key>.md` of the set that owns the file at fault (the path `items` prints; a cause
that names no file of a set goes to the project's own set); a known key adds a `seen:` line instead:

    # <plain name of the problem in Ukrainian, at most 6 words; the done list quotes it>
    - status: waiting | fixed | worked | reverted | second-try | parked | expired | rejected | handed | no-fix | settled | closed-unchecked
    - kind: <cause kind>
    - from: <project the finding came from>
    - seen: <YYYY-MM-DD> | <session title (id8)> | <the finding line, its part and lines kept>
    - points: <kind and place in the store, when the cause came from repeats there>
    <the cause and the planned fix with `file:line`, two lines>

The owner reads the title in the retro report (`rules-kit report`): roles are named Lead, Manager, помічник or кодер,
with no English words or tool names («Кодер не запускає тести», not «coder skips run-tests»). Each run re-titles every
open item (waiting, second-try, handed or fixed) of its sets whose title breaks this. Why:
titles with English words and tool names were unreadable to the owner (owner, 2026-12-06; `docs/features/fix-agent-problems-in-the-retro.md`).

The `fix:`, `revert:` and `mark:` lines are written only by `rules-kit fixed`, `revert` and `mark`. A recurrence
counts separate sessions or days: a lead and its own subagents are one session. When an item's cause is known and when its
status changes, each of its points in the store gets `dev-kit-records problem-update --key <key> --cause <cause key> --fix
<short> --status known|fixed|not_a_problem --item <item file>` (the `key` column of `problems`): `known` while the item is
waiting, handed or reverted, `fixed` for fixed, worked and settled, `not_a_problem` for noise, expired, rejected and no-fix.

## 3. Decide each item

- Already fixed: no item. Noise: when no item has the line's cause key, one with that key and `status: no-fix`, so that
  the next line of that cause starts no run; an item that has the key keeps its status, and a line with no cause gets no item. `code bug` and `other set`: as "Scope" says.
- An item of kind `docs run` (a rule-text finding of the weekly docs run, `rules-kit docs-finding`; `items` lists them
  first): fix it in this run through step 4 with no repeat needed and outside the weekly cap; its reviewer line only
  confirms the passage still reads so. Why: the problem is plain in the text
  (`docs/features/fix-agent-problems-in-the-retro.md` of the plugin repo).
- An item of kind `repeat` (a rule written twice or two that disagree, found in step 1 or by the docs run; `items`
  lists them last): fix it in this run through step 4, with no repeat sighting needed and outside the weekly cap. One
  the docs run handed over first gets the same `rules-kit:rule-reviewer` look as a find of step 1 (home, details,
  readers); `side unknown` there -> `rules-kit mark --item <key> --status no-fix --note "side unknown"` and the
  `question:` line. A home in a set this project does not review: fix the copy only when that home already holds every
  detail, else the item is handed over as "Scope" says (`handed`). A home and a copy in two repositories (the global
  folder and a plugin): two commits, the home first; `fixed` records the copy's. Its fix becomes `settled` and its
  effect is never checked later. Why: nothing new is asked of the agents, so there is no effect to follow.
- `one-off`, or a first sighting that is not urgent: `status: waiting`; it expires by itself after 14 days.
- Seen in a second session or on a second day, or urgent: fix it now (step 4), while `items` shows fewer than 5
  landed fixes for its set this week; an urgent one also over the cap. Take them in the order `items` lists them:
  costliest first, by the share of the weekly limit behind their sightings (owner, 2026-11-27, `docs/features/catch-wasted-work.md`
  of the plugin repo).
- `ignored rule`: its fix is a hook, script or check, never a new wording: a `task: <what to build and why> (item
  <set>/<key>)` line for
  the closing `ГОТОВО`, then `rules-kit mark --item <key> --status handed --note "<task>"`.
- `sign-gap`: the fix is a new row in that set's Signs table, through step 4 like any fix (`fixed --sign`).
- `check` verdicts: `worked` -> `rules-kit mark --item <key> --status worked`; `did not work`, a breakage the
  reviewer lays to that fix, or a `figure:` line `not better` (also `not better (worse: <signs>)`: only the quality got worse) -> step 5; `not met yet` changes nothing. `worked`
  is never marked over a `figure:` `not better` or `not met yet`; returns after the fix count against it.
  Why: the retro could not tell whether its changes helped (`docs/features/retro-finds-patterns.md`).
- `figure:` `better, but the cost per session rose: check by hand`: this session decides in the same run, never the owner.
  It compares in some sessions of `check`'s list and of its `before sessions:` line whether the work the change touched
  itself grew (more calls, turns or helper runs of that work), or the change was meant to save: yes -> `not better`, step 5;
  no -> the figure counts as `better` and the reviewer's verdict stands.
  `nothing to compare` (no problem on either side): the figure says nothing, the reviewer's verdict alone decides, never a
  revert for the figure. Why: the cost is that of whole sessions, and good fixes were read as failed.
- The report's texts, once the verdicts are marked: `rules-kit report --project . --days 8 --out <scratch file>.html`
  (never without `--days`: that moves the window of the Lead's report) shows the changes the next report lists. Each
  one with a missing text, or one that breaks "The texts of a change" in `rules-kit:edit-rules` step 7, is filled or
  rewritten with `rules-kit describe --item <key> --set <set> [--at <its time>]` and the same options, from the item
  (found by the change's text in the item files), its commit and the session of the case. Why: sessions write these
  texts in inner words, and the owner could not tell what the problem was.
  A listed change of another session whose case shows the owner raised it himself and said yes to it there gets
  `rules-kit describe ... --asked`, which takes it out of the report. Why: he already knows a change he asked for.
- A revert request `items` lists -> step 5 at once, with no check.
- Every rule edit is checked, not only the retro's own (but not a `repeat` fix, above): a session's edit already has
  an `edit-<date>-<hash>` item (`rules-kit:edit-rules` writes it); `rules-kit sweep` of step 1 gives each other commit
  to this project's sets since the last review a `check-<hash>` item. The check reads later sessions for them the same
  way (an edit of the global or a plugin set in every project's sessions); their `did not work` becomes a new finding,
  never a revert of another session's work. They do not count to the weekly cap of landed fixes. The script alone closes an
  edit recorded with the problem it answers as `worked` (never in the report), and one with none as `closed-unchecked`, an honest
  «nobody checked it», unless the weekly draw gave it to the reviewer. Why: silence proves nothing about an edit with no
  problem to look for.
- `needless` (the edit's situation never met in a month, or it repeats another rule): `rules-kit mark --item <key>
  --status needless --note "<why>"`; one `rules-kit:approver` (model opus) gets the item, that reason and the diff
  `rules-kit revert --item <key> --dry-run` prints (no replay: a rule never met has no problem part). `reject: <why>`
  -> `rules-kit mark --item <key> --status worked --note "<why>"`. On approve, in the worktree (the global set: in
  its folder) `rules-kit revert --item <key> --change "Прибрано зайве правило: <що>" --why "<why>"` (and the other texts of `rules-kit:edit-rules` step 7); it restores only
  that edit's rule files, and the item keeps `needless`, with no second try.

## 4. Fix through the gates

Work in the worktree of "Worktree" above. A fix of the owner's global set is made in that folder instead
(`C:/Users/korov/.claude/`, its own git repo, edited in place): before the edit run `rules-kit global check --file
<each file>`; on exit 1 a file has uncommitted changes (the owner's own edit), so do not touch it: skip the fix and
say it in the closing `ГОТОВО` (`global file <file> has uncommitted changes, fix skipped`). Only a file the set's
«May change itself» table lists is edited here; for any other file (rules-kit's own approver and replayer are not
listed: the gates cannot edit themselves) write a `task:` line for the closing `ГОТОВО` and
`rules-kit mark --item <key> --status handed --note "<task>"`.

Self-fix limits: a fix of the retro's own skill or its reader and reviewer agents is a self-fix. Before its edit run
`rules-kit self-check --item <key> --file <each file>`: exit 3 (another self-fix landed in the last 7 days, an earlier
one on the same file has no verdict yet, or a gate file) means no edit; leave the item `waiting` and name the reason in
the closing `ГОТОВО`. `rules-kit fixed` refuses the same (exit 3) as a backstop: then drop that commit (`git reset
--hard HEAD~1` in the worktree) and do the same. A new problem of the retro that a reviewer lays to
its own earlier self-fix is not fixed: it is a `question:` line of the closing `ГОТОВО`. Exempt: an owner-pointed item
(its finding came from an owner message of level `high` or `medium` in a message reader's answer, a talk reader's
line on such a message, or the corrections log); write `- owner-pointed: yes` under its `kind:` line (`add --owner-pointed` marks the finding line).
Why: no cascade of the retro fixing itself (`docs/features/fix-agent-problems-in-the-retro.md` of the plugin repo).

Each fix, one at a time:
1. Edit through `rules-kit:edit-rules` steps 4-5 (a `repeat`: the home first takes over every detail only the copy
   had, but not the side the text shows to be wrong; then the copy becomes one line that names the home and what is
   there; the reviewer did steps 1-2; steps 3 and 6 are replaced by the gates below): the smallest edit, removing or
   merging what the reviewer named.
2. Approve: one `rules-kit:approver` (model opus) gets the item file, the diff (`git diff`), the set's
   `rules-subscription.md` and the read set. `reject: <why>` -> undo the edit (`git checkout -- <files>`; for the global
   set `rules-kit global restore --file <each file>`, which restores only those files) and
   `rules-kit mark --item <key> --status rejected --note "<why>"`.
3. Replay: `rules-kit replay --item <key> --file <each edited file>`; one `rules-kit:replayer` (model sonnet) per
   printed packet gets the old and the new rule text, the packet path and its role. It lands only when every problem
   part answers `covers` and no good part `breaks`; no problem part found, or any other answer -> undo and mark
   `rejected` as above. A `docs run` item has no problem part (`docs run: good parts only`): it lands when no good
   part `breaks`. A `repeat` item has no replay: the approver is its one check.
4. Commit it alone (`retro-fix: <set> <key>`), so a revert is one `git revert`; in the global folder `rules-kit global
   commit --file <each file> --message "retro-fix: global <key>"` (it commits only those files and prints the hash);
   then `rules-kit fixed --item <key> --commit <hash> --what "<what it removed or merged>"`
   with the texts of the change (`rules-kit:edit-rules` step 7), `--saves <estimated % of the weekly limit saved a week,
   from the token counts behind its sightings>` when it saves, and `--visible` when it changes what the owner sees or
   does (add `--sign` for a Signs row).
   A change is interesting, and alone is listed and offered, when it is `--visible` or saves at least 3%; a wording
   tweak gets neither.

After the last fix, each changed plugin gets one version bump (`.claude-plugin/plugin.json`) with a routine release
mark in its own `releases.json` (the format of `plugins/dev-kit/releases.json`; create the file when missing), in one
commit. A project set lands by its lead's merge; the global set's commits stay in its folder, with no push.

## The news run

Only in the project that reviews the Claude facts file (ClaudeDevKit), in a session started with the argument `news`. No other step of
this skill runs, save the closing `ГОТОВО` of step 6 (no `rules-kit done`). First the check of "Spend cap": on `over` or `unknown` only the
`ГОТОВО`, the lines wait for the next day. Then `EnterWorktree` (name `retro-news-<YYYY-MM-DD>`: a fixing run may work beside it).

`rules-kit facts --project .` prints the lines about the Claude app and the official Claude news. One `dev-kit:facts-keeper` (model
sonnet) gets its `claude app` and `owner check` lines as candidates and writes `plugins/dev-kit/claude-facts.md` in the worktree; its
brief also says "re-check", with `claude --version`, when a line reads `updated <old> -> <new>` or `weekly re-check due`, or the
file's `Last re-check:` line is `none yet`. Its edits are one commit and need no bump. The owner-only questions it returns are not
asked: they replace the body of `items/claude-facts-owner-check.md`, then `rules-kit mark --item claude-facts-owner-check --status
parked --note "owner-only questions of the facts keeper"` (the note is the reason the done list shows).

A `claude app | news <source>: <N> new line(s) in <file>` line (the scan's daily check of the official Claude news
sources, `scripts/claude_news.py`) gives the facts keeper that file, never the whole page, as news candidates. Before
the facts commit, `rules-kit news-copies --into <worktree>` and `git add docs/claude-news`; the commit
message names each source page (the `Source:` line of each news file). For each entry the keeper returns as changed,
Grep its title over the plugins and the repositories of the projects this retro serves; each place found is added
with `rules-kit add --set <its set> --text "facts changed: <title>: <file:line>"`: a finding of the next fixing run, which
decides alone whether the rule needs a change. When the keeper returns `big update: <line>` (a new model, or a
feature that changes how the owner or the agents work), this session sends its Lead one `ПУШ` per big update with
that line in plain Ukrainian, under 200 characters (`messages.md` of dev-kit), except for a temporary benefit that
`rules-kit benefits` lists: it has its own push. Why the Lead: a push from a background session is
refused (`plugins/dev-kit/claude-facts.md`, "A push from a fresh session is refused").

After the commit, or when the keeper changed nothing, `rules-kit facts --project . --done`, then the `ГОТОВО`. Why a run of its own: the news are promised within a day
(`docs/features/claude-updates-news.md` of the plugin repo), a fixing run starts at most once in 3 days.

## 5. Revert and the second try

`rules-kit revert --item <key>` in the worktree (for the global set it reverts in that folder; in a main checkout it
refuses). Status `reverted` (a `repeat`: `rejected`, with no second try):
one second try by other means, through step 4 again when it is rule text; a hook, script or check becomes a `task:`
line for the closing `ГОТОВО` and `rules-kit mark --item <key> --status second-try --note "<task>"`. A handed item
(its fix was built by a Manager) is never reverted here: its revert is a `task: revert <commit> (revert of <set>/<key>)`
line (no `(item ...)` tag, so the revert is never linked as a fix), with no owner ask, then `rules-kit mark --item <key>
--status reverted --note "<task>"`; the second try and the park below go as for any reverted item. When the second
try fails too, `revert` parks a rule-text item itself; a handed one gets `rules-kit mark --item <key> --status
parked --note "<the actual reason>"`. A park after two failed tries leaves the Lead a question (`rules-kit due`:
`question`), which it asks the owner; this session still asks nothing. Other parked items are shown by the Lead (`rules-kit list`) with their
reason and never asked.

## 6. Close

Run `rules-kit done --branch <branch>` (plain `rules-kit done` when nothing was committed; it also stamps the weekly reading this run did): the weekly docs session
waits for that branch's merge. Then send the Lead one `ГОТОВО` in 3 lines: state, result (fixes landed, reverted, parked),
what is needed (merge branch `<branch>`, the `task:` lines, `unbuilt:` lines, `question:` lines, or nothing); the result line also carries the count line `messages` printed and, after a weekly reading, its line of helper talks and, on the same line, each
kind of automatic work with its count and share of the limit. A decision the run needs (whether to start or merge something included) is
a `question: <topic>: <what happened>. <yes/no question>` line there, never a question in its own chat: its last
turn is that `ГОТОВО`. The session then waits; the Lead closes it
(`claude stop`). Why: owner, 2026-11-29 (`docs/features/fix-agent-problems-in-the-retro.md` of the plugin repo): a retro session nobody closed hung.

Why: the retro fixes each project's problems in its own context, only causes that recur
(`docs/features/fix-agent-problems-in-the-retro.md` of the plugin repo). The owner's yes would be given unread, so the
retro asks the owner nothing; an approver on another model, a replay on past sessions and a revert of what did not work replace
his yes, and everything it did is a passive list (`rules-kit list`) the Lead shows on the owner's ask.

## Findings from the docs run

The weekly docs run hands each finding that would change rule text here, with `rules-kit docs-finding --project
<root> --file <file> --passage "<short passage>" --change "<proposed change>" --key <its own item key>`, with `--repeat` for a rule written in two homes or two rules that disagree: `docs item:`
or `known:` means the retro has it; `no set:` or exit 2 (no retro in the project) means the run keeps its own docs
item.

## The Lead's part

A project lead (`dev-kit:project-lead`) follows this section; the Lead's skill names no add-on and points here as "the
retro slot's skill". Every project with a lead has its own retro; no Lead runs a scan. rules-kit hooks only log each
ending session's problems; the Lead starts and closes the retro on the `retro due` lines (event lines of
`dev-kit:project-lead`, "Wake-up", or the start check below; the reasons: the docstring of `scripts/retro_due.py`).
The retro session fixes, checks and reverts rules by itself and asks the owner nothing. No retro runs out of turn, and no fixing run or weekly reading sooner than 3 days after the last one, save for the owner's «поверни». Both retro commands (`rules-kit due` and `rules-kit start`) run in the background, so the owner can write to the Lead
meanwhile. Why: foreground runs took up to 16 minutes and held the owner's
messages.

Start check: at every start, a restart included, the Lead also runs `rules-kit due --project <root> --run-signals` in the background (it
rewrites the flag file `<rules-kit dir>/due/<project folder>.json`), since a `retro due` line sent to a stopped Lead is
lost; it acts on each line it prints as on that event line, and after a `critical`, `report` or `question` line runs
`rules-kit due --project <root> --mark <reason>` itself.

- `retro due: retro`: the Lead runs `rules-kit start --project <root>` in the background (it checks the docs gate and a running retro
  itself; a `not started: <why>` line needs nothing more; before it, also with no `ЛІМІТ` line seen, the Lead reads the
  weekly limit hold of a retro run in `limits.md` of `dev-kit:project-lead`). It starts the background session `Retro: <repo folder>`.
- `retro due: news`: the Lead runs `rules-kit start --project <root> --news` in the background (near the weekly limit held like a
  retro run). It starts the small session `Retro: news <repo folder>`; its `ГОТОВО` and `ПУШ` are handled like any retro session's.
- `ГОТОВО` from `Retro: <project>`: the Lead merges its branch as in `dev-kit:project-lead`, "Acceptance and merge",
  with no «Approved design» check, then closes the session with `claude stop <id>` (its id from `claude agents --json`
  by its name); with nothing to merge, the Lead only closes it. After the close it removes the session's worktree and the branch its
  `ГОТОВО` named, as in that section, when the branch holds no unmerged commit. Each `task:` line in it (a hook, script or check the
  retro does not build itself; it ends with `(item <set>/<key>)`, which the Manager's first prompt passes on for
  `rules-kit change --item` and as a `Retro-Item: <set>/<key>` trailer line in each of its commits, so `rules-kit
  link` ties the build to the item) becomes a Manager started with no owner ask (near the weekly limit: the hold of
  retro work in `limits.md` of `dev-kit:project-lead`); so does each weak code spot it names. Each `unbuilt:` line (a handed task with no build after 7
  days): when no session in `dev-kit-sessions list` runs that task, it is started again as a Manager the same way, once. Each `question:` line goes into the queue under «Питання від
  ретро», as for `retro due: question` below. The Lead shows the owner nothing else about the retro unless he asks
  (on his ask, `rules-kit list` shows what it did).
- `retro due: critical`: a `dev-kit:coder` (opus) takes the critical item first, with the same approver, replay and
  spend cap as a retro fix (step 4 and "Spend cap" above); one that cannot leaves it a record. An item that is big
  (more than one file, or needs a check in a live session) gets a full Manager instead. A critical cause in another
  project's rule set is not fixed here: the scan already routes it to that set's owner project.
- `retro due: question`: a fix failed twice and was parked (step 5 above). The Lead reads the item and puts one yes/no
  question in agent-kit's form into the queue under «Питання від ретро» (`dev-kit:project-lead`, "Owner queue
  and critical items"); the owner sees retro fixes nowhere else.
- `retro due: report` (at most once a week, and only when an interesting change landed since the last offer): the Lead
  runs `rules-kit report --project <root> --out <file in a scratch folder>.html` in the background; its second line
  `offer: ...` is the queue question, asked word for word in agent-kit's form («**Ретро Zhratva за тиждень:** 3
  зміни, ~2% ліміту на тиждень менше. Показати?»). On `offer: none` it asks nothing. On «так» it sends that file with
  `SendUserFile` and `display: render`, with one plain line on what it holds. The owner's «покажи ретро» gets the report even with no
  interesting change. Each project keeps its own report; there is no joint one. Why: the owner wants only what was
  improved, rarely (`docs/features/fix-agent-problems-in-the-retro.md` of the plugin repo).
- The owner's «поверни <що>» about a retro change: the Lead finds its key in `rules-kit list` and runs `rules-kit
  revert-request <key>`; the next retro run reverts it.

Why: the owner's part is kept minimal (`docs/features/fix-agent-problems-in-the-retro.md` of the plugin repo):
the retro asks the owner nothing; an approver agent and a replay on past sessions replace his yes, and every action is
a passive list the Lead shows on the owner's ask. The Lead starts and closes the retro, no weekly retro session,
questions and the weekly report: an old retro session nobody closed hung.
