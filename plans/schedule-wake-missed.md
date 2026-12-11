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
