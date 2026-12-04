# No ЧЕКАЮ while a Manager waits on its own run

Source: retro of ClaudeDevKit, 2026-12-04, task line: «хук або прапор проти ЧЕКАЮ під час власного прогону Менеджера (manager/SKILL.md:59-61 ігнорується)».

Problem: Manager sessions send ЧЕКАЮ to the Lead while they wait on their own run, though dev-kit:manager lines 59-61 say not to.
Success criterion: a hook or flag stops such a ЧЕКАЮ (or turns it into nothing); a test covers a send during the Manager's own background run and a real outside wait that still goes through.
Details: the retro's item files (rules-kit list) name the sessions.

Status: done. The SendMessage hook (plugins/dev-kit/hooks/message-form.py) refuses a ЧЕКАЮ while the sender's
transcript holds its own background shell run or async helper with no finish notice; a lone sleep/timer and a denied
launch do not count. Tests: tools/tests/test_message_form.py (OwnRunWaitTests). dev-kit 0.1.179.
Known gap (reviewer, below threshold): a run left open by a session resume never gets a notice and would block ЧЕКАЮ.
Spend: ~1% of the weekly limit, estimate; API: 0 USD
