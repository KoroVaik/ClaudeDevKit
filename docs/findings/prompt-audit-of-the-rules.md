# Claude Code's prompt audit on our rules

One trial of `/doctor prompt-audit <file>` on `plugins/agent-kit/rules.md`, 2026-12-31, Claude Code 2.1.358, on a throwaway clone.

- Claim: it runs on one file and with no window: `claude -p "/doctor prompt-audit <file>"`. It proposes a diff and changed nothing (git status
  of the clone stayed empty; the edit tools were also switched off for the run). In Git Bash set `MSYS_NO_PATHCONV=1`, else `/doctor` turns into a
  file path and the model audits by itself without the command's guide.
- Claim: a first try on Haiku gave no answer in 3 minutes and was stopped; the cause is not known. Opus at medium took 3 minutes and about
  0.1% of the weekly limit.

| Finding | Verdict |
|---|---|
| The edit for a self-noticed mistake: `docs/process-mistakes.md` says at the end of the task, the rules and the hook want it in that reply | right, fixed |
| The maintainer note does not name the narrow helpers, which get no rules | right, fixed |
| With commits set to "ask first", nothing says whether a rule edit's own commit is asked | right, not worth it: the owner's setting commits by itself |
| The exceptions on repeating an open question are layered | right, not worth it: a long rewording with no known misreading |
| Three `Why:` lines tell a past case, not a reason | right for one of them, not worth it: ten words |
| Quoted host phrases may go stale | right, not worth it: nothing is stale now |
| The session title's number is dev-kit's work, not agent-kit's | right, not worth it: both are always installed together here |
| "Always go to a helper" pushes too much delegation | wrong for us: the known failure is a session that read too much itself |
| Numeric length caps | wrong for us: the owner's own setting, checked by a hook |

- Claim: it found no text written for older models and no dead path. The one finding that changes what agents do is a clash between two files,
  which the retro's sweep of old rule text looks for too.
- Consequence: 2 accepted findings, under the agreed 3, so the other rule files are not audited. Worth another try only when the rules move to a new
  model generation.
