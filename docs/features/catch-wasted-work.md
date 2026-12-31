# Catch wasted work

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
The owner cares about tokens spent against the quality of the work, not the type of limit. Owner: «Мені пофігу на тип
ліміту, головне це кількість потрачених токенів і якість виконаной роботи»; «Потрібно різними шляхами відловлювати
лишню роботу». Several signals catch work that was wasted, the retro fixes the costliest causes first, and the
Lead shows where the tokens went when the owner asks.

## Rules
### Re-asks and rework
- Every owner message is checked: a bare «?», «що?», «ще раз», a repeated question and the strong correction words
  all count as a re-ask. No per-run cap drops one; the first message of a `M:` / `Discuss:` session is the task and
  is skipped.
- The tokens from a re-ask to the next owner message (the session and the helpers it launched in that span) are its
  rework, counted per session and per task.
- Each retro item carries the share of the weekly limit behind its sightings; the retro fixes the costliest first.

### Model, reasoning and duplicated work
- Each step's model and reasoning level are read from the transcripts. Flagged: a helper running above its agent
  file's model or reasoning, and a cheap model or low reasoning whose step was then redone (a re-ask or a repeated
  helper launch for the same task).
- Flagged too: several helpers of one session reading the same files, and a session reading again what its helper
  already read and reported, or launching the same helper task again. Rounds that differ in a number, in digits or as a word («batch one», «batch two»),
  are not the same task, nor are launches whose prompts differ under the same description.

Why: owner, 2026-11-27, on what else shows wasted work: «Або ж вибрана невірна модель, або недостатній різонінг, або
завищений різонінг».

### Model choice without micromanagement
- `dev-kit:investigator` runs on Opus with low reasoning; `dev-kit:coder` and `dev-kit:reviewer` run on Opus with low
  reasoning, the winners of their experiments below; `rules-kit:rule-reviewer` has high reasoning in its file.
- A caller's Opus or Fable choice for a helper whose work fills a large context but is not hard goes back to the
  helper's own model.
- A caller's cheaper model for a helper in an experiment (coder, reviewer, rule reviewer) is overridden by the
  hook; a dearer one is left alone. Why: retro, 2026-12-10: 16 of 65 coder runs went on Sonnet.

Why: owner, 2026-11-27: «Не хочу мікроменеджити опус і сонет. Хіба що для задач які очікують сильного заповнення
контексту, а самі задачі не дуже важкі». Why Opus low for the investigator, the coder and the reviewer: [model choice experiments](../findings/model-choice-experiments.md).

### Experiments
- The experiments are decided: `dev-kit:coder` and `dev-kit:reviewer` Opus low, `rules-kit:rule-reviewer` Sonnet high,
  Managers Opus low. While a type's experiment runs, its runs alternate the variants and each run is marked with its variant.
- Once a day a script counts each variant's runs, units per run and the signs after them (re-asks, a repeated helper
  launch, a failed check). After 3 runs of each, an alarming sign has a cheap model read those runs: an obvious
  problem stops that variant (the old one takes over); unclear goes on to 10 runs per variant, then the decision.

Why: owner, 2026-11-27: «Скрипт дає кількість спрацювань, отже можна запускать поверхневий аналіз якщо є якась
кількість спрацювань і перевірять чи уже зараз очевидна проблема. А якщо результат нечіткий то збір статистики
продовжується».

### Critical findings
A critical finding (an experiment variant with an obvious problem, a critical token problem, a refusal of a
custom compact) is told once to the Lead of the project that reviews its rules (`rules-kit due`: `critical`); a
helper takes it first. No retro starts out of turn (owner, 2026-11-29).

### Retro report: what changed, weekly
The retro report lists only changes made; its form and rules: [Fix agent problems in the
retro](fix-agent-problems-in-the-retro.md), «What you see».
Why: owner, 2026-12-12 («Discuss: Ретро і його сповіщення»): the old report of
problems and limit tables meant nothing out of context, «не треба перечисляти весь смітник».

