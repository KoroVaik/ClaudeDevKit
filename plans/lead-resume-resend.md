# A plain Lead resume re-sends the project-lead skill

BACKLOG item (defect, picked by the Lead; no owner words), verbatim:

- [ ] Defect: a plain Lead resume with no handoff and no restart re-sends `/dev-kit:project-lead` (`plugins/pc-kit/scripts/resume-lib.ps1:126, 133-136`); check first that `lead-reply-form.py` and spend attribution still know the Lead.

Success criterion: a plain resume of a Lead (no handoff, no restart) no longer re-sends the skill line, while the checks that recognise a Lead session (the Lead reply form hook, spend attribution) still recognise it after such a resume; tests cover it; the BACKLOG item is ticked.

## Spend

(Manager keeps the spend line here.)
