# Wait estimates close to the real time

Status: points 1-4 built 2026-12-04 (dev-kit 0.1.173); point 5 failed on 2026-12-24, its cause is fixed (below); the check runs again on new sessions.
Spend: ~3% of the weekly limit, estimate; API: 0 USD

Owner's words (2026-12-03, Zhratva «Discuss: Перевірка фото рецептів»): «передай ліду щоб додав в беклог розгояд оціночного часу виконання, бо похибка надто велика».
Owner's yes to the talk: 2026-12-04, «Так».

Source: BACKLOG.md, entry «Wait estimates far above the real time» (what, why, cheapest test).

## Accepted so far

- 2026-12-04, owner «Так»: the owner hears a realistic time (e.g. «близько 3 хвилин») taken from measurements of the same kind of work, not a padded upper bound.
- 2026-12-04, owner: «Треба придумать архфтектуру щоб логування і збір інфи були легкими і не ставали окремой задачой агента на яку тратяться токени». Measuring and collecting must cost the session no work and no tokens.

- 2026-12-04, owner «Ок» to: the records store takes wait times from transcripts by itself, and before a launch a hook gives the session a hint like «такі макети йшли 30-60 с»; the session only repeats that number to the owner.
- 2026-12-04, owner «Ок» (after asking «Тобто агент сам вирішуватиме скіки це часу приблизно?» and hearing: yes, only for a kind of work never measured; after the first run the measured time is used): with no measurement the session says its usual guess with no padding (e.g. «зазвичай кілька хвилин»); the padded bound stays only as the hard stop limit.

Checked for the design (2026-12-04): the dev-kit records store already imports each helper run's `subagent_type` and end time/`totalDurationMs` from transcripts with no hook or agent work (`transcripts.py:189-192`, `492-503`); it keeps no description text and does not pair a background shell command with its finish notice. A PreToolUse hook can add text to the session's context while allowing the call (`hookSpecificOutput.additionalContext`, code.claude.com/docs/en/hooks, "PreToolUse decision control").

## Checked facts (2026-12-04)

- Stated estimates in Zhratva ran 5-20 times the real time (mockup review «до 10 хв» took 15-40 s; walkthrough «до 20-25 хв» took 0.5-2 min; only the app start matched).
- No rule says where "measured times" come from; no store of durations by kind of wait exists. The dev-kit records store has timestamps but no kind of wait.
- Likely causes: the rule asks for an upper bound with no source; the helper's "stop after N min" cut-off is shown as the wait time (global CLAUDE.md, "Never block the conversation while waiting"); series totals add up padded steps.

Success criterion: the owner approves a short plan for how sessions state a wait (a mockup, a model run, a build) so the stated time is close to the real one; the plan is written in this file's «Owner's approval» section with every agreed point in builder detail.

## Owner's approval

Owner's «Так» (2026-12-04) to the short plan «Точніші оцінки часу»:
1. Сховище записів само зберігає, скільки тривало кожне очікування, з короткою назвою на 2-3 слова.
2. Перед запуском сесія автоматично отримує підказку, скільки такі роботи йшли раніше.
3. Тобі називають цей звичайний час, а не межу із запасом; для нової роботи - звичайну здогадку.
4. Правила очікування в усіх проєктах оновлюються під це.

Build detail for the builders (all points below and the «Settled by the session» part are approved with the plan):

1. Records store importer (`plugins/dev-kit`, `transcripts.py`): for each helper run keep `subagent_type`, a 2-3 word label made from the call's `description` (see «Kind key» below) and the real duration (`totalDurationMs`, or launch time to its finish notice for a background run); for each background shell command keep the same kind of label from its `description` and pair its finish notice with the call so it gets an end time. No hook, no session work: the importer already runs on every store query.
2. A "kind of wait" key: helper type plus the label (e.g. `web-kit designer` + «перевірка мокапу»); for a shell command, "shell" plus its label. A small store command returns, for a key, the typical (median) time and the range of the last runs of that kind in the same project.
3. A dev-kit PreToolUse hook on Agent and Bash/PowerShell launches that run in the background: it queries the store for the kind and adds one line to the session's context (`hookSpecificOutput.additionalContext`), e.g. «такі запуски йшли 30-60 с, зазвичай 40 с»; with no runs of that kind it adds nothing. The hook only reads; it never blocks the call; it must be fast (a time limit inside it).
4. Rules: the owner's global rule «Never block the conversation while waiting» and its status-line lines (global `CLAUDE.md`, edited through `rules-kit:edit-rules`) and `dev-kit:manager` say: the stated time is the hint's typical time («близько 40 секунд»); with no hint, the session's own usual guess with no padding; the hard stop limit (about twice the estimate) and a helper's "stop after N min" stay internal and are never told to the owner as the wait time; a series is stated as the sum of its steps' typical times.
5. Check after build: on a few real waits in Zhratva, the stated time is within about 2 times of the real one (the store query from point 2 shows it).

