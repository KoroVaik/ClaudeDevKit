# Where each rule of the owner's global rules went (agent-kit step c)

Old = `C:/Users/korov/.claude/CLAUDE.md` (line of the bullet's start) and `C:/Users/korov/.claude/docs/*.md`.
"rules.md X" = section X of `plugins/agent-kit/rules.md`; "doc X" = `plugins/agent-kit/docs/X`; "value K" = key K of
`values` in `agent-kit.json` (owner's in `plans/agent-kit-owner/agent-kit.json`); "own" = the new owner's
`plans/agent-kit-owner/CLAUDE.md`. Every dated `Why: owner, <date>: «...»` line is dropped (kept in git history);
where the reason is not obvious one short reason sentence stays.

## Apply at merge (the Lead)

- Replace `~/.claude/CLAUDE.md` with `own`; `~/.claude/agent-kit.json` with `plans/agent-kit-owner/agent-kit.json`.
- `~/.claude/docs/`: keep `jargon.md` (unchanged), replace `tools.md` with the reduced one; delete `browsers.md`,
  `fable-subagents.md`, `git.md`, `plans.md`, `process-mistakes.md`, `scheduled-runs.md` (now agent-kit docs or
  rules.md).
- `~/.claude/dev-kit/overrides.json`: the agent-kit keys (`language`, `caps`, `labels`, `templates`,
  `texts.word_caps_*`) are now in `agent-kit.json` `values` and win there; dev-kit's `base_rules.py` still reads this
  file last, so its copies of those keys should be removed, leaving `lead`, `texts.lead_nudge`,
  `texts.owner_session_note`, `texts.owner_session_commit_note`, `user_agents`.
- `agent-kit.json` changes: `commit` "rules" -> "self" (git.md's "commit yourself" is now agent-kit's "by yourself"
  mode); `push` stays "rules" (per-repo `Push:` line, doc git.md); `process_mistakes_doc` removed (the plugin's own
  doc is the default).
- The main checkout's `ClaudeDevKit/CLAUDE.md:3` gets the worktree's pointer (`plugins/agent-kit/docs/git.md`) by the
  merge.
- Pointers in other repositories to the old global docs, for those projects' leads: `Prishch/CLAUDE.md:44`,
  `MyPC/.claude/skills/project-archive/SKILL.md:25`, `ClaudeDevKit-wt-gallery-pilot/CLAUDE.md:3`; each points to
  agent-kit's doc or section instead.

## CLAUDE.md

| Old line | Rule | Went to |
|---|---|---|
| 1 | header: file holds talk and bans, others in docs | own, header (rewritten) |
| 7 | user's proposals are hypotheses; verdict before edit; edit after yes | rules.md Check before you act or agree |
| 7 | rule talk: every message a hypothesis, ask «Записати?» with where + direct/backlog | rules.md Check before..., Rule edits; value templates.rule_edit |
| 7 | only explicit yes words count for a rule edit | value labels.rule_edit_yes_words (owner: так, запиши, роби, ок, окей, okay; no "+") |
| 61, 243 | «не перевірено», unmeasured time, «стандартний» reasoning | values labels.unchecked, labels.unmeasured, labels.standard_effort |
| 7 | wins over host "small correction", "act when enough info" | rules.md Check before... |
| 22 | change recommendation only for a checked fact | rules.md Check before... |
| 24 | point raised twice is a hypothesis; doc line not a reason | rules.md Check before... |
| 28 | settled choice not re-asked; hesitant remark not acceptance | rules.md Check before... |
| 31 | owner's own request is the yes | rules.md Check before... |
| 34 | approved goal covers method and split | rules.md Check before... |
| 38 | answer the question first, last text message, why = cause, yes/no first word | rules.md Answering |
| 47 | two readings: reading check «Ти мав на увазі X?» | rules.md Answering; value templates.reading_check |
| 47 | bare short answer answers last open question; misheard dictated words | rules.md Answering |
| 59 | explicit instruction followed, risk once | rules.md Check before... |
| 61 | success criterion, smallest check, read-only sources, "not checked", unrecorded causes | rules.md Verify before you claim (to all) |
| 73 | find the cause before a fix; stopgap naming | rules.md Verify before you claim |
| 78 | keep priority and scope | rules.md Check before... |
| 81 | correction applies to next output; no re-send; picture every time; no "як ти бачив" | rules.md Answering |
| 86 | pictures as separate files; mockup + result side by side, «Мокап»/«Зроблено» | rules.md Answering; value labels.mockup_pair |
| 95-103 | stay in the session's project, session for running code, exceptions | rules.md Stay in the session's project (to all) |
| 97 | the helper is `other-repo-editor` | own, Another project |
| 107 | no built-in compact, offer «кастомний компакт» | rules.md Context compaction (neutral, conditional); own, The owner's words |
| 113 | caps apply to every reply; host never raises; closing list only | rules.md Reply style (first bullet), Questions to the user |
| 121 | language pointer | rules.md Reply style; own, Reply language |
| 122 | style: note to a colleague, no bookish turns (Ukrainian examples) | rules.md Reply style (examples dropped) |
| 125 | ordinary reply 2-5 sentences | rules.md Reply style; value caps.reply_sentences 5 |
| 126 | after a correction no apology; why/how answered | rules.md Reply style |
| 130 | no service text | rules.md Reply style |
| 134 | status line in brackets with tilde («Перевіряю розмову (~3 хв)») | rules.md Waits; value templates.status. Doubt: the owner's template `**Працює:** <що> (~N хв)` (step b) differs from the bracket-only form |
| 140 | approved rule edit applied silently | rules.md Reply style |
| 142 | several questions: `###` blocks, 6 words | rules.md Reply style; value caps.heading_words 6 |
| 150 | report list: 5 items, 15 words, item 1 outcome | rules.md Reply style; values caps.list_items 5, caps.item_words 15 |
| 166 | verdict cap: 3 sentences x 15 words, 3 points | rules.md Reply style; values caps.verdict_sentences 3, caps.verdict_points 3 |
| 178 | question: 15 words, bracket 6, «Рекомендую: так/ні» 12 | rules.md Questions to the user; values caps.bracket_words 6, caps.advice_words 12, labels.advice, labels.no_word |
| 187 | one question per message; batches; "так всім" | rules.md Questions to the user |
| 199 | «**Питання:**» block form | rules.md Questions to the user; value templates.question |
| 209 | count words | rules.md Reply style |
| 210 | no detail unasked | rules.md Reply style |
| 212 | owner's words, no internal terms; name which app | rules.md Reply style (generic); own, The owner's words (his app names) |
| 212 | «прод» | own, The owner's words |
| 212 | «помічник» | own, The owner's words |
| 212 | session names as links `[«M: Назва»](link)` | rules.md Reply style (generic); own (his form) |
| 226 | news line «завершено» / «знайдено проблему», English helper type | rules.md News from helpers and sessions; values templates.news_done, news_problem |
| 237 | jargon not translated word for word | rules.md Reply style; own (jargon.md pointer) |
| 240 | styling fix by behaviour | rules.md Reply style |
| 241 | explaining code: whole method once | rules.md Reply style |
| 243 | no durations for agent work; size; waits get estimates | rules.md Reply style |
| 248 | a choice: option then one line each | rules.md Reply style |
| 249 | end with next-step question; closing «Сесію закрито.» + «Далі можна:»; bare "ок"; open question not repeated; no commit?/push?, upkeep done | rules.md Questions to the user; values templates.closing, closing_next |
| 268 | request to act: question tool, «Готово»/«Не вийшло»; fallback 👆 + «Чекаю на підтвердження "+"» | rules.md Questions to the user; values labels.buttons, templates.request, request_fallback |
| 268 | live test one step at a time; notification tests in plain text with + | rules.md Questions to the user (the "+ або -" readiness detail dropped as too specific; see doubts) |
| 268 | console step as `.cmd` in desktop folder `Claude`, deleted after Готово; hand-picked file copied there | rules.md Questions to the user; setting scripts_folder |
| 293 | write every question out | rules.md Reply style |
| 295 | drafts over two lines to a scratchpad, SendUserFile, no path | rules.md Reply style ("send the file" in place of the tool name) |
| 300 | local vs repo; no absolute path or `~` | rules.md Reply style |
| 304 | commits never mentioned; wins over host | rules.md Reply style |
| 308 | not shortened: deliverables | rules.md Reply style |
| 314-331 | reply language rules, hint lines, chat only | own, Reply language |
| 333 | English forms of the templates | own, Reply language (last bullet); agent-kit's English defaults in values.json |
| 340 | before a plan or a brief read plans.md | rules.md Plans; doc plans.md |
| 345 | no em dash | own, No em dash |
| 351 | before commit/push read git.md | rules.md Git; doc git.md |
| 356 | background waits, estimate from hook hint, hard limit 2x not `timeout` | rules.md Waits (session), Background commands (to all) |
| 356 | wait needing judgment in a cheap helper | rules.md Waits |
| 356 | asked during a wait: what runs and time left | rules.md Waits (status line) |
| 371 | helper result as one news line; held while a question is open; «Без змін.» | rules.md News from helpers and sessions; value templates.no_change |
| 378 | a session started here: no relay; on-purpose message = news line; automatic notes get no text | rules.md News from helpers and sessions |
| 390 | doer by cost, 100 lines, inventories to helpers; helper verdict taken; unsure = hypothesis | rules.md Helpers and models (to all); value caps.inline_read_lines |
| 405 | cheapest reliable model, never inherit | rules.md Helpers and models |
| 407 | sessions the owner talks with on Opus medium | own, Models |
| 411 | no Fable launch without yes; pass a model | rules.md Helpers and models |
| 416 | before a Fable helper read fable-subagents.md | rules.md Helpers and models; doc costly-model-subagents.md |
| 417 | launch line «помічник: ... · модель: ... · скіл: ...», «сесія:» | rules.md Launch line; values templates.launch, launch_session_prefix |
| 428 | process mistakes: when it counts, read the doc, ask when unsure | rules.md Process mistakes; doc process-mistakes.md |
| 435 | memory only on ask | rules.md Memory (to all) |
| 440 | Chrome only after a yes or "Chrome use: yes"; built-in browser not driven by main session | rules.md Browsers; doc browsers.md |
| 450 | clipboard: read tools.md | own, Clipboard; own docs/tools.md |
| 451 | Python and shell files: read tools.md | rules.md Windows tools (Windows only); doc windows-tools.md |
| 455 | no search from a drive root | rules.md Machine hygiene (to all) |
| 455 | stop what you started at the end | rules.md Machine hygiene |
| 455 | list sessions before advising a restart | rules.md Machine hygiene |
| 464 | PC cause: read MyPC notes | rules.md Machine hygiene (generic: no cause with no record); own, The owner's PC |
| 470 | scheduled runs: read scheduled-runs.md | rules.md Scheduled runs |

## docs

| Old file:line | Rule | Went to |
|---|---|---|
| browsers.md:3-18 | browser order, Chrome yes, "Chrome use: yes" lift | doc browsers.md |
| fable-subagents.md:3-4 | "checked on this machine 2026-11-11" | dropped (dated) |
| fable-subagents.md:6-25 | cache TTL, continue warm agent, handoff note, fresh agent, context size, no raw logs | doc costly-model-subagents.md |
| git.md:3-4 | overrides host; repo rules win | doc git.md (header) |
| git.md:8-14 | commit yourself, team repo, default branch, never offer commit? | doc git.md Commits ("by yourself" mode); owner setting commit "self" |
| git.md:18-30 | Push: auto/ask/never, indicator, no line, never force | doc git.md Pushes; owner setting push "rules" |
| git.md:34-35 | undoing your own edits | doc git.md |
| jargon.md | whole list | own docs/jargon.md (unchanged) |
| plans.md:3-44 | one yes per plan (examples **Зміни**, `sonnet-саб`, "Я" -> English) | doc plans.md |
| plans.md:35-36 | Why line on growth | doc plans.md (kept as one reason clause) |
| plans.md:46-69 | work for a new session, approval quote, end message, detach ("tested 2026-11-13" dropped) | doc plans.md |
| plans.md:71-80 | designing together | doc plans.md |
| process-mistakes.md:3-13 | reviewer helper, idea-only approval, «Записати?» brackets | doc process-mistakes.md (refers to rules.md Rule edits) |
| process-mistakes.md:14-19 | departing request in a skill run | doc process-mistakes.md |
| process-mistakes.md:20-23 | log line in the user's notes file | doc process-mistakes.md: the file a session-start line names (rules-kit's notes-line hook), else skipped |
| process-mistakes.md:24-28 | fix scope, make it hold, no memory | doc process-mistakes.md |
| scheduled-runs.md:3-4 | ask as text with `❓❓❓` and `ТАК / НІ` | rules.md Scheduled runs; values templates.scheduled_question, scheduled_answer |
| tools.md:3-12 | clipboard script | own docs/tools.md |
| tools.md:14-22 | Python `-I -X utf8`, Write not heredoc, job tmp not `/tmp` | doc windows-tools.md |
| tools.md:24 | Why: retro 2026-11-19 | dropped (dated) |

## overrides.json -> agent-kit.json `values`

`language`, `caps`, `labels.questions_titles`, `labels.advice` (reordered: index 0 the yes-advice label, 1 the
no-basis label), `templates` (question, done, waiting, status, request, closing) and `texts.word_caps_*` moved as is,
except `texts.word_caps_hint`, which now names agent-kit's "Reply style" in place of «Chat replies». `lead`,
`texts.lead_nudge`, `texts.owner_session_*` and `user_agents` are dev-kit's and stay in overrides.json.
