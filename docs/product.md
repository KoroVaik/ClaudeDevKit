# ClaudeDevKit

Поточна ціль: Та сама якість роботи за менше ліміту (agreed 2026-12-24): each kind of work gets a cost and a quality figure, the retro first, and the largest costs are cut only where quality does not drop.

Seven plugins for [Claude Code](https://claude.com/claude-code) that give AI coding agents a fixed
development process: plan, code, review, test, update the docs. It is a personal tool for solo
developers who let agents write most of the code and want to stay in charge of the decisions.

## The problem

An agent left alone on a project skips steps. It changes code without a test, forgets the docs, or
reviews its own work. These plugins write the process down as skills and agents, and a small amount of
Python code enforces the parts that can be checked by a program.

## Purpose

The main goal is autonomous development: the owner's involvement shrinks over time, while decisions on
what the owner gets, money and hard-to-undo steps stay with the owner.

## Principles

### Plugins hold no project facts
Each project describes itself in one file, `.claude/dev-kit.md`; the sections are listed in
[the project profile](tech/project-profile.md).

### Enforce by program what a program can check
The process is written down as skills and agents; the parts that can be checked mechanically are
enforced by Python code (see [the map](tech/map.md)).

## Plugins and epics

- `agent-kit` - the common rules for all agents (enable at user scope): checks before acting, reply style, questions,
  helpers, waits, git, and the hooks that enforce them. It depends on no other plugin.
  Feature: [Keep common agent rules in agent-kit](features/global-rules-plugin.md).
- `dev-kit` - the core: the process, generic agents (coder, reviewer, investigator), the documentation
  standard and its checker. It gives three epics:
  - [Run a task through the process](epics/run-a-task.md)
  - [Work through a project lead](epics/work-through-a-project-lead.md)
  - [Keep docs and tests in order](epics/keep-docs-and-tests-in-order.md)
- `web-kit` - browser checks: end-to-end scenarios, layout checks, mockups, wide screenshots.
  Epic: [Check and design screens in the browser](epics/check-and-design-screens-in-the-browser.md).
- `design-kit` - a UI/UX designer for any session, with or without a project (enable at user scope).
  Feature: [Design a page in any session](features/design-a-page-in-any-session.md).
- `unity-kit` - Unity: a bridge to the open editor, a scripted "user check" of play, scene sketches, GIFs.
  Epic: [Check and show Unity play](epics/check-and-show-unity-play.md).
- `pc-kit` - the PC's machinery (enable at user scope): logon start of the leads, the Watcher, and the PC Service session for emergencies from the phone. Its
  PC Service rules load only in the home folder, the rest serves every project on the PC.
  Epic: [Run all projects from the phone](epics/run-all-projects-from-the-phone.md).
- `rules-kit` - everything about rules (enable at user scope): how to write them (`edit-rules`) and how to improve
  them (the retro that checks each plugin's, the owner's global and each project's rules against past sessions and
  fixes them itself). The plugins and projects subscribe with a `rules-subscription.md`.
  Feature: [Fix agent problems in the retro](features/fix-agent-problems-in-the-retro.md).
- `spend-kit` - everything about Claude spend (enable at user scope): the weekly limit and the status line,
  per-session spend and the API money client. Other plugins only read its data files.
  Feature: [Log and reconcile API spend](features/log-and-reconcile-api-spend.md).
