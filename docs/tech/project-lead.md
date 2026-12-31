# Project lead tools

Code: `plugins/dev-kit/scripts/sessions.py`, `plugins/dev-kit/scripts/migrations.py`, `plugins/rules-kit/scripts/retro.py`,
`plugins/dev-kit/scripts/docs_weekly.py`, `plugins/dev-kit/bin`, `plugins/dev-kit/skills/project-lead`. The rules the owner sees:
[Hand work to the project lead](../features/hand-work-to-the-project-lead.md) and
[Take over a session I started](../features/take-over-a-session-i-started.md); the rules for the Lead itself are in
`plugins/dev-kit/skills/project-lead/SKILL.md`, which holds the rules used on most turns and points to the
other files of its folder for the rare steps (restarts, «Discuss:» and «Interaction:» sessions, pushes, limits,
hard bans, takeovers and others): each is read only when its pointer says, so every Lead message carries less text.

## Sessions: `dev-kit-sessions`

- `others` lists the other live sessions of the repository, one the owner started included, without reading
  code; the `dev-kit:overlap-checker` agent then compares them with the task (who runs it and when: the
  feature, section "No two sessions on the same task").
- `check` is one round of the watch, run by the watcher each minute for each lead: one line per event
  not delivered yet (gone, finished, limited, stale, fill, restart, missed, handoff, held), marks nothing. The watcher sends the
  lines (a `fill` line of a «Discuss:», «Design:» or «Interaction:» session or of a Manager goes to that session instead, a Manager's as the order to save a handoff) to the lead as a cross-session message and, once the message reached the lead, runs `mark` for each
  (`delivered.json`, `limits.json`, `stale.json` or the restart file beside the registry). When the Lead wakes: [Lead keeps running](../features/lead-keeps-running.md),
  section "The Lead wakes only when needed".
- `held` prints the background sessions that stand on Claude Code's permission prompt, with the text of the owner's push; the watcher runs it only while
  the session list shows such a prompt (`Invoke-HeldPush`). What it reads: `plugins/dev-kit/scripts/held_prompt.py`.
- `watch` is the older background watcher, kept for leads on dev-kit before 0.1.78: silent while its sessions
  live, it exits when one ends, writes the line «**Готово:** роботу завершено», stops on the usage limit, or has waited
  a push moment of `scripts/push_schedule.py` since its last reply (the moments: [Push fewer times](../features/fewer-pushes.md)).
- `fill --self` prints the caller's own fill (the lead's custom compact); `handoff save|go|line|request|status|clear` (`line`: a Lead's warning with the size of its context; `save --pause`: the move waits for the
  session's next message, status `paused <file> <age>`)
  keeps the lead's handoff marker that the watcher acts on (`request` is the watcher's ask that reaches the lead
  as `handoff requested: <file>`); `save --session <id>` refuses an id no running session has. `restart request --version V --clean` asks for a move to a clean context (a release marked
  `"clean": true`; the event line ends with ` clean`), and `release` prints a second line `clean` for such a range.
- `unchanged` prints the lead's forced-output line: the waiting line with N and the time of the question window shown
  last (the window itself in full, time now, once 4 or more messages stand after it), else the no-change line with the local time of its last real message (`unchanged_line.py`, shared with the Stop
  hook `lead-reply-form.py`, which checks the line the lead wrote).
