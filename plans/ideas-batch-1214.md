# IDEAS batch 2026-12-14

Build these four IDEAS.md entries (read each in full there; the owner's words and causes are in them):

1. «Scheduled sessions get the idle move (custom compact) from the scheduler» (owner, Job chat: «DevKit має про це
   заботитися», «нехай додасть у нормальний скедулер це все»). The Job project rule «Compact» is in Job's repo: leave a
   note for Job (its own IDEAS or a ДО ВІДОМА through the Lead), do not edit Job yourself.
2. «Every picture sent to the owner has a caption saying what it is and why it is shown» (owner: «всі картинки повинні
   мати description із підкресленим текстом»).
3. «A process mistake is never answered with a promise» (owner approved as an idea; his words ask for a global rule).
4. «Watcher reports a false `gone` for a Manager started a minute ago» (defect; find the cause first).

Success: rules through rules-kit:edit-rules (one home, no clash), code with tests, each entry's «Cheapest test» run where
it can be without the owner (or named as not run), the entries leave IDEAS.md, versions bumped as `.claude/dev-kit.md`
says. Run only the tests your change affects, the full suite once before hand-in at most.

Spend: ~0.3% of the weekly limit, estimate; API: 0 USD

## Result (Manager)

1. Scheduled sessions: `schedule due` prints `move | <session> | yes|no` (yes only when the newest slot was checked
   and the next is over 30 min away); the watcher adds live scheduled sessions to the idle-move list (same ask, guards
   and move as registry sessions). Tests: test_scheduled_wakes, test_watch_servers_schedule. Cheapest test (live, idle
   50 min) not run. Note for Job: its `.claude/dev-kit.md` rule «Compact» (Standing session) can be dropped once this
   release is in; Job not edited.
2. Picture captions: agent-kit `rules.md` "Answering", pictures bullet. Cheapest test needs a live talk: not run.
3. No promises: agent-kit `rules.md` "Process mistakes" + `docs/process-mistakes.md` (same reply when pointed out).
   Reviewed by rules-kit:rule-reviewer; replay not run.
4. False gone: cause confirmed in code - the watcher reads the session list at the start of its round, `check` reads
   the registry later; a session registered in between looked gone. Fix: `not_new` in sessions.py skips a gone with no
   list entry whose record started under 120 s ago. Test NewSessionGraceTest.

