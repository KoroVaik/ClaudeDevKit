# Backlog

The one ordered queue of agreed tasks and defects: the top item is the next one. The project lead keeps the order by
«Поточна ціль» in [the product overview](docs/product.md); an agent adding an item puts it at the end. Raw ideas and
plugin change requests from other projects go to [IDEAS.md](IDEAS.md). Item format: see the Backlog item kind in
[the documentation standard](plugins/dev-kit/skills/documentation/SKILL.md).

- [ ] Check the built-screen review by replaying the Prishch review prompt (needs a Unity run there; not tested live).
  [Design a screen](docs/features/design-a-screen.md)
- [ ] Check that a message sent on the owner's ask reaches a default-mode owner session and PC Service (not tested
  live). [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check the credit helper's sign-in cycle and resuming a finished helper by `SendMessage` (not tested live).
  [Log and reconcile API spend](docs/features/log-and-reconcile-api-spend.md)
- [ ] Zhratva lists its whole-store court commands in its profile's `## long commands`; needs the owner's yes to a migration entry or a Zhratva task.
  [Run long commands in the background](docs/features/run-long-commands-in-the-background.md)
- [ ] Check a real PC reboot: the watcher brings the task sessions back (not tested live).
  [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] Check a real limit stop: the stopped session goes on by itself after the reset (not tested live).
  [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] Run a 20-call batch of the catalogue judge in Zhratva with the hook on and count the failed shell calls, the live half of the check that the refusals cut the failures; needs a Zhratva run.
  [Stop the known Windows shell traps](docs/features/stop-the-known-windows-shell-traps.md)
- [ ] Check live: an owner-asked go on a busy session is force-moved within about 30-40 s and the new session gets
  the owner's later messages verbatim (tested only by replay, 2026-12-10).
  [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Check live that a background session whose process died shows `(!?)` after 10 minutes, and its earlier mark again
  after it comes back. [Session titles show state](docs/features/session-titles-show-state.md)
- [ ] Check live that a button question answered from the phone shows its count in the session title and clears it after
  the answer.
  [Session titles show state](docs/features/session-titles-show-state.md)
- [ ] Check in Zhratva, on a few helper waits in sessions started with dev-kit 0.1.295 or later, that the stated time is
  within about 2 times of the real one ([plans/wait-estimates.md](plans/wait-estimates.md), point 5). On 2026-12-18 shell
  waits were, helper waits were said 2-16 times too long: they got no hint (fixed in 0.1.295).
- [ ] Check the mailbox live: a ГОТОВО sent while the owner talks with the Lead gives only the one line «**Злито:**» in the
  Lead's chat while the talk is still on (the merge within about a minute is seen: 10-13 s, three cases). Watch three open doubts: the talk window follows only the first reply after the owner's last
  message (a later reply on an event opens none); when `mail send` fails on an unreadable session list, the hook still
  refuses a SendMessage of ГОТОВО, ЧЕКАЮ or ПРОДОВЖУЮ; one watcher test run once failed on two mail tests, cause unknown.
  [Session mailbox](docs/features/session-mailbox.md)
- [ ] Watch the first real runs of `rules-kit pick` and `sweep`: do the counts pick the right sessions
  (`sweep` ran on 2026-12-16, 17 and 18; `pick` was skipped each time).
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] The retro watches the silent Lead event turns for misses and false catches until 2026-12-27.
  [One look for service lines](docs/features/one-look-for-service-lines.md)
- [ ] Defect: a phone push came when the Lead started a Manager without `--remote-control` (seen once, 2026-12-05; four
  test sessions gave none, cause unknown). The owner reports it himself if it repeats: do not ask him.
  [Push fewer times](docs/features/fewer-pushes.md)
- [ ] Check live that a session changes its kind (Discuss to Design or back): the new chat picks up the talk and the old
  one ends with its link. [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check live that «Беру айтем» comes before the fix in a «Design:» session started after dev-kit 0.1.296, and that the
  reminder brings no extra message while an item is tuned. [Design a screen](docs/features/design-a-screen.md)
- [ ] Check live in the next «Design:» session (dev-kit 0.1.297 or later): after a second place gets a slider, `hidden` in
  the state file holds the first place's keys, the popup no longer shows them and their values still work.
  [Design a screen](docs/features/design-a-screen.md)
- [ ] Check live in the next «Discuss:» session (dev-kit 0.1.299 or later) whose closing check finds an open point on the
  rules or the owner's own work: the owner is asked about it. [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check live (dev-kit 0.1.303): a talk session that showed a result and asks nothing has «(1)» in its title; one that
  waits for another session has «(Z)» and sends no reminder ([plans/discuss-verdict-mark.md](plans/discuss-verdict-mark.md)).
  [Session titles show state](docs/features/session-titles-show-state.md)
- [ ] Check live from 2026-12-22 (pc-kit 0.1.98): read the ERROR-STOP, ERROR-PUSH and PUSH-DROPPED lines in `servers.log`; a real stop on a
  Claude error got one message, then at most one push ([plans/discuss-pc-service-compact.md](plans/discuss-pc-service-compact.md)).
  [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] A rule that `rules-kit:edit-rules` proposes or writes must describe the whole class of mistake, not the single case
  that triggered it, so other variants of the same mistake are caught too. Likely places: `plugins/rules-kit/skills/edit-rules/SKILL.md`
  (steps 3 and 4) and the rule-reviewer's check; today neither asks for it. Approved by the owner 2026-12-20 (DevKit
  works out the implementation). Case: project Job, session «Discuss: Технічна співбесіда Google»; the learner read
  «його створює команда» as a team of people and the session proposed a rule about that one phrase. Owner: «Правило ти не
  повинен вносити для якоїсь специфіки, це заборонено. Ти маєш абстрактно якось пояснити в правилі, щоб такого не було.
  Щоб інші можливі варіанти відсікалися.»
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] After an automatic compact the new session does not start by itself: it waits for the owner's first message, then loads
  the handoff file and answers; also find why the retro saw no problem in it and have it look
  more at automatic actions (owner, 2026-12-20; not now)
  ([plans/compact-waits-for-owner.md](plans/compact-waits-for-owner.md)).
  [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] In a talk with a stated goal (cheaper, faster, simpler) the agent weighs each idea of the owner against that goal.
  Likely place: `plugins/dev-kit/skills/discovery-round/SKILL.md`, step 4, after the paragraphs "Every idea of the owner ..."
  and "An idea about how a mechanism works ..." (they cover screens, wording and mechanisms in code, not cost or process);
  also the closing check in `plugins/dev-kit/skills/project-lead/discuss.md`, which returns open points but not points
  accepted with no critical look. Proposed wording, to check: "An idea in a talk with a stated goal (cheaper, faster,
  simpler) is also weighed against that goal: name what it costs or saves with a number or a counted example from the
  project, or say "not measured", and what stays wrong or late because of it. «Згоден» with nothing added is a miss."
  Owner, 2026-12-20 («Discuss: Здешевлення навчання», project Job): «Тепер хочеш, щоб ти критично подумав, де ти тупо
  погодився на те, що я говорив, замість того, щоб проаналізувати і зробити це краще. Бо інколи в тебе таке трапляється.»;
  «Так» to this backlog entry.
  [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] In a «Discuss:» session the question whether the talk is over goes away once the owner starts new work after it.
  Likely place: `plugins/dev-kit/skills/project-lead/discuss.md`, "Short plan" (it says no topic question while a point
  waits, but not that one already asked is withdrawn); agent-kit's "The count line" makes every reply count the open
  question, so «кінець розмови - так чи ні?» stood under a helper's launch line. Proposed wording, to check: "An owner
  message after the topic question that starts new work (a check, a fix, a new point) withdraws that question: it is not
  counted or repeated, and is asked anew when the work is done."
  Owner, 2026-12-20 («Discuss: Здешевлення навчання», project Job): «Чому кінець ти ж агента запустив?»; «Так» to this
  backlog entry. [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Defect: the dev-kit cap hint is lost: `plugins/dev-kit/hooks/word-caps.py:36` reads the transcript at Stop, where
  the last reply may not be written yet; take `last_assistant_message` first, as the agent-kit hook does (cause
  assumed). (retro) [Keep replies within the word caps](docs/features/keep-replies-within-the-word-caps.md)
- [ ] Defect: the talk checks flag replies that are fine; `plugins/rules-kit/scripts/talk.py:203` lacks «окей» in
  `LEADING`, and the no-example check at `talk.py:271` takes a status line as the answer (no `STATUS_START` guard, as
  `:262` has). (retro) [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] Defect: the shell-trap hook refuses a correct scratch path built by adding a quoted suffix to the job folder variable;
  (`plugins/agent-kit/hooks/windows-traps.py:44`), and its heredoc refusal tells a helper with no Write tool to use it
  (`:97-98`). (retro) [Stop the known Windows shell traps](docs/features/stop-the-known-windows-shell-traps.md)
- [ ] Defect: `rules-kit check` prints the same session lines under many items, about half of its output
  (`plugins/rules-kit/scripts/retro_items.py:565-570`); print id and title per item and one id-to-path table. (retro)
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] Think over how the custom compact is organised: the session or its kind names what matters and what is secondary
  (owner, 2026-12-22, an idea: nothing is built before he agrees) ([plans/compact-by-session-kind.md](plans/compact-by-session-kind.md)).
  [Catch wasted work](docs/features/catch-wasted-work.md)