- `fill --over-only` prints only the sessions past the fill limit; `size --id ...` prints a session's
  conversation size and window (the watcher's 0.7 push and its size log), and `limit=0.4` for a chat past the plain fill limit whose reload was heavy (`fill_limit`).
- `ended --id <id>` prints `asked` (the talk's one open question is whether it ends), `closed` or `open`, read from the last reply (`compact_talk.ended`). `fill` and `check` name no such
  session as full; the watcher asks it before it delivers a held fill ask and before a 50-minute ask. `handoff ready|stopping` answers `wait 0 ended` for one
  and removes its marker.
- `state` prints each registered session as working, waiting, limited, finished, closed (no process yet, the watcher may respawn it) or gone with the gist of its last reply.
- A record keeps its background job's short id (`job`); `check`, `state` and `watch` move a record whose session id no
  longer finds its job to the id the session list shows for that job, so a moved or refreshed Manager is neither reported
  gone nor left closed (Zhratva, 2026-12-07).
- `answers` prints what the owner wrote in a session after its last SendMessage or `mail send` letter (its last report or
  question), so the lead never asks him what he already answered there.
- `add --owner` registers a session the owner started; `add --task-id --reason` keeps the plan or BACKLOG id and why the session
  was started, `end --outcome accepted|redone|cancelled` records how a Manager's task ended ([store of records](record-store.md)).

Why: the host kills a background watcher after a cap ([Claude facts](../../plugins/dev-kit/claude-facts.md), "The host kills a background Bash run after 2 hours"), and the leads and PC Service were woken only to re-arm
theirs ([measured](../findings/idle-wake-cost.md)); the owner approved on 2026-11-20 that no Claude session keeps a watcher. The
watcher, which runs outside Claude Code, also brings back task sessions that Claude Code closed
([Start leads at logon and heal them](../features/start-leads-at-logon-and-heal-them.md)).

## Mailbox: `dev-kit-sessions mail`

The rules the owner sees: [Messages between sessions through a mailbox](../features/session-mailbox.md). Logic in
`plugins/dev-kit/scripts/session_mailbox.py`; all commands are `dev-kit-sessions [--project P] mail ...`. The state dir
is the project's (`dev_kit_state.project_state_dir`, the same for every worktree of a repo).

- Which project: `mail send` stores the letter in the receiver's project (`receiver_store`: the sender's project when its
  registry has the receiver, else the project of the receiver's folder in the session list), from whatever folder it runs;
  the report clock stays in the sender's. When the receiver's project cannot be told, or two projects have a live session
  of that name, exit 2 and nothing is stored. The other commands without `--project` (`project_of`): `handoff` and `mail`
  take the session's own folder from the session list first, the rest the current repository first. `~/.claude` is a
  repository of its own but never a project: a command that writes state refuses there with exit 1 when the
  session's project is unknown.

- Storage: `<state dir>/mail/<receiver session id>/<letter id>.json`, letter id `<UTC yyyymmddHHMMSS>-<4 hex>`;
  fields `id, sent, from, from_id, to, to_id, kind, text, wait_min (null = until the talk ends, 0 = at once), why`. One file per
  letter, keyed by session id, not name (names repeat across projects and during moves). A read or delivered letter
  moves to `mail/<id>/done/`; done letters older than 14 days are deleted by any `mail` call.
- A `ГОТОВО` of a plain case (`acceptance.reason` finds nothing) is staged by `mail send` in `<state dir>/mail-accept/<letter id>.json`, outside the Lead's
  mailbox. `mail due` (the watcher) starts `mail accept --letter <id>` detached once the sender's turn is over, one per project at a
  time; it merges, closes the session and stores the letter with the result. A staged letter goes to the Lead as it is after 5 minutes with
  no start (also queued behind another run), once the run's `pid` in the staged file is dead, or at once in the full stop and the super saving mode.
  `mail read` and the hook `lead-mail-inject.py` give late ones back too (`acceptance.give_late`), for a time with the watcher down.
- `mail send --to <name> (--text <t> | --text-file <path> | --text -) [--wait <min> --why <reason> | --at-once] [--self <id>]`.
  Sender: `--self` or env CLAUDE_CODE_SESSION_ID, name from `agents_list`. The kind check is shared with the hook
  `message-form.py` (`message_kinds.py`). Mailbox kinds: ГОТОВО, ДО ВІДОМА, ЧЕКАЮ, ПРОДОВЖУЮ, ПРОГРЕС (no wait, held by `due_ids` until another letter comes; a grown ПРОГРЕС comes at once, [Time left on each running task](../features/task-time-left.md)), ПИТАННЯ and ЗАСТРЯГ
  (`--wait` and `--why` required). Exit 0 with the echo `mail sent | to=<name> | id=<letter id> | kind=<KIND> |
  wait=<min or ->` then a line per text line (the readers parse it); exit 2 bad form or receiver not live; exit 3
  «send this with SendMessage: <why>» for a direct kind (ВЛАСНИК ВІДПОВІВ, ДОРУЧЕННЯ, ЗАКРИТО, ВІДПОВІДЬ, ВКАЗІВКА), a
  letter whose text starts `<KIND> терміново - `, a letter that passes the owner's ask (`owner_ask`: the text after
  the kind opens with «На прохання власника:» or says «власник просить передати»; it is a ДОРУЧЕННЯ), or a receiver the
  watcher cannot wake. `--at-once` (a sender whose SendMessage cannot reach the receiver: a scheduled task session)
  lifts all but the last of these refusals and stores the letter with `wait_min` 0. Wakeable
  (`wakeable(name, state_dir)`): a lead title (`session_titles.LEAD_PREFIXES`) or an active non-owner record of the
  registry.
- `mail read [--self <id>]`: the caller's letters whole, oldest first, in the delivery format; moves them to done;
  `no letters` when none.
- `mail talk --id <session id>`: `talk` or `free`. Talk: the owner's last message (not peer, not meta; one queued
  mid-turn counts) is younger than 30 min and has no final reply after it, or the first final reply after it is
  younger than 20 s.
- `mail due` (env DEV_KIT_AGENTS_JSON as for `check`): one JSON line per receiver due now, `{"to", "to_id", "ids",
  "text"}`, and one line `next-due <epoch seconds>` when a letter is still held (the earliest moment a held letter's
  wait runs out or the talk ends). Due: talk free; during a talk every `ГОТОВО`, plus the oldest letter whose wait is
  3 min or less or ran out. Skips a
  receiver that is not live or has a saved or go handoff marker (a paused one does not count: the letter wakes it). A folder whose id is no longer live, while its
  letters name a receiver live under a new id, moves to the new id first (a `/clear` move gives a new id).
