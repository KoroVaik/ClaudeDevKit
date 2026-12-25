# Five approved ideas of 2026-12-25 (second batch)

Status: started 2026-12-25 by the Lead.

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

None yet.
