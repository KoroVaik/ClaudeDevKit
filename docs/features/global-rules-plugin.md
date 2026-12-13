# agent-kit: a plugin of common agent rules for every project

Name: `agent-kit` (owner, 2026-12-11: «Okay»).

Status: under discussion («Discuss: Чистка правил і перенесення в плагін», plan [plans/discuss-rules-plugin.md](../../plans/discuss-rules-plugin.md)). Not built.

## Purpose
The owner's global rules are long and every session reads all of them; about half is process (git, helpers, waits,
browsers), and part of it is already enforced by dev-kit hooks that do not run where dev-kit is off (MyPC). The
reply caps live in four places with different numbers. One plugin enabled for all projects carries the common
process rules and their hooks, so the global rules keep only how to talk with the owner.

## Rules (agreed so far)
- The split: the talk style moves into this plugin too, with its convenient forms (a questions block with a
  recommendation, yes/no questions, «yes to all», Done / Didn't work buttons, session names as links, saying where a
  rule edit goes). The global rules become in effect the owner's settings for the plugin plus a few truly personal
  points: his language, his numbers, his words («прод», «помічник»), his scripts folder, notes on his PC, his
  Chrome with his sign-ins. The plugin's default numbers are softer than his.
  Why: owner, 2026-12-11: first «Окей, ідея правильна» to «talk stays global, process goes to the plugin», then
  «Можливо, винести навіть стиль розмови у плагін, щоб воно там все лаконічно було. А в глобальних лишити... якісь
  реально сугубо мої штуки», then «Чудова ідея. Що це просто налаштування до плагіна фактично. І якісь там дуже
  специфічні моменти».
- Self-contained: the plugin depends on no other plugin (not on dev-kit). It works as soon as it is enabled; a
  project's own settings file is optional and only tunes it. Other plugins may rely on it, never the reverse.
  Why: owner, 2026-12-11: «без DevKit так точно»; project settings left to the agent.
  Builder's detail (agent's choice): dev-kit and pc-kit declare `agent-kit` as required where the plugin system
  allows it, and their install check warns when it is off; the project settings live in one file in the project's
  `.claude/` folder, the owner's local overrides in one file in the user's `.claude/` folder (not in the repo).
- Open source and neutral: it lives in the public plugin repo and must make sense to anyone who forks it. No owner
  quotes, names or paths of his PC; neutral rules with default numbers. The forms themselves (the questions block,
  the recommendation line) are in the plugin; only the owner's own words and numbers (Ukrainian labels such as
  «Питання:» and «Рекомендую», his caps) stay in his global rules and a local settings file that replaces the
  defaults. Later confirmed by «Що це просто налаштування до плагіна фактично».
  Why: owner, 2026-12-11: «я не хочу, щоб цей плагін був сугубо тільки для мене... щоб на GitHub він виглядав як
  open source і далі, щоб хтось форкав».
- Windows-only parts are marked as such and switch themselves off on other systems.
  Why: owner, 2026-12-11: «можна так явно вказати в новому плагіні, що це тільки для Windows підходить».
- Contents: the talk style and its forms (see «The split»); how an agent replies (short, one question at a time, a question with a recommendation,
  a word-count check); how it works (long commands in the background, check before acting, no search from a drive
  root); how it launches helpers (a cheaper model for reading, the launch line, approval for the costliest model);
  the Windows block (shell and Python traps); the scripts folder mechanism; «say where a rule edit goes».
- dev-kit gives up everything common: its base reply rules and its generic hooks (word caps, background waits,
  shell traps, puzzled marks and the like) move into this plugin; dev-kit keeps only the project process (tasks,
  docs, the Lead and sessions). The reply caps then live in one place. Why: owner, 2026-12-11: «Так».
- Project rules lose the repeats the plugin covers (for example «commit finished work yourself» in four projects);
  their contradictions are settled on the way. Edits in other repos go through their own leads or rules.
  Why: owner, 2026-12-11: «Так».
