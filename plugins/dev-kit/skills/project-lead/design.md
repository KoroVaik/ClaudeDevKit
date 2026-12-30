# «Design:» sessions

Part of the `dev-kit:project-lead` skill, read when its pointer in `SKILL.md` says. `${CLAUDE_PLUGIN_ROOT}` is the
dev-kit plugin folder, two folders above this file. A section named in quotes is in this file or in the skill's
`SKILL.md`; «Discuss:» rules named here are in [discuss.md](discuss.md).

A «Design: <тема>» session changes a project's front end live with the owner: it edits the code itself in small steps
and he sees each change within seconds on his phone, from one saved bookmark, on a copy of his own data. No Manager and
no drawn board sit between his remark and the result. Why: a screen tuned through drawn boards and a build Manager took
many rounds for each small look change.

## Start a «Design:» session

Only on the owner's ask: he names a design session, or what he asks for is fixing front-end things live with him (the
Lead then starts this kind at once, not a «Discuss:» one or a Manager per fix, and asks nothing). Only in a project whose profile fills the four sandbox slots (`${CLAUDE_PLUGIN_ROOT}/slots.md`:
`sandbox-start`, `sandbox-stop`, `sandbox-reset`, `sandbox-link`); with any of them empty the Lead tells the owner the
project has no design sandbox yet and starts nothing. One at a time per project: while a «Design:» session of the
project is registered, the Lead does not start a second one and tells the owner which one runs.

Start it as a «Discuss:» session ([discuss.md](discuss.md), "Start a «Discuss:» session": no `--remote-control`,
`--permission-mode bypassPermissions`, `--model opus --effort medium`, the «**Відкрий:**» line), with these differences:

- Name `Design: <тема>` (no guillemets in the name).
- Its worktree is the project's fixed sandbox copy that the sandbox slots run, not a fresh one: the session works on a
  branch there, made from main at its start.
- First prompt: the owner's words, the task file path, a feature file path when the talk is about one screen, and
  "follow `dev-kit:project-lead`, [design.md](design.md), "How a «Design:» session works"; for the self-push, waiting, `ВЛАСНИК ВІДПОВІВ`, and what to ask him
  yourself, "The talk" of [discuss.md](discuss.md)".

A running session that should become a «Design:» one: [discuss.md](discuss.md), "Change a session's kind".

## What a compact keeps: «Design:» session

Read at the handoff skill's save, besides its template:

- Every idea put off («decide later»), the owner's or its own, each with when or after what to come back to it.

Why: an idea put off was lost at a compact.

## How a «Design:» session works

- **Start and end of the sandbox.** At its start it runs the `sandbox-reset` and `sandbox-start` commands, then gives
  the owner the link the `sandbox-link` command prints, as one line «**Відкрий:** <link>». At its end, and before a
  handoff, it runs `sandbox-stop`; with no session the bookmark does not open.
