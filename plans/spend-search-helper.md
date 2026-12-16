# A cheap helper for spend-record searches

Status: started 2026-12-16 by the Lead (owner «Ок» 2026-12-16 to the Lead's proposal).

Owner's words (via L: Job, 2026-12-16): «скажи дев кіт ліду нехай створить агента для цьой цілі і лрласть в правила щоб пошук витрат сатв лаконічним».

Context (L: Job): asked «перевідкриття зїдає багато токенів?», L: Job first answered «не виміряно» without looking at the records; then read the whole `dev-kit-records schema` output (~350 lines) and wrote several SQL queries itself to find the cost of a session start (7 starts of «Discuss: Технічна співбесіда Google», 0.05-0.16% of the week each). A reviewer named the cause: project-lead SKILL.md «A question about records» and records.md «Ask the store first» speak of past spend, not the price of a proposed step; agent-kit rules.md:138-139 («не виміряно») was stretched from time to cost.

Approved idea (the Lead's proposal, owner «Ок»): a cheap helper (agent) that answers spend questions from the records store (dev-kit-records) in a few lines; a rule: on «how much will a step cost» a session takes the figure from past records of the same step through this helper, and «не виміряно» stays only for time with no records.

Success criterion: the helper agent exists (cheap model), answers the L: Job question (cost of a session start) in a few lines from the store; the rule lives in one home with pointers (rules-kit:edit-rules); versions bumped; tests green.
