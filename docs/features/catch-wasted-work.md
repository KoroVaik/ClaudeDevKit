# Catch wasted work

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

Status: built 2026-11-27; one point open (below).

## Purpose
The owner cares about tokens spent against the quality of the work, not the type of limit. Owner: «Мені пофігу на тип
ліміту, головне це кількість потрачених токенів і якість виконаной роботи»; «Потрібно різними шляхами відловлювати
лишню роботу». Several signals catch work that was wasted, the retro fixes the costliest causes first, and once a week
the owner sees where the tokens went.

## Rules
### Re-asks and rework
- Every owner message is checked: a bare «?», «що?», «ще раз», a repeated question and the strong correction words
  all count as a re-ask. No per-run cap drops one; the first message of a `M:` / `Discuss:` session is the task and
  is skipped.
- The tokens from a re-ask to the next owner message (the session and the helpers it launched in that span) are its
  rework, counted per session and per task.
- Each retro item carries the share of the weekly limit behind its sightings; the retro fixes the costliest first.

### Model, reasoning and duplicated work
- Each step's model and reasoning level are read from the transcripts. Flagged: a helper running above its agent
  file's model or reasoning, and a cheap model or low reasoning whose step was then redone (a re-ask or a repeated
  helper launch for the same task).
- Flagged too: several helpers of one session reading the same files, and a session reading again what its helper
  already read and reported, or launching the same helper task again.

Why: owner, 2026-11-27, on what else shows wasted work: «Або ж вибрана невірна модель, або недостатній різонінг, або
завищений різонінг».

### Model choice without micromanagement
- `dev-kit:investigator` runs on Opus with low reasoning; `dev-kit:reviewer` and `rules-kit:rule-reviewer` have medium
  reasoning in their files; `dev-kit:coder` runs on Opus with low reasoning, the winner of its experiment below.
- A caller's Opus or Fable choice for a helper whose work fills a large context but is not hard goes back to the
  helper's own model.

Why: owner, 2026-11-27: «Не хочу мікроменеджити опус і сонет. Хіба що для задач які очікують сильного заповнення
контексту, а самі задачі не дуже важкі». The investigator's Opus low: his «Так» after one research brief cost about 30%
less on it than on Sonnet high, both answering correctly (one sample). The coder's Opus low: 18 runs per variant, about 0.7M units per run against
1.0M on Sonnet high, with fewer signs per run (1.3 against 1.7); in «M: Єдина база записів» (2026-12-02) four Sonnet high
coders took over half of the session's 3.7% of the weekly limit, each 2-3 times an Opus low coder there (retro, 2026-12-03).

### Experiments
- `dev-kit:reviewer` and `rules-kit:rule-reviewer` alternate Sonnet high and Opus low, every other run (the
  `dev-kit:coder` experiment is decided: Opus low); Managers alternate Opus low and Opus medium, every other task. Each run is marked with its variant.
- Once a day a script counts each variant's runs, units per run and the signs after them (re-asks, a repeated helper
  launch, a failed check). After 3 runs of each, an alarming sign has a cheap model read those runs: an obvious
  problem stops that variant (the old one takes over); unclear goes on to 10 runs per variant, then the decision.

Why: owner, 2026-11-27: «Скрипт дає кількість спрацювань, отже можна запускать поверхневий аналіз якщо є якась
кількість спрацювань і перевірять чи уже зараз очевидна проблема. А якщо результат нечіткий то збір статистики
продовжується».

### Critical findings
A critical finding (an experiment variant with an obvious problem, a critical token problem, a refusal to move to a
fresh context) is told once to the Lead of the project that reviews its rules (`rules-kit due`: `critical`); a
helper takes it first. No retro starts out of turn (owner, 2026-11-29).

