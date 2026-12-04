# One central API credit balance check before paid calls

Status: started 2026-12-04 (M: Залишок коштів на API); owner's «Так» 2026-12-04 to start it.

Owner's words (2026-12-03, Zhratva «Discuss: Перевірка фото рецептів»): «має буть один централізований апі який видає остачу коштів, скажи це ліду, бо фігня якась з цими перепитуваннями».

Source: BACKLOG.md, entry «One central API credit balance check before paid calls (spend-kit)» (what, why, cheapest test). Remove the entry when built.

Success criterion: one spend-kit command gives the current API credit balance with its age (from an API endpoint if one exists, else the latest Console read plus the API spend log since then); a rule makes a session check it before a paid run: over 10 USD runs without asking, under 10 USD asks its Lead, spend over 1 USD per task is still reported to the Lead. First step: the backlog's cheapest test (re-check the Anthropic API reference for a balance or cost endpoint) and record the result through dev-kit:facts-keeper.
