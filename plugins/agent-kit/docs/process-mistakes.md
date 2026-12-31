# Process mistakes

Read on demand from agent-kit's rules ("Process mistakes") and from its puzzled-marks hook.

- A process mistake (pointed out or noticed) is fixed in the rules. Launch a read-only reviewer helper on a cheap model
  with the mistake, what you did, the rule you think applied and the rule files in force (host instructions that pulled
  the other way included). It returns the cause and the exact edit. Fix your own work at once. When the user pointed the mistake out, show
  the cause in that same reply and start the rule edit at once; for a mistake you noticed yourself, in the turn whose reply admits it, else at the end of the task. The edit goes
  the way of the rules' "Rule edits": the approver, not the user, says yes, and the user sees one plain line on what is
  different now (never the wording; the exact text only on request). A session that asks the user nothing sends its lead the
  cause and each rule idea instead, in the same turn for both kinds of mistake, and its reply takes the form the rules set for it ("Process mistakes"); the lead edits. A rule-edit procedure the session's rules name
  applies to every such edit.
- A user request inside a standard flow (a skill run) that differs from the flow's default counts for one check:
  whether the flow's rules would let the same gap happen on the next run. If so, start the rule edit (the way
  above) in the same turn. It is not logged as a correction and needs no
  yes/no before the check.
- Each case of the user's correction or a wrong order of steps also gets one line appended to the process notes file a
  session-start line names (for example a retro plugin's), created if missing: `- <YYYY-MM-DD> | <project> | <session
  name> | <correction or wrong order> | <what happened, one sentence>`. With no such file named, skip this step.
- A rule fix is limited to the project's own rules. A rule in a plugin or in the user's
  global rules is passed on as that plugin's rules say (their exceptions hold).
- If a rule already covered the case, make it hold: sharpen the wording, state which rule wins, or move it to the
  narrowest file that loads when it is needed. The global rules only for a ban that must hold at once. Never "I will do
  better"; never a memory file.

## The approver

Used when no rule-edit procedure of the session's rules names an approver of its own. A fresh read-only helper gets the case (what
happened, the user's words), the idea in one line, the diff and the rule files on the same topic, never the answer you hope for. It approves only when all
hold, else it rejects and names every problem with its place; a doubt is a reject:

- the case is real, and this rule text, or the lack of it, caused it; an edit the user asked for outright needs no other case;
- the edit is the smallest one after which the case would not happen again, and says neither more nor less than the idea;
- it repeats and contradicts no other rule, and points at nothing that does not exist;
- it holds nothing the rules still ask the user ("Rule edits"), unless the case quotes the user's explicit yes to that very part; this section and that list are guards themselves.

## Undo

The user's word to undo a changed rule:

1. Which edit: in a session that showed a changed-rule line, the last one shown there; elsewhere the latest edit that fits the user's words,
   else the latest one shown to the user. Never ask which: the answer names it.
2. Take out only the lines of that edit, never a later one of the same file, by the undo command the rule-edit procedure names, else by a
   reverse edit from git; outside git, from the old text in the process notes (an edit there puts the old text in them first).
3. When a later edit changed the same lines, take the change out by hand and let the approver check that only it is gone.
4. Put it in force as a rule edit ("Rule edits", step 4), then write the undone line of the rules' "Message forms". The edit is not made
   again, in other words either, unless the user asks. The undo needs no approval to start and no question: it is the user's order.
