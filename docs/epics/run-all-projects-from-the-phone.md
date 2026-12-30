# Run all projects from the phone

Part of the [ClaudeDevKit product](../product.md).

## What it gives

The `pc-kit` plugin holds the machinery of this PC: it starts the project leads at Windows logon, runs the
Watcher that brings sessions back, and runs one Remote Control server, "PC Service": on the phone the PC has one entry, which holds the PC Service session, and «+» there opens a new session on the PC (in the home folder; you say where to work and close it yourself with «Завершити»). PC Service
is the emergency entry from the phone: for a problem a Lead cannot handle (the Lead is down or will not start) or
something wrong on the PC as a whole. The state of a project you ask its Lead. PC Service reads other projects' status
files and session state; on a problem it proposes a fix and acts after an explicit yes (a Lead that is down it starts itself and then tells you). A request you give it for
work in a project it passes to that project's lead (the Lead's rules: Hand work to the project lead). The PC Service rules
act only in the PC Service session, not in a session opened with «+» nor in a project; a session you start by hand in the
home folder gets them too. How to operate it:
[the plugin README](../../plugins/pc-kit/README.md); the PC Service rules:
[PC Service rules](../../plugins/pc-kit/rules/hub.md).
Why: owner, 2026-12-04: «Мені не подобається, що пульт в черговий раз фігурує як якийсь суперменеджер, а не точка
доступу для телефону», «чому ти його називаєш пультом, якщо це наглядач або watchdog»; the parts were renamed
(Watcher, plugin `pc-kit`) and the old names cut on 2026-12-05 (owner: «Так»). The session's name: owner,
2026-12-05: «Не аварійний а типу сервісний», then «Так» to «PC Service».

## A day with a project lead from the phone

The lead's rules (queue, task sessions, merge) are in the epic
[Work through a project lead](work-through-a-project-lead.md).

1. Each Lead ("L: Zhratva", "L: Prishch", "L: ClaudeDevKit", "L: Job") is up and ready when you open it; you do not
   start it yourself. How it starts and comes back:
   [Start leads at logon and heal them](../features/start-leads-at-logon-and-heal-them.md).
2. On the phone, open the Claude app and pick the session "L: <project>" from the session list. Give the Lead work
   in your own words: "add X", "fix Y". The Lead may show what it understood and ask "так".
3. The Lead starts a Manager named "M: <task>". It shows in the Claude app (phone and desktop) with no push
   ([Claude facts](../../plugins/dev-kit/claude-facts.md), "The «Remote control enabled» push comes with the `--remote-control` flag, not with Remote Control itself").
   You may open it and write to it: it follows your words and tells the Lead at once. It reports to the Lead when it is done, stuck, waits over a minute or needs your decision, and the Lead tells you. For a
   talk about the details the Lead proposes a "Discuss:" session, where the whole idea stays, from the talk to the built result (its start sends no push: the Lead tells you in one line to open it; while it
   waits on you it pushes by itself, step 7).
4. The Lead checks the finished work, merges it into main, removes the Manager and tells you the result.
5. Ask the Lead "що зараз іде?" to see what runs and what waits on you. Open the "PC Service" session only when a
   Lead is down or will not start, or something is wrong on the PC as a whole.
6. After a dev-kit plugin update, a running Lead keeps the old skill until it is restarted; each Lead then
   continues its previous conversation with the new skill, or, after an update that renames things, goes on from its saved
   notes with a clean context (the feature `docs/features/lead-keeps-running.md`). When and how the restart
   happens: [Start leads at logon and heal them](../features/start-leads-at-logon-and-heal-them.md).
7. Only urgent events reach your phone: a Lead pushes when a Manager crashed or cannot go on without you, a risk to
   data or money (each such item its own push). A session that waits on you reminds you by a push too; when, for a Manager and
   for a talk: `docs/features/fewer-pushes.md`. A push also comes when the Watcher gave up on a
   server or session, sessions waited over 10 minutes for memory, or a session stopped on a Claude error and did not go on; news about Claude itself:
   `docs/features/claude-updates-news.md`. You also get one push when a session's conversation grows past 0.7 of its window, so you
   move it to a new session. The Watcher cannot push by itself (a new session's push is refused: [Claude facts](../../plugins/dev-kit/claude-facts.md), "A push from a fresh session is refused"), so it asks a
   running Lead to send each push, and PC Service only when no Lead is running, every running one is paused or the Lead's send failed; a paused Lead is asked last. Nothing is shown while the Claude app is open on screen ("No push shows while the Claude app is open on the phone").

The commands behind step 6 (`list-sessions.py`, `restart-leads.ps1`) are in the plugin README.

## Features

- [Start leads at logon and heal them](../features/start-leads-at-logon-and-heal-them.md)
- [Stop everything automatic](../features/stop-everything-automatic.md)
- [Save the weekly limit](../features/save-the-weekly-limit.md)
- [Share the PC's memory between projects](../features/share-pc-memory-between-projects.md)

## Not written yet

The PC Service rules (`plugins/pc-kit/rules/hub.md`) have no feature file of their own; "What it gives" and step 5 above
say what you get from them. The phone pushes are features of the epic
[Work through a project lead](work-through-a-project-lead.md): "Push fewer times" and "The Lead's messages to the owner".
