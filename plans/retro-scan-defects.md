# Retro scan defects

BACKLOG items (defects in plugins/rules-kit/scripts/, picked by the Lead; no owner words), copied verbatim:

- [ ] Defect: the retro scan reads a sent mail as empty (`retro.py:2489`), counts `update_plan` advance calls as repeats (`retro.py:1459`) and flags questions with a question word inside as yes/no (`talk.py:154`); all under `plugins/rules-kit/scripts/`.
- [ ] Defect: the retro scan takes a chained or piped command's output as the sent letter (`mail_letter`, `plugins/rules-kit/scripts/retro.py`; L: ClaudeDevKit 7253db7f L1467, d1ffad81 L736).
- [ ] Defect: a handoff skill part runs to the end of the session, so its findings name the wrong skill; end it at the next owner message (`plugins/rules-kit/scripts/parts.py:19-22`).

Line numbers may have moved after the retro build merged on 2026-12-13; find the code by name.

Success criterion: each defect fixed with a test that failed before; the full rules-kit test set green; the three BACKLOG items ticked.

## Spend

(Manager keeps the spend line here.)
