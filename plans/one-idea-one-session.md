# One idea stays in one session

Status: built on `c/one-session`, reviewed; waits for the merge. Built after step 1 of [the memory task](discuss-memory-broker.md) (both change
`plugins/dev-kit/skills/project-lead/`). Asked by the owner on 2026-12-24 in the chat «L: Prishch», passed on by that Lead.

Spend: ~0.3% of the weekly limit, estimate; API: 0 USD.

## The owner's words (2026-12-24)

> А нащо ми створюємо цю купу сесій для того, щоб тестувати нове ядро? Чому в одній сесії не спілкуватися постійно, а ти там запускаєш
> сесії імплементації за потреби і так далі?

> Тут взагалі має бути такий принцип, що зараз ми проговорюємо одну ідею основну, і в ній потрібно вести діалог далі. Зміна сесії має
> сенс, і то невеликий сенс, якщо змінюється тема розмови. Тобто це більше до девкіт ліда, щоб він оформив це все.

## What happened

One idea (new skin physics in Prishch) went through «Discuss:», «M:» and «Interaction:» in one day, and his decisions passed between
them by letters. The rules force it: a «Discuss:» closes before the build unless the work is small, an «M:» never asks him, an
«Interaction:» builds nothing.

## What he gets

- One idea has one chat from the first talk to the end: there he talks, sees the result, checks it by hand and changes his mind.
- That session builds the agreed work itself through helpers, large work too, while he can go on talking.
- A new session with him starts only when the topic changes. Work he need not take part in still goes to an «M:».

## To weigh in the build

- What of the present split was there for a reason, and what replaces it: the builder works only from the written approval, never from the
  talk's dropped ideas; a new screen gets a look independent of its builder; a talk's cache and context stay small (the custom compact);
  the current goal is the same quality for less limit.
- How a part reaches main while the talk goes on, and when the session closes (today the closing «так» comes before the build).
- Which kinds of session stay, and whether «Change a session's kind» is still needed.
- Prishch tries it now: an «Interaction:» session that talks, lets him play and builds through helpers. L: Prishch sends a letter on how it went.

## Success

- Replayed on that day in Prishch, the new rules give one session with the owner, not three, and no letter that carries his decision.
- No two rules of the skill contradict each other on who builds (an independent rule review); the feature doc
  [Hand work to the project lead](../docs/features/hand-work-to-the-project-lead.md) says the new way.

## Design (2026-12-24, waits for the Lead's answer)

1. **Kinds.** «Discuss:» is the one chat of an idea: talk, mockup, build, showing, hand checks, changes, end. «Design:» stays (it must run
   in the project's sandbox copy) and works the same way with live front-end edits. «M:» stays for work he need not take part in.
   «Interaction:» stays only for hand steps of work that has no open talk (an «M:»'s test, a leftover step); steps of an idea with an
   open talk are done in that talk. If an «Interaction:» turns into an idea, it goes on in the same chat by the «Discuss:» rules.
2. **Who builds.** The talk itself, through `dev-kit:coder` helpers in the background, any size, screens included. The limits «two
   briefs, no screen» go. Money over the threshold and hard-to-undo steps it asks him directly, in its own chat. An independent part
   he need not take part in goes to the Lead for an «M:» (`ДОРУЧЕННЯ`, exists today).
3. **What is built.** Only points with his «так», written into the «Owner's approval» / «Approved design» section before the brief; briefs
   are cut from the section, never from the talk. Before the first build of an idea a `dev-kit:reviewer` compares the section with the
   talk (today's closing check, moved to before the build). No separate «build?» question: his «так» to the points is the yes.
   A changed mind: the section is changed first, then only the helper whose work it touches is stopped or re-briefed.
4. **Merge while the talk goes on.** A part is ready when its tests and an independent review pass and, if he judges it by eye or hand, he
   said «так» to it. The talk commits, pulls main and sends `ДО ВІДОМА` «Частина готова: <what>, гілка <branch>»; the Lead merges it
   with the usual checks and does not close the session; the talk goes on with the next part on the same branch.
5. **Close.** «Це все, що хотів обговорити?» comes only when everything agreed is built and shown and nothing waits. His «так» sends
   `ЗАКРИТО`; the Lead merges the rest and closes. The plan before the build becomes information, not an end of the talk.
6. **The independent look.** Helpers that did not build: `dev-kit:reviewer` over each part's diff; for a screen the check-look and
   check-usability slots on shots of the built screen beside the mockup and real references. Then the talk shows him the shots. The
   second «Discuss:» session for a built screen and its letters with a Manager go.
7. **Small context.** Code, logs and test output stay in helpers; decisions stand in the section; a full or idle talk does the custom
   compact in the same chat (exists today).
8. **Change of kind** stays only between «Discuss:» and «Design:» (another folder). The «Interaction:» directions go.

Text: `discuss.md` loses «builds small work itself» and most of «Short plan»; `designed-screen.md` shrinks to the checks of a built
screen; `design.md` loses «What it hands on»; pointers in `SKILL.md`, `interaction.md`, `messages.md`, the manager and test-change skills and
the feature docs follow. The scripts and hooks key on title prefixes, and none of these changes, so no code change is expected.

Weak spots: a talk with a long build costs more per turn than a short-lived «M:» would (its own context is reread at each helper report);
an «Approved design» left by an already closed talk is built by a new «Discuss:», since he must see the screen.

Replay on the Prishch day: skin physics is one «Discuss:»: he talks, helpers build, he plays in the same chat, the Lead merges the parts.
One session with him instead of three; no letter carries his decision.
