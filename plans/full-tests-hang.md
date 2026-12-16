# The full test run of tools/tests hangs

Status: started 2026-12-16 by the Lead (defect seen twice on 2026-12-16).

Facts (from Manager reports, 2026-12-16): «M: Розбір нових ідей плагінів» showed «Повний прогін тестів, ~3 хв» for over 10 min and stopped it; «M: Підказка про довгу відповідь»: «повний прогін tools/tests завис понад 14 хв (зупинив)». Earlier the same day «M: Визнання помилки за формою» passed a full run. Which test hangs and why: not checked.

Success criterion: the cause is found (the test or tests that hang, and why: a wait on a live server, a lock, a prompt, a missing timeout); the full run finishes in its usual time in a fresh worktree; a hanging test can no longer hang the whole run unseen (a per-test time limit or similar); tests green.
