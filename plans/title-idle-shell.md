# A session that only keeps a server running is not shown as working

Status: built, waits for the merge (dev-kit 0.1.321, routine).

Owner, 2026-12-23 18:37 (chat of L: ClaudeDevKit, with a screenshot of the phone): «Серія позначена як та, що виконує якусь
роботу, але ці фонові сесії це просто ніякої роботи не виконують.» («Серія» is a dictated «сесія».) The title was «(5>) Discuss: Навчальна ...»; its two
background tasks were `node learning-game/server.mjs` («Serve the game from this worktree») and `node learning-game/watch.mjs`
(«Wait for the owner's Done in the game»), both 23 min old. The session itself had said that no work runs.

## Cause (checked by the Lead)

`plugins/dev-kit/scripts/title_count.py` counts any running background command as work: `NO_WORK` leaves out only timers and
monitors, `still_runs` only monitors, and the process status "shell" is in `BUSY`. The same complaint about a timer was fixed
on 2026-12-19 (`docs/features/session-titles-show-state.md`, "`>` comes after about 10 seconds").

## Success

- A session that stands and whose only background commands serve something (an app, a dev server) or wait for the owner
  shows no `>`: here «(5)».
- A real background job (tests, a build, a download, a long script) and a helper still show `>`, also a long one.
- Works for every project and every such command, not for this game's file names only. Check first what the job file, the
  Stop call and the transcript tell about a background command (its command text, description, age, output). In doubt between
  the two kinds, `>` stays.
- The reminder pushes and every other reader of the same "works" sign (the Watcher, the self-push, the move of an idle session)
  are checked: they do not hold back or fire wrongly because of it.
- The feature doc says the new rule; tests hold both kinds; replay on the real session's data (read only):
  `~/.claude/projects/C--Users-korov-MyRepositories-Job--claude-worktrees-learning-game/9ebac052-2737-4f38-b69c-5483503d1cb2.jsonl`.

## Outcome

- `plugins/dev-kit/scripts/standing_runs.py` judges a background command by its text and description: servers and waits for the
  owner only stand, anything in doubt is work. Claude Code gives no kind of a command: the Stop call holds command and
  description, the job file only the command cut at about 200 signs, so the transcript fills the rest by the run's id.
- Readers changed: the title (Stop hook and the minute check), `dev-kit-sessions` state, late waits and the progress clock (the
  session list says «busy» for a server too, so its pushes were held back), and the refusal of a ЧЕКАЮ during an own run.
- Checked, left as is: the self-push does not read the sign; the Watcher's restarts and moves treat such a session as busy, as
  a move would stop its server.
- Replay: the real session gives «no work» with its two commands; of about 1310 past background commands of 3 weeks, 64 are
  judged as standing, all of them servers or waits for the owner.
- An independent review found six ways real work was taken for a server; fixed, with a test case each.
- Known limit: a server under an unusual script name with no telling description still shows `>`.

Spend: ~0.2% of the weekly limit, estimate; API: 0 USD.
