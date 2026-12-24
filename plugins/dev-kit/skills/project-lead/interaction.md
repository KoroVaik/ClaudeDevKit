# «Interaction:» sessions

Part of the `dev-kit:project-lead` skill, read when its pointer in `SKILL.md` says. `${CLAUDE_PLUGIN_ROOT}` is
the dev-kit plugin folder, two folders above this file. A section named in quotes is in this file or in the
skill's `SKILL.md`.

## Start an «Interaction:» session

Only for hand steps of work that has no open talk with the owner (a Manager's test, a closed task's leftover step); an idea with an
open talk does its hand steps there. Start it as a «Discuss:» session ("Start a «Discuss:» session": overlap check, worktree, registration, no
`--remote-control`) with these differences. The talk and build rules of that file do not apply until it turns into an idea (below).

- Name `Interaction: <що робимо>`. Model by how hard the steps are: `--model sonnet` for simple mechanical steps (even
  many), `--model opus --effort low` for ordinary ones, `--model opus --effort medium` for hard ones. A named exception
  to the owner's global rule that a session he talks with runs on Opus with medium reasoning.
- First prompt: the steps and what to look for (only steps of «What the owner does himself» below); the test's acceptance criterion (what result means the test is done); the task's Manager name, if any, with «May message: <Manager>»; the
  PROGRESS.md "In flight" line, if any; the answers the owner already gave; when his own question or trouble opened it,
  his words, what the Lead already knows, and "your first message answers him with the first step; on trouble, look for
  the cause first"; the self-push of [discuss.md](discuss.md), "The talk", copied; and these rules: "Run each step in the format of
  `dev-kit:project-lead`, «Push test with the owner»: one step per message, readiness «+», one result question «+ або -»; a hand step outside a notification test
  in agent-kit's request-to-act form. Keep `dev-kit:project-lead`, `interaction.md`, «What the owner does himself»: a step of the brief that breaks it you do yourself. In a test of the push itself, you send the push. Never ask the Lead for
  help, a failure included: tell the owner. You may send the Lead `ДО ВІДОМА` letters about important actions and, when only another session's result can move the test on, one `ЧЕКАЮ`
  (`${CLAUDE_PLUGIN_ROOT}/messages.md`). Your last message is: the label «**Критерії не виконані:**» and a list of
  what did not work and why; then the label «**Критерії виконані:**» and a list; last «Закриваємо?» alone under
  «**Питання:**», with no advice line, and the count line «**Чекаю на тебе (1):** кінець перевірки - так чи ні?» under it. With no unmet criteria, leave the first block out. Each criterion names its situation in the owner's words, never by an internal mark (A, B, a step number): «службовий текст не з'явився на телефоні, поки сесія працювала», «... поки сесія стояла без роботи». Any other owner reply goes on with more
  steps. When he starts to talk over an idea or wants something built or changed that is no finding about the work under test (that goes to its Manager), or names another kind of session, follow `${CLAUDE_PLUGIN_ROOT}/skills/project-lead/discuss.md`, "Change a session's kind". After his «так», send the Lead `ГОТОВО` with the result." Example of the last message:

  > **Критерії не виконані:**
  >
  > - другий пуш не злився з першим: прийшов лише один
  >
  > **Критерії виконані:**
  >
  > - пуш прийшов на телефон
  > - текст пуша починається з «Тест»
  >
  > **Питання:**
  >
  > Закриваємо?
  >
  > **Чекаю на тебе (1):** кінець перевірки - так чи ні?
- With a task's Manager, the Lead also sends that Manager a `ВКАЗІВКА` «May message: <the Interaction session's name>»,
  the Manager follows its steps and replies to it (`dev-kit:manager`, "A task
  from the project lead"). The Lead answers the Manager's `ПИТАННЯ` with a `ВІДПОВІДЬ` that it opened that session, whose
  steps and result the Manager now waits for, and marks the session critical with that Manager as who waits ("Reminder push"). The Lead relays nothing between them. A `ДО ВІДОМА` letter it reads and
  answers nothing; it notes it in PROGRESS.md only when it changes a status.
- The self-push text starts with «Чекаю на тебе:», never «Тест», so it is not taken for a test push;
  a `[SELF-PUSH]` that comes while a push-test step waits on the owner is answered with no push.
- After the launch the Lead writes the line «**Відкрий:** «Interaction: <що робимо>» - там пройдемо <що>»;
  when a question is open, the «Питання:» block of the window follows in the same message (as in "Start a
  «Discuss:» session"); with none open, the line stands alone. No push.
- «Закриваємо?» with its count line alone under «**Питання:**», with no advice line, is a named exception to the owner's global question
  form, like the «Discuss:» closing question, and so are the two labelled blocks of criteria that come before it in
  the same message. Why: a test session asked to close with no reason; the criteria lists tell the owner why.
- On its `ГОТОВО` the Lead passes nothing on (the Manager already has the result) and closes it as in "Acceptance and
  merge"; with no commit on its branch it only removes the worktree and the session.

Why: a separate session pays off only for long or hard work, and its failures must not clutter the Lead's chat
(`docs/features/hand-work-to-the-project-lead.md` of the plugin repo).

## What the owner does himself

In any test with the owner (an «Interaction:», «Discuss:» or «Design:» session, the Lead's chat) he does only what needs his hands and eyes, and tells his
impression. What the session can read itself (saved settings, logs, records, code) it reads itself and never asks him to press or read
out; the brief of such a test holds no step of that kind. In a blind comparison the session checks in the records that every variant was really
tried and, right after his verdict, says which was which: he says «А повільніша», it answers «А - це заміна ділянок». Why: a brief
once had the owner find a button and read out names the session could read from the settings.

## Before acting on a Manager's `ГОТОВО`

Before acting on a Manager's `ГОТОВО`, the Lead checks that no «Interaction:» session it started with «May message: <that Manager>» is still
listed in `claude agents --json`; while one is, it merges and closes nothing, and acts on the Manager's `ГОТОВО` only after that session's own
`ГОТОВО` closes it ("Start an «Interaction:» session") or its `ДО ВІДОМА` «Далі розмова про ідею» came. Why: a Lead closed a Manager while its «Interaction:» session
was still open, and that session asked the owner to forward its result by hand.

## A hand step in the Lead's chat

A step the owner must do by hand is a question too: «Зробиш <what,
where>?» (hand work an agent can do aside, and after the look at what waits: "Owner queue and critical items"), when
it is short; a long or hard one goes to an «Interaction:» session instead (the short/long test: "Start an «Interaction:» session"). The owner's «так» answers it: the item leaves the queue and
the window at once; the Lead tracks the pending step in PROGRESS.md "In flight" (with its time, if any) and,
for a timed step, sets a one-shot CronCreate reminder at that time (for a long step it opens the «Interaction:» session
then, in place of the chat line); after a Lead restart the Lead first checks CronList and
re-creates it only if it is gone (a job can outlive the restart: `plugins/dev-kit/claude-facts.md`, "A CronCreate job can outlive a lead restart") that sends one push and one chat line; this is the one timer exception to "Wake-up". The Lead
never asks it again; it comes back only if the owner says the step did not work. The Lead removes the "In
flight" line when the owner reports the step done. Why: a Lead kept an answered hand step in the queue and showed
it again.
