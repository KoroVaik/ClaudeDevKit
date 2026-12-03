# Questions to the owner: one at a time in talks, one standard block everywhere

Status: started 2026-12-03 by L: ClaudeDevKit.

Source: two `BACKLOG.md` entries the owner agreed on 2026-12-03 (the idea, not the exact wording):

1. «Discuss:» talk: one question per message, most critical first - with its «Agreed» part: a closing helper
   checks that every question of the talk is closed and nothing is ambiguous before the short plan is shown.
2. Questions to the owner: one standard last block «Відкриті питання» - with its «Agreed» part: the template
   (verbatim in the entry) for the owner's global `CLAUDE.md` "Chat replies", and the Lead's window takes the
   same title and sub-sections per asking session.

The owner's words are quoted in the entries; read them whole in `BACKLOG.md` of this branch.

## Success criterion

- `plugins/dev-kit/skills/discovery-round/SKILL.md` asks one question per message, most critical first,
  only what the owner's words and sources do not settle (replaces "at most 3 numbered questions per round").
- Before the short plan of a «Discuss:» session (`plugins/dev-kit/skills/project-lead/SKILL.md`, "Short plan"),
  a helper checks the whole talk, the task file and its open points; the plan is shown only when nothing is left.
- The Lead's message template uses the title «Відкриті питання» with the sub-section form of the entry; the
  owner's global `CLAUDE.md` (local folder `C:/Users/korov/.claude`, its own local git) gets the template for
  ordinary sessions. No clash with the rest of either file.
- Both entries are removed from `BACKLOG.md`; the dev-kit version is bumped with its release mark.
- Cheapest tests of the entries are run or named as not run in the done report.

All rule text changes go through `rules-kit:edit-rules`.

## Result (2026-12-03)

Done: discovery-round one question per message; Short plan closing check by a `dev-kit:reviewer`; Lead block
«Відкриті питання» with italic sub-sections (hook and tests updated); global `CLAUDE.md` template (committed in
its local git); both entries removed; dev-kit 0.1.166, web-kit 0.4.10. Lint clean; hook tests pass; the full suite
was cut at 10 min with no failure printed. Cheapest tests of the entries (a live «Discuss:» talk, a Lead message)
not run: they need real talks. Left open: `new-feature` keeps its 3 numbered questions (outside the entries).
Spend: ~2% of the weekly limit, estimate; API: 0 USD.
