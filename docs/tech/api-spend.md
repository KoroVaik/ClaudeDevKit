# API spend

Code: `plugins/spend-kit/scripts/api_client.py` (command `spend-kit-api`), `plugins/spend-kit/api-prices.json`.
The rules the user sees: [Log and reconcile API spend](../features/log-and-reconcile-api-spend.md).

## The log

One file, `~/.claude/spend-kit/api-calls.jsonl` (next to the weekly credit-check log `credits.md`), or the
path in env `DEV_KIT_API_LOG`. One JSON object per line, UTF-8 without BOM, `\n` at the end, appended (never
rewritten) by one write of the whole line.

Why the old path `~/.claude/dev-kit/` is read too: [One log, one line per
call](../features/log-and-reconcile-api-spend.md). In code: `spend_dir.migrate_api_files` makes the one copy (the old files
stay), `read_all_lines` in `api_client.py` reads both files. With env `DEV_KIT_API_LOG` only that file is read.

`spend-kit-api balance` reads the last `- <date> | balance ...` line of `credits.md` (purchased plus promotional),
subtracts a credit past its expiry and the log's spend from 00:00 UTC of that date, and prints the estimate with
the read's age; `--min USD` exits 3 below it, and no read exits 1. `bonus_credit` adds the line that compares the credit
expiring next with an even spend ([the rule](../features/log-and-reconcile-api-spend.md)).

## The spend line

The format and every field: the module docstring of `plugins/spend-kit/scripts/api_client.py` (its one home: the
docstring ships with the installed plugin, so agents in other projects can read it). It also names the other programs
that append the line themselves. What readers do with a broken line: the feature, "One log, one line per call".

## Cost

Why one price table: the feature, "Cost from one price table". The cost rule is in the same docstring;
`spend-kit-api prices` prints the table.

The prices were read from Anthropic's pricing page on 2026-12-23 (`source` and `as_of` in
`plugins/spend-kit/api-prices.json`). Not priced: fast mode (Opus 5.5
`speed: fast`, 2 times) and server tools (web search fees); nobody uses them now. The client sends the API
version `2026-10-21`, retries on 408, 409, 429 and 5xx, takes the key from env `DEV_KIT_API_KEY` and the key's
Console name from `--key-name` or env `DEV_KIT_API_KEY_NAME`; the project name defaults to the repository folder
(the main repository for a worktree).

## What writes a line

`spend-kit-api call` writes one line per response that carries `usage` (a refusal included) and only for the
Messages API: it has no Message Batches call. A line with `batch: true` comes from another program that
appends it itself; `report` and `reconcile` price it at the batch rate.
