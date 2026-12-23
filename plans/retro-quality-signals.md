# The retro keeps signs of how good the work was

Status: built, waits for the merge. Point 1 of the build order in `docs/features/retro-finds-patterns.md`, "Known limits" (agreed by the owner on
2026-12-17, facts and details in `plans/discuss-retro-architecture.md`, "Owner's approval", step 2). Owner, 2026-12-23: «Так.»
to «Запустити нову сесію «M: Ретро бачить якість роботи»? (фонова перевірка знатиме, чи робота вийшла добре)». The details
of how are left to the building session (owner, 2026-12-17: «Зараз ти фактично сам вирішуєш, як це буде відбуватися»).

## Scope

- Signals produced today but thrown away are stored, in this order: first test results and a bug found after a task was
  accepted; then the levels of owner messages, reviewer verdicts and each project's own source.
- The before/after figure of a change (`rules-kit check`) shows them beside the problems and the cost. Whether they also
  move its verdict: the approved section decides; if it does not say, ask the Lead with a recommendation.
- Collected by scripts from records that exist already: no extra model turns and no work for the sessions.

Not here: the retro's own cost, the cuts of big costs, the search for repeats (points 2-6).

## Success

Each kind of signal is filled from real past sessions of at least two projects, and a hand check of 10 stored signals
against their transcripts finds none wrong; a signal that cannot be told reliably is left out, with the reason written.

## Progress, 2026-12-23

All trials ran on a copy of the store; the counts are of that copy (test runs: transcripts changed since 2026-11-25 refilled
with the last code, older rows from an earlier version of it).

Kept signals:

- **Test runs** (`test_run`, `plugins/dev-kit/scripts/records/quality.py`), runs / failed: ClaudeDevKit unittest 892/182,
  run-tests 208/38; Zhratva dotnet 379/102, unittest 93/38, vitest 69/4; Prishch scenarios 76/10; Job 8/0. Hand check: 18 runs
  read against their transcripts; 2 were wrong (a wrong module name or folder counted as a failed test), so such runs are now
  skipped. 12 failed runs read after that: none of this kind. Not every excerpt showed the exact summary line, so a last
  strict check of 10 signals on the final code is still due.
- **Bugs after acceptance** (`bug_after_accept`, `plugins/rules-kit/scripts/later_bugs.py`): Zhratva 3, ClaudeDevKit 2, Job 0,
  Prishch 0. All 5 diffs read: 4 fix what the named task wrote; 9ef582c8 in Zhratva is doubtful (it reworks the rule of the
  earlier task and also adds new ones). It finds few: a fix that only adds lines, or a task merged without a fast-forward, is missed.
- **Owner message levels** (`owner_level`, from the retro's `talk-scores.jsonl`): lines read: ClaudeDevKit 77, Job 69, Zhratva 66,
  Prishch 2. 6 sessions looked at next to the owner's messages, the levels look plausible; the counts were not matched message by message.

Left out:

- **Reviewer verdicts:** 20 random past `dev-kit:reviewer` answers read; the type also does cause analyses, fact checks and
  audits, and its answers are free text in many shapes, so a script cannot tell a verdict reliably.
- **Projects' own sources:** Zhratva's phone feedback names no session or task; Prishch's look-check logs are few and name no session;
  Job has none. Prishch's scenario results are kept as test runs.

The figure: `rules-kit check` prints a `quality:` line under `figure:` (7 of 8 figures of ClaudeDevKit and Zhratva had one). The
approved section says a change with a worse quality sign is not better, so quality moves the verdict: `not better (worse: <signs>)`
when a sign rose beyond chance with 5 or more sessions on each side. None of the 8 was turned by it.

## Finish, 2026-12-23

- Hand check of 10 random stored signals on the final code (5 test runs, 3 owner levels, 2 bugs; ClaudeDevKit, Zhratva,
  HisaAutomationFramework, Job): none found wrong. Block 3 cannot be told fully from its log tail (5 errors, no tracebacks
  shown); block 8 was unclear to the reader because its listing was cut, and fits the messages before its scoring time.
- Found and fixed on the way: the newest bug-fix commit was always skipped; a test run started in a subfolder was filed
  under the folder's name instead of the session's project.
- Independent review: nothing that blocks. It measured how often test runs alone would wrongly say "worse": about 1% at 10
  sessions a side, up to 5.5% at 5 a side in time order (Zhratva).
- Known and left: a dotnet or vitest run shown and then read from its log counts twice (at most 8 of 716); a bug may rest on
  2-3 lines; a rule that makes agents write failing tests first would raise the failed share with no loss of quality.

Spend: ~0.7% of the weekly limit, estimate; API: 0 USD
