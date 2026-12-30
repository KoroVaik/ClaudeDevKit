---
name: spend
description: Use when a session makes a paid Claude API call, checks the API credit left, recommends paying for work from the weekly limit or from the API, states a session's share of the weekly limit or needs the limit's size in units, or when a project lead is asked for spend statistics or runs the weekly API credit check.
---

# Spend

spend-kit fills dev-kit's `paid-api` slot (`slots.md` of this plugin). dev-kit's rules name the duty; the commands are
here: a paid call is `spend-kit-api call`, the credit left is `spend-kit-api balance --min 10`, the totals are
`spend-kit-api report`, a session's share of the weekly limit is `spend-kit session` (`dev-kit:manager`, "Claude API
calls" and "Stating the cost of work", hold the rules on when). The limit's size in units on a day is
`spend-kit limit --day <YYYY-MM-DD>` (now: no option); when to use it: dev-kit's `records.md`, "A share of the weekly limit". The spend line a project's own program appends: the
docstring of `scripts/api_client.py` in this plugin. This plugin's hook on every helper launch may change the model
and reasoning of a running experiment (`dev-kit:manager`, "Which subagent type"); `spend-kit experiment next` gives a
Manager's effort (`dev-kit:project-lead`, "Start a Manager").

## The weekly limit or the API

Before any session recommends paying for work from the weekly limit or from the API, it runs `spend-kit-api balance` and
recommends the side its bonus credit line names; the API only when that credit covers the work's estimate, else the weekly
limit. The line compares the bonus credit left with an even spend up to its expiry date (full sum x days left / days of
the term, both taken from the first Console read that shows the credit): more left means the API, less the weekly limit. The offer names the sum left, the even-spend sum and the
expiry date. No Console read (exit 1): say that the credit is unknown. This picks only the recommendation: the consent
and balance rules of a paid run stay (`dev-kit:manager`, "Claude API calls"). Why: unused bonus credit is lost on its
date, and credit spent ahead of time is missing later.

## The Lead's part

A project lead (`dev-kit:project-lead`) follows this section; the Lead's skill names no add-on and points here as "the
paid-api slot's skill".

### Spend statistics

When the owner asks where the weekly limit went («покажи статистику витрат»), the Lead runs `spend-kit stats` and
shows its output in chat as a code block, unchanged, then the owner's usual next-step question; the table is a
deliverable, a named exception to the owner's «Chat replies» caps, and the Lead adds no analysis to it. A past week not
in the archive (exit code 2): the Lead says so in one line. Asked for more on one group («детальніше», «по всіх
агентах», «скільки пішло на помічників»), the Lead runs `spend-kit stats --detail projects|tasks|agents|skills` for that
group; asked about a past week, `spend-kit stats --week -1` (-2 for the week before). Why: owner, 2026-11-25
(`docs/features/limit-usage-stats.md`).

### API credit check (plugin repo only)

Once a week, at the first start status or owner message at least 7 days after the
last line of the local log `~/.claude/spend-kit/credits.md` (copied once from the old `dev-kit` folder by spend-kit), the Lead launches a
`spend-kit:console-reader` (sonnet) with the brief `start. The owner approved this weekly read-only check of his Claude
Console in his Chrome (Billing and Cost pages).` (every later brief to it ends with the same sentence; without it the helper's Chrome tools were refused in the
2026-11-29 test run); the Lead itself never drives Chrome. The helper reads the
Console pages Billing and Cost by script in a new tab of the owner's Chrome, read only, and returns the credit balance,
each credit's sum left and expiry date, and each API key's spend over 30 days. When it returns `sign-in needed: tab
<id>`, the tab stays open and the Lead asks the owner once, as agent-kit's plain-text request to act: «`$\color{D9A05B}{\bullet}$ **Зроби:** вхід у Console - вкладка Chrome,
яку відкрив помічник`». «+»: the Lead sends the same helper `continue tab <id>` by
`SendMessage` (a new helper with that brief if that fails). «-», other words that it did not work, or no answer by the Lead's next start: a new
helper gets `close tab <id>`, and the Lead skips the check until its next start. `chrome unavailable`: the Lead skips and tries at its next start,
with no question to the owner. Why (`docs/features/log-and-reconcile-api-spend.md`): the Lead closed a sign-in page,
gathered the numbers itself and clicked natively.
With the numbers the Lead reconciles the Console against the local spend log, per key: `spend-kit-api reconcile --days 30
--console "<key name>=<USD>"`, one `--console` per key the Cost page lists. A key marked `gap`, `not logged` or
`not in Console`, or a model with no price, is spend the log missed or misplaced: the Lead records it as a defect of
this repo (the key, both sums, the likely cause: a project that calls the API around the client, a key with no
log line, a price missing in `api-prices.json`), as "Where things go" in `dev-kit:documentation` says. The key «Factorio»
marked `not logged` is no defect: a known source outside the client spends it. The Lead appends one line to the
log: `- <YYYY-MM-DD> | balance <$> | <credit>: <$> left, expires <date> | spent 30d <$> by <keys> |
<the reconcile command's "line:" text>`. Why (`docs/features/log-and-reconcile-api-spend.md`): the API gives no
balance (`plugins/dev-kit/claude-facts.md`, "The Anthropic API gives no credit balance"), so the Console check stays, now as a reconciliation against the log; its line is the base of `spend-kit-api balance`. It pushes (PushNotification, one line) when the balance is under 20 USD, or when
a credit with more than 5 USD left expires within 7 days, and queues the same as a question only if the owner must act. Why: the owner wants a spend log, a weekly Console
check of where the money goes and a reminder before a credit expires.
