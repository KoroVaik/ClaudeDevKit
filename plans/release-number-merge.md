# Release numbers during a merge

Status: to build. Started by the Lead with no owner ask (a small defect of BACKLOG.md).

- Defect: `tools/release-number.py`, run while a merge of main into a branch is not committed yet, renumbers plugins the branch never touched
  (agent-kit and pc-kit, 2026-12-24, on `c/memory-broker`). The session had to undo it by hand.
- Success: in that state only the plugins the branch itself changed get a new number, and a real clash of numbers is still found; a test
  that builds an uncommitted merge fails on the old code. `merge-checks.md` («Release numbers») says when to run it, if that matters.
- The item leaves `BACKLOG.md`; the finished plan is deleted in the same branch.
