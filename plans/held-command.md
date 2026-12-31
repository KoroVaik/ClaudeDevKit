# A command held for permission stops a session unseen

Status: agreed as a defect 2026-12-31 (found by the Lead from the owner's phone shot), part 1 (the hook) in main; part 2 (the watcher) built and checked; the Lead's rule on a `held:` line is open (below).

## Owner's words

2026-12-31, 11:20, with a phone shot of «Discuss: Моніторинг Claude» (MyLife) asking «Claude хоче виконати команду» with «Дозволити один раз» / «Відхилити»: «Перевір чого вилізло це».

## What was found (checked)

- The session runs in `bypassPermissions`. Its helper `design-kit:page-drawer` sent a Bash command at 03:05:39 local time; the result came at 11:16:59, after the owner allowed it: 8 h 11 min of standing.
  Record: `~/.claude/projects/C--Users-korov-MyRepositories-MyLife--claude-worktrees-claude-monitor/8fff4eb6-86eb-4184-b20a-24d489681f84/subagents/agent-a558d475f0d81c10e.jsonl`, 02:05:39Z.
- The command: a quoted heredoc (`<<'EOF'`) of about 6900 characters of JS (backticks, `${...}`, backslashes) written to a file, then `node ... && rm <literal absolute path>`. Claude Code 2.1.358 cannot read it surely and asks in any mode.
- Replayed headless (haiku, `bypassPermissions`, only a hook that swaps the command in): the raw command and a cut one (only the heredoc and an `rm`) are refused with "This command could not be checked for dangerous rm operations: the
  shell may read it differently than it was parsed"; the raw one with its `rm` taken out is refused too ("can't be sure it read this command the way the shell will"). With a one-line body, with 8000 characters of plain text, and with the same
  body whose backticks, backslashes and `$` were replaced, it runs. So the signs in the body are the cause, not the length and not the `rm` alone. Variants and outputs: `C:/Users/korov/.claude/jobs/e173b177/tmp/hold/`
  (`*.cmd`, `*.out`, `swap.py`, `proj/`). Which sign exactly: not found yet.
- Two minutes earlier the same helper sent a like command of 12900 characters and it ran: `plugins/agent-kit/hooks/windows-traps.py` moves a quoted heredoc body into a file, but only over `HEREDOC_LIMIT = 7000`. The held one was just under it.
- Nobody was told: the watcher and the session tools know no permission prompt (no mention in `plugins/pc-kit/scripts` or `plugins/dev-kit/scripts`), the title showed `(>)` as if it worked, and the self-push at 08:05 asked for «відповідь (5 год)»,
  which no question waited for. On 2.1.336 such a prompt timed out by itself after about 2 minutes (`plugins/dev-kit/claude-facts.md`, "An rm with a variable path asks for permission even in bypassPermissions"); here it did not.

## What to do

1. Find the smallest body that is held (cheap headless runs as above), then make the hook move every quoted heredoc body that would be held, whatever its length, as it moves long ones now: only in `bypassPermissions`, and never a body a shell
   runs. This must not loosen the guard: a dangerous `rm` outside the body is still held, and `variable-rm.py` works as before. If the only way would loosen it, ask the Lead.
2. A session that stands on a permission prompt, its own or a helper's, is noticed within a few minutes: find where the state shows (`claude agents --json`, `state.json`, the transcript, the daemon log; a throwaway background session can hold such
   a prompt), then the watcher tells it. The owner gets one push that names what waits (a command to allow in <session>), the title does not show `(>)`, and no push asks for an answer nobody waits for. Its lead is told as for a stuck session. Fit it into
   the existing pushes and marks ([Push fewer times](../docs/features/fewer-pushes.md), [Session titles show open questions](../docs/features/session-titles-show-state.md)).
3. Bring the facts file up to date through `dev-kit:facts-keeper`: this hold, and that the prompt no longer times out by itself.

No live session of the owner is touched, and no test push reaches him.

## Done and found since

- The sign: two dollar signs followed by `(`, `{` or `[` in a quoted heredoc body, with an `rm` outside it. Without it, 20 groups of real past bodies ran beside an `rm`.
- Part 1: `windows-traps.py` moves such a body into a file, in plain shapes only (`movable`). Headless runs through the real hooks: the samples of 02:05:39Z and 10:31:31Z ran (folders swapped for absent ones); held or
  refused as before: a root child, two variables, a body that names `rm`, `xargs rm` with the list in the body.
- The prompt of a session's own turn still times out after 2 minutes; a helper's does not (8 h 11 min).
- For part 2, live probes (a session's own prompt, then a helper's): `claude agents --json` and `~/.claude/sessions/<pid>.json` give `status: waiting`, `waitingFor: permission prompt`; the job's `state.json` gives `tempo: blocked`,
  `needs: approve Bash: <command>`. The process entry's `statusUpdatedAt` is the start of the wait.

- Part 2 built: `held_prompt.py` reads the state; `sessions.py check` gives the Lead `held: <name> | <id> | <N> min, approve Bash: <command>`; `Invoke-HeldPush` of the watcher pushes the owner once per prompt after 3 minutes (not at night);
  the title shows `(1!)` after a minute; a talk sends no push of its own meanwhile, nor when it said «Чекаю на тебе (0): нічого» while its helper works (that was the false push of 08:05).
- A commit message in a heredoc (`git commit -F -`, `-m "$(cat <<'EOF'`) is moved too, also when it names `rm`: git only stores it.

- Live check of part 2: a throwaway background session whose helper stood on a prompt was listed by `sessions.py held` (the push text) and by `check` (the Lead's line) at 3 minutes. The push itself went only in the tests (fake sender): no test push
  reached the owner. Not checked: two helpers of one session on prompts at once (the second may get no push of its own, if Claude keeps one start time).

## Open: what the Lead does on a `held:` line

The rule edit was dropped after two rejects of the approver, so the Lead gets the line with no bullet on it in "Event lines". Draft: show a Manager with one as `чекає на тебе`, reason «дозволити або відхилити команду»; a talk stays in
«Відкриті розмови»; before a later status run `dev-kit-sessions held`, a session it no longer lists is shown by its state; no push of its own (the watcher's `phone push request` comes to a Lead); never answer the prompt or get the same
command run another way. What the approver wants beside it: the exception also in the definition of `чекає на тебе` ("Only for a session whose question stands in the Lead's queue"), in the rule that a message with no question says nothing
waits on the owner (both in `project-lead/SKILL.md`), in `pushes.md` "Phone push", and in `docs/features/lead-messages-to-the-owner.md` (the two rules that repeat these).

## Success criterion

The recorded command, sent through the real hook in a headless `bypassPermissions` run, is not held, while `rm` cases held before still are. In a throwaway background session a held command is reported by the watcher within a few minutes (dry run of
the push). Tests for both.

## Spend

Spend: ~0.6% of the weekly limit, estimate; API: 0 USD.
