# Retro tasks: hooks and release numbers

Status: started 2026-12-10 by L: ClaudeDevKit from the ГОТОВО of Retro: ClaudeDevKit (2026-12-10). One Manager for these, since all bump dev-kit or spend-kit and would clash on release numbers.

1. A launch hook forces Opus for dev-kit:coder when a caller passes sonnet (plugins/spend-kit/hooks/experiment.py:54-55 leaves the caller's model alone). 16 of 65 coder runs were on Sonnet.
2. A hook arms the one-shot self-push reminder after a waiting reply and cancels it on an owner message, replacing the CronCreate instruction (project-lead SKILL.md:695-699); 57+57 calls, about 23% of one session's spend.
3. Assign the plugin release number at merge time, or a script reports a taken number, so the Lead sends no «version is taken» pings (3 in one day).
4. A prompt hook that reminds to read C:/Users/korov/.claude/docs/process-mistakes.md on an owner message with !!! or ????.

Success criterion: each built with a test that shows it works, or reported back with why not; rule text edits follow the edit-rules slot's skill; releases marked routine.

Result: all 4 built with tests (hooks self-push, puzzled-marks; spend-kit experiment override; tools/release-number.py). dev-kit 0.1.219, spend-kit 0.1.18, routine. Not tested live: the detached self-push waiter on Windows.
Spend: ~3% of the weekly limit, estimate; API: 0 USD
