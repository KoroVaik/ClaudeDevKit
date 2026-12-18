# Retro tasks: agent-kit hooks and rules, global items

Status: done 2026-12-18, waits for the merge; started by the Lead from the task lines and the unbuilt lines of the retro (Retro: ClaudeDevKit, 2026-12-18); no owner ask.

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

## Result (2026-12-18, branch c/retro-tasks-agent-kit, agent-kit 0.2.26)

Built now:
- sleep-poll-under-limit: `noop-commands.py` refuses a foreground command that only waits (`sleep 15; echo ok`, `echo waiting`); a pause in one command with its check and a background timer pass.
- helper-model-over-agent-file: agent-kit `rules.md`, "Helpers and models" and "Launch line".
- timeout-hook-refusal: `windows-traps.py` moves a leading `timeout` (also after `cd x &&`) into the Bash call's own limit; still refused where that limit cannot replace it. `variable-rm.py` sees through `timeout N rm`, or the rewrite would have hidden such a delete from it.
- resume-reprints-rules: `session-line.py` skips a part the transcript holds after its last compaction. Checked first on two resumed transcripts: the first request after the resume still carried the old text, so nothing is lost.
- reviewer-rules-weight: both types in NARROW; the report now also splits by helper type, since a reviewer run is far bigger than a question-reader one.

Already built, tied to the item now (`rules-kit change`):
- python-utf8-refusal 81b7709; utf8-rewrite-breaks-assignment 6578af9 (with a test); timeout-hook-quoted-word 441654c; powershell-bash-c-wrap 74dfa8e; word-caps-noop-loop 7ebec67; process-mistake-fixed-privately 42bb740; why-answer-without-cause e39a6be.
- time-limit-vs-timeout-ban: the wording left the owner's global CLAUDE.md in 971394b (2026-12-08, that folder's repository); no question to the Lead needed.
- handoff-prune-variable-rm: the skill names a ready `prune_handoffs.py`; its folder is in no git history, so the item is marked fixed with a note.
- job-agent-frontmatter-yaml: Job a256b35; nothing to edit there.

For dev-kit (not touched here, another Manager's plugin):
- `skills/project-lead/push-test.md:22` allows a bare `sleep 5`, which the hook now refuses: it should say `sleep 5` with `run_in_background`.
- `skills/manager/SKILL.md`, "Which subagent type": «Always pass the type and `model` explicitly» overrides the new agent-kit line; its table already matches the agent files, so it can say «pass the type; a model only when its file sets none».
- `claude-facts.md`, "After `/compact` a `SessionStart` hook's `additionalContext` is lost": its workaround should say that a resume keeps the old text.

Spend: ~0.3% of the weekly limit, estimate; API: 0 USD
