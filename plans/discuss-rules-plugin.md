# Discuss: clean the rules and move global ones into a plugin

Status: discussion started 2026-12-11 by the Lead on the owner's «так».

## Owner's words (2026-12-11, in «Discuss: Нові сесії з телефона», passed to the Lead)

Context: he asked «чи можна підключати плагіни на рівні глобальних правил?» and heard «так, плагін можна ввімкнути
для всіх проєктів» (as pc-kit). Then: «Тоді скажи [Ліду], що потрібно подумати, що можна винести в плагін для
глобальних правил. Тобто, щоб почистити і глобальні правила, і по проектам, по іншим плагінам, позбирати якісь речі,
покращити. Бо я не знав, що так можна, а ти не пропонував. От, наприклад, момент коли я прошу змінити щось в правилах,
я б хотів би, щоб у всіх сесіях писалось, де буде зміна цього правила, в якому плагіні, проєкті, чи глобально, чи ще
десь.»

Fact for his example: since 2026-12-11 the global rules already ask «Записати?» with brackets naming where the rule
will live and whether it is a direct edit or a backlog entry (C:/Users/korov/.claude/CLAUDE.md, first bullet of «Check
before you act or agree»).

He then said «Так» to: «Запустити нову сесію «Discuss: Чистка правил і перенесення в плагін»? (обговоримо, що з твоїх
загальних правил винести в плагін)».

## Where the rules live now

- Global: C:/Users/korov/.claude/CLAUDE.md and C:/Users/korov/.claude/docs/ (local git in C:/Users/korov/.claude).
- Plugins in this repo: plugins/dev-kit, rules-kit, spend-kit, pc-kit, web-kit, unity-kit and others.
- Projects: C:/Users/korov/MyRepositories/<project>/CLAUDE.md and .claude/ (Job, Prishch, Zhratva, MyPC and others).

## Open for the talk

What moves into a plugin enabled for all projects (new or existing), what stays global, what is duplicated or stale
across global, project and plugin rules, and the order of the work. Not agreed yet. The build is planned in this
repo; edits in other repos go through their own leads or rules.

## Owner's approval

Agreed in the talk on 2026-12-11, point by point (each with the owner's words): the rules of the new plugin are in
[docs/features/global-rules-plugin.md](../docs/features/global-rules-plugin.md), «Rules (agreed so far)». In short:

1. A new plugin `agent-kit`, enabled for all projects, in this public repo; it depends on no other plugin, works
   with no project settings, is neutral (no owner quotes, names or PC paths); Windows-only parts marked and off
   elsewhere.
2. It carries the talk style with its convenient forms and the common process rules (replies, how an agent works,
   helpers, the Windows block, the scripts folder, «say where a rule edit goes»), with the generic hooks moved from
   dev-kit (base reply rules, word caps, background waits, shell traps, puzzled marks) and from pc-kit (scripts
   folder). dev-kit keeps only the project process.
3. The owner's global rules become his settings for the plugin plus truly personal points (language, his numbers,
   his words, the path of his scripts folder, his PC notes, his Chrome); the forms and the scripts-folder mechanism
   are in the plugin.
4. Defaults: actions outside the chat or hard to undo (commits, push, desktop files, a browser with sign-ins) are
   asked once per project in a first-run setup the agent runs itself (no install script) and the answers are
   stored in the project; style and cost choices get neutral softer defaults; chat follows the user's language,
   project files are English by default and not asked. No placeholders in context: a session gets only the one resolved line at start.
5. Cleanup: project rules lose repeats the plugin covers; dated owner quotes leave global rules, plugins (the
   project-lead skill first) and projects for git history, keeping one short reason; a hook refuses new dated quotes
   in rule files (not in plans or feature files); the rule-editing convention that asks for `Why:` changes with it.

