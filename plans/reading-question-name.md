# Reading question name in dev-kit skills

Status: done 2026-12-06.
Spend: ~1% of the weekly limit, estimate; API: 0 USD

Source: BACKLOG.md entry «Question name «1 чи 2?» in dev-kit skills after the owner rule changed» (from L: Zhratva, owner rule 2026-12-05).

What: the owner's global rule now asks one yes/no «Ти мав на увазі X?» (the likelier reading) in place of «1 чи 2?». Reword the old name in `plugins/dev-kit/skills/discovery-round/SKILL.md` and `plugins/dev-kit/skills/project-lead/SKILL.md` (and any other place in `plugins/`); the ban on asking back about a bare «так» stays.

Success criterion: grep «1 чи 2» in `plugins/` finds nothing; the meaning of each rule is unchanged otherwise; dev-kit version bumped with its release mark; lint passes; the BACKLOG entry removed in the same branch.
