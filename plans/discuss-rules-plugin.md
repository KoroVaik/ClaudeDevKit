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