### Moving by a custom compact
Sessions move by a custom compact through the handoff route at a safe point (no helper or build
running; the work's state written into the handoff). A live session idle about 50 minutes, before its cache expires,
writes its handoff and is paused ("A paused session"), but only when its conversation grew at least 50 thousand tokens since it started or last moved: one move per
growth, so a session that sits idle with nothing new is left alone until an event or the owner wakes it. A session that holds
under 150 thousand tokens is not asked either: it goes cold with no notes and no pause. Why: of 27 such compacts 5 paid back, over 200
thousand nearly all did ([measured](../findings/custom-compact-payback.md)); owner, 2026-12-30: «1 так». The floor does not touch a compact the owner or a
lead asks for, the limit of the context below, or the notes before the super saving mode closes a session. An ask
not yet delivered is dropped once the session works again (the owner talks with it), so it is never moved mid-talk. A session of a
`## schedule` slot is paused the same way, outside its slot's work ([schedule wakes](scheduled-wakes.md)). PC Service
is never moved: Claude Code's built-in auto compact keeps it short instead, since its server starts with
`CLAUDE_CODE_AUTO_COMPACT_WINDOW=200000` (only that server; its sessions inherit it). Why this window (owner «Так», 2026-12-18): a smaller one stopped PC Service
([Claude facts](../../plugins/dev-kit/claude-facts.md), "`CLAUDE_CODE_AUTO_COMPACT_WINDOW` counts the whole context, and a
window near the starting size makes autocompact thrash"). Why a built-in compact: nothing can type `/clear` into its session, and
Claude Code's idle compaction never fired in a CLI session (the same file, "A message a Remote Control server session schedules into itself
with `send_later` arrives as plain text, not as a command" and "Claude Code's built-in idle compaction did not fire in a `--bg`
session"). Owner, 2026-12-15: «я не хочу
щоб мені треба було думати про те, як воно там чиститься, все має бути автоматично».
The idle clock counts from the last transcript row's time, not the file's write time, which may move later with no new
turn.
The limit is a third of the window. A chat that already holds over 200 thousand tokens after its first 20 answers since a move, because its work needs much code
in view, has 40% instead; a script counts it, and when it cannot, a third stands. It is a trial. Why: owner, 2026-12-31: «цій сесії здається надто
часто компакт робиться»; at a third such a chat was moved again after about 40 answers, at 40% after about 69 for no more of the weekly limit
([measured](../findings/custom-compact-payback.md)).
A «Discuss:», «Design:» or «Interaction:» session whose context passes its limit is told so itself, not
while the owner talks in it, and again after 10% of the window more if it did not move; it starts no new helper and moves at once when its turn is over, with no pause; its Lead gets no message about it. A Manager past
the same limit is told itself to save its notes at the next step's end and to send its Lead the file's name; the Lead is
woken only by that answer and starts a fresh one. A talk at its end gets no such notice ("A compact in a talk"). Why: retro findings of 2026-12-10 and 2026-12-24: the Lead only passed
the notice on, or wrote the same order by hand; of 2026-12-30: a session told only once was compacted again and again for a day.
A move the owner asked for does not wait for an idle session: about 30 seconds after the go a busy session is stopped and
moved, and the new one gets his later messages word for word.
A background command that only keeps running (a server, a file watcher) does not hold a move: it goes on running through it,
and the session's fresh context is told which commands still run, so it starts no second copy. A turn or a helper still
holds it. Such a session gets no 50-minute ask, only its own or your go moves it. Why: skipping the ask costs one cold start later,
and nothing gets stuck. A session's or the Lead's go that has waited 15 minutes is told to the Lead once. Why: 2026-12-23, a «Discuss:» session of Job
with a local server waited 5 hours for its move and nobody was told; Claude Code shows such a session as busy for ever.
A session may refuse only with a written reason whose effect is critical (work or a decision the handoff
cannot carry would be lost); a refusal is logged as a critical record for the Lead.
Why: owner, 2026-11-27: «Але чистку треба зробить розумнішой, щоб відбувалась без втрати проміжних данних, якщо іде якась
робота»; «Зроби відразу що відмова від стискання має чітко пояснюватись і мати критичний ефект. Все інше стискається.»

A handoff also holds what sessions of its kind lost at past compacts: a short list per kind (Lead, Manager, «Design:»,
scheduled), and a project adds its own kinds in its profile, such as learning talks. The language of the talk is kept for
every kind. Why: owner, 2026-12-22: «Для типу сесії має бути вказано, що важливе в цих сесіях»; of 21 moves checked, 8 lost
something that changed the work.

### A compact in a talk
From the moment a session decides to compact until its chat is cleared, the very last line of every reply is
«**Кастомний компакт:** за хвилину, зайнято 345 тис. токенів», below the count line and the grey lines; while the session's own helper still works,
«**Кастомний компакт:** після цієї роботи, зайнято 345 тис. токенів». The figure is the context at that moment (left out only when it cannot be read). Why: owner, 2026-12-31: «буде вказувать скіки зайнято токенів на той
момент, щоб розуміть що воно там компактить взагалі». The compact comes by itself, with no wait for your message. A message you write after
the notice is answered at once in the old chat (a Lead keeps its own line: [The Lead keeps running](lead-keeps-running.md)); the compact waits until you had the time to read the answer (20 to 60 seconds, by its
length), and the new chat gets your message and the answer word for word. A message that comes while the chat is being cleared is
answered in the new chat, quoted, as after a pause. A question that was open is asked again there in full. A compact you asked for
yourself does not wait for the reading.
A talk at its end is not compacted: when its only open question is whether it ends («Це все, що хотів обговорити?», «Закриваємо?»), when it is
closed, or when a Manager handed in its whole work, the limit of the context is not told, and a notice or an own go given before that is dropped. A script reads
this from the last reply. Your next message, or an order of the Lead, puts the usual limit back. A compact you asked for still comes. A
talk that waits for your yes 50 minutes is still paused, since a late yes on an expired cache costs more than the pause; a closed one is
not ([measured](../findings/custom-compact-payback.md)). Why: owner, 2026-12-31: «Компактить немає сенсу вже дефакто завершену розмову».
Why: owner, 2026-12-30: «ми можемо просто писати в кінці кожного повідомлення, що зараз буде компакт, типу, бо в тому моменті він тупо
зверху був цей надпис, я не побачив і почав писати свій промпт»; «Як на мене, автоматичний компакт непогана штука, на що чекати
40 секунд»: an answer in the old chat comes sooner than one after the compact.

### A paused session
An idle session that wrote its handoff does nothing more. Its chat is not cleared, so the whole talk stays readable, and its last
text is «**Пауза:** НАСТУПНЕ ТВОЄ ПОВІДОМЛЕННЯ ЗАПУСТИТЬ КОМПАКТ (~40 с)». While a question to you is open, the count line
of its last message stands above it, the dot line «**Чекаю на тебе (1):** доля ідеї»; the question itself is not repeated.
Why: owner, 2026-12-24: «щоб не гортать вгору і перевірять суть». Your next message, or new data (a letter from a
session, an event, a schedule slot), clears the chat, loads the handoff and is answered in the same go. The session's first text after it opens with
your message as a one-line quote, also when the answer is still being looked for, and so does every later text until the answer
is there; the same after a forced move, for the messages it carried:

> \> І як сесія вирішила проблему в тих випадках?
>
> $\color{5F6875}{\small\textsf{Шукаю відповідь (8 хв)}}$

Why: owner, 2026-12-24: «Сесія проігнорувала питання після автокомпакта»: its first text was only a status line. With no message and no new data there is
no new start. A due reminder push still comes, and does not wake the paused session. A compact you ask for, and one of a session
past the limit of its context, goes on at once. If the clear fails, the message is answered in the old chat; a move that did not come in 5 minutes frees the kept message there by itself. While the Watcher does not run (no sign of life for 10 minutes; it gives one every round, also a quiet one), or while everything
automatic is stopped and the session is not one you keep reachable, your message is simply answered in the old chat.
Why: owner, 2026-12-20 and 2026-12-24: the new session cost tokens to start and went cold again before he wrote («після clear
нічого не відбувалося. І чекалось, поки я щось напишу»; «Мені треба щоб в сесії була інфа про останню розмову»; the capitals:
«капсом бажано, щоб я чітко розумів це»). To switch the pause off for the whole PC, put a file named `compact-pause-off` into
the `.claude/dev-kit` folder of the home folder: idle sessions then move at once as before.

## Acceptance criteria
- A bare «?» from the owner after a reply shows as a re-ask with its rework share in the retro's findings.
- `spend-kit stats` shows the spend by cause with last week's share next to each.
- A helper running above its agent file's model or reasoning shows as a finding.
- Two helpers of one session reading the same files show as a duplicated-work finding.
- A `dev-kit:coder` launch runs on Opus with low reasoning, its agent file's model (the experiment is decided).
- An alarming experiment sign is told to the Lead of the reviewing project once, without waiting 20 hours.
- An idle session that grew 50 thousand tokens since its start or last move and holds at least 150 thousand writes its handoff before its cache expires and is paused with its chat kept, or its refusal is logged with the reason.
- A handoff of a Lead, Manager, «Design:» or scheduled session names what its kind's list asks for, and the language of the owner's last message.
- A paused session costs nothing until a message, a letter, an event or a schedule slot comes; that one clears the chat and is answered in the same go, and its text is not lost when the clear fails.
- A paused session is not told to the Lead as waiting, is not asked again, and survives a PC restart paused.
- After a pause or a forced move the first text quotes your message, and later texts keep the quote until it is answered.
- A session that pauses with a question open ends with its count line and then the pause line, and its title still counts the question; with none open it ends with the pause line alone.
- A paused talk's due reminder push comes to the phone and starts no turn in the paused session.
- The notice of a compact names the size of the context now, in thousands of tokens; a reply whose figure is a little off is not sent back.
- A session just moved by a custom compact that stays idle is not asked to move again.
- An idle session of 140 thousand tokens gets no ask and no pause line, however much it grew; one of 160 thousand that grew gets the ask.
- A session whose turn is over and that only keeps a server running gets no 50-minute ask, but its go moves it like an idle one; its fresh context names that server.
- A session with a running helper is not moved on a watcher's ask; after 15 minutes its Lead gets one line about it.
- A move ask not yet delivered is dropped when the owner talks with that session meanwhile.
- A «Discuss:», «Design:» or «Interaction:» session passes the limit of its context: it gets the notice itself after the talk pauses, its Lead gets no such notice.
- A chat that holds 230 thousand tokens after its first 20 answers since a move is asked to move at 40% of its window; one that holds 150 thousand, or a new session, at a third.
- A Manager passes the limit of its context: it saves its notes and its Lead gets one letter with the file's name, then starts the fresh one.
- Every reply between the decision to compact and the compact ends with the notice, a reply without it is sent back by a hook.
- You write after the notice: you get one answer, it stays at least 20 seconds, and the new chat knows both.
- A talk past its limit whose one open question is «Це все, що хотів обговорити?» is not compacted; you write new work instead of a yes: it gets the notice again.
- A closed talk, or a Manager that waits only for its merge, gets neither the notice at the limit nor the 50-minute ask.
- You write while the chat is being cleared: the new chat quotes and answers your message.
- PC Service is never asked to move; its server process runs with `CLAUDE_CODE_AUTO_COMPACT_WINDOW=200000`, and no other server or lead does.

## Built in
- `plugins/spend-kit/scripts/signals.py`, `spend.py` (scan, `findings`, `stats` block «Куди пішли токени», weekly `causes`)
- `plugins/spend-kit/scripts/experiments.py`, `plugins/spend-kit/hooks/experiment.py`, `plugins/spend-kit/agents/run-reader.md`
- `plugins/rules-kit/scripts/packets.py` (re-asks), `plugins/rules-kit/scripts/retro_items.py` (`items` by cost), `plugins/rules-kit/scripts/retro_spend.py` (`report`), `plugins/rules-kit/scripts/retro.py` (`due` critical lines), `plugins/rules-kit/skills/retro/SKILL.md`
- `plugins/pc-kit/scripts/watch-servers.ps1`, `resume-lib.ps1` (move ask and move), `plugins/dev-kit/scripts/sessions.py` (`handoff --session`, `refuse`, `rekey`)
- `plugins/pc-kit/scripts/start-servers.ps1` (the compact window of PC Service), `plugins/dev-kit/experiments.json`, `plugins/rules-kit/experiments.json`
- `plugins/dev-kit/agents/investigator.md`, `reviewer.md`, `coder.md`, `plugins/rules-kit/agents/rule-reviewer.md`, the `dev-kit:manager` and `dev-kit:project-lead` skills
