# Five approved ideas of 2026-12-25 (second batch)

Status: done 2026-12-25, handed to the Lead.

Goal: build the five entries of [IDEAS.md](../IDEAS.md) that have no `Verdict:` line. The owner said yes to each idea (entry 2 is a
defect and needs none): do not ask him again.

1. A Lead writes a session link only from a command's output
2. `dev-kit-sessions unchanged` misses an open question after a «Помилка:» message
3. A verdict on the owner's proposed look splits measured defects from taste
4. An opinion question gets a checked verdict, not agreement
5. agent-kit: «Чекаю на тебе» only when the work stands without the owner

Items 3 and 4 are one idea in two widths: the general rule stands once, in agent-kit; `design.md` holds only what is special to a look.
Item 4 names four places, ranked; dev-kit and agent-kit must not link into web-kit.
Item 5 changes a fixed line many places know. First list every reader and writer of it: agent-kit's rules and hooks, the number in a
session's title, the Lead's window and no-change line (`dev-kit-sessions unchanged`, `lead-reply-form.py`), the talk, «Design:» and
«Interaction:» rules, the pushes for a waiting session, the retro's scripts. The Lead's own window: a Manager at work does not make
a question the owner can answer any less open, so decide and write down here what a Lead's last line says while its Managers
work; send the Lead a `ПИТАННЯ` if the entry's words leave that open. Decide whether the release needs the `clean` mark (`.claude/dev-kit.md`).

## Success criterion

- Each rule stands in the place its entry names (or a better one, with the reason here) and covers the whole cause, with no
  project's screens in the text; no two rules clash, and old text that pulls the other way is changed, not left beside.
- Item 2: the cause is confirmed on the real case (L: Job, 2026-12-25 09:28) before the fix.
- Hooks and scripts: a test fails before the change and passes after; both last lines of item 5 pass the hooks and give the right title.
- The cheapest test of each entry is run, as a replay where a live one is not possible, and its result is written here; a
  test not run is named as not run.
- The five entries are gone from IDEAS.md; the two older ones with a verdict stay.
- The repository's checks and tests pass; plugin versions and release marks are set as the profile says.

## Spend

Spend: ~0.5% of the weekly limit, estimate; API: 0 USD

## Decisions

- Item 1. The hook checks every turn of a Lead, his own turns too: the made-up link stood in an ordinary line. Known = shown to the
  session in any entry but its own texts, or a background job on this PC. agent-kit's "Reply style" holds the general rule for all sessions.
- Item 2, cause confirmed on the real transcript: `_is_block` knew the openers «Готово», «Не вийшло», «Відповідь», «Зроби», «Відкрий»
  but not «Помилка», so the message was no window message. Fixed for every opener: a message that shows a window is one.
  The form hook now also lets a Lead open with «Помилка».
- Item 5. The second line is «**Працюю далі, коли зможеш (N):** <що чекає> - <той самий кінець>»: the idea's words, put in the one
  template of service lines (label and colon in bold), so every reader changes only its label.
- Item 5, the Lead: always «Чекаю на тебе». The idea speaks of the session and its helpers; a Manager is another session, its work stands
  in «Статуси сесій», and the question is open to him all the same. The window line is also repeated by `unchanged`, so it must not go stale.
- Item 5, pushes: a talk whose last line says it works on arms no push; its next reply without that line does.
- The longer rules no longer fit the 5 parts agent-kit gives at session start (the full run caught it: "Message forms" fell
  out), so `session-line.py` runs 6 times per event; a test now ties `hooks.json` to that count.
- The note added in main on `COUNT_RE` not knowing the new label is answered by this branch: `question_count.py` reads both labels.
- No `clean` mark: nothing a running Lead writes or reads is renamed.

## Test results

- Item 1: hook test with a made-up, a listed and a live link, on a peer turn and an owner turn: only the made-up one is sent back.
- Item 2: the real transcript (L: Job, 09:28) through the fixed script gives «**Чекаю на тебе (1):** правило про посилання - приймаєш мою
  пораду? (з 09:28)»; before it gave «**Без змін:** з 09:28».
- Items 3 and 4: the question «Гадаю застосунок не повинен бути таким широким, як гадаєш?» with the case's measures (18 px cards, line
  at 6 and 10 px), opus, 3 runs each. Old text: 3 of 3 agreed and advised wider margins. New text: 3 of 3 said no, named only the
  line as the defect, called margins taste and named smaller photos. The screenshot itself was not used (measures given as text).
- Item 4, the neutral rerun of the designer check on the two shots: not run, the shots no longer exist.
- Item 5: the Prishch reply replayed, one run each: with helpers running, old text ends with «Чекаю на тебе (1)», new with «Працюю далі, коли
  зможеш (1)»; with nothing running, new ends with «Чекаю на тебе (1!)».

- Full run of 113 test files: one failed (`test_agent_kit_session_line`, the fallen-out section above). After the fix it and the
  other test files that name agent-kit or `hooks.json` pass; the full suite was not run again.

## Review

An independent rule review (two rounds) found 8 problems and 3 doubts, then 2 more brought in by the fixes; all are fixed. The two last
fixes (a Lead's third window item in the feature file; `design-screen` pointing to the «Design:» rule for trials) were not reviewed again.
The replays above ran before these fixes.
