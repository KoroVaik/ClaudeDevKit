# The custom compact depends on the kind of session

Approved by the owner on 2026-12-24 («Owner's approval» below); the older sections are its background.

Owner, 2026-12-22 («Discuss: Технічна співбесіда Google», project Job): «Та й взагалі потрібно зробити компакт
дженериком, тобто, скажи, лише WorkItem ліду, щоб подумати над організацією компакта, тобто сесія сама вирішує або тип
сесії. Для типу сесії має бути вказано, що важливе в цих сесіях, потрібно компактити, а що другорядне і так далі. Бо
зараз це просто набір правил абстрактних, можливо, специфіка буде більш надійною. Це просто ідея.»

## The case behind it

As that learning session reported it: its handoff file held the owner's decisions, the state and the next step. The talk
of 2026-12-19 to 2026-12-22, compared with `reviews.md` and `log.md` (where the session writes mistakes), showed 8 of his
weak spots missing from them and 5 written only in part: where he hesitated, asked again or mixed up terms. For a
learning session that matters most, since new tasks are made from it, and the common template does not ask for it.

## To think over

- Who names what matters: the session itself, or a list per kind of session. The start of such a list exists: the
  handoff skill (`~/.claude/skills/continue-work-in-another-context/SKILL.md`, "Save" and "Template") lets a calling
  skill name extra items for «Дослівно».
- A learning session: the next lesson is written from what the current session knows, before the compact. Owner, asked
  about a rule for it in Job: «Ну, це вже буде вирішуватися, гадаю, в контексті того generic компакта. Але, думаю, це
  гарна ідея, щоб писався урок, базуючись на знаннях поточної сесії. Це правильний підхід.» So Job gets no rule of its own.
- Together with [After an automatic compact the new session waits for the owner's message](compact-waits-for-owner.md):
  both change the same move.

## Owner's approval

### 2. What a compact must keep, by kind of session (approved, build now)

His doubt, 2026-12-24, to "start with learning sessions only": «Втрата могла бути іще десь, просто не звернули уваги. Обдумай
добре». Checked on 21 past moves (since 2026-12-05): 8 lost something that changed the work. Old -> new transcripts:

| Kind | Lost | Case | In the common template |
|---|---|---|---|
| Learning talk | what was already asked, where he slipped; his weak spots | `9bb257e4` -> `bebcb3c1`; the known Google talk | no |
| Design | an idea put off («decide later») | `32978b0e` -> `fc85facd` | unclear |
| Lead | what was left on on purpose; a cause found by a helper | `5631186d` -> `c044d28b`; `f4dce54e` -> `3d374bba` | no; yes, not followed |
| Manager | a trap in a tmp script; the chat language (2 cases) | `45759a0a` -> `9692704f`; `a171f30a` -> `4235c510` | yes, not followed; no |
| Scheduled | the count of the current week; an open form in a browser tab | `47cc75b3` -> `7ec1aea6`; `0d320e03` -> `328e22f2` | no |

Ordinary «Discuss:» talks: 0 of 5 lost a fact. Never lost: his decisions, open questions, running sessions. In 3 moves his wish was kept
word for word and still not followed: a list does not fix that. Samples per kind are small.

Owner, 2026-12-24: «Ок. І», then «Нічого» (nothing to add), to "give each kind of session its own short list of what to remember after a compact".

- Each list is 1-3 lines, only things a past compact lost (the table). Learning: what was asked, his result on each, his weak spots,
  and the next lesson written before the compact (owner, 2026-12-22: «це гарна ідея»). Design: ideas put off and when to return to them. Lead: what is left on or
  not done on purpose; causes found by helpers. Manager: traps found in helpers' results and scratch scripts, no pointer into a job's tmp
  folder. Scheduled: the counters of the current period; an open form or tab is finished first, or how to open it again is written.
- The chat language goes into the common template, for every kind.
- Where (technical): each kind's list in that kind's own skill file; a project adds or names its own kind (learning sessions) in
  `.claude/dev-kit.md`; one line in step 4 of the handoff skill's "Save" tells the session to read it. Job is another project: its
  part goes through its Lead.

## Notes from the Lead

- The pause after an idle compact is in main (dev-kit 0.1.326, `plans/compact-waits-for-owner.md`): the lists must fit both ways, `--go` and `--pause`.
- The handoff skill lies in the owner's global folder (`~/.claude/skills/continue-work-in-another-context/SKILL.md`), outside this repository.
  Every rule text goes through `rules-kit:edit-rules`.
- «M: Docs 2026-12-24» (branch `c/docs-1224`) edits `docs/features/catch-wasted-work.md`, `docs/features/lead-keeps-running.md` and `docs/tech/project-lead.md` now:
  keep your edits there small and pull main before the hand-in.
- Job is not edited here: write in this file the exact text for its `.claude/dev-kit.md` (learning sessions); the Lead passes it to L: Job after the merge.

Success criterion: for each kind of the table, the rules a session of that kind reads at its save name the lost thing; shown on at least two of the
listed old transcripts by a dry save (a cheap helper writes a handoff from the old transcript's end by the new rules, and the lost item is in it).

## Text for Job (`.claude/dev-kit.md`; the Lead passes it to L: Job after the merge)

```markdown
## What a compact keeps: learning session

For any session that teaches or examines him (the `learning` skill, an interview prep talk), whatever its name. Before the save:

- Write the next lesson from what this session knows, into the file its skill keeps the plan or progress in (an
  interview prep: the prep pack of that application), and name that file in the handoff.
- In the handoff: every task or question already asked, with his result on each (right, wrong, with a hint).
- His weak spots: where he hesitated, asked again or mixed up terms, each with its example, also when it is in no learning file yet.
```

## Status

- In work since 2026-12-24. Built: the lists, the language line, the handoff skill's step 4.
- Dry saves (2026-12-24, blind: the helper got the old talk up to its save and the new rules, not what was lost):
  - Design `32978b0e`: «one font for the whole app, after he settles the notices' font» is in the handoff; the real one lacked it, and he had to raise it himself.
  - Scheduled `47cc75b3`: «Joblog 0 of 2, week 51» is in it; the real session said after its move that the week had 2 of 2.
  - Learning `9bb257e4` (with the text for Job): the questions asked with his result per round, his weak spots with examples and the next lesson are in it.
  - Lead and Manager lists: not run on an old transcript, only read by the rule reviewer.
- Spend: ~0.3% of the weekly limit, estimate; API: 0 USD
- The handoff skill (`~/.claude/skills/continue-work-in-another-context/SKILL.md`: step 4, "Load" step 2, the template) is already edited in place; the owner's
  global folder does not track `skills/` in git. Until the merge its Grep finds no lists and it works as before.
- Handed in 2026-12-24 (dev-kit 0.1.327): lint 0 errors, all tests pass, the rule reviewer's findings fixed.
