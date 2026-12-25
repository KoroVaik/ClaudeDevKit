# Session titles show open questions

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
In the session list of the Claude phone app you see at once how many questions wait on you in each session, whether one is
urgent, and whether the session works, sleeps or broke. The same number stands in the last line of the session's reply, except
where a talk shows a result and asks nothing ("A talk that asks nothing").
Why: owner, 2026-12-17: «я хочу бачити в списку сесій на телефоні в назвах, типу в дужках, скільки чи там питання
відкрите, чи скільки їх».

## Rules

### The marks
The mark stands first, in brackets, since the phone cuts a long title at its end.

| Title | Meaning |
|---|---|
| `(3) <name>` | three questions wait on you |
| `(3!) <name>` | one of them is urgent: the work stands until you answer |
| `(3>) <name>`, `(3!>) <name>` | questions wait, the session works on |
| `(>) <name>` | the session works, nothing waits on you |
| `(Z) <name>` | nothing is needed from you and it does not work: it waits for its next run, for another session, or you postponed its question |
| `(?) <name>` | this title mechanism broke: the script cannot read the session |
| `(!?) <name>` | the session itself broke and cannot go on without you |
| `(M) <name>` | you started it yourself; the mark never changes |
| `<name>` | the script does not follow this session |

`(?)` and `(!?)` stand alone; `(!?)` wins over `(?)`.
Why: owner, 2026-12-18: «одиничка більш інформативна, ніж знак питання в назві»; «якщо в сесії нічого не чекає, то в
дужках писати букву Z, типу спить».

### The last line of a reply
While any question to you is open, a session's reply ends with one line that counts them all:
«**Чекаю на тебе (3):** <що чекає> - приймаєш мої 3 поради?»; with one, «**Чекаю на тебе (1):** <що чекає> - приймаєш мою пораду?». Questions with no
advice: «**Чекаю на тебе (5):** <що чекає> - приймаєш мої 3 поради? На 2 інші питання відповідай словами.», «**Чекаю на тебе (2):**
<що чекає> - відповідай словами.» or, for one yes/no question, «**Чекаю на тебе (1):** <що чекає> - так чи ні?». A request to do something counts
as one: «**Чекаю на тебе (1):** <що чекає> - підтвердження "+"». A next step you take elsewhere, with nothing in the
session waiting for it, is a plain line and is not counted. An urgent question adds `!`: «(3!)».
A Lead counts its whole queue: «**Чекаю на тебе (6!):** <що чекає> - приймаєш мої 2 поради? Ще 4 питання в черзі.»
«Чекаю на тебе» stands only when the session has nothing left to do until you answer. While its own helper or background
run still works, the same line says so: «**Працюю далі, коли зможеш (1):** нова гра - підтвердження "+"», with no `!`; when that work
ends and the question is still open, the session writes the «Чекаю на тебе» line. A Lead always writes «Чекаю на тебе»: the
sessions it leads work beside your question, and its status list shows them.
Why: owner, 2026-12-25: «Але ж ти не чекаєш на мене, а робиш роботу. Нащо ти брешеш?».
The line always names what waits before the « - »; a session that leaves it out is asked once to add it.
No such line: nothing waits on you, except in a talk ("A talk that asks nothing"). A session that forgets the line is asked once to add it.
Why: owner, 2026-12-18: «чи погоджуєшся ти з моїми 3 рекомендаціями».

### A talk that asks nothing
A talk («Discuss:», «Design:», «Interaction:») that stopped with no question waits for your look or word: `(1)`, also after
several results you have not judged. So after «Пофіксив» the title shows `(1)`, though the reply has no count line. It shows `(Z)`
only when:
- it waits for another session: it sent that session a question, a report or «ЧЕКАЮ» since your last message there, and no answer
  came yet;
- it set itself a timer in the turn that just ended;
- you postponed its question and nothing else waits: its reply ends with «**Чекаю на тебе (0):** нічого».

A question still open to you wins: the number shows. The script learns all this from the messages the session sent, with no model
call. Every other session (a Lead, «M:», «Docs:», «Retro:») shows `(Z)` when it asks nothing.
Known limit: you write in the talk while another session's answer is still awaited, and the reply asks nothing: `(1)`.
Why: owner, 2026-12-18: «Z значить, що від мене нічого не потрібно. І, відповідно, сесія не виконує ніяку роботу, просто чекає
на щось інше».

### What changes the number
The number is the one of the last line. If a reply has questions and no line, the script counts the questions it finds, at
least 1. A question quoted at the end of a reply (a letter, a sample) is not one to you.

Any message of yours takes the number and `!` off at once and the title shows `(>)`: a plain «так», «1 так», an answer in
words, a question back, a remark, also to a Lead. You need not answer in any special way. The session's reply then sets the
number again: `(1)` when one question is still open; when none is, `(Z)`, in a talk `(1)` ("A talk that asks nothing").

