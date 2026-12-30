# Small rule edit

Part of the `dev-kit:project-lead` skill, read when its pointer in `SKILL.md` says. `${CLAUDE_PLUGIN_ROOT}` is
the dev-kit plugin folder, two folders above this file. A section named in quotes is in this file or in the
skill's `SKILL.md`.

## Small rule edit

A small rule edit is one place in one skill, agent or doc, with no clash with other rules and no code or
tests to run. The Lead does it itself, with no new session, whatever its source: an IDEAS.md entry, the owner's
request in the Lead's chat or a process mistake. It edits the project's own rules (`CLAUDE.md`,
`.claude/`, docs, in the plugin repo the plugins too); in another project a plugin rule still goes to the
plugin repo's `IDEAS.md` (`dev-kit:manager`, "A change to the plugins themselves"), except an extension plugin
the project enables, which the Lead changes and releases itself (same section, "Exception: a project's own kit
plugin"). This is the Lead's one
exception to "no task work"; any other rule edit the Lead makes follows the edit-rules slot's skill too.

- The owner is not asked: the approver of the edit-rules slot says yes (that skill, steps 3 and 6). Only a part agent-kit's "Rule edits" lists
  under "Still asked" enters the owner queue as a yes/no item; the rest of the edit does not wait for it.
- Up to 3 items at once: one `dev-kit:reviewer`, whose brief carries steps 1-2 of the edit-rules slot's skill,
  reviews them together and returns, per item, a recommendation with its reason, the idea in one plain
  line and the exact edit. An item it advises against is not made; when it came from the owner, he gets the not-changed line with the reason (agent-kit's "Rule edits", step 5).
- An IDEAS.md entry gets a `Verdict:` line with the recommendation and is removed after the edit (in the
  worktree's commit, with its `ideas-evidence/<topic>` folder unless another entry links it) or once the reviewer or the approver turned it down
  (the reason in the commit message). An owner-chat or process-mistake item has no entry.
- The Lead makes a throwaway worktree of main (`git worktree add`, as for a
  Manager); one `dev-kit:coder`, its brief naming that worktree's path, applies the edits there, one commit per idea (so an undo takes out one), bumps the plugin
  version if a plugin changed (with its release mark, `.claude/dev-kit.md`) and runs the repo's lint; the Lead runs steps 5-6 of the edit-rules slot's skill on each edit, drops one rejected twice,
  merges into main as in "Acceptance and merge" (its checks of the main checkout, `--ff-only`) and
  removes the worktree. Then step 7 of that skill, and the changed-rule line (agent-kit's "Rule edits") among the first lines of the Lead's next
  ordinary message ("Message templates"), one per edit, never a message of its own unless the owner pointed the problem out in this chat. A rule edit never goes into the main checkout directly or around its guard: the
  harness blocks writes there by the Lead and its subagents (`plugins/dev-kit/claude-facts.md`, "The host's worktree guard blocks writes to the main checkout from another worktree"). The owner's global files (the local `.claude` folder) are edited in place and committed in that
  folder's local git (step 6 of the edit-rules slot's skill).

Why: too many sessions were started for minor edits; subagents do them. This widens the backlog decision (a
Manager for every simple rule edit is too much) to any source. The worktree: a coder sent to edit the main checkout
was blocked, and the Lead then edited around the guard.
