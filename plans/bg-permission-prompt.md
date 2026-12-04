# A background session in bypassPermissions stopped on a permission prompt

Status: started 2026-12-04 (M: Запит дозволу у фоновій сесії), from L: Zhratva on the owner's ask.

Owner's words (2026-12-04, L: Zhratva): «Чому воно юзає заборонену команду? Такі команди є сенс виконувать тіки через тебе»; then «Напиши дев кіт ліду хай розбереться».

What happened (reported by L: Zhratva): Manager «M: Правки пілоту» (bg, --permission-mode bypassPermissions, Opus) was blocked on a permission prompt (claude agents --json: waitingFor «permission prompt») for a Bash command with `rm -rf $J/$b` (a variable path) in a for loop, followed by web-kit-shot. Zhratva settings and the user settings have no ask rules; no dev-kit hook returns ask; Zhratva hard bans deny only data-folder deletes. claude-facts.md says a bg session in bypassPermissions runs commands with no prompt, which this contradicts.
L: Zhratva's proposal (not approved by the owner): a rule for Managers - no rm -rf with a variable path. The owner's own idea: route such commands through the Lead.

Success criterion: the cause is found and checked (which layer asks: Claude Code's own safety check, a hook, a settings rule), the fact is recorded in plugins/dev-kit/claude-facts.md through dev-kit:facts-keeper, and a fix is in place so a Manager never stops on an owner approval for this kind of command (the cheapest reliable fix: a rule, a hook or a tool change), with the reason the owner's idea of routing through the Lead is or is not taken.

## Finding of the first Manager (2026-12-04, stopped by the Lead after the owner's «Так»)

The first Manager itself stopped on the same permission prompt (claude agents --json: waitingFor «permission prompt»), in bypassPermissions, on a Bash call whose text held `rm -rf $J/$b` inside a quoted `claude -p` prompt (a probe). So the ask comes from Claude Code's own check of the command text, not from settings or hooks, and it fires even when the risky part is only inside a quoted string. Do not run such a command again to test it; take this as the observed record and work from it.

## Diagnosis (second Manager, 2026-12-04)

Cause (docs, code.claude.com/docs/en/permission-modes, "Actions no mode auto-approves"): Claude Code never auto-approves, in any mode including `bypassPermissions`, "Recognized `rm` and `rmdir` critical-path removals ... and Bash commands flagged `Dangerous rm operation not ruled out`". Critical paths are the root, a direct child of root, home, drive roots, the working directory and its parents; a target that starts with a shell variable counts, because the check cannot rule out an empty variable (`rm -rf $J/$b` with J empty is `rm -rf /<name>`, a direct child of root). The check reads the command text, so a quoted string (a `claude -p` prompt) trips it too (first Manager's finding). No allow rule and no PreToolUse hook `allow` approves it; a deny rule or a hook `deny` still works in every mode. In a background session the prompt has nobody to answer it: the transcripts show the session sat on it about 2 minutes (Zhratva f741c8aa, line 954 at 16:08:43Z, result line 977 at 16:10:44Z), then got an error result "Permission for this command was denied by a built-in Claude Code safety check ... (the permission prompt timed out, or none was shown). The command was NOT run. Dangerous rm operation detected in `rm -rf $J/$b`. The target '$J/$b' is a shell variable expansion" and went on. In Zhratva J was a literal job tmp path and b a loop name, so the delete itself was harmless. The first Manager (53b79ca6, line 144) got the same denial for the text inside its quoted prompt, with the note that a quoted rm is parsed again, so a `${J:?}` guard inside quotes does not help. While it waits, the owner sees a pending permission prompt in the Claude app.

Not a settings rule, not a dev-kit hook: confirmed by the Zhratva report (no ask rules, no ask hook) and by the docs line above.

Owner's idea (route such commands through the Lead): not taken. The Lead is also a Claude Code session and gets the same prompt; relaying it only moves the hang to the Lead and makes the owner approve a delete an agent can write safely. Better: the command is never sent in that form.

Fix plan: a dev-kit PreToolUse hook check (Bash and PowerShell) that refuses at once, with a rewrite hint, any `rm`/`rmdir` whose target starts with a variable or command substitution (quoted or not, in a quoted string too, as Claude Code's own check does). The agent gets a refusal in a second instead of a hang, and rewrites with a literal path or Python `shutil.rmtree` on a checked path. Unit tests in `tools/tests`. Fact recorded in claude-facts.md via dev-kit:facts-keeper (the bypass entry gets this exception).

## Done (second Manager, 2026-12-04)

- Hook `plugins/dev-kit/hooks/variable-rm.py` (dev-kit 0.1.175) refuses at once a recursive rm or rmdir whose target starts with a variable or command substitution, in quoted text too, with the working forms (literal absolute path, or Python shutil.rmtree on a checked path). Feature: docs/features/stop-an-rm-the-safety-check-holds.md.
- Fact recorded in claude-facts.md by dev-kit:facts-keeper: "An rm with a variable path asks for permission even in bypassPermissions"; the "runs commands with no prompt" entry names the exception.
- Checks: tools/tests/test_variable_rm.py passes; lint 0 errors; a dev-kit:reviewer (sonnet) found nothing confident, its doubts on gaps (./$x, ~/$x, env, sudo -u) are fixed, the rest are Open items in the feature. Not checked live: whether the hook's deny really comes before Claude Code's prompt (docs say hooks run before the permission prompt); a live check would itself risk a prompt.
- Full suite: two failures outside this change (test_retro "expired" status, test_spend units 0), both date-dependent and in files this change does not touch; the suite also ran past 15 minutes in the PowerShell watcher tests.
- Spend: ~1% of the weekly limit, estimate; API: 0 USD.
