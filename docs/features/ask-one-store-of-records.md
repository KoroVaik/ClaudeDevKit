# Ask one store of records

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

Status: agreed, not built. Plan: [plans/logging-db.md](../../plans/logging-db.md).

## Purpose
One store on this PC holds the records of all projects (sessions, wakes and moves, limits, spend, tool calls), so a
question gets its answer from one place by any filter, not by collecting parts from many files. Owner: «Поминен бути
зручний механізм для отримання інфи, а не постійне збираня інфи по частинам».

## Rules
### One place to ask
- The owner asks in plain words; any session (a Lead, Pult, a Manager, the retro) answers from the store by any project,
  session, time, kind of event, model, helper or tool. No new screen.
- The answer holds everything recorded up to the moment of the question.

### A gap is recorded
- When the store cannot answer, the session at once adds the missing record to this repository's work list
  (`BACKLOG.md`: what was asked, what is missing) instead of only collecting it by hand.

### What it keeps
- Facts only, no conversation texts: who, when, what, how much, and a pointer to the conversation.
- Kept forever; a copy on this PC once a week.
- A local file outside any repository; nothing is sent anywhere.

Known limits: what no file kept before the store existed cannot be restored.

## Acceptance criteria
- «Хто розбудив L: Zhratva вчора і скільки це коштувало» is answered from the store in one query (One place to ask).
- A question with three filters at once (project, day, helper type) needs no new script (One place to ask).
- A question it cannot answer leaves one new work-list entry (A gap is recorded).
- After a rotation of the watchdog's log its old lines are still in the store (What it keeps).
- No conversation text and no full command is found in the store (What it keeps).

## Built in
- Not built yet.
