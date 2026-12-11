# Scheduled session got no wake and no «missed» event

Status: started 2026-12-11 by the Lead.

## Report (ДО ВІДОМА from «L: Job», 2026-12-11 16:38, verbatim)

L: Job: перший ранок «Scheduled: Вакансії» (2026-12-11) не вдався.
Сесія f133a480 не працювала з 2026-12-10 17:25 ([Request interrupted by user]); claude respawn о 07:00 показав working,
але в її журналі за сьогодні жодного запису, слова оновлено-2026-12-11 немає; watcher о 09:00 надіслав «не запущена»,
подію schedule missed я не отримав.
Lead о 16:4x зупинив і видалив її та запустив нову (47cc75b3) командою з профілю; чекаю, що watcher дошле пробудження.

## Task

Find why the Watcher's schedule did not wake the session after the respawn, why it reported «не запущена» while the
session showed working, and why no `schedule missed:` line reached L: Job. Use the watcher logs and L: Job's records
of 2026-12-11 (project C:/Users/korov/MyRepositories/Job, read only; profile `.claude/dev-kit.md`, section
`## schedule`). Fix the cause in the plugin with tests. Do not change files in the Job repo.

## Success criterion

A test reproduces the 2026-12-11 sequence (session interrupted, respawned, scheduled wake due) and shows the wake is
sent, or a `schedule missed:` line reaches the Lead when it is not.

## Result

- Cause: at 09:00 the watcher's live check (`Find-LiveEntry`, needs kind=background, exact name and a pid) did not
  find f133a480, so it sent «не запущена» and no wake. The `schedule missed:` line came only from the code-word
  check, which starts after a wake, so a never-woken slot could not produce one. Which field failed (most likely no
  pid after the respawn) is not in the log; the watcher now logs `kind/status/pid` on `SCHEDULE-NOT-RUNNING`.
- Fix: `schedule due` yields `unwoken` for a slot not woken by the check delay; the watcher sends the Lead
  `schedule missed: <session> <date> - не розбуджено` once (`SCHEDULE-MISSED-UNWOKEN`), and logs a busy skip once.
- Tests: `test_listed_session_without_pid_is_never_woken_and_the_lead_gets_a_miss`,
  `test_a_never_woken_slot_is_due_as_unwoken_after_the_delay_from_the_later_of_slot_and_created`.
- dev-kit 0.1.226, pc-kit 0.1.68 (routine).

Spend: ~1% of the weekly limit, estimate; API: 0 USD
