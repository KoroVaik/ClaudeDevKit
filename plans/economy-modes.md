# Two saving modes for the weekly limit

Talk: «Discuss: Накопичені дефекти», 2026-12-29. Build after the weekly reset (2026-12-30 16:00). It replaces the item «a full token-saving mode» of BACKLOG.md.

Owner, 2026-12-26: «щоб все працювало нормально, але не було автоматичних дорогих запусків, а були тільки ті, що як критичні або дуже дешеві».

Owner, 2026-12-29 (dictated, his main points word for word):
- «доведеться дуже детально перевірити, чи нічого автоматично не їсть токени в цьому режимі. Це саме важливе з усього»
- «можна тушити, щоб вони не займали пам'ять [...] особливо сесії системні, типу розробки, там, investigation [...] А те, з чим я спілкуюсь, можна лишати
  активним.»
- «режиму суперекономії, тобто, помимо того, що вимикається вся автоматизація, створюється ще обмеження на створення сесій [...] любе створення сесій
  потребуватиме апрува. Буде вказуватися, скільки там, яка модель, reasoning, і чому треба створити сесію, а не виконати в поточній.»
- «якщо лишилось там 10% [...] до резета там 4 дні, то включається режим економії. Якщо лишилось 4 дні, а лишилось тільки 3%, то включається режим
  суперекономії»; «не треба там якісь суперформули видумати [...] 5 днів і 10%, 4 дні і 5%, то це економія, а якщо менше 4%, то суперекономія [...] 3 дні і 8%, то
  економія, а 3% суперекономія»
- «тушаться навіть сесії, тобто створюється список сесій, які варто лишити, і я можу ще вказати там, які сесії лишити або прибрати [...] щоб не було навіть
  теоретичної можливості, що до сесії щось постукається, і вона проснеться і з'їсть токени на читання в кеш»
- «головна суть, що я можу мати якусь одну хоча б сесію і працювати з нею»
- «сесії повинні будуть знати, що у режимі суперекономії, що вони не мають права лізти до інших сесій [...] Тільки за конкретним апрувом. Але це не повинно нам
  роздуть правила там до безкінечності.»

## What it costs now (store of records, week 2026-12-17 to 24, an estimate; the shares sum to over 100%)

Lead turns not started by him 17.8% of the weekly limit (2,804 turns), retros 7.7% (17), docs 1.1% (6), the vacancies schedule 1.2% (3), compacts and
restarts 0.5%. Unlabelled turns in Manager sessions are not split.

## Owner's approval

- In the saving mode a Lead is woken only when work stands without it: finished work to merge, a question, a stuck session («Ну да»).
- The points of his words above.
- The thresholds: percent of the weekly limit left, divided by the days to its reset. At most 4.5 a day: saving; at most 1.5 a day: super saving («Так» to 3 and
  1, then «помножимо на 1,5 іще оці відсотки всі», as he had judged by the weeks of doubled limits). They are meant for the usual Max plan, so they stay after 2027-01-04.
- The saving mode switches on by itself, with a push; the super saving mode asks him first, and that request comes as a push too («Так, і [...] запит на
  суперекономію має надіслати push також»).
- Super saving mode: a session starts its helpers with no question, on Opus too (the costliest class still needs his yes, as always); it asks only before more than two at once («питати є сенс, коли треба
  запустити [...] більше, ніж два»). A new session always needs his yes, with its model, reasoning and why the current session cannot do it.

## The doubled limits (Holiday 2026)

From 2026-12-21 to 2027-01-04 01:00 local time usage counts half toward the 5-hour and weekly limits, Max included (help center article 19096155, read
2026-12-29). The per cent Claude shows already holds it. DevKit's own shares («N% of the weekly limit» of a session or a task) do not: `weekly_limit()` of
`plugins/spend-kit/scripts/spend.py` keeps one size of the limit. Rough check in the store: about 6.8M units per 1% before, 10-12M after. The article was in
the collected list, but the benefit check never judged it: a defect fixed on 2026-12-30 ([Claude updates news](../docs/features/claude-updates-news.md)). The wrong shares are their own item of BACKLOG.md, not this build.

## The two modes in short

| | Saving | Super saving |
|---|---|---|
| Switches on | by itself at 4.5% a day or less, with a push | at 1.5% a day or less only after his yes; the request is also a push |
| Automatic starts (retro, docs, schedules, timers, news) | off, save critical or very cheap ones | all off |
| Leads | woken only when work stands without them | closed, unless he keeps one |
| Sessions that work alone | closed once idle | closed |
| Sessions he talks in | open | only those of the list he confirms: the script proposes it, he adds or removes |
| A new session | as always | only with his yes: how many, the model, the reasoning, why not in the current one |
| Helpers | up to five at once; more: his yes (2026-12-30) | with no question, up to two at once; more: his yes |
| Another session | a letter wakes it only when work stands on it | never touched or woken without his yes |
| Before large work | the Lead asks: now or after the reset | the session he talks in asks the same |

## Where things are