- Commits: by default the plugin does not commit on its own. Once per project the agent asks whether to commit by
  itself, whether to push by itself and which commit rules to follow (the owner's rules shown as a ready example),
  and writes the answers into the project's settings file; it never asks again there. The owner's own «commit
  yourself» stays in his global rules, so nothing changes for him.
  Why: owner, 2026-12-11: «я розробляю не для комерції, а для себе... А хтось встановить, і воно само почне
  комітити все підряд... Краще нехай по дефолту в плагіні буде заглушка... він зобов'язаний буде перепитати, чи
  комітать самому... і які правила комітів, чи притримуватися моїх правил», then «Так».
- Ask once only for actions outside the chat or hard to undo (commits, push, files on the desktop, a browser with
  the user's sign-ins); style and cost choices (language, reply length, models) get neutral defaults and are not
  asked. Chat follows the user's language; project files (docs, commits) are in English by default and the user
  changes that himself if he wants; it is not asked. First-run setup: in the first session of a project the plugin
  sees no settings and gives the agent one line «ask the setup»; the agent asks those few questions (commits, push,
  scripts folder and the like) and stores the answers; no install script.
  Why: owner, 2026-12-11: «цей же принцип треба до інших моментів застосовувати»; on language «немає сенсу... питати
  мову файлів проєкту. Хай воно буде, як є, англійською. А якщо людина схоче, то хай міняє сама»; «так» to the agent
  asking the setup in the first session; «Так» to «chat language is not asked, it follows the user's language».
- No placeholders in context: a session never sees a default and an override with explanations. At session start
  the plugin reads the settings and gives the agent only the one resolved line («commit by yourself», «replies up to
  5 sentences»), or one line «ask about commits» while there is no answer yet; the numbers live in the checks, not
  in rule text. First check before building: does that line reach helpers and survive context compaction (not
  checked). Why: owner, 2026-12-11: «це роздуває контекст... Треба подумати, як здихатись цих плейсхолдерів із
  поясненнями, тобто з двома значеннями, динамічними і дефолтними», then «Так».
- History stays in git: long «Why: owner, date, quote» lines leave the global rules; the commit message keeps the
  quote and date, the rule keeps one short reason sentence that still tells an agent what was meant.
  Why: owner, 2026-12-11: «Все, що записується в гіті, нехай лишається в історії гіта, нащо це дублювати і забувати
  контекст».
  The same cleanup covers the plugins (the project-lead skill above all) and the projects' rules (old incident notes,
  dated one-off decisions), together with the rule-editing convention that now asks for a `Why:` line, so the quotes
  do not come back. Why: owner, 2026-12-11: «Так, треба подумати, як це зробити надійно, без використання купи
  лишнього тексту».
  A check in this plugin keeps the quotes out: an edit that adds a dated owner quote to a rule file (CLAUDE.md,
  skills, agents, rule docs) is refused with «put the quote in the commit message»; plans and feature files, which
  need the owner's words, are not watched. It costs no context, since it speaks only on a violation.
  Builder's detail (agent's choice): a quote means a `Why:` line naming the owner and a date with a quoted passage;
  rule files are `CLAUDE.md`, skills, agents, `.claude/` rule docs and the global docs folder; notes such as
  `PROGRESS.md`, plans and feature files are never refused.
  Why: owner, 2026-12-11: «Так».
- Before a rule edit the agent says where it will live (global rules, a plugin, a project) and whether it is a
  direct edit or a backlog entry, in a neutral form. Why: owner, 2026-12-11: «якраз про це і говорив, що усі такі
  зручні штуки... синтаксичний сахар, є сенс винести в плагін».
- The scripts folder: a step the user does in a console is a ready script file put in a folder on the desktop,
  deleted, and its console window closed, after the user confirms it is done (the Done label follows the user's language); the folder path is a setting, default `Desktop/Claude`; the script type follows the
  system (`.cmd` on Windows). The hook now in pc-kit moves here.
  Why: owner, 2026-12-11: «Хай буде папка [Claude] ... також в плагіні... але, звісно, варто зробити це, щоб можна
  було налаштовувати на майбутнє», then «Так».
