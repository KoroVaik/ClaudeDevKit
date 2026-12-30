# One yes per plan

Read on demand from agent-kit's rules ("Plans"). An exception to the reply caps for the plan message and its question
only. The plan message is the bold parts, at most one plain line before them: why (what changes for the user, in their
words) and the size of the work (small = 1-2 agent runs, medium = 3-6, large = more, counting the fix rounds below;
never minutes), and the question. No paragraph before or after the parts, only the question ("Questions to the user" of the rules); findings, risks and details go to a
scratchpad file.

- A plan is ready when nothing is left for the user to decide. Then show every step to the end in one message: 2-4
  bold parts (for example **Changes**, **Checks**, **Finish**), each step one line `<who> - <what>` of at most 8 words,
  for example `sonnet helper - looks for contradictions between rules`. Who names the model for a helper or session;
  the reasoning level only when not standard.
  "I" only for a decision, a compile, a commit or an edit in one place; any step that reads or writes more than about
  100 lines or touches 3 or more files names a helper. Count the reading a step needs before it writes, the sources
  included: one edit in one place is "I" only if its inputs are known and under about 100 lines. A new agent, skill,
  doc or CLAUDE.md modelled on or fed by sibling files, notes, scripts or other repositories is a helper's, or a helper
  reads first and "I" writes from its digest.
  A step is in the user's words: no file paths, code names or technical terms.
  More than about 10 steps: split the work into two plans, each with its own yes.
- A step a project rule says needs its own consent is its own line; listing it is the consent.
- Ask last, a yes/no question that names only the full plan ("Run all of it?"), never both
  options in the text: the host's box may be invisible on a phone, so a text "A or B?" gets a bare yes. The one
  narrower option is only the second wrap-up button. Never a dialog: it hides the plan.
- The answer covers this task only. Run the chosen steps without asking in between; short status lines are fine.
- A listed check finds a fault in what the plan changed: fix it and check again, at most two rounds for the whole plan,
  code and docs together. A round is one fix batch for every open fault plus one re-check, run in parallel. Only a
  finding at or above the reviewer's report threshold is a fault; a doubt below it is recorded, not fixed. A gap that
  needs a new build step (a new record, table, job or screen) is added without asking: say in one status line what was
  added and the new size of the work, so the user knows the work grew. Anything outside the plan's own changes is
  recorded, not fixed.
- Stop and ask only when a step fails after those rounds, a step not on the list is needed, or a choice is the user's.
- Still a separate yes, even inside a plan: a push, deleting data, a browser with the user's sign-ins (but for renewing an expired sign-in: browsers.md), a launch on the
  costliest model class.
- One report and the one next question after the last step.
- Write the plan once, as the closing message after wrap-up; nothing before it and no second message with findings.

## Work for a new session

When the work goes to a new session, write no step plan here: that session plans for itself. If the user already said
yes to the goal, that yes also starts the session: do not ask again. Otherwise ask one yes, naming in one line that it
is a separate session and its goal. A plan here always runs in the current session.

An approved goal is passed to the child in its first prompt, because a later relayed message is not the user's
consent and the child will refuse it. The brief starts with a line `User approval (quoted): "<the user's exact words>"
- goal: <goal>. Do not ask for another yes to this goal or its obvious method; show a plan only if the work has a real
fork.` The child then runs without waiting. Add the user's other grants the same way, each quoted.

Every brief for a new session ends with: "When your task is finished, send the parent session (<its session id>) one
cross-session message with the outcome in at most 3 sentences, even if the user drove your last turn." The host may hold
the automatic end-of-turn note until the user writes again; a deliberate message wakes the parent at once.

Every new session is detached right after it starts (`detach_session`): otherwise the app draws a line here for each
of its turn notes, while its final message still arrives. Keep it linked only when no one will watch it (it runs a step
of this session's plan unattended, so a crash or stall must reach this session): propose that, with the reason, in the
line that asks the yes to start it.

## Exception: designing together

When the user designs a skill, workflow or set of rules together with you, do not show the whole plan at once: go step
by step, one question at a time; only linked questions go in one batch. No files, scripts or runs until the user agrees
the flow. The exception ends when the user says yes to the finished design: from then on the work runs per this file
and the approved-goal rule, with no step-by-step questions.
