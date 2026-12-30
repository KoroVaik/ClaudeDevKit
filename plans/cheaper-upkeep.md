# Cheaper upkeep: a proposal for the owner

Owner, 2026-12-30: «Так» to «25 грудня ти просив подумати, як менше витрачати на ретро й перевірку документів, але не тоді. Запустити нову сесію, яка все порахує й принесе
пропозицію?». Goal it serves: `docs/product.md`, «Поточна ціль».

## The item (moved from BACKLOG.md)

Later, not now (owner, 2026-12-25): a proposal to him on how to spend less on upkeep that is not work on his projects, with the saving of each step;
nothing is built or switched off without his yes. His words: «треба сказати DevKit ліду, щоб подумав, як зменшити витрати на цих ретро і
перевірку документів. Бо виглядає це як величезні витрати по 10% на день тільки на не бізнес роботу».
The figures (store, `message_cost`, list price, 2026-12-24 UTC; about 23 USD per weekly 1%, an estimate): leads 151 USD (about 6.5%), retros 39 (1.7%),
docs checks 23 (1%), the vacancies schedule 28 (1.2%); together about 10%. The leads are the biggest part, not the retros and the docs; how much of it
is upkeep and how much leads real tasks is not measured.

These figures were counted before the size of the limit was fixed (`docs/findings/token-weights-and-weekly-limit.md`, "The limit holds more units during a usage offer"): count anew.

## What to deliver

1. What upkeep costs per week, as a share of the weekly limit with the size of each day (`spend-kit limit --day`), over at least the last two whole weeks: the leads per project, the
   retros, the docs checks, the vacancies schedule (project Job), and what else shows up. For the leads: how much leads real tasks (merges, starts, answers to the owner) and how much is
   upkeep (event wakes, no-change turns, start checks, status messages).
2. A proposal: 3-6 steps, the largest saving first. Each has its saving (with how it was counted), what the owner would lose, and the size of the build. What is already cheaper since
   2026-12-24 (the saving modes, the 150k floor of a compact, one mailbox message per batch) is not counted twice.
3. For the Lead: one short text in Ukrainian it can show the owner, and each step worded as a question whose advice is yes.

Not in this task: building or switching off anything; paid API runs. Reading the store costs nothing: `dev-kit-records` (`plugins/dev-kit/records.md`).

## Success criterion

- Each figure names its query and how many cases it rests on; an independent helper recounts the two largest.
- The proposal stands here; a finding worth keeping stands in `docs/findings/`.

## State

Spend: none yet.
