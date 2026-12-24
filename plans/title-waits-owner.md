# The title shows no work while a session only waits for the owner's press

Owner, 2026-12-24, in the Lead's chat, on a screenshot of «(1>) Discuss: Навчальна гра»: «Яка ткт активна задача?», then «Я питав про
індикатор стану сесії».

Agreed behaviour ([Session titles show open questions](../docs/features/session-titles-show-state.md), "`>` comes after about 10
seconds"): a background command that only serves something or waits for the owner is no work, so that title should be `(1)`.

Cause (checked): two commands ran there: the game server (`stands` says yes) and `node learning-game/watch.mjs` with the
description «Wait for the next "Done" in the game» (`stands` says no: `WAITS` in `plugins/dev-kit/scripts/standing_runs.py` needs a word
for the owner). The first run of the same command, «Wait for him to press "Done" in the game», gave yes.

Success criterion: the same talk's two commands give no `>`; a wait for a build, a test, a CI run or another session still
gives it; tests for both. Look at the descriptions of past waiting commands in the store of records or the transcripts, so the
fix covers the class (a wait for a press, a tap, an answer, a «Done»), not this one sentence. Consider whether a rule that the
description names the owner is the surer half, and where it would be read.

Out of scope: the reminder's own turns, the pause.

Status: both parts built on c/title-waits-owner; the last review and the whole test run remain.

## A log of the mark changes (owner, 2026-12-24)

«То може додати логування до змін станів із вказанням причини зміну стану?»; «Так» to «Записувати в журнал на ПК кожну зміну
позначки сесії разом з причиною?». Every change of a mark, from the hook and the Watcher, gives one log line: time, session, old and
new mark, reason in plain words. Approved sample: 04:12 «Discuss: Навчальна гра»: (1) -> (1>), бо працює «Wait for the next Done in the game».
