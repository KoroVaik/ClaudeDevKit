# The store of records

One store on this PC holds the records of all projects: sessions and their names, wakes, moves, limits, spend by project,
task, helper, skill and tool, problems, task outcomes, task time estimates (`task_estimates`; view `estimate_misses` sets
each beside the real active time) and signs of how good each session's work was (view `session_quality`). Facts only, no texts; one named exception: each helper run and
background shell command keeps a 2-3 word label of its description, so wait times are known by kind (owner, 2026-12-04). Any session reads it with one command in the
Bash tool; PC Service runs it as `python -X utf8 {DEVKIT}/bin/dev-kit-records`.

## Ask the store first

A question about sessions, wakes, moves, spend, limits or problems is answered from the store, not by reading logs and
transcripts or by writing a script:

    dev-kit-records schema                 tables, views and an example query of each view
    dev-kit-records sql "SELECT ..."       imports what is new, then answers; read-only; times are UTC

Use a view when one fits (each has its example), else SQL over the tables; any filters combine in one query. A line
`import problem: ...` above the answer means some records may be missing: say so. A question that needs the words of a
conversation finds the place in the store (`files.path` with `pos`) and reads only those lines. What runs right now is
live state, not the store's: `claude agents --json`, `dev-kit-sessions`.

## A share of the weekly limit

Units become a share by the size of the weekly limit, which changes while Claude counts usage lower for some days: past
spend takes the size of its own day, a proposed step the size of the day it will run. The `paid-api` slot's limit-size
command tells it; the brief of a `dev-kit:records-reader` gives the size, for past spend one per date range when it changed.

## The cost of a proposed step

A question on what a step will cost (a session start, a helper run, a task of one kind) is answered from past records
of the same step, as a share of the weekly limit marked as an estimate, never as not measured or a guess; the API money
stands beside it (`dev-kit:manager`, "Stating the cost of work"). A search over the store that needs more than one
ready view query goes to a `dev-kit:records-reader` helper (haiku), which returns the figure in a few lines. A step
with no past records is said to have none. Why: a lead once called a session start's cost not measured, then read the
whole schema and wrote the queries itself.

## A gap

The store cannot answer: the same turn add one entry to the plugin repo's `IDEAS.md` (`dev-kit:manager`, "A change to the
plugins themselves"; `What:` the missing record, `Why:` what was asked), unless an entry for it exists, and
`dev-kit-records problem --kind gap --key "gap:<missing record>" --detail "<missing record>"`. Then answer from what there
is and say what is missing. A helper that changes nothing names the gap in its answer; its caller records it.
Why: facts come from one handy store, not gathered piece by piece each time
(`docs/features/ask-one-store-of-records.md` of the plugin repo).
