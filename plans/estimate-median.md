# Task time estimate from the median

Status: done 2026-12-16 (sessions add takes the median; SKILL.md rule rewritten; test added, 122 tests green). Started 2026-12-16 by the Lead (a `task:` line of «Retro: ClaudeDevKit», 2026-12-16; item dev-kit/estimates-far-over-real).

Retro finding: the rule in plugins/dev-kit/skills/project-lead/SKILL.md, «Start a Manager», «Estimate the task's time ... start from `dev-kit-sessions estimate-basis`», is not followed: 18 of 21 tasks were estimated more than twice too long. The retro's task: `dev-kit-sessions add` takes the median itself when no estimate is given.

Success criterion: `dev-kit-sessions add` with no `--estimate` stores the project's median (estimate-basis) as the estimate; the Lead's rule says so in one place; tests green. When it is built, run `rules-kit change ... --item estimates-far-over-real --set dev-kit`.

Spend: subscription only, no API calls.