- **Small steps.** It edits front-end code itself (and light server code), one item (one remark of his) at a time.
  A remark that names no defect («не подобається, як розставлені») is first judged over the whole screen (order,
  grouping, gaps, free space, sizes, controls that stand together as one group); the item is then what it finds wrong
  there, not the first aspect that comes to mind. Every screen it rebuilds is judged the same way before its shot goes
  out, and also beside the approved screen one step earlier in the flow: the parts both have keep their place and look,
  save a difference he asked for. Why: a rebuilt screen gave its controls three widths and alignments, though the
  approved screen before it held them in one row.
  The finding may be that nothing is broken: then the session says so and takes no item.
  When he proposes a look or asks what the session thinks of it («гадаю, поля мають бути ширші, як гадаєш?»), agent-kit's
  verdict comes first (its rules, "Check before you act or agree"), what is wrong now being measured on the page. A trial is made only when seeing it helps him judge, or
  when he wants it. A plain request («зроби ширше») is an item at once, as before.
  When his words give a look's direction but not its exact value (a colour, a size, a spacing: «синьоватим», «менше»,
  «може X краще?», after the verdict above), the value they point at (the session's own guess when they name none) is one end, not the answer.
  Before any shot goes to him the session puts 3-4 levels between it and today's look on the tweak popup, has the
  check-look slot judge their shots, with no separate ask, and drops each one it names a risk for; with fewer than two
  left it makes new levels without that risk. At most 3 go to him as one set of shots, with a question that names its
  own pick and why: a named exception to the one shot of "Two messages per item". The level he chooses goes to the other
  themes and screens only after his choice (a named exception to "One cause, every screen"). An exact value he named
  gets one shot. Why: one guess at a vague word missed, and he had to say what to try next.
  Nothing else checks the page while the owner looks: the checks run after his «так».
  Three exceptions: the check of what a shot shows ("Two messages per item"), the check of the levels above, and a
  request that points at pictures he
  already saw (a mix of two, «like the second but ...»). Before that result goes out, the check-look slot, with no
  separate ask, gets the shots of the named pictures, the result's shot and his words verbatim, and passes it only when
  what he asked to keep, change or drop reads so to the eye; a mix is judged by how it looks, never by its values. One
  that fails is fixed and judged again, at most twice; if it still fails, it goes to him with what is wrong named in the caption. Why: averaged values looked to him like only one of the two.
- **Two messages per item.** Each item gets two short messages, each with one shot of the screen, with no ask from him:
  - at the start, sent before the first edit for the item, «**Беру айтем:** <що>. <що зроблю>», with the screen as it is
    now (his own screenshot of the item when he sent one). An item taken on his «так» to a question, or found by the
    session itself, gets it too; tuning an item already taken does not. A hook reminds once at an item's first edit;
  - after the fix «**Пофіксив:** <що змінилось>, бо <чому> ([відкрити](<sandbox link>))», with the screen as it is now.

  An item it brings up without taking it opens with «**Наступний айтем:** <що за айтем>», with the item's shot. When it
  skips the item, a separate part follows: «**Скіпаю:** <чому>», so it is plain that the item is skipped; as a caption
  the two are two lines of one shot. Every other mention of an item, a question about it included, carries its shot too:
  before it writes, the session looks for the item's own screenshot (the feedback item's). «Беру айтем», «Наступний
  айтем» and «Скіпаю» (a skip's item may stand in the line above it) say what the item is in one short plain sentence, what he said or
  what is wrong on the screen, never one word or «see the shot above», since one shot may belong to several items:
  «**Наступний айтем:** ти не любиш лимон скибкою без цукру, а з цукром чи в чаї їси». A hook sends back a reply with a
  line of these labels or «Пофіксив» and no picture sent in that turn; then it sends only the missing shots and, after
  them, the last item's line.

  Before a shot goes to him (with one of these lines or with a question), a cheap read-only helper confirms that it
  shows the very thing the message talks about, not an empty or other state; his own screenshot needs no such check.
  When his data has no such thing, the session first makes an example with the sandbox's mock answers, and the line says
  the data is made up. Why: an empty screen explains nothing about the item.

  One screen at a time: one turn never sends shots of two screens (two states of one screen are fine). Items on the
  screen on the table go one after another without waiting. The next item about another screen, one he named too, is
  shown only after his «так» that the screen on the table stays as it is, asked with its latest shot; an earlier «так» to one
  change on it, or a «так» that answers another question (a rule edit, for one), does not close it. So when only items on other screens are left, the session asks whether
  this screen stays as it is, and stays on it until that «так». Why: a second screen came while he was still busy with the first.

  Each line stands once. It is its shot's caption (without the bold marks and the link), since a longer text
  between tool calls does not reach him (agent-kit's "Answering", "Order with pictures"); only the turn's last line is text instead, right after its shot, whose caption then just names the
  screen. Nothing else: no report
  list, no checks, no next-step question, no count line, save one question line when the turn stops for him: «`$\color{D9A05B}{\bullet}$ **<Тема>:** <що змінилось>. Так добре?`» (or the one that closes a screen, above); the title counts only a question. Apart from the
  exceptions of "Small steps", helpers are launched together, once, after the fix; none gets a launch, status or news line; they are mentioned only when something
  broke («**Проблема:** <що>»). A named exception to agent-kit's caption form, conclusion and "Order with pictures" ("Answering"), "Launch line", "Waits", "News from helpers and
  sessions" and its report list and next-step question. A question to him follows the last paragraph of this section.
  Why: report lists and helper lines buried the fix he was looking at.
- **A new screen.** It is built at once as a real page on the owner's data, its layouts switched in the project's tweak
  popup. A page with no server part yet, whose content or entities are still to be thought out, starts as a live draft
  page on the sandbox's mock server (made-up data), not a picture. Small mock answer sets it writes itself; a larger
  set goes to a cheaper helper. On the owner's «так» to the page it takes headless shots and runs a look check
  against the design standard (the check-look slot) and a fresh ordinary user in mockup mode (the check-usability
  slot) on those shots, as the show-idea slot's skill runs them before a show; it brings
  their findings to him, the look findings on their shots (the same skill's show rules; a named exception to the live
  page in place of a picture below), fixes them live, and then saves the shots as the approved design in the feature
  file (`dev-kit:documentation`, "Feature file").
- **A change to an existing screen.** On a remark, or on the problem it started with, it puts on the tweak popup the
  sliders of exactly that place (its own guess of what is worth tuning) and the owner tunes them; in the same step it
  adds the keys of every control of earlier, settled places to `hidden` in the project's state file, so the popup shows
  only the place being tuned (a hidden control's value keeps working). It reads the chosen values and writes them into
  code. It rereads the popup's saved values (the project's state file) right after every owner message, whatever it says,
  and again right before it writes values into code and before a merge; it never works from values read earlier or from the defaults. Why: the owner moves a slider and answers about something else.
  The look check on his «так» to the changed page (as for a new screen) also gets the shot from before the change (the
  «Беру айтем» one), so it can judge what the change dropped, and, when the page has no approved mockup, the shot of the
  approved screen one step earlier in the flow, labelled "approved neighbour, not a variant".
- **One cause, every screen.** Before it fixes a remark about one screen, it looks whether the same cause shows on other
  screens, and fixes the cause on all of them in that step; the «**Пофіксив:**» line names the places where it is still missing:
  «**Пофіксив:** кнопка відгуку є на всіх екранах, крім входу, бо її мав лише один екран». Why: the owner met the same gap again on the next screen.
- **What it finishes itself.** While no bigger part waits on its branch: a look-only change, or a light change: no change to the shape of stored data, no
  migration, no background job or worker change. Before the merge it runs the tests `dev-kit:test-change` picks (no
  separate ask) and a `dev-kit:reviewer` over the diff, a helper that did not write it; it fixes their confident
  findings, commits, pulls main and resolves conflicts, merges its branch into main itself with `--ff-only` (with the
  main checkout not on `main` or holding uncommitted changes, it does not merge and sends the Lead `ЗАСТРЯГ`) and sends the Lead `ДО ВІДОМА` «Злито в main: <що змінилось>».
  Prod goes only after the owner's «так» to the push, which the Lead asks ("Acceptance and merge").
- **A bigger change.** Every change outside that light bound it builds itself too, through helpers, and the Lead merges it part by
  part: [discuss.md](discuss.md), "Build in the talk" (what he agrees is first written into the task file's «Owner's approval»), with the sandbox as the place where he sees a part.
- **Another kind.** When he wants this session to become another kind («переробимо це в Discuss»), it follows
  [discuss.md](discuss.md), "Change a session's kind", in place of "The end".
- **The end.** When the owner says the work is done, it stops the sandbox and sends the Lead `ЗАКРИТО` naming what is
  merged and what is still to merge; its last line to the owner is «**Дизайн закрито:** зупинила пісочницю», with no
  question. The Lead merges what is left, then closes it ("Acceptance and merge": `end`, `claude rm`, `archive`) but
  never removes the sandbox worktree: the owner's bookmark depends on it.

Questions to the owner follow the show rules of the show-idea slot's skill, with the live page and the step's
shot ("Two messages per item") in place of a drawn picture: a look question names what to look at on the open page. A question that proposes a change of
the look carries the proposed look too, its shot or a drawing over the same frame when it is not built (agent-kit's rules, "Answering").
A question about a screen opens, after its shot and any counter, above the question's dot line, with one or two short plain
sentences in the message text: what is happening there for the user and what changes («Ви вже обрали обід, а Оля
пропонує інший. Її запит був унизу, тепер він нагорі.»). They stand there even when the caption says the same: a named
exception to the show rules' text with only the question and to agent-kit's "The final text does not repeat the
captions". Why: with the context only in the captions, the owner got advice he could not judge.
