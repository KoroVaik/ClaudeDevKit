# One central API credit balance check before paid calls

Status: started 2026-12-04 (M: Залишок коштів на API); owner's «Так» 2026-12-04 to start it.

Owner's words (2026-12-03, Zhratva «Discuss: Перевірка фото рецептів»): «має буть один централізований апі який видає остачу коштів, скажи це ліду, бо фігня якась з цими перепитуваннями».

Source: BACKLOG.md, entry «One central API credit balance check before paid calls (spend-kit)» (what, why, cheapest test). Remove the entry when built.

Success criterion: one spend-kit command gives the current API credit balance with its age (from an API endpoint if one exists, else the latest Console read plus the API spend log since then); a rule makes a session check it before a paid run: over 10 USD runs without asking, under 10 USD asks its Lead, spend over 1 USD per task is still reported to the Lead. First step: the backlog's cheapest test (re-check the Anthropic API reference for a balance or cost endpoint) and record the result through dev-kit:facts-keeper.

Result (2026-12-04): the API reference has no balance endpoint (claude-facts.md re-checked). Built `spend-kit-api balance [--min USD]` (last credits.md read minus logged spend from that day, less an expired credit; exit 3 below --min, 1 with no read) and the rule in `dev-kit:manager`, "Claude API calls": `--min 10` before a paid run, under 10 USD ask once per task. Note: today it shows about 4.33 USD, so the next paid run asks; a credit expires 2026-12-05.
Unrelated test failures seen (not in this change's files): test_retro old statuses, test_spend retro-titled session, watch_servers restart/wake hang.
Spend: ~0.3% of the weekly limit, estimate; API: 0 USD
