# A test that hangs the full suite

Status: started 2026-11-29 by L: ClaudeDevKit; owner «Так» to «запустити сесію «M: Тест, що зависає»? (повна перевірка
знову закінчуватиметься)».

## Task

On 2026-11-27 «M: Дублі в ретро» reported that the full test suite did not finish in 8 minutes: it hung in a test
outside the retro (which one was not checked; `plans/retro-dedupe.md`). Find the test that hangs, find why (a wait on
a process, a network call, a lock, a prompt), and fix the cause; add a time limit so one test cannot hang the run.

## Success criterion

The full suite (`tools/tests`, as the repo runs it) finishes with all tests passing; a test that would hang fails on
its time limit instead.
