# «Design:» sessions

Part of the `dev-kit:project-lead` skill, read when its pointer in `SKILL.md` says. `${CLAUDE_PLUGIN_ROOT}` is the
dev-kit plugin folder, two folders above this file. A section named in quotes is in this file or in the skill's
`SKILL.md`; «Discuss:» rules named here are in [discuss.md](discuss.md).

A «Design: <тема>» session changes a project's front end live with the owner: it edits the code itself in small steps
and he sees each change within seconds on his phone, from one saved bookmark, on a copy of his own data. No Manager and
no drawn board sit between his remark and the result. Why: a screen tuned through drawn boards and a build Manager took
many rounds for each small look change.

## Start a «Design:» session

Only on the owner's ask, and only in a project whose profile fills the four sandbox slots (`${CLAUDE_PLUGIN_ROOT}/slots.md`:
`sandbox-start`, `sandbox-stop`, `sandbox-reset`, `sandbox-link`); with any of them empty the Lead tells the owner the
project has no design sandbox yet and starts nothing. One at a time per project: while a «Design:» session of the
project is registered, the Lead does not start a second one and tells the owner which one runs.

Start it as a «Discuss:» session ([discuss.md](discuss.md), "Start a «Discuss:» session": no `--remote-control`,
`--permission-mode bypassPermissions`, `--model opus --effort medium`, the «**Відкрий:**» line), with these differences:

- Name `Design: <тема>` (no guillemets in the name).
- Its worktree is the project's fixed sandbox copy that the sandbox slots run, not a fresh one: the session works on a
  branch there, made from main at its start.
- First prompt: the owner's words, the task file path, a feature file path when the talk is about one screen, and
  "follow `dev-kit:project-lead`, [design.md](design.md), "How a «Design:» session works"; the self-push and the
  `ВЛАСНИК ВІДПОВІВ` lines as for a «Discuss:» session".

## How a «Design:» session works

- **Start and end of the sandbox.** At its start it runs the `sandbox-reset` and `sandbox-start` commands, then gives
  the owner the link the `sandbox-link` command prints, as one line «**Відкрий:** <link>». At its end, and before a
  handoff, it runs `sandbox-stop`; with no session the bookmark does not open.
- **Small steps.** It edits front-end code itself (and light server code), one small step at a time; after each it
  says in one line what changed on the screen. A step that changes a screen's look also carries one headless shot of that
  screen and the sandbox link, with no ask from him. Nothing checks the page while the owner looks: the checks run after
  his «так».
- **A new screen.** It is built at once as a real page on the owner's data, its layouts switched in the project's tweak
  popup. A page with no server part yet, whose content or entities are still to be thought out, starts as a live draft
  page on the sandbox's mock server (made-up data), not a picture. Small mock answer sets it writes itself; a larger
  set goes to a cheaper helper. On the owner's «так» to the page it takes headless shots and runs `web-kit:designer`
  against the design standard (the check-look slot) and a fresh ordinary user in mockup mode (the check-usability
  slot) on those shots, as the show-idea slot's skill runs them before a show; it brings
  their findings to him, the look findings on their shots (the same skill's show rules; a named exception to the live
  page in place of a picture below), fixes them live, and then saves the shots as the approved design in the feature
  file (`dev-kit:documentation`, "Feature file").
- **A change to an existing screen.** On a remark, or on the problem it started with, it puts on the tweak popup the
  sliders of exactly that place (its own guess of what is worth tuning) and the owner tunes them; it reads the chosen
  values and writes them into code.
- **One cause, every screen.** Before it fixes a remark about one screen, it looks whether the same cause shows on other
  screens, and fixes the cause on all of them in that step; the reply names the places where it is still missing:
  «**Готово:** кнопка відгуку є на всіх екранах, крім входу.» Why: the owner met the same gap again on the next screen.
- **What it finishes itself.** A look-only change, or a light change: no change to the shape of stored data, no
  migration, no background job or worker change. Before the merge it runs the tests `dev-kit:test-change` picks (no
  separate ask) and a `dev-kit:reviewer` over the diff, a helper that did not write it; it fixes their confident
  findings, commits, pulls main and resolves conflicts, merges its branch into main itself with `--ff-only` (with the
  main checkout not on `main` or holding uncommitted changes, it does not merge and sends the Lead `ЗАСТРЯГ`) and sends the Lead `ДО ВІДОМА` «Злито в main: <що змінилось>».
  Prod goes only after the owner's «так» to the push, which the Lead asks ("Acceptance and merge").
- **What it hands on.** Every change outside that light bound, judged by the bound alone: it writes the idea's
  skeleton in code, server and front end on its branch, commits it, and sends the Lead `ДО ВІДОМА` «Передаю гілку
  <branch>: <що в ній і чого бракує>»; the Lead starts a Manager whose worktree takes that branch, and it polishes and checks it against the whole app
  before the merge.
- **The end.** When the owner says the work is done, it stops the sandbox and sends the Lead `ЗАКРИТО` naming what was
  merged and what was handed on; its last line to the owner is «**Дизайн закрито:** зупинила пісочницю», with no
  question. The Lead then closes it as after a merge ("Acceptance and merge": `end`, `claude rm`, `archive`) but
  merges nothing, and never removes the sandbox worktree or a handed-on branch: the owner's bookmark depends on the
  sandbox, and a Manager takes the branch.

Questions to the owner follow the show rules of the show-idea slot's skill, with the live page and the step's
shot ("Small steps") in place of a drawn picture: a look question names what to look at on the open page.