Settled by the session after the closing check (2026-12-04):
- Live check: a PreToolUse hook's `additionalContext` reaches the model while the call is allowed (`claude -p` on haiku with a throwaway settings file; the model repeated the injected word).
- A background finish notice carries the call's `<tool-use-id>`, so pairing is possible.
- Timing: the session launches the wait first, then writes its status line with the hint's time (the rule already lets the line follow the launch).
- Cost: the hint is one short line per launch (a few tokens, no session work); the hook reads the store's current data without importing (a store query with import took about 1 s on 2026-12-04, measured twice), then starts the import in a detached background process so the next hint is fresh; it has its own time limit of about 2 s and adds nothing when the store is slow or has no match.
- Scope: background launches only (Agent and shell). A foreground call gives no moment for a status line, and the owner's rule already sends every wait over about a minute to the background; median of the last runs of the same kind in the same project, the slowest run left out when there are 5 or more.
- Kind key, owner «Так» (2026-12-04) to «Дозволяємо сховищу записувати коротку назву кожного очікування з 2-3 слів? (наприклад «перевірка мокапу»)»: the store keeps a short label of 2-3 words per wait, a named exception to its "facts only, no texts" (`plugins/dev-kit/records.md:4`; write the exception there). The importer makes the label itself from the call's description (first meaningful words, lower case), so sessions do no extra work; the key is helper type (or "shell") plus that label. Matching (decided by the session after the second closing check): lower-case words, a past run matches when it shares at least one meaningful word with the new label (Ukrainian and English stems both count); with no label match, the median of the same helper type is used; with no runs of that type, no hint.

## Check of 2026-12-24

Zhratva, helper runs since 2026-12-18 19:00 UTC, the launch line's time beside the real one: of 53 runs over a minute 19 were within 2 times,
31 were said too long. Over all 141 runs with a hint the hint was within 2 times of the real time in 93; the time told was a median 8.6 times
the hint. So the hint is good and the sessions did not use it. 96 of the 141 lines were written before the call, where the hint cannot be seen
yet (agent-kit's "Launch line" allowed it); after the call the time told was still a median 3.2 times the hint.

Fixed: the launch line always comes after the call (agent-kit 0.2.49), and the hint ends with the time to write (dev-kit 0.1.329).

## Check of 2026-12-31

Zhratva, helper runs over a minute in sessions started from 2026-12-24, 04:00 to 2026-12-30 (UTC): 56 with a time told in the launch line. Within 2 times of the real one: 32;
told longer: 19 (up to 33 times); shorter: 5. Before the fix it was 19, 31 and 3 of 53, so it is better but not enough. The lines were matched to runs by order, so a pair launched
together may be swapped. The cause of what is left was not looked for.

## Task of «M: Час очікування помічників» (2026-12-31)

The backlog defect «the time told for helper waits over a minute in Zhratva is still often too long».

1. Find the cause of the 19 waits told too long: was the hook's hint given, was it right, did the session follow it, or did it write its own guess? Match line to run surely
   (a pair launched together may be swapped), then sort the 19 and the 5 told shorter by cause.
2. Fix the cause that explains most of them: a better hint by script first, a rule only when a script cannot. A rule edit goes through the approver of the edit-rules slot.
3. Replay the fix on the same 56 waits.

Success: a cause with its count for each miss, and the replay gives clearly more than 32 of 56 within 2 times, with no more waits told too short. If no fix does that, say so with the
figures and propose to accept the present state or drop the check. The backlog item is closed or replaced to match.
