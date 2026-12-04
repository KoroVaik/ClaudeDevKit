# A background session in bypassPermissions stopped on a permission prompt

Status: started 2026-12-04 (M: Запит дозволу у фоновій сесії), from L: Zhratva on the owner's ask.

Owner's words (2026-12-04, L: Zhratva): «Чому воно юзає заборонену команду? Такі команди є сенс виконувать тіки через тебе»; then «Напиши дев кіт ліду хай розбереться».

What happened (reported by L: Zhratva): Manager «M: Правки пілоту» (bg, --permission-mode bypassPermissions, Opus) was blocked on a permission prompt (claude agents --json: waitingFor «permission prompt») for a Bash command with `rm -rf $J/$b` (a variable path) in a for loop, followed by web-kit-shot. Zhratva settings and the user settings have no ask rules; no dev-kit hook returns ask; Zhratva hard bans deny only data-folder deletes. claude-facts.md says a bg session in bypassPermissions runs commands with no prompt, which this contradicts.
L: Zhratva's proposal (not approved by the owner): a rule for Managers - no rm -rf with a variable path. The owner's own idea: route such commands through the Lead.

Success criterion: the cause is found and checked (which layer asks: Claude Code's own safety check, a hook, a settings rule), the fact is recorded in plugins/dev-kit/claude-facts.md through dev-kit:facts-keeper, and a fix is in place so a Manager never stops on an owner approval for this kind of command (the cheapest reliable fix: a rule, a hook or a tool change), with the reason the owner's idea of routing through the Lead is or is not taken.
