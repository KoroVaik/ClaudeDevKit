# Discuss: English labels in replies

Owner, 2026-12-13, in L: ClaudeDevKit, to the Lead's question «Зробити так, щоб написи в англійських відповідях (поради,
кнопки) були однакові щоразу? (зараз їх щоразу придумують заново)»: «Запусти обговорення щодо цих надписів.»

Background (rules-checker, 2026-12-13): the owner's global `C:/Users/korov/.claude/CLAUDE.md`, «Reply language», says an
English reply uses agent-kit's English forms ("Recommend: yes - <reason>", "Done" / "Didn't work", "helper: <type> ·
model: ...", "Waiting for confirmation"). Those forms are in agent-kit's `values.json`, but
`C:/Users/korov/.claude/agent-kit.json` overrides `labels.advice`, `labels.buttons`, `templates.launch` and
`templates.request_fallback` with Ukrainian ones, so after the merge no English forms remain and an agent makes them up.

Goal of the talk: agree with the owner how the labels of English replies should look and where they live.

## Owner's approval

(written by the talk session)

1. 2026-12-13, owner confirmed the real problem: not the fixed labels, but short English lines a session writes in
   the chat between tool calls, which the owner sees. Example from the Zhratva Lead, 2026-12-12 00:17 Kyiv time, right
   after a mailbox letter from another session: «Within the defect scope; I answer it myself.», then the Ukrainian
   «Без змін з 22:58. Приймаєш мої поради до обох?». Owner: «Англійський рядок, вірно, здається.» The scan of 11 Zhratva
   transcripts (2026-12-08..13) found about 26 such lines in 8 files, mostly after tool results, some after a helper
   result or another session's message. The owner does not see incoming cross-session messages (the `[EVT-...]
   Watcher: Mailbox...` text); only the session's own text.
   Fact: agent-kit «Reply style» already bans service text (narrating the next step); `word-caps.py` checks only the
   turn's final text, so mid-turn lines are not checked by any hook.

2. 2026-12-13, owner: the language is not the point. On a turn woken by an event (a helper result, another session's
   message) with nothing for him, the session writes only «Без змін ...» and no other text at all, in any language:
   «той текст мені не цікавий, щоб він мене не відволікав». Fact: `dev-kit:project-lead` («Forced output») already
   wants no text on such a turn, but its words cover the end of the turn, and `lead-reply-form.py` checks only the
   turn's final text; a line written before a tool call is neither named nor checked. A hook cannot hide a line
   already shown; it can only remind the session before (with the event message) or nudge it after.

3. 2026-12-13, owner: «Ну окей, давай спробуємо. Але хай ретро слідкує за тим, як буде поводитися ця
   функціональність.» Agreed build, Lead sessions only, turns woken by an event (not by the owner):
   a. Prevention: every event message the Watcher delivers to a Lead (the `[EVT-...] Watcher:` text built in pc-kit)
      carries one short reminder line: on this turn write no text except the final message the Lead's rules allow
      («Без змін ...», the waiting line, or the template blocks); no line before or between tool calls, in any
      language; launch lines stay allowed.
   b. `dev-kit:project-lead`, «Forced output»: name in words that the no-text rule covers the whole turn, also lines
      before a tool call, not only its end.
   c. `lead-reply-form.py` checks every text block of the event turn, not only the final one, with the same
      exceptions it has now (launch lines, the forced line, the template blocks, a real message written before a
      later tool call). A miss stays the same soft nudge (no new text for the owner, never blocks twice).
   d. The retro watches it: a check item for the retro that, over the next runs, looks at Lead transcripts for
      (1) mid-turn lines still shown on event turns and (2) nudges on proper messages (false catches), and reports or
      fixes per its own flow. Owner's point: the hook may flag a proper answer; the cost is only a silent extra step.

4. 2026-12-13, owner «Так» to «Закрити початкове питання ліда про однакові англійські написи без змін?»: the fixed
   English labels (agent-kit.json overrides) stay as they are; nothing to build for them.

5. Closing check (reviewer, 2026-12-13), settled from the owner's words, for the builders:
   - The reminder (3a) goes into every Watcher text that wakes a Lead: the `event` branch and the mail branches
     (`mail`, `late`; text from `sessions.py mail due/late`), since the owner's example was a mail letter
     (`watch-servers.ps1`, `Get-WakeText`). Not into the push-relay text, which already says «write nothing else».
     A helper's result wakes the Lead with no Watcher text, so there only the check (3c) works; this is accepted
     («давай спробуємо»).
   - 3c has no «real message before a later tool call» exception: every non-allowed text block of an event turn is a
     miss; a false catch costs only a silent extra step (owner accepted). Which turns count as event turns stays as
     `lead-reply-form.py` decides now (`woken_by_owner`, `owner_still_waits`); a turn where the owner still waits for an
     answer is not checked.
   - 3d: add a retro check item with both signs through `rules-kit add` (check its fields and that the item lives over
     several runs), besides the automatic item per rule commit.
   - Keep the reminder short (Watcher message cap about 1500 characters).

## Build (Manager, 2026-12-13)

- 3a: `Get-WakeText` adds one quiet line to a Lead's `event` and `mail` wakes; `late` wakes reach only task sessions
  (`Invoke-MailLate`, Kind `task`), so they get none. Push-relay text unchanged.
- 3b: `dev-kit:project-lead`, «Forced output»: the rule covers the whole turn; a launch line and the restart line pass.
- 3c: `lead-reply-form.py` flags any text block before the turn's last message (launch lines and the named one-liners,
  the restart line among them, pass: the reviewer found the restart handshake writes its line before `handoff go`).
- 3d: `rules-kit change` made the post-change check items (dev-kit and pc-kit, commit 1181e9e); `rules-kit add` put a
  watch finding with both signs into the dev-kit set, to keep to 2026-12-27.
- Releases: dev-kit 0.1.255, pc-kit 0.1.78, routine, no clean.
- Spend: ~1% of the weekly limit, estimate; API: 0 USD
