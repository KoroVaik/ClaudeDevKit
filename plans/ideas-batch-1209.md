# Ideas batch 2026-12-09

Status: started 2026-12-09 by the Lead.

## Task

Review every IDEAS.md entry that has no `Verdict:` line, as one batch (`dev-kit:project-lead`, "Plugin backlog":
more than 3 new entries go to one Manager).

Entries in the committed IDEAS.md with no verdict:
- Sessions check an owner's off-flow remark for a repeating rule gap
- Sessions handle misheard words in the owner's voice messages
- Retro reviews every kind of talk, not only talks with the owner
- Every session knows the custom compact and never asks for the built-in /compact

Three more entries sit uncommitted in the main checkout's IDEAS.md (C:/Users/korov/MyRepositories/ClaudeDevKit/IDEAS.md),
written by another project's session; copy them word for word into this branch first, then review them too:
- Tell the owner at once when a sent message is not delivered
- A rule-edit question names where the rule goes (edits the owner's global docs, outside this repo)
- Lead honours project push kinds and status sections from the profile

## Success criterion

Each entry has a `Verdict:` line with a recommendation and its reason. An entry the owner already approved in its
own words (the entry quotes his «Так») is built, not asked again; the rest that need his yes go to the Lead as
`ПИТАННЯ` (one yes/no per idea, linked ideas as one). Built entries are removed from IDEAS.md; plugin versions bumped
with release marks; lint passes.

## Spend line

Spend: ~2% of the weekly limit, estimate; API: 0 USD

## Progress

- Copied the three uncommitted entries from the main checkout.
- Build (owner approved in the entry): custom compact, undelivered message, rule-edit names place.
- Asked the Lead (ПИТАННЯ 2026-12-09): off-flow remark check, misheard voice words, Lead push kinds, retro every talk (park).
- Built: undelivered send -> messages.md "How it is sent" (+ manager retry back-link); rule-edit place -> edit-rules step 3 and global process-mistakes.md; custom compact -> global CLAUDE.md "No built-in compact" (base-rules.md is loaded by no session). dev-kit 0.1.213, rules-kit 0.1.22.
- Retro every talk: parked (Lead's ВІДПОВІДЬ). Items 1-3 wait in the owner's queue; built later after his yes.
- Also built: off-flow remark check and misheard voice words (global rules), session names as links and project push kinds/status sections (project-lead SKILL). Tests OK.
