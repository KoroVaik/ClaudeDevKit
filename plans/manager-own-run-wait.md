# No ЧЕКАЮ while a Manager waits on its own run

Source: retro of ClaudeDevKit, 2026-12-04, task line: «хук або прапор проти ЧЕКАЮ під час власного прогону Менеджера (manager/SKILL.md:59-61 ігнорується)».

Problem: Manager sessions send ЧЕКАЮ to the Lead while they wait on their own run, though dev-kit:manager lines 59-61 say not to.
Success criterion: a hook or flag stops such a ЧЕКАЮ (or turns it into nothing); a test covers a send during the Manager's own background run and a real outside wait that still goes through.
Details: the retro's item files (rules-kit list) name the sessions.

Status: new.