- Delivery text: `Mailbox: N letter(s) (read them like messages from those sessions).`, then per letter `<KIND> from
  «<name>» (<HH:MM local>): <text>`; over 1400 characters, per letter `<KIND> from «<name>»: <first 80 chars>... (wait
  <min> min | no wait)` and a last line `Read them whole: dev-kit-sessions mail read`.
- `mail late [--wake-failed <epoch>] [--now <ISO>]`: one JSON line `{"to","to_id","key","text"}` per active registry
  sender whose newest `ГОТОВО` is 5 min old or more and whose reason key changed since `mail-late.json` of the state
  folder. Keys in order: `merged` (the sender's last commit before the letter is on main; recorded, nothing printed), `answered` (the Lead sent it any `ВКАЗІВКА` after the letter; recorded, nothing printed),
  `down` (`--wake-failed`), `owner` (the Lead's running turn answers the owner), `busy` (its turn runs, letter unread),
  `unknown`. `text` is «PC Service, причина затримки злиття - покажи власнику один рядок: » plus the reason line of
  `docs/features/session-mailbox.md`. `mail late-mark --id <sender id> --key <key>` records the key after delivery.
- `mail ids`: every letter id still waiting in the project; `mail done --ids <id,id>`: moves those letters to done.
- The watcher queues one wake item per `mail due` line (Cause `mail`, EventKeys `mail|<letter id>`), runs `mail done`
  on WAKE-TAKEN, sends a queued batch only while this round's `mail due` still lists it, and drops an unsent item
  whose ids `mail ids` no longer lists. Between rounds its 5-second look (`Wait-NextRound`) lists the `mail/<id>/`
  folders (no Python) and starts the round at once when the stored `next-due` passed or a letter file is newer than
  the round's start. A batch with a `ГОТОВО` skips the 120 s wake cooldown. Each round it runs `mail late` per lead
  project and sends each line to that Manager as a wake item (cause `late`), then `mail late-mark`. While `mail talk` says `talk` it also holds its own non-urgent events (finished,
  limited, fill, limit notices, retro due) and the fill ask of a talk session or a Manager (cause `fill`); gone, stale, held, restart, handoff, move and size go at once.
- Readers: the retro (`named_send`, `count_messages`), the `answers` relay and `records/transcripts.py` take a
  Bash/PowerShell call holding `mail send` with its echo line as a sent message.

## Migrations: `dev-kit-migrations`

After a dev-kit update, PC Service restarts the leads so they load the new skill (a routine update on a later day). On start and after that restart
the Lead runs `dev-kit-migrations pending` and hands the changes every project must make in its own files (the
entries of `plugins/dev-kit/migrations.md`) to one task session.

## Retro: `rules-kit`

What the retro does and its rules: [Fix agent problems in the retro](../features/fix-agent-problems-in-the-retro.md). How it
runs: rules-kit hooks scan, with no model, each ending session's transcript (and once a day all of them) and sort the
findings into the project's local item folder. After the daily scan the same detached process does the daily read (`rules-kit daily`,
`retro_daily.py`): headless haiku calls with no tools and no transcript, whose tokens reach the store of records as `model_call` lines. When a fixing run or the weekly reading is due (`rules-kit due`, which the watcher runs and sends to
the Lead), the project's Lead launches a background «Retro: <project>» session with `rules-kit start` and closes it on its
`ГОТОВО`. `rules-kit rule-files` gives each run the few rule files to search for repeats. `rules-kit list` shows what it did and the rule edits other sessions made (with the keys «поверни» needs), `rules-kit report` the changes made. A dev-kit hook (`dev-kit-docs`,
`docs_weekly.py`) launches the background «Docs: <project>» session (`dev-kit:maintain-project-docs`, "Background run"),
which hands rule-text findings to the retro with `rules-kit docs-finding`; when it runs and what it does:
[Tidy the docs every two weeks](../features/tidy-the-docs-once-a-week.md). The
critical token problems are listed by `spend-kit critical`. `spend-kit session` gives one session's
units as a share of the weekly limit; the message readers (`rules-kit messages`, agent `rules-kit:message-reader`)
take 12 owner messages, 20 sends or 6 talks with helpers per batch and run on Opus with low reasoning (owner messages: haiku, in the daily read). Why: test of 2026-12-04 on one week
of ClaudeDevKit: at 40 per batch Haiku and Sonnet missed about half the corrections; at 12 Sonnet still missed real
ones, Opus none that a notes line did not hold. The limit is refitted by `spend-kit scan` and `calibrate` from the log that the status
line script `spend-kit-statusline` keeps (`usage-log.jsonl` in the spend-kit folder of the user's .claude folder); the retro takes the token findings by running `spend-kit findings`.
