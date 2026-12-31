# Glossary

One name per concept. Chat, docs, skills, agent files and UI text use these names. The names are
approved by the owner on 2026-11-19.

| Name | Meaning | Do not say |
| --- | --- | --- |
| Run a task through the process | Epic: an agent follows the fixed process (plan, code, review, test, update the docs) for a task. | - |
| Work through a project lead | Epic: one lead session per project starts task sessions, merges their work and keeps the owner's queue. | - |
| Keep docs and tests in order | Epic: the documentation standard, its check, and tests that say what they protect. | - |
| Check and design screens in the browser | Epic: the `web-kit` browser checks and the design of screens. | - |
| Check and show Unity play | Epic: the `unity-kit` checks, sketches and GIFs of play in the open editor. | - |
| Run all projects from the phone | Epic: the `pc-kit` plugin that starts the leads at logon, runs the Watcher, and holds the PC Service session the owner opens from the phone for emergencies. | - |
| Check that a test says what it protects | Feature: every added test carries a mark of what it protects. | - |
| Start and stop the app | Feature: the project's run-app and stop-app commands run in order and in reverse. | - |
| Launch only the project's own agents | Feature: a project can start only its own agents and those of its enabled plugins. | - |
| Hand work to the project lead | Feature: the owner gives work to the Lead, who starts task sessions and merges them. | - |
| The Lead's messages to the owner | Feature: the Lead writes in one fixed form (session states, a window of the 2 oldest open questions) and pushes only critical items to the phone. | - |
| The Lead keeps running | Feature: the Lead wakes only when needed, loses no report in a restart and moves itself by a custom compact. | - |
| Take over a session I started | Feature: the lead watches a session the owner started on their own; it ends its work with «**Готово:** роботу завершено». | - |
| Design a screen | Feature: a mockup the owner approves, then polish on real components in the design sandbox. | - |
| Take a wide screenshot | Feature: a headless full-resolution screenshot of a wide screen. | - |
| Show a GIF of play | Feature: a short GIF of a moment of play for the owner to judge. | - |
| Play a recipe as a user | Feature: a scripted recipe of play run in the editor, with a report. | - |
| Start leads at logon and heal them | Feature: PC Service starts the leads at Windows logon and brings a dead one back. | - |
| Share the PC's memory between projects | Feature: one script decides who starts and who waits when memory is short, and frees memory nobody uses. | - |
| Stop everything automatic | Feature: one word from the owner switches off every automatic start on the PC that spends the Claude limit, and one word switches it back. | - |
| Save the weekly limit | Feature: two modes for a week with little of the limit left, the saving mode and the super saving mode (режим економії, режим суперекономії). | - |
| Stop the known Windows shell traps | Feature: a shell command with a known Windows trap is stopped before it runs, with the working form named. | - |
| Run long commands in the background | Feature: a known long command run in the foreground is refused, so the owner can still talk to the session. | - |
| Log and reconcile API spend | Feature: every paid API call leaves one line in one local log, and a weekly check compares the log with the Console. | - |
| Fix agent problems in the retro | Feature: each project's problems of agent work are collected and fixed by a background retro session by itself; the owner gets a passive list from the Lead on ask and may say «поверни». | - |
| State cost as a share of the weekly limit | Feature: agents state the cost of subscription work as a share of the weekly limit, never in dollars. | - |
| Tidy the docs every two weeks | Feature: a background session audits a project's docs every two weeks, fixes the trivial and leaves the rest as items. | - |
| Ask one store of records | Feature: one store on the PC holds the records of all projects (sessions, wakes and moves, limits, spend, tool calls), so a question gets its answer from one place. | - |
| Catch wasted work | Feature: signals catch wasted work (re-asks, a wrong model or reasoning level, duplicated reads), the retro fixes the costliest first and the Lead offers a report of changes at most weekly, only with an interesting change. | - |
| Check the look by references | Feature: the helpers that judge a look judge it against references and the data a block shows, not by their own taste. | - |
| Clean up scripts made for the owner | Feature: the `.cmd` files agents write for the owner land in one folder and vanish by themselves a day later. | - |
| Keep Claude app facts | Feature: one file keeps what agents learned about how the Claude apps behave, so every session reads it before it relies on an app. | - |
| Keep replies within the word caps | Feature: a check at the end of each turn counts the words of a reply against the owner's word caps. | - |
| Show where the weekly limit went | Feature: on the owner's ask the Lead shows how the weekly limit split across projects, tasks, agents and skills, with past weeks for comparison. | - |
| Messages between sessions through a mailbox | Feature: a message that can wait lies in the receiver's mailbox until the receiver is free, and the Lead writes the owner one message per batch. | - |
| Push fewer times | Feature: each «сесія чекає» push comes once, at a moment that fits how urgent the wait is; a quiet talk pushes only after 5 hours. | Fewer pushes |
| Schedule wakes for project sessions | Feature: a project's duty in its profile wakes the named session at a fixed time through the watcher, which checks the work was done. | Scheduled wakes for project sessions |
| Push to main after the owner's yes | Feature: where main deploys, the Lead pushes to main only after the owner's «так», and a hook stops a push made by mistake. | - |
| Claude updates news | Feature: the official Claude news is read every day, so agents work from current facts and the owner hears about the big updates. | - |
| Find useful practice | A script looks through outside sources for each project that turned it on and brings the owner a rare checked idea as one push. | - |
| One look for service lines | Feature: every fixed line an agent writes into the chat follows one template, «**<Мітка>:** <хто> - <що> (<час>)». | - |
| The retro finds repeated work across sessions | Feature: the retro tells whether each change it made helped; the search for steps agents repeat is agreed and not built. | The retro finds patterns |
| Session titles show open questions | Feature: a mark at the start of a session's title in the Claude app shows how many questions wait on the owner and whether the session works, sleeps or broke. | Session titles show state |
| Time left on each running task | Feature: the owner sees about how much time each running task still needs, and the Lead notices a session that hangs or does needless work. | - |
| Keep common agent rules in agent-kit | Feature: one plugin enabled for every project carries the common agent rules and their hooks; the owner's global rules keep only his settings and personal points. | Global rules plugin |
| agent-kit | The plugin of common agent rules for every project; it depends on no other plugin. | global rules plugin, rules plugin |
| Solve a hard core problem | Feature: a strong engineer agent takes one hard subproblem of a project's core from the cause to the change, with helpers doing its side research. | - |
| Stop an rm the safety check holds | Feature: a recursive `rm` whose path starts with a shell variable is refused before it runs, with the working forms named. | - |
| Wind down work near a usage limit | Feature: near the weekly or 5-hour usage limit, work stops at safe points each Lead chooses. | - |
| Project lead (Lead) | The one session per project that starts task sessions and merges their work; it does no task work itself. | - |
| Task session (Manager) | A session the project lead starts for one task, in its own worktree. | - |
| Owner queue | What waits on the owner, kept in PROGRESS.md "Open questions"; the Lead's messages show the 2 oldest open questions in full (urgent first) with the whole queue counted in the last line («Чекаю на тебе (6!): ...»), and the window changes only after the owner's answer. | - |
| Custom compact («кастомний компакт») | A session's context cleared with `/clear` and resumed from its handoff in the same session (a Lead's restart, a move the owner asked for or a full context caused, the Watcher's move of a paused session at its next message); Claude Code's built-in compact is not used. | fresh session, fresh context, compact |
| Discussion session («Discuss:») | A session where the owner settles the meaning and the mockup of a feature with one agent. | - |