### Retro report every 3 days
The weekly retro session is gone (owner, 2026-11-29: the old session nobody closed hung). Every 3 days the Lead offers the project's report
(`rules-kit report --project <root> --days 3`) with a question that names its share of the weekly limit and how many
interesting cases its summary holds («Показати звіт ретро? 20% ліміту, 2 цікаві випадки»); with no case it is not
offered. The report: a two-line title (the share of the limit, the 3 days before in brackets), a short summary (the two
costliest rows, then the cases: helpers whose run got pricier, the problem seen most, fixes not yet checked), then two
tables: «Проблеми» (plain titles, times seen in the window, share, «виправлено, не перевірено» or «ще не виправлено»)
and «Куди пішов ліміт» (helpers and session instructions, then «Решта роботи», so the rows add up to the title). On the
owner's ask a Lead may run `rules-kit report --all` for all projects (the same shape, with the experiments).
Why the new shape: owner, 2026-12-05/06 («Discuss: Звіт ретро», `plans/retro-report-talk.md`): «там якась каша,
непонятно з чого»; «коротке самері по самом цікавом і важливом. І далі деталі без купи лишнього тексту».
Why its form: owner, 2026-11-29: «придумай таблицю або декілька таблиць щоб було не так розмито і спочатку основна і
цікава інф а далі деталі менш мажливі окремим блоком»; «Не требп пояснення, текст і так розтягнутий».

### Moving to a fresh context
Sessions move to a fresh context through the handoff route at a safe point (no helper, background job or build
running; the work's state written into the handoff). A live session idle about 50 minutes, before its cache expires,
is moved, but only when its conversation grew at least 50 thousand tokens since it started or last moved: one move per
growth, so a session that sits idle with nothing new is left alone until an event or the owner wakes it. PC Service
is not moved: its conversation cannot be cleared from outside while it keeps its phone link. A session may refuse only with a written reason whose effect is critical (work or a decision the handoff
cannot carry would be lost); a refusal is logged as a critical record for the Lead.
Why: owner, 2026-11-27: «Але чистку треба зробить розумнішой, щоб відбувалась без втрати проміжних данних, якщо іде якась
робота»; «Зроби відразу що відмова від стискання має чітко пояснюватись і мати критичний ефект. Все інше стискається.»

## Acceptance criteria
- A bare «?» from the owner after a reply shows as a re-ask with its rework share in the retro's findings.
- `spend-kit stats` shows the spend by cause with last week's share next to each.
- A helper running above its agent file's model or reasoning shows as a finding.
- Two helpers of one session reading the same files show as a duplicated-work finding.
- Every other `dev-kit:coder` launch runs on Opus with low reasoning while the experiment runs.
- An alarming experiment sign is told to the Lead of the reviewing project once, without waiting 20 hours.
- The 3-day report of a project opens with a two-line title (its share of the limit, the period before in brackets) and a short summary of cases, then the tables «Проблеми» (each with its state, not yet fixed or fixed and not yet checked) and «Куди пішов ліміт», whose rows add up to the title's share.
- The Lead's offer of the report names its share and number of cases, and a report with no case is not offered.
- An idle session that grew 50 thousand tokens since its start or last move is moved to a fresh context before its cache expires, or its refusal is logged with the reason.
- A freshly moved session that stays idle is not asked to move again.

## Built in
- `plugins/spend-kit/scripts/signals.py`, `spend.py` (scan, `findings`, `stats` block «Куди пішли токени», weekly `causes`)
- `plugins/spend-kit/scripts/experiments.py`, `plugins/spend-kit/hooks/experiment.py`, `plugins/spend-kit/agents/run-reader.md`
- `plugins/rules-kit/scripts/packets.py` (re-asks), `retro.py` (`items` by cost, `due` critical lines, `report`), `plugins/rules-kit/skills/retro/SKILL.md`
- `plugins/pc-kit/scripts/watch-servers.ps1`, `resume-lib.ps1` (move ask and move), `plugins/dev-kit/scripts/sessions.py` (`handoff --session`, `refuse`, `rekey`)
- `plugins/dev-kit/agents/investigator.md`, `reviewer.md`, `plugins/rules-kit/agents/rule-reviewer.md`, the `dev-kit:manager` and `dev-kit:project-lead` skills

## Open
- [ ] Check whether PC Service (a Remote Control server session, not a `--bg` job) can move to a fresh context without
  losing the phone link; until then PC Service is not moved (Lead, 2026-11-27).
- [ ] Check that the idle move's handoff turn ends before the cache expires at 60 minutes (not measured live).
- [ ] The all-projects report covers 7 days by default: the owner's choice of the
  period.