If the session stops working and its reply said nothing of questions (only a status, a helper's news or a no-change line),
or you interrupted it, the number comes back. A plain «так» or «ні» has then taken off the questions with advice, and
those to answer in words come back; to a Lead it takes off none, so its whole queue comes back. One such line does speak of questions: a Lead that only sends you to a
talk («**Відкрий:** «Discuss: Меню» - ...») has no question open, or its questions would stand under that line, so the title shows `(Z)`. While a helper or
background command of the session still runs, the title stays `(>)`. If the usage limit or an error of Claude stopped the
session before it replied, the title shows `(Z)`, since you have answered; `(!?)` still shows as below.

A question you postpone («потім», «поки не біля пк») is no longer counted or asked; the session says how to return to it
and, with nothing else open, ends with «**Чекаю на тебе (0):** нічого».
After a session move (a handoff load, a custom compact) an open question about a later step, whose earlier step is not
finished, is neither asked nor counted until its step comes; one the current step needs is asked at once.
Why: owner, 2026-12-24: «Нащо ти мене зараз це питаєш, ми ж ще не закінчили подачі. Не забивай чат лишнім текстом.»
A step a Lead only tells you about («**Можна зробити:** ...») is not counted; its request «**Зроби:** ...» counts as one
([The Lead's messages](lead-messages-to-the-owner.md), «A step you do by hand»).
A message of another session changes no number.
Why: owner, 2026-12-18: «чому там число лишається, а не стрілочка, йде робота?».

### `>` comes after about 10 seconds
A short turn does not change the title, unless your message takes a number off: then `>` shows at once. A session whose
helper or background command still runs works too. One stopped by the usage limit, or waiting on a question with buttons,
does not. A scheduled timer or a monitor alone is no work either: a Lead that stands and only has an hourly timer shows
`(Z)`.
Why: owner, 2026-12-19: «Lead job чомусь має статус, що він чогось з чимось працює, замість того, щоб чекати ... Хоча там
ніякої роботи не виконується взагалі».

A background command that only serves something (an app, a dev server) or waits for you is no work either: a talk that stands with
five questions while its game server runs shows `(5)`. Tests, a build, a download, a long script and a helper show `>`, however
long they run, also beside a server. The script tells the two apart by the command and its description; in doubt it shows `>`. A
wait for a press («Wait for the next "Done" in the game») or for an answer on a screen counts as a wait for you, also when the
description does not name you; a wait for a build, a log or another session's answer is work. The
reminders about a long wait, a session's state for the Lead and the clock of progress reports go by the same rule. A session with a
server still counts as busy for a restart, but not for a move by a custom compact: the server goes on running through it
([Catch wasted work](catch-wasted-work.md), «Moving by a custom compact»).
Why: owner, 2026-12-23: «Серія позначена як та, що виконує якусь роботу, але ці фонові сесії це просто ніякої роботи не
виконують» («серія»: the session).

### When `(!?)` shows
In exactly these cases: the session crashed and did not come back in 10 minutes; Claude refused to go on with this talk
(the safeguards stop); the session stands on an error of Claude for over 10 minutes. Not for the usage limit, nor for a
session stopped on purpose, closed, finished, on hold or archived; the time the PC was off does not count. It goes away when the session runs or replies again, and
the title follows the other rules again. With the Claude login broken no mark can be set.

### Your own sessions
A session you started yourself (the desktop app, a terminal, the phone) gets `(M)` once and is then left alone: no number,
no check, no archiving; a name you give it later stays. While its name is still an automatic one, the mark waits up to 10
minutes for the real name. PC Service and the sessions its server opens in the home folder get no mark. The desktop app's own list may keep its
local title; the promise is the phone's list. The last line of a reply applies there too.
Why: owner, 2026-12-18: «Якщо я сам стартонув сесію то вони уже не частина процесу того що веде лід, тому їй треьа
позначить і ігнорувать».

### It changes by itself
The mark lives only in the app's title: the session keeps its own name without it, also after a restart (a restarted session
shows the bare name for about 20 seconds). A script on the PC sets the titles, checks the sessions every minute and the title
the app really shows every 10 minutes, and repairs a wrong one; a failed change is tried again. The phone's list shows a new
title with no manual refresh, and a title change raises no notification. No model call and no tokens.
Why: owner, 2026-12-18: «Подумай як зробити все надійно і щоб не витрачати лишні токени на цей механізм»; «щуб були
актуальні числа завжди».

Known limits: with the PC off or offline the phone keeps the last title; a session brought back may take the marked title as its
own name: until its next message, or for good in a project that does not enable dev-kit. The scripts that look a session up by
its name leave the mark out, so it counts as the same session.

### The log of the marks
Every change of a mark is one line in a log on the PC, `changes.log` in the `title-count` folder of dev-kit's state
(`~/.claude/dev-kit`): the time, the session, the old and the new mark and the reason in plain words, for example
«2026-12-24 04:12:33 «Discuss: Навчальна гра»: (1) -> (1>), бо працює «Run the tests»». The reason names the running command or helper
by its description, your message, the session or notice that began the turn, the number of open questions, a crash, an error or the
usage limit. A change that never reached the title (a short turn) is not logged. After a restart the log shows the bare name
and then the mark again. The log keeps about the last 1-2 MB.
Why: owner, 2026-12-24: «То може додати логування до змін станів із вказанням причини зміну стану?».

### A push does not repeat the count
The phone titles a push with the session's title, mark included, so the push text names the question, not its number.
Why: owner, 2026-12-18: «чи там дублюватимуться ці каунтери».

### Pilot
Built as a trial; the owner looks at it in use and then keeps, changes or drops it.
Why: owner, 2026-12-18: «це буде пілотна спроба».

## Acceptance criteria
- A session asks two questions with advice: its reply ends with «**Чекаю на тебе (2):** <що чекає> - приймаєш мої 2 поради?» and its title
  starts with «(2)» ("The last line of a reply").
- A reply ends with «**Чекаю на тебе (1):** так чи ні?»: the session is sent back once and writes «**Чекаю на тебе (1):**
  кінець розмови - так чи ні?» ("The last line of a reply").
- A talk asks you to try a game while its helpers work: its last line starts with «**Працюю далі, коли зможеш (1):**» and its title
  with «(1>)»; when the helpers are done, with «**Чекаю на тебе (1):**» and «(1)» ("The last line of a reply").
- The owner answers a Lead's only question with «так»: the title starts with «(>)» while it works, then with «(Z)» ("What changes the number").
- The owner writes «Поки не біля пк»: the reply ends with «**Чекаю на тебе (0):** нічого», the title starts with «(Z)» ("What changes the number").
- Five questions, three with advice, and a bare «так»: the title starts with «(>)» at once, then with «(2)» when the session
  has replied ("What changes the number").
- Two questions and «1 так»: the title starts with «(>)» at once, then with «(1)» when the reply still asks one ("What
  changes the number").
- A Lead with «(6!)» gets «так» and replies only that nothing changed: «(>)» at once, then «(6!)» again ("What changes the
  number").
- A Lead with «(1)» gets the answer and replies only with «**Відкрий:** «Discuss: Меню» - ...»: the title ends on «(Z)»; with questions
  and a count line under that line, on their number ("What changes the number").
- A «Design:» session ends on «Пофіксив»: the title starts with «(1)»; the owner writes: «(>)» at once ("A talk that asks
  nothing").
- A «Discuss:» session sends the Lead a question and stops with none to the owner: «(Z)»; the Lead answers and the session shows
  a result: «(1)» ("A talk that asks nothing").
- A session's process dies and does not come back: after 10 minutes its title starts with «(!?)» ("When `(!?)` shows").
- A session titled «(2) M: Меню» is restarted: its own name is still «M: Меню» ("It changes by itself").
- «L: Job» stands with only its hourly timer set: the title starts with «(Z)»; with a helper running beside the timer, with
  «(>)» ("`>` comes after about 10 seconds").
- A «Discuss:» session with five questions stands while its dev server and a wait for the owner's «Done» run: the title starts
  with «(5)»; with a test run beside them, with «(5>)» ("`>` comes after about 10 seconds").
- A «Discuss:» session with one open question starts a test run and stops: the log gets one line with «(1) -> (1>)» and the
  run's description ("The log of the marks").
- The owner opens a session in the desktop app: in the phone's list its title starts with «(M)» ("Your own sessions").
- A push of a session with two open questions shows «(2)» once, in its title ("A push does not repeat the count").

## Built in
- `plugins/agent-kit/rules.md` ("The count line"), `plugins/agent-kit/values.json` (its wording)
- `plugins/agent-kit/scripts/question_count.py` (reads a reply), `plugins/agent-kit/hooks/question-line.py` (a forgotten line)
- `plugins/dev-kit/scripts/title_count.py`, `plugins/dev-kit/scripts/talk_state.py` (what a talk waits for),
  `plugins/dev-kit/scripts/standing_runs.py` (which background commands are no work)
- `plugins/dev-kit/scripts/title_log.py` (the log of the marks and its reasons)
- `plugins/dev-kit/hooks/title-count.py`, `plugins/dev-kit/hooks/hooks.json`
- `plugins/dev-kit/scripts/self_push.py` (the question a push names)
- `plugins/pc-kit/scripts/watch-servers.ps1` (the check every minute)
- `plugins/pc-kit/scripts/sync-app-titles.py`
- Tests: `tools/tests/test_title_count.py`, `test_standing_runs.py`, `test_talk_state.py`, `test_question_line.py`, `test_watch_servers_titles.py`, `test_sync_app_titles.py`,
  `test_self_push.py`
