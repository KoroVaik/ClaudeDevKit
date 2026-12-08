# Retro tasks, 2026-12-08

Status: started 2026-12-08 by L: ClaudeDevKit from the `task:` lines of «Retro: ClaudeDevKit» (dev-kit 0.1.202).
Retro records: `C:/Users/korov/.claude/rules-kit/` (`rules-kit list`, `done.jsonl`).

## Tasks

1. Two edits of the owner's global CLAUDE.md, set `global`: items `status-after-open-question` and
   `time-limit-vs-timeout-ban`. The retro may not edit the global file. Prepare each idea (reviewer, steps 1-2 of
   `rules-kit:edit-rules`) and send the Lead one ПИТАННЯ per idea in plain owner words (one line, what will behave
   differently); the Lead asks the owner. Note: the owner queue already holds «Записати у твої правила: час очікування
   довгих завдань контролюємо самі, без команди Windows timeout?» - reuse it for `time-limit-vs-timeout-ban`, do not
   ask twice. Apply only after the Lead's ВІДПОВІДЬ with the owner's yes (global file: edit in place, commit in the
   local git of `C:/Users/korov/.claude`).
2. A hook that refuses empty no-op commands (`:`, `true`, bare `echo`) a Lead runs only to make a turn non-empty
   (item `lead-form-hook-noop`).
3. `reviewer.md` -> opus with low effort, and the «(sonnet)» mentions in the places that launch it; `rule-reviewer.md`
   effort high (item `reviewer-opus-won`).

## Progress

- Task 1: both ideas already passed the retro approver and replay (rules-kit items); two ПИТАННЯ sent; moved to the Lead (ВКАЗІВКА 2026-12-08): it applies both after the owner's yes.
- Task 2: `plugins/dev-kit/hooks/noop-commands.py` + tests; Lead Stop-hook nudge now forbids a tool call.
- Task 3: reviewer.md opus/low, launch mentions -> opus, catch-wasted-work.md updated; rule-reviewer.md effort high.
- Spend: ~1% of the weekly limit, estimate; API: 0 USD.

## Success criterion

Tasks 2 and 3 built, tested and released (version bump with release mark); task 1 applied after the owner's yes or
recorded as declined; each retro item marked in rules-kit.
