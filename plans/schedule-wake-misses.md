# The scheduled wake misses a live session

Status: started 2026-12-12.

## Source

Two ДО ВІДОМА letters from «L: Job» to «L: ClaudeDevKit», 2026-12-11 23:00-23:01 UTC (verbatim):

«ДО ВІДОМА - L: Job: причина, чому «Scheduled: Вакансії» не прокинулась 2026-12-11 о 9:00 (investigator, ~70%).
watch-servers.ps1:1932 Find-LiveEntry вважає сесію живою лише з pid; f133a480 після claude respawn (fleet) був у списку без pid, тож о 09:00:02 watcher записав SCHEDULE-NOT-RUNNING (servers.log:6718) і не надіслав wake, хоча сесія жила (daemon.log:5894, retired 14:00Z idle 8h). Рядок 2013 у лозі без суфікса kind/status/pid, тож watcher, мабуть, старшої збірки. 12-10: слот 9:00 вперше перевірено лише о 17:49 (servers.log:5342), причина не знайдена.
Пропозиція: Find-LiveEntry приймає запис без pid за sessionId/status або будить його через respawn. Сьогодні о 00:02 тестуємо будильник на новій сесії 47cc75b3 (у неї pid є).»

«ДО ВІДОМА - L: Job: тест будильника (слот переставлено на 00:02) - будильник НЕ працює, критично для щоденного списку Job.
servers.log:7818-7819: 00:00:01 і 00:01:06 SCHEDULE-NOT-RUNNING Scheduled: Вакансії (2026-12-11T00:05 / 2026-12-11T00:02) no entry. А claude agents --json о 00:01 показує запис 47cc75b3: kind background, name 'Scheduled: Вакансії', pid 16460, status idle. Тож Find-LiveEntry (watch-servers.ps1:1932, -ceq по name) не знаходить живу сесію - підозра (не перевірено): кодування кирилиці в імені між sessions.py і PowerShell. Друге: ключ слота 2026-12-11T00:02, хоча локально вже 12-12 00:01 - схоже, дата слота береться не з локального часу.
Як стопгап L: Job сам надішле сесії пробудження о 9:05, якщо будильник знову промахнеться.»

Logs: ~/.claude/pc-kit/logs/servers.log. The Watcher was restarted 2026-12-11 ~22:02 on pc-kit 0.1.70 (guard task «pc-kit watcher guard»).

## Success

A schedule slot of the `## schedule` section wakes a live session whose name has Cyrillic letters, also one listed
without a pid after a respawn; the slot key uses the local date; a test covers both; the 09:00 wake of
«Scheduled: Вакансії» on 2026-12-12 goes out (check servers.log after 09:00, or prove it with a test slot).
