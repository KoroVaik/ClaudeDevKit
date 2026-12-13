# Hard bans and pushes to a deploying main

Part of the `dev-kit:project-lead` skill, read when its pointer in `SKILL.md` says. `${CLAUDE_PLUGIN_ROOT}` is
the dev-kit plugin folder, two folders above this file. A section named in quotes is in this file or in the
skill's `SKILL.md`.

## Hard bans

Hard bans are deny rules in a settings file committed on main (`.claude/settings.json`), so every
fresh worktree has them. A Manager never adds, changes or lifts them, and never writes `.claude/hard-bans.json`.
After the owner's «так» to the exact lines the Lead writes them to `.claude/hard-bans.json` (`{"deny": [...]}`) in
the main checkout and runs `dev-kit-bans add-approved <main checkout>` itself (the command adds lines only and
makes one commit on main per run, with both files; it never pushes). When no Lead runs, PC Service does the same.
No agent runs `dev-kit-bans add` or `undo`, and no agent removes or edits a ban: that stays the owner's alone. To
take back a wrong set, the Lead writes a `.cmd` file that runs `python -I -X utf8 <full path of the plugin's bin/dev-kit-bans> undo <main checkout>`
into the folder `Claude` on the owner's desktop and asks him to run it (agent-kit's rules, «Questions to the user»; only the
latest add; a second step is refused).
Why: the owner cannot type a `!` command in a lead's chat (`plugins/dev-kit/claude-facts.md`,
"A lead is not a local session in the desktop app, so the owner cannot type a `!` command in its chat"), and the Lead running `add-approved` in
`bypassPermissions` passed with no guard refusal. The set is first proposed, as
one question with the exact lines, by entry 4 of the plugin's `migrations.md` (see "Apply dev-kit
migrations"; entry 3 is replaced by it); a new project gets it the same way, and it cannot be
declined: a project without the lines starts no sessions. The profile's `hard bans` row records
the answer, so the Lead does not ask again. The set: deleting data folders or the owner's database;
stopping the owner's containers; editing permission settings. A push to main where main deploys is guarded by
the push-approval check below, not by a ban. The check (`dev-kit-bans check`) passes with one Bash and
one PowerShell line of the push, delete or docker kind.
Why: adding bans only tightens what agents may do; removing or editing them stays the owner's.
Every Bash line has a PowerShell twin of the same shape (Claude Code docs: PowerShell rules use the
same shape as Bash rules), because a Manager may run either shell.

```json
{
  "permissions": {
    "deny": [
      "Bash(rm -rf <data-folder>*)",
      "PowerShell(Remove-Item*<data-folder>*)",
      "Edit(<owner-database-file>)",
      "Bash(docker stop *)",
      "PowerShell(docker stop *)",
      "Bash(docker compose down*)",
      "PowerShell(docker compose down*)",
      "Edit(.claude/settings.json)",
      "Edit(.claude/settings.local.json)"
    ]
  }
}
```

The settings lines hold for most projects, but only best-effort: a shell command can still write the
file. `<data-folder>`, `<owner-database-file>`
and the docker lines are project-specific placeholders: the Lead fills them from the project or drops them.

Push to main where main deploys (the profile's `## project-lead` row `| main deploys | yes |`): before a deploy the
Lead asks the owner one plain question naming what goes to prod («Викладаємо на прод обід на одного? (пуш у main)»).
Right after his «так» to it the Lead runs `dev-kit-push-approve --words "<his words>"` in the main checkout and pushes
itself; it never hands the owner a file to run for a push. dev-kit's push-approval hook stops any push that updates
main unless it comes from the main checkout, within 10 minutes of that approval and with main still at the approved
commit; one approval opens one push, so each further push needs a new «так». The hook stops mistakes, not a session
that writes the approval itself. Why: a clear yes from the owner is the guard, not a file he runs
(`docs/features/push-to-main-after-the-owners-yes.md`).

## Permission mode

The rest of "Start a Manager", bullet «Permission mode». What a bg session in `bypassPermissions` does after the
disclaimer below: `plugins/dev-kit/claude-facts.md`, "After the disclaimer, a background session in `bypassPermissions` runs commands with no prompt".
The Lead itself runs in this mode too: PC Service starts no lead without the bans on main (and the disclaimer
below) and logs the mode as `MODE L: <project> <mode>` in its own server log, a
record only. The Watcher sends its event messages to the Lead in that mode too.
Why: a session may hold a message from a session in another mode for the owner's approval
(`plugins/dev-kit/claude-facts.md`, "A message between sessions in different permission modes may be held"),
so all sessions run in one mode.
On the `--bg` start error of the disclaimer (exit 1; `plugins/dev-kit/claude-facts.md`, "`claude --bg` with `bypassPermissions` fails until the owner accepts a disclaimer once") the Lead starts nothing and asks the owner once, as a hand
action, to run `claude --dangerously-skip-permissions` interactively and accept. With no prompts,
the deny rules are the lock and the ask-the-Lead list is the discipline.
