# Retro tasks: agent-kit hooks and rules, global items

Status: started 2026-12-18 by the Lead from the task lines and the unbuilt lines of the retro (Retro: ClaudeDevKit, 2026-12-18); no owner ask.

For each line: first check whether it is already built (the code, the plugin's releases.json, `rules-kit list`); if it is, only tie the item to the commit that built it, else build it with a test. Each line ends with its item key: pass it to `rules-kit change --item <key> --set <set>` and add the trailer line `Retro-Item: <set>/<key>` to each commit that builds it. An item that should not be built gets its reason here and in the final report.

New:
- noop-commands.py refuses a bare sleep or echo waiting; keep the old guard (agent-kit/sleep-poll-under-limit)
- agent-kit rules.md:298: pass a model only when the helper's file does not set one (agent-kit/helper-model-over-agent-file)
- windows-traps.py moves a leading `timeout` into the tool's timeout parameter (agent-kit/timeout-hook-refusal)
- session-line.py on resume does not print rules the session already has (agent-kit/resume-reprints-rules)
- add dev-kit:reviewer and posting-scorer to NARROW in rules_experiment.py (agent-kit/reviewer-rules-weight)
Not built earlier (7+ days):
- windows-traps.py adds -X utf8 itself (updatedInput) instead of refusing (dev-kit/python-utf8-refusal)
- windows-traps.py utf8 rewrite breaks an assignment, urgent, with a test (dev-kit/utf8-rewrite-breaks-assignment)
- windows-traps.py timeout hook reacts to a quoted word (dev-kit/timeout-hook-quoted-word)
- powershell -Command wrapping bash -c (dev-kit/powershell-bash-c-wrap)
- word-caps.py: a no-op loop, non-blocking hint (dev-kit/word-caps-noop-loop)
- a prompt hook that reminds to read docs/process-mistakes.md on an owner message with !!! or ???? (global/process-mistake-fixed-privately)
- the talk check flags a reply to a why-question that has a question block and no cause (global/why-answer-without-cause)
- the owner's global CLAUDE.md wording «inside the command itself» leads to `timeout` (global/time-limit-vs-timeout-ban): an owner's global rule; only check whether it still stands there and send the Lead the proposed wording as a ПИТАННЯ, do not edit
- the global skill continue-work-in-another-context gives a safe prune command (global/handoff-prune-variable-rm)
- the Job helper posting-scorer.md:3 description needs quotes (ClaudeDevKit/job-agent-frontmatter-yaml): the Job repository, through the other-repo-editor helper only

Success criterion: every line above is built, tied to its commit, or has a reason not to; tests and lint green; each touched plugin bumped once with its release mark.
