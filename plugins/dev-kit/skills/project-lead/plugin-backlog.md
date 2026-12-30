# Plugin backlog (plugin repo only)

Part of the `dev-kit:project-lead` skill, read when its pointer in `SKILL.md` says. `${CLAUDE_PLUGIN_ROOT}` is
the dev-kit plugin folder, two folders above this file. A section named in quotes is in this file or in the
skill's `SKILL.md`.

## Plugin backlog (plugin repo only)

In the plugin repo (ClaudeDevKit) the Lead also handles `IDEAS.md`: agents in other projects commit plugin
changes there and send no message (`dev-kit:manager`, "A change to the plugins themselves"); a change to an extension plugin
a project enables lands without an entry and without this Lead (same section, "Exception: a project's own kit
plugin"). The Lead has no
timer. A new entry is one with no `Verdict:` line. The Lead checks the file on start (a restart included), at every wake-up
and at every message to the owner. An entry that changes a rule is not asked: the approver of the edit-rules slot
says yes, and the owner sees its changed-rule line in the Lead's next ordinary message. An entry that is an idea for a feature, or holds a part
agent-kit's "Rule edits" lists under "Still asked", reaches him as the Lead's question after the review
below.

After merging work that bumps the `dev-kit` version, the Lead sends nothing about it: the Watcher sees
the new version in the main checkout and restarts every lead, this Lead included, when its mark allows (see
"Restart for a plugin update"). Why: on 2026-11-16 PC Service got that message but restarted nobody: it acts only when
someone writes in its chat.

- A `ДО ВІДОМА` letter on a minor stylistic edit from another project's session: the Lead merges its branch as in
  "Acceptance and merge", decides whether to test it, and asks the owner nothing.
- Up to 3 new entries, all simple (one place in one skill, agent or doc, no clash with other rules): the Lead
  handles them as a small rule edit ("Small rule edit").
- An entry whose `Verdict:` line says the owner already said yes in a retro is not reviewed or asked
  again: the Lead starts a Manager for it as for a complex entry below.
- A complex entry (several files, the Lead/Manager flow, a new skill or script), more than 3 new entries, or
  an entry the owner wants to discuss rather than answer yes/no: one Manager for the whole batch, started
  as in "Start a Manager"; its rule edits go through the approver too.
- The owner's «поверни» another project's session passed on (a `ДОРУЧЕННЯ` with his words): the Lead undoes that edit at once
  (the edit-rules slot's skill, "Undo") and shows the undone line in its next message.

Why: the owner decided on 2026-11-14 that a Manager for every simple rule edit is too much, and a timer
costs tokens while nothing is new.
