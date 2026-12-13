# The store of records

One store on this PC holds the records of all projects: sessions and their names, wakes, moves, limits, spend by project,
task, helper, skill and tool, problems, task outcomes, task time estimates (`task_estimates`; view `estimate_misses` sets
each beside the real active time). Facts only, no texts; one named exception: each helper run and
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

## A gap

The store cannot answer: the same turn add one entry to the plugin repo's `IDEAS.md` (`dev-kit:manager`, "A change to the
plugins themselves"; `What:` the missing record, `Why:` what was asked), unless an entry for it exists, and
`dev-kit-records problem --kind gap --key "gap:<missing record>" --detail "<missing record>"`. Then answer from what there
is and say what is missing. A helper that changes nothing names the gap in its answer; its caller records it.
Why: facts come from one handy store, not gathered piece by piece each time
(`docs/features/ask-one-store-of-records.md` of the plugin repo).
