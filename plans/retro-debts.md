# Retro debts: handed tasks that were never built

Status: open. Source: `ГОТОВО` of «Retro: ClaudeDevKit», 2026-12-23. No owner ask is needed (the retro slot's skill,
"The Lead's part"); a choice that changes what the owner sees goes to the Lead.

Success: each item below is built and checked by its smallest disproving check, or found already built (name the
commit), or closed with a checked reason. Each commit that builds an item has the trailer `Retro-Item: <set>/<key>`.

## Items

1. Add the prices of Opus 5.6 and Sonnet 5.6 to `plugins/spend-kit/api-prices.json`; they are the default models since
   Claude Code 2.1.354. Prices from the official page, never from memory. (item spend-kit/api-prices-miss-5-6)
2. The `unbuilt:` lines: handed on 2026-12-13 or 2026-12-15, no build commit tied to them. First check in the history
   whether each is built without the trailer («M: Правила з беклогу ідей» was named as the builder of the first two;
   the four marked "defect" stood in BACKLOG.md and are not there now). Then tie, build or close.
   - agent-kit/rule-talk-direct-request - an agent asks back after the owner's direct request
   - dev-kit/ask-sent-as-letter - the owner's ask went out as a silent letter
   - dev-kit/dictated-question-as-decision - a check that, on a dictated message with no «?», reminds to decide whether
     it asks or answers (agent-kit `rules.md:76`)
   - dev-kit/lead-context-grows-long - a two-variant experiment on the Lead's compact threshold before a long pause
     (spend-kit experiment)
   - pc-kit/resume-resends-lead-skill - defect: a resume of a Lead sends the skill again
   - rules-kit/handoff-part-swallows-session - defect: the retro does not split a session after a handoff
   - rules-kit/mail-letter-takes-command-output - defect: the scan reads a command's output as a letter
   - rules-kit/talk-title-lines-counted - defect: title lines count as extra sentences
   - global/talk-long-item - the retro says: no new edit, the length check exists and a block was turned down before;
     only tie or close it so it is not listed again

Records: `rules-kit list`, `C:/Users/korov/.claude/rules-kit/done.jsonl`, `rules-kit link`.

Not here: the structure of the often-fixed scripts (ClaudeDevKit/weak-code-scripts); it starts after this task merges.