Order of the work (agent's choice): (a) check first that a line given at session start reaches helpers and survives
context compaction; (b) build `agent-kit` and move the hooks and base rules into it, dev-kit and pc-kit relying on
it; (c) move style and process out of the global rules, leaving the settings; (d) clean dev-kit, the other plugins
and the projects (other repos through their own leads), with the quotes hook. Global rule edits go through
`rules-kit:edit-rules`.

### Gaps found by the rules scan (2026-12-11), for the builders

The owner asked for a surface scan of all rules before closing; it found gaps in machinery, not in what was agreed.
They are settled by the agreed principle (generic goes to agent-kit, the owner's own goes to his settings, project
process stays in dev-kit) and are part of the build:

- The owner's local caps file now read by dev-kit hooks and `plugins/rules-kit/scripts/user_values.py` moves to
  agent-kit's own settings path, with a move step, so no hook loses the owner's caps.
- `plugins/rules-kit/scripts/talk.py` names global sections («Check before you act or agree» and others): point it at
  agent-kit's rules plus the owner's settings; decide whether it shares the word count with agent-kit's hook.
- `plugins/rules-kit/templates/global-rules-subscription.md` is rewritten for the new split (agent-kit rules plus the
  owner's settings file).
- `dev-kit:rules-checker` and the install check compare the owner's settings with agent-kit's defaults instead of
  the global rules with dev-kit's base rules; the check moves with the base rules.
- `plugins/dev-kit/hooks/puzzled-marks.py` hard-codes the global process-mistakes doc: in agent-kit the doc path is a
  setting or the doc ships neutral with the plugin.
- Message forms: dev-kit's base «First lines» (bold labels), the project-lead templates and the hooks
  `lead-reply-form.py`, `message-form.py` keep one source; the form goes to agent-kit, the owner's labels to his
  settings; Lead-only templates stay in dev-kit.
- Homes of the remaining global sections: «Stay in the session's project» (with the `other-repo-editor` helper),
  «Scheduled routine runs», the Fable-launch doc, push modes, the memory rules and «One yes per plan» are generic
  (agent-kit, or dev-kit where they are project process); the custom compact, the jargon list and the PC notes are
  the owner's own.
- Rule-editing process has one owner: `rules-kit:edit-rules`; agent-kit carries only «say where a rule edit goes»,
  and the dev-kit slot, the project-lead «Small rule edit» and the rules-checker point to it.
- Stale items join the cleanup: `pult@korov-dev` in the user settings, the leftover `plugins/pult` folder (already
  queued in PROGRESS), the «P:» prefix code (`lead-reply-form.py`, `pc-kit/rules/hub.md`, `status-page.py`), the
  `pult` name in the gallery-pilot profile.
- Project contradictions (KnowledgeBase branch rule vs worktrees, Zhratva «no AI attribution», the
  Zhratva-design-sandbox copy, glued lines in Pult) are decided with each project's lead, not by this plan.

## Build log

Spend: ~1% of the weekly limit, estimate; API: 0 USD.

### (a) Session-start line: helpers and compaction (checked 2026-12-11, Claude Code 2.1.341)

Probe: a throwaway plugin (`--plugin-dir`, headless `claude -p`, haiku) whose `SessionStart` hook returns
`additionalContext`; then `/compact` on the resumed session and a question.

- A helper (subagent) does NOT see the `SessionStart` line (answered NONE).
- A `SubagentStart` hook's `additionalContext` DOES reach the helper.
- After `/compact` the line is gone unless the hook prints it again: `SessionStart` fires with source `compact`
  (also `resume`), and a hook that prints on every source keeps it; one that prints only on `startup` loses it.
- Consequence for agent-kit: its one resolved line is printed on every `SessionStart` source and again on
  `SubagentStart`.

### (b) Build, slices 1-2 (2026-12-11)

- Slice 1: `plugins/agent-kit` 0.1.0 with the session line (every SessionStart source and SubagentStart) and the
  hooks windows-traps, noop-commands, variable-rm, puzzled-marks (dev-kit) and owner-scripts (pc-kit); stubs at old
  paths; dev-kit install check warns when agent-kit is off.
- Slice 2: reply values (`values.json`, overrides under `values` in `~/.claude/agent-kit.json`, fallback to
  `~/.claude/dev-kit/overrides.json`), word-caps (dev-kit keeps a thin lead-only Stop hook), long-commands
  (`long_commands` setting plus the old profile rows). wait-hint stays in dev-kit (records store).
- Owner's local `~/.claude/agent-kit.json` written: commit/push "rules", scripts folder, process-mistakes doc,
  `skip_title_prefixes` for L:/P:/Retro/Docs. His `values` still come from overrides.json (move in step c).
- Open: a dev-kit user without `L:` in `skip_title_prefixes` gets lead hints from both hooks; the first-run setup
  should add dev-kit's prefixes, or dev-kit's install check should say so. Sessions started before the release lose
  the non-lead caps check until restart.
- Slice 3: dated-quotes hook in agent-kit, OFF by default (`dated_quotes_check`), turned on in (d) together with the
  edit-rules `Why:` convention change (`plugins/rules-kit/skills/edit-rules/SKILL.md` steps 4 and 6 still ask for
  quotes); talk.py finds rules moved into agent-kit; the rules check also watches agent-kit's values and rules.
- Slice 4: `plugins/agent-kit/rules.md` holds the reply rules and message forms (reference text, not yet given to
  sessions); `templates` moved to agent-kit `values.json`; dev-kit base-rules keeps the Lead part.
- (b) done 2026-12-11. For (c): give `rules.md` to sessions (resolved numbers, through the session line) when the
  global style leaves; rewrite `plugins/rules-kit/templates/global-rules-subscription.md`; move the owner's `values`
  from `~/.claude/dev-kit/overrides.json` into `~/.claude/agent-kit.json`.

### (c) and (d) (2026-12-12)

- (c): agent-kit 0.2.0 carries the generic rules (`rules.md`, 23 sections, resolved from values, given to sessions
  over five hook slots of at most 9,000 characters: a hook's context over 10,000 characters is cut to a preview, see
  claude-facts) and docs (`plugins/agent-kit/docs/`). The owner's new global files, settings and a line-by-line
  mapping are in `plans/agent-kit-owner/`; the Lead applies them at merge (`MAPPING.md`, «Apply at merge»).
  Live probe: a session gets all 23 sections whole; a helper gets the `to: all` sections; the slots may arrive out of
  order (sections are independent).
- (d): dated owner quotes removed from all plugin rule files (one short reason or nothing), the «P:» prefix code in
  reply-form, hub and status page removed, the edit-rules skill puts the owner's words in the commit message, and
  the quotes check is on in the owner's settings.
- For the projects' leads (not done here): drop rules agent-kit now covers (for example «commit finished work
  yourself»), dated quotes, and the pointers to deleted global docs listed in `MAPPING.md`; the project
  contradictions of the gaps list are theirs too. Left `P:` handling in sessions.py, mailbox, retro, serverlog and
  pc-kit scripts goes with the PROGRESS cleanup due 2026-12-19.