- Today's stop, which has one mode: `plugins/dev-kit/scripts/autostart.py` (`dev-kit-autostart stop|check`, state `~/.claude/dev-kit/autostart-stop.json`: since, until, keep),
  the list of every starter `plugins/dev-kit/autostart.json`, the notes and refusals `plugins/dev-kit/hooks/autostart-gate.py` (SAVING, SAVING_WORK), the PowerShell side
  `plugins/pc-kit/scripts/autostart-lib.ps1` and `watch-servers.ps1` (`Test-HeldFor`, `Test-TaskHeld`: his talks come back also during the stop). In the super mode only the
  confirmed list may come back.
- New sessions pass `plugins/pc-kit/scripts/pc_memory.py` and the hook `plugins/pc-kit/hooks/raw-session-start.py`: the place for the super mode's yes.
- The per cent left and the reset time: view `limits` of the store (`week_pct`, `week_resets_at`; `plugins/dev-kit/scripts/records/views.sql`). A dated push: `push-queue`
  (header of `watch-servers.ps1`).
- The feature: `docs/features/stop-everything-automatic.md`; near the limit also `docs/features/wind-down-at-weekly-limit.md`, which must not clash.

## Compacts at the switch

Owner, 2026-12-30: «коли [...] переходить в Efficient мод з нормального, то там достатньо токенів, щоб зробити компакти для всіх сесій, які будуть фактично
вимкнені. Щоб не прокисав кеш.»

- When a mode switches on, each session it closes or stops waking makes its custom compact first, while its cache is warm; only then is it closed.
- A session opened while a mode stands gets the idle compact like any other. Today the keep list is fixed at the start of the stop, so such a talk is
  skipped (the defect in BACKLOG.md, seen 2026-12-29: 254k tokens written to a cold cache by one short question the next day).
- No exception for sessions silent for over an hour. Owner, 2026-12-30: «Якщо сесія мовчить понад годину, то вона сама автокомпактиться, там нема чого
  прокисати.» Checked in `watch-servers.ps1`: the idle ask comes after 50 minutes (`$MoveQuietMin`) to a session that grew by 50k tokens (`$MoveGrowTokens`). So
  at the switch only the sessions that worked within the last hour still need the compact; a session that has its notes saved is not asked again.

## Closing a finished talk

Owner, 2026-12-30, on a chat that hung open for three days after his «Так» (the defect in BACKLOG.md): «Ні, це треба якось по-нормальному.» to a patch of today's stop;
then, to a script that merges and closes the chat with no lead: «Це тіки доя супер економії годиться підхід».

- Normal and saving mode: the lead merges and closes, as always. In the saving mode its `ЗАКРИТО` wakes the lead at once: it is finished work to merge.
- Super saving mode, where the leads are closed: after his «так» a script (no Claude turn) merges the branch and closes the chat. When it cannot merge, the chat is
  still closed, the branch stays, and the lead gets it after the mode ends.
- In every mode his own ask to write to another session wakes that session, and the session he asks knows it.

## For the builder to decide

- What a session is told about the mode: short, from the script, no new rule text in the skills (his «не повинно нам роздуть правила»). The bans (letters, wakes, new
  sessions) are held by the hooks and scripts.
- In the saving mode a session that works alone is closed once it stands idle, never in the middle of its work.
- Both modes end by themselves at the weekly reset; the closed sessions come back then.
- The stop that works today is stricter than the saving mode agreed here: SAVING allows a lead one Sonnet helper, and `stopped()` of `pc_memory.py` starts from the queue
  only his talks. In the new saving mode helpers and new sessions work as always; the limits on them belong to the super mode.
- Which starts count as critical or very cheap in the saving mode: go through `autostart.json` one by one with the cost from the store, and show him the list.
- Defaults he was not asked about: he can switch either mode on or off by his word at any time, and «вимкни все» stays the full stop; after a «no» or no answer to the
  super request the saving mode stays, and he is asked again at most once a day; he confirms the list in the chat that the push opens.
- The proof: after each switch and once a day, a script (no Claude turn) checks in the store that no turn ran without him; a turn that did is named to him.

## State (2026-12-30, evening)

Spend: ~1.3% of the weekly limit, estimate; API: 0 USD.

Built, both reviews' findings fixed, on branch c/economy-modes. The rules as built: [Save the weekly limit](../docs/features/save-the-weekly-limit.md). His word on the list of what still starts: «Так» (2026-12-30, plans/economy-modes-talk.md). The full test run passed on the final code, main merged in
(only `test_no_addon` fails, as on main). Left: the live check (needs the Lead's yes).

Settled by the builder, for the Lead to show the owner:
- A Manager is not closed in the saving mode: at rest it waits for its lead's answer, which could not reach a closed one (the table says «sessions that work alone: closed once idle»).
- His two changes of 2026-12-30 (plans/economy-modes-talk.md): a critical release is asked about, `dev-kit-autostart leads` is his yes; five helpers at once.
- A closed talk (`ЗАКРИТО`) wakes its lead in the full stop too.
- The proof reads the sessions' own records, not the store: the store keeps no text to judge a turn by.
