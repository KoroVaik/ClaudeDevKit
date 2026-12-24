# Log and reconcile API spend

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
Every paid Claude API call, from any project, leaves one line in one local log, so the owner knows what each
project and key spent without opening the Console, and the weekly Console check finds spend the log missed.

## Rules
### One log, one line per call
The log is one file, `api-calls.jsonl` in the spend-kit folder of the user's `.claude` folder, next to the weekly
credit-check log `credits.md` (env `DEV_KIT_API_LOG` points elsewhere, for tests or a container). Both used to
live in the dev-kit folder: they are copied to the new folder once, and other projects' programs still append to
the old path, so the old path is still read and a report counts a line found in both files once. Each call
appends one JSON object on one line, written by one append of the whole line; the file is never rewritten. A
line holds the time, the project, the API key's Console name, the model, the token counts and the cost. The
format and every field: [API spend](../tech/api-spend.md). Readers skip a line that is not valid JSON or has no
valid time, and say how many they skipped.
Why in spend-kit: owner, 2026-11-24, on everything about Claude spend: «Нехай переїдуть туди всякі клієнти, короче все
що цього стосується».

Known limits: `spend-kit-api call` uses only the Messages API, so it writes no line for Message Batches; a
program that runs Batches from its own call point appends one line per succeeded request itself.

### Agents call the API only through the client
An agent calls the API only with `spend-kit-api call`, which sends the request, writes the line and prints the
answer (rule: `dev-kit:manager`, "Claude API calls"). A project's own program that calls the API from its single
call point appends the same line itself instead of switching to the client; a failed write is a warning and
never fails the call, since the money is spent. Deny rules on the API host back the rule where the owner added them; a leading `*` (`Bash(*<host>*)`) blocks, in
PowerShell too ([Claude facts](../../plugins/dev-kit/claude-facts.md), "A deny rule with a leading `*` blocks").
Why: owner, 2026-11-21: the API credit was spent unseen on the keys of one project; every call is to be logged
and reconciled weekly. The shared part is the line format and the one file, not a code library, so a project
keeps its own client where it has one.

Known limits: a project's worker that is not running (Zhratva's home Docker worker) is not joined to the log; it keeps
its per-call records in its own database until it runs again.

Known limits: the Console key «Factorio» is spent by a source outside any project (the Factorio mod ai-player-v3
through an outside bridge, about 1 USD a month), so it never writes a line and shows up in each reconcile as unlogged.
Why: owner, 2026-12-13: keep the key; it is a known source outside the logging client.

### Cost from one price table
The API returns tokens, not dollars. `plugins/spend-kit/api-prices.json` holds the USD per million tokens of each
model, and `spend-kit-api report` and `reconcile` compute every line's cost from this table, so a line with
`cost_usd: null` still counts; a model missing from the table is named, never counted silently as free. How a
line is priced (cache, batch and long-prompt rates): [API spend](../tech/api-spend.md).

### Each project its own key
Each project calls with its own API key, named in the Console, and the line carries that name, so spend is
known per key and per project. The client reads the key from env `DEV_KIT_API_KEY`, never `ANTHROPIC_API_KEY` ([Claude facts](../../plugins/dev-kit/claude-facts.md), "A headless `claude -p` bills `ANTHROPIC_API_KEY` if it is set").

### The weekly check reconciles per key
The project lead of the plugin repo has a helper read the Console's spend per key for 30 days once a week (by
script, read only; a sign-in page keeps its tab open and asks the owner once) and runs
`spend-kit-api reconcile`; a key whose Console sum and log sum differ by more than 0.50 USD and 10%, a key with
spend and no lines, or lines under a key the Console does not list, is recorded as a defect of the plugin repo: spend the log
missed (rule: `spend-kit:spend`, "API credit check"). The key «Factorio» is no defect: it is a known source outside the
client ("Agents call the API only through the client", Known limits). A Console key name that ends in a status word the Console
adds ("Expired", "Disabled") is matched to the log's name without it.
Why: owner, 2026-11-29, after the Lead ran the check itself: «Чому ти закривав сторінку після того як побачив
незалогінену сторінку? Також чому лід сам збирає інфу а не помічник якись? І чому кліки нативні а не все скриптами?».

### One command gives the credit left
The API gives no balance, so `spend-kit-api balance` estimates it: the last weekly Console read in `credits.md`
minus the spend logged from that day on (that day counted in full, so the estimate errs low), less a credit past
its expiry. Before a paid run a session runs `spend-kit-api balance --min 10`: 10 USD or more runs without asking,
under 10 USD or no Console read asks the Lead (rule: `dev-kit:manager`, "Claude API calls").
Why: owner, 2026-12-03: «має буть один централізований апі який видає остачу коштів ... бо фігня якась з цими
перепитуваннями».

### Bonus credit is spent evenly up to its expiry
`spend-kit-api balance` also compares the bonus credit left with an even spend up to its expiry date (full sum x days
left / days of the term; the sum and the start are those of the first `credits.md` line with that date) and names the
side to recommend: more left, the API; less, or no bonus credit, the weekly limit. Sessions follow it when they recommend
who pays for work (rule: `spend-kit:spend`, "The weekly limit or the API").
Why: owner, 2026-12-24: «чим ближче до дати згоряння, тим менше доступних доларів бонусних має бути на рахунку. Якщо їх
більше, то має пропонуватися використання API коштів, а не лімітів. І навпаки».

Known limits: the logged spend since the last Console read is taken off the bonus credit first, before purchased money
(assumed, not checked).

## Acceptance criteria
- With 98.41 USD left of 100 and an expiry on 2027-01-02, `spend-kit-api balance` on 2026-12-24 names an even-spend sum of 33.33 USD and recommends the API.
- `spend-kit-api balance --min 10` prints the credit left with the date of its Console read; it exits 3 under 10 USD.
- `spend-kit-api call` gets an answer: the log gains one line with the project, the key name, the model, the tokens and the cost.
- A call that fails with a 400 writes no line; a 529 is retried and writes one line.
- A line with `cost_usd: null` from another program is counted in `spend-kit-api report` at its table price.
- `spend-kit-api reconcile --console "Zhratva test=5"` with no Zhratva lines marks the key `not logged` and exits 1.
- `reconcile` matches the Console's «Zhratva test Expired» to the log's «Zhratva test» (`tools/tests/test_api_client.py`).
- A model missing from the price table is named by `report` and `reconcile`.

## Built in
- `plugins/spend-kit/bin/spend-kit-api`
- `plugins/spend-kit/scripts/api_client.py`
- `plugins/spend-kit/agents/console-reader.md`
- `plugins/spend-kit/api-prices.json`
- `plugins/spend-kit/skills/spend/SKILL.md`
- `docs/tech/api-spend.md`
- `plugins/dev-kit/skills/manager/SKILL.md`
- `plugins/dev-kit/skills/project-lead/SKILL.md`
- `tools/tests/test_api_client.py`
