# Rules without repeats

Talk: «Discuss: Повтори в правилах», 2026-12-30.

Owner, 2026-12-30: «колись ми створювали підхід, де в правилах упоминаються референси на інші правила і коротенький опис про що там. Тобто, щоб уникати
різних повторів, які пишуться в декількох правилах одночасно. А цей skill dog maintenance, він покривається?» («dog maintenance»: `dev-kit:maintain-project-docs`)
and, to the Lead's offer of a backlog item: «запусти дискас, хочется обговорить.»

## What the Lead found (read in the files, 2026-12-30)

- The approach stands in `plugins/rules-kit/skills/edit-rules/SKILL.md`, step 2 ("Duplicates", "Home", "Readers"): one home per rule, other files get one line «X is set
  in <file>, section Y». It works only when a rule is edited.
- `plugins/dev-kit/skills/maintain-project-docs/SKILL.md`, "Two homes", looks for repeats, but its weekly scope (`plugins/dev-kit/scripts/docs_weekly.py`) leaves out rule
  text: `CLAUDE.md`, `.claude/`, `docs/standards/`, the folders `skills`, `agents`, `rules`, and a plugin's `docs/`, `rules.md`, `slots.md`, `messages.md`.
  An audit he asks for by hand may look at them.
- A repeat of rule text the docs run does meet goes to the retro (`plugins/rules-kit/skills/retro/SKILL.md`, "Findings from the docs run").
- So nobody looks regularly for repeats in old rules. Not measured: how many there are.

## Proposed, not agreed

- A regular check of old rule text for repeats, in a dev-kit or rules-kit run.

## Success criterion

To be agreed in the talk.
