# Wind down work near a usage limit

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
When the weekly or the 5-hour usage limit is close, work stops at safe points chosen by each project lead,
instead of sessions being cut mid-step or stopped by hand.

## Rules
### Each lead is told and decides itself
Every project lead gets a notice when the weekly or the 5-hour limit is getting close. The lead itself decides
which of its sessions to stop and how best to stop each one. Nothing stops sessions centrally.

### Thresholds
For the weekly limit a lead gets a notice at 90%, at 95% and at 98%; for the 5-hour limit, one notice at 90%.

### An idle lead is not woken
A notice never wakes a lead that is idle and has no working Manager, and a reset line wakes it only in the case below. The line waits, and the lead gets only
the newest one with whatever wakes it next: a message, the owner's own message to it, or one of its Managers working again.
A notice still waiting when the limit resets is dropped. The reset line goes to an idle lead at once when work may
wait for it: the lead got the weekly notice of 90% or more (it may hold a retro run or other long work), or it has an open Manager (it may have
paused it). Why: notices woke idle leads with nothing to wind down, and each wake cost a share of the limit.

### Base stop rules and project additions
The base stop rules live in the project lead's rules;
a project adds its own in its dev-kit settings file.

### Which sessions stop
By default a session keeps working until the limit runs
out, so the last share of the limit is used, not left idle out of caution. A lead stops a session at a
safe point only on a concrete sign from a list: helpers (subagents) are running, or a large change is
half done. The importance of the task alone is not a sign. A paid run is not a sign by itself: a
background script keeps running at the limit; a run driven by a helper is covered by the helpers sign.
More signs may be added over time, to the base list or by a project.

### Long work is held near the limit
Until the weekly reset notice a lead holds long work and asks nothing: a Manager with several steps or helpers from
95% of the weekly limit; a retro run from 90% when the reset is more than 24 hours away, from 95% when it is 24 hours
away or less. Work from a retro's findings (a task or an unbuilt task it reports, a weak code spot it names, a backlog
defect marked `(retro)`), small or not, is held like a retro run; a critical retro item is not held. The lead notes the
held start in PROGRESS.md and starts it by itself on the reset notice; a held retro or work from its findings starts
earlier, on a later `retro due` line, once the rule no longer holds it. Below its percent each starts as usual. Other small
work, work the owner just told the lead to start («роби», «запускай»), and a refresh or restart of a running Manager
start at once. This does not change which running sessions stop, a running retro included. Why a retro has its own
threshold: owner, 2026-12-19: «Нехай і ретро на 10% стопається», then «Якщо більше ніж 1 день до скидання лімітів то 10%,
а якщо сутки до скидання то 5%». Why work from its findings too: owner, 2026-12-19: «Чому зараз ретро щось там робить,
якщо вже менше 10% лімітів?», «Ну, це я маю на увазі ці дефекти плагінів».

### A reserve at 98% of the weekly limit
At 98% of the weekly limit, when
the reset is more than 6 hours away, every lead stops all its sessions at a safe point, signs or not, and the
leads themselves stay up for the owner's urgent requests. Below 98%, or with 6 hours or less to the reset,
the default above holds. Why: owner, 2026-11-25: «щоб мати
ліміти на рандомні термінові запити». Not checked: whether 2% of the weekly limit is enough for an urgent request.

### After the reset
After the limit resets, PC Service tells each lead the limit is
back, and the lead itself wakes the sessions it paused. PC Service's watcher itself wakes only sessions cut by
the limit; a session paused on purpose is the lead's to wake.

### PC Service does not miss a limit stop
PC Service's watcher sees a session cut by the limit even when reports of its cut helpers arrive after the limit
notice. Why: a session once slept about a day after a 5-hour stop the watcher did not see.

### No weekly forecast push to the owner
The owner's phone gets no push that forecasts when the weekly limit runs out. The same work costs the same limit in
parallel or one by one; the 98% stop keeps the reserve.
Why: owner, 2026-11-25: «Який сенс? Я маю ліміт і витрачаю його на задачі, яка різниця чи будуть задачі в паралелі йти чи по одній?»

## Acceptance criteria
- When the weekly limit reaches 90%, every live project lead that works (or has a working Manager) gets one notice with the per cent and the reset
  time; at 95% one more; at 98% one more (next item); never again in that week. A jump straight past a threshold gives one notice, for the highest.
- At 98% of the weekly limit every such lead gets one more notice with the reset time; when the reset is more
  than 6 hours away, the lead stops all its sessions at safe points and stays up itself.
- Until the weekly reset a lead holds a Manager with several steps or helpers from 95% of the weekly limit, and a retro
  run or work of any size from its findings (except a critical item) from 90% (from 95% when the reset is 24 hours away or less), with no question to the owner, keeps it in
  PROGRESS.md and starts it on the reset notice; a held retro or work from its findings starts earlier, on a later `retro due` line, once the rule
  no longer holds it; below its percent each starts as usual. Other small work, work he just ordered, and a refresh or restart of a running Manager start at once.
- When the 5-hour limit reaches 90%, every such lead gets one notice, once per 5-hour window.
- An idle lead with no working Manager gets nothing at a threshold, and one line, the newest, with its next wake or at the
  owner's next message to it; after the reset it gets no old notice.
- A lead that is not live when a notice goes out gets the last notice of that limit once it is live (idle: as
  the line above says), if the reset is still ahead; a lead that already had it (restarted under its name) is not told again. A lead that got a notice
  but is not live at the reset gets the reset line once it is live, idle or not as the next line says.
- After a limit resets, the leads that got a notice for it are told once that it is back (an idle one at once only when it
  got the weekly 90% or more or has an open Manager, else with its next wake); a lead that got no
  notice is told nothing.
- Below 98%, or with 6 hours or less to the reset, a lead lets its sessions run to the limit unless it sees helpers running or a large change half done; then
  it stops that session at a safe point with its resume steps written and its work saved, and wakes it after
  the reset.
- A session cut by the limit whose helpers report after the limit notice is still seen as stopped by PC Service and
  woken after the reset.
- The owner's phone gets no weekly limit forecast push.

## Built in
- Thresholds and once-per-window marks: `plugins/spend-kit/scripts/limit_notices.py` (`notices`); the 5-hour
  readings it needs: `plugins/spend-kit/scripts/statusline.py`.
- Sending to the leads: `plugins/pc-kit/scripts/watch-servers.ps1` (`Invoke-LimitNotices`; to a lead not live or
  idle then: `Invoke-LimitCatchUp`, `Add-HeldLimitLines`; at the owner's message: `plugins/dev-kit/hooks/lead-mail-inject.py`).
- What a lead does: `plugins/dev-kit/skills/project-lead/limits.md`.
- The missed stop: `plugins/dev-kit/scripts/sessions.py` (`usage_limit`).
