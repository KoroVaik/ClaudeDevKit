# Discuss: how the retro and the scheduled docs cleanup work together

Status: discussion started 2026-12-13 by the Lead on the owner's request.

Owner's words (2026-12-13, L: ClaudeDevKit): «Запусти дискас про взаємодію ретро та прибирання документів по Schedule.»

Where things live:
- The retro: rules-kit:retro (plugins/rules-kit/skills/retro/SKILL.md), docs/features/fix-agent-problems-in-the-retro.md; started by the Lead on `retro due` lines.
- The weekly docs cleanup: dev-kit:maintain-project-docs, «Weekly background run» (session «Docs: <project>»), docs/features/tidy-the-docs-once-a-week.md.
- Scheduled wakes: docs/features/scheduled-wakes.md (the project's `## schedule` section, the Watcher's wakes).
- In flight: «M: Ретро - звіт і розбір сесій» builds plans/discuss-retro-review.md «Owner's approval» (retro report, whole-session analysis, check items); what this talk agrees must not undo that.

Direction confirmed (owner, 2026-12-13): the talk is about the logic of the two, not timing. Timing already works (the docs run waits for the retro); the owner wants to settle who handles what, since both look at the same rule and doc texts and neither sees the other's findings.

Facts found (helpers, 2026-12-13): the retro fixes rule text itself, from records of agent problems, with no owner ask (rules-kit retro SKILL.md). The weekly docs run audits docs and rule text against the docs standard; it never edits rule text, a change to what a rule says becomes a `status: owner` item, the rest an `open` item for a Manager (maintain-project-docs SKILL.md, «Weekly background run»). Neither reads the other's items.

Accepted (owner, 2026-12-13): a rule-text finding of the weekly docs run becomes a retro item, never an owner item. Owner's words: «Всі зміни в правила - це ретро-айтеми, без виключень. Це має бути десь записано.» Not written anywhere today; the nearest is plans/discuss-retro-review.md point 5 (every rule edit becomes a check item after it lands). Answered (owner, 2026-12-13): «всі» does not mean the retro makes every edit. An edit the owner asks for in a session is made at once there, but becomes a retro item tracked for whether it helped. This is already approved as point 5 of plans/discuss-retro-review.md (every rule edit becomes a check item). Owner: «Зараз виконується робота по апдейту ретро, тому можна туди віддати цю інформацію. І, в принципі, результат нашої розмови.» So the build goes to the in-flight «M: Ретро - звіт і розбір сесій», not a new Manager (sent to the Lead as ВЛАСНИК ВІДПОВІВ).

Scope: what the owner wants from the two together (who runs when, on a schedule or on demand, overlap of what each checks, what reaches the owner). The talk decides; the build is a later Manager.

## Owner's approval

Agreed 2026-12-13 in «Discuss: Ретро і прибирання документів». Built by the in-flight «M: Ретро - звіт і розбір сесій» together with plans/discuss-retro-review.md, not by a new Manager (owner: «можна туди віддати ... результат нашої розмови»). Nothing here undoes that plan's «Owner's approval» 1-9.

1. **Every rule change is a retro item, no exceptions** (owner: «Всі зміни в правила - це ретро-айтеми, без виключень»). Either the retro makes the change, or it tracks a change made elsewhere. Rule text means what the retro's sets cover: `CLAUDE.md`, `.claude/` rules, agent files, skills, plugin rule files, the owner's global rules and agent-kit. Write this as an accepted rule in both docs/features/fix-agent-problems-in-the-retro.md and docs/features/tidy-the-docs-once-a-week.md.
2. **An edit the owner asks for in a session is made at once there**, as today; it becomes a check item the retro tracks for whether it helped. This is plans/discuss-retro-review.md point 5; no extra build here beyond the feature rule of point 1.
3. **The weekly docs run hands rule-text findings to the retro.** In `dev-kit:maintain-project-docs`, «Weekly background run», a finding that would change rule text (a rule in two homes, a clash, a stale rule, a rule that disagrees with the code, a "Do not say" term in a skill or agent file) no longer becomes a `status: owner` or `open` docs item. It becomes a retro item in the set that owns the file (the retro's `items/<key>.md`, written through a rules-kit command so the format and key rules hold), marked as coming from the docs run, with the file, the passage and the proposed change. A known key gets a `seen:` line, as for the retro's own findings. Owner items of the docs run stay only for the product description (`docs/product.md`, epics, a feature's rules).
4. **The retro fixes such an item in its next run with no repeat wait** (owner: «Okay» to «Знахідку прибирання в правилах ретро править одразу, без чекання на повтор?»). The 14-day first-sighting wait and the need for a repeat do not apply: the problem is plain in the text. All other gates stay: the approver, the per-set weekly cap, the commit, `rules-kit fixed`. The fix then gets a check item like any rule edit (plans/discuss-retro-review.md point 5).
5. **Docs follow-up in the same build:** the docs run's skill text and docs/features/tidy-the-docs-once-a-week.md say rule text goes to the retro; the retro skill and docs/features/fix-agent-problems-in-the-retro.md say the retro takes items from the docs run. Also fix the stale line in tidy-the-docs-once-a-week.md that says docs items live in the retro folder (they moved to the docs folder, `docs_weekly.py`).
6. **The split, as agreed on the table** (owner: «виглядає, начебто вони не пересікаються»): the retro owns all rule text, from agent problems and from docs-run findings; the docs run owns the rest of the docs (features, epics, product, tech, map, plans, BACKLOG, IDEAS, PROGRESS) and fixes only trivial docs edits itself, as today.
7. **Fixes to the docs run itself, same build** (owner, 2026-12-13: «ти можеш з тією сесією скооперуватися, і нехай вона внесе відповідні зміни»; the in-flight retro Manager makes them, this session passes them to it directly). Found by a review of the flow (runs do happen weekly in every project with a lead; the flow is sound, these are small): (a) docs items wait for weeks with nothing raising them again: the Lead acts only when the «Docs:» ГОТОВО arrives (cause checked 2026-12-13: Prishch items wait on owner questions still unanswered in PROGRESS.md, one `open` item blocked behind such a question with no status to say so; a Job item was done by the docs-fix Manager but its file was never set `fixed`; nothing re-raises an old item, the Lead acts only on the ГОТОВО, project-lead/background.md). Fix: whoever finishes an item's work (the docs-fix Manager, or the Lead on the owner's answer) sets its file to `fixed` or `rejected` in the same step, and the Lead's handoff to the Manager says so; an item waiting on the owner or on an outside event gets a `waiting: <what>` line so later runs and the Lead see why; each weekly run lists items still `open`/`owner`/waiting older than one run in its ГОТОВО, so the Lead re-raises them; (b) project-lead SKILL.md «Docs:» bullet (about line 1416) says the Lead merges and closes it "the same way", but the bullet it pointed to is gone: name «Acceptance and merge» directly; (c) maintain-project-docs SKILL.md «Weekly background run» says "plugin files" are never trivial: say a plugin's rule files (skills, agents, hooks, rule docs), not its docs, so trivial doc fixes under `plugins/` stay allowed. Also: an item status outside the allowed set was seen in zhratva («rejected - not this session's file (main checkout)...»); the skill should say what to do with a passage in a file the run may not touch.
   (d) The audit's check list misses kinds the documentation standard (plugins/dev-kit/skills/documentation/SKILL.md, «Kinds of content») now has: folder rules (`<folder>/CLAUDE.md`), operator README next to code, mockups named after their feature, «Поточна ціль» in `docs/product.md`, files cited by IDEAS entries copied into `ideas-evidence/`, the defect format in BACKLOG, feature file structure, glossary and epic rules; add a check for each that `dev-kit-check-docs` does not already cover mechanically. All four projects with a lead (ClaudeDevKit, Job, Prishch, Zhratva) get weekly runs; no project is missed.

Builder details settled by the session from the owner's words (closing check, 2026-12-13):
- Rule text includes `docs/standards/` (agent-facing rules; «без виключень»). A feature's rules, epics and `docs/product.md` are product description, not rule text: they stay docs-run owner items.
- «Без виключень» also covers edits a Lead or Manager makes on its own: they are found by the `git log` sweep of plans/discuss-retro-review.md point 5 and become check items; point 1's feature rule says so plainly.
- Replay for a docs-run item: no problem part exists, so the "every problem part covers" gate does not apply; replay runs on good parts only and blocks on any `breaks`.
- «Одразу» means docs-run items do not wait behind the per-set weekly cap: they are left out of it, like ClaudeDevKit's `check-<slug>` items (retro SKILL.md, check items), and are taken first in the run.
- A file outside the set's «May change itself» table becomes a `handed` task, as for any retro finding.
- An item the approver rejects is `rejected`; a later docs run reopens it only if its passage changed, as docs items do today.
- The item is written by a rules-kit command (new, or a flag on an existing one); its `seen:` line takes `<date> | docs run | <file and passage>` in place of a session.
- At build, open docs items about rule text in each project's `docs-items/` move to the retro as such items and are closed there.
- A project with no retro (rules-kit off) keeps today's docs-run behaviour for rule text.

Point 7, settled by the session after the second closing check (2026-12-13):
- The Lead's «Docs:» handling lives on main in `plugins/dev-kit/skills/project-lead/background.md`, «`ГОТОВО` from `Docs: <project>`» (this branch predates that split). (b) is there: "the same way" now names «Acceptance and merge».
- (a): the rule that the docs-fix Manager sets `fixed` and the Lead sets `fixed`/`rejected` on the owner's answer already exists there; it is not followed. So the build enforces it: the `M: Docs <date>` task file lists, per item, "set `status:` when done", and the Lead's merge check of that Manager refuses a merge while a listed item is still `open`. No second copy of the rule.
- `waiting:` format: an optional line `- waiting: <YYYY-MM-DD> | <what: owner question in PROGRESS.md, outside event, another plan>` in the item file, set by whoever parks the item and removed when it moves. `dev-kit-docs items` prints it. Age is from the item's first `seen:` date: the weekly run's ГОТОВО lists items not `fixed`/`rejected` whose first `seen:` is over 7 days old, with their `waiting:` reason, and the Lead re-raises those (owner ones as queue questions, open ones into the next `M: Docs`).
- (c) uses point 1's exact list of rule text (incl. `docs/standards/` and agent-kit docs): the same files are "never trivial" for the docs run and "go to the retro".
- A passage in a file the run may not touch (main checkout, another repo): rule text goes to the retro as in point 3; anything else is an `open` item with `waiting:` naming who owns that file. No free-text status.
- (d) accepted (owner: «Звичайно»): widen the audit to every kind the standard has. Mechanical checks (mockup names, `ideas-evidence/` copies, defect format, feature file structure) go into `dev-kit-check-docs`; judgment checks go into the skill's audit list. The full list of what is missed: see the comparison below.

(d) What the audit misses, full comparison of the standard (`plugins/dev-kit/skills/documentation/SKILL.md` on main, line refs as of 2026-12-13) with the audit list and `plugins/dev-kit/scripts/check_docs.py`. The builder adds each: "M" to `dev-kit-check-docs`, "J" to the audit list of `maintain-project-docs`.
- Open questions: date and feature link (M); one the docs already answer (J, exists). :34, :103-107
- PROGRESS top priorities link to backlog items (M). :33, :99
- BACKLOG item format `- [ ] <task>`, no ticked `[x]` left (M). :35, :111-113
- Defect line `- [ ] Defect: <what>; <where>` with a feature or tech link (M). :117
- `Поточна ціль:` right under the title of `docs/product.md` (M). :121-123
- IDEAS entry 2-4 lines (M length, J content). :36, :126
- Mockups named `<feature>-<screen>` and linked from a feature; add mockups to "files nothing links to" (M). :40-42
- `ideas-evidence/<topic>/` copies committed and linked, no link to a temp or scratch folder, no orphan copy (M). :131-134
- Finding has claim, evidence, consequence (M evidence date, J rest). :135-138
- Finished plan step marked done (J). :124-125
- Feature file: `## Approved design` fields, `### rule` headings without number or date (M); `State:` matches reality (J). :152-182
- Epic: `Part of the [product]` line and "Features" list (M). :188-189
- Folder `CLAUDE.md` holds no contents list, points to the reverse index (J). :29, :208
- `<folder>/README.md` links its feature for user-visible rules (J). :30
- Glossary covers feature and epic names (M); naming by action (J). :47-55
- Layout/language rules live in the UI standard, platform rules in the engineering standard (J). :53-55
- No dated log, no closed/archived state in any doc, not only PROGRESS (M date lines, J rest). :66-69, :122
- No "Decisions" heading (M); deliberate choice has `Why:` (J). :70-72
- Tech files follow the code: shared tech file for shared code, one per part (J). :27, :90-92
- No check results, hypotheses or declined checks in any doc, not only PROGRESS (J). :139-144
- A plugin change or defect is not recorded in a project's docs (J). :129-130
- Stale script options: drop `area-alias`, `file-ext`, `--by-file` (no effect) from `check_docs.py` and from this repo's profile; align the "open section" wording (standard calls it a structure problem, the script a warning).
- Docs outside `docs/` are in scope too: `plugins/*/docs/*.md`, `plugins/dev-kit/claude-facts.md`, `plugins/*/messages.md`, root `README.md` for "two homes" (J) and for link/path scan (M: the profile's `scan` rows must cover them; confirm with a deliberately broken link in a plugin doc during the build); a plan file in `docs/` (here `docs/plan.md`, `docs/plan-unity-kit.md`) is flagged as outside `plans/` (M); `docs/standards/*` checked for being current (J).
Process rules of the standard that are not audit items (reviewer on feature-rule changes, reading the project standard first) stay out.

Settled after the final closing check (2026-12-13):
- Routing in (d): every "J" or "M" finding whose passage is rule text under point 1 goes to the retro (point 3), not to a docs item. This covers folder `CLAUDE.md`, `docs/standards/*` (incl. the UI and engineering standards and `Why:` lines inside them), skills, agents and plugin rule docs (`plugins/*/docs/*.md`, `plugins/*/messages.md`, `plugins/*/slots.md`). `plugins/dev-kit/claude-facts.md` is not rule text: its single writer is `dev-kit:facts-keeper`; a docs finding there becomes an `open` item that the Manager hands to that agent.
- Exception for the script's mechanical fixes: a broken link, path or anchor in a rule-text file that only needs the target corrected (no wording change) is fixed by the docs run itself as trivial. Point 7(c) "never trivial" applies to any change of rule wording, not to such a link fix.
- Retro coverage: each project's rules-kit subscription must list `docs/standards/*` and folder `CLAUDE.md` files among its paths (with «May change itself» rows for word/sentence edits); the build adds the rows where missing, so these findings are fixed, not `handed`.
- Re-raising: the weekly run lists old unclosed items in its ГОТОВО; the Lead re-raises them (as written in "Point 7, settled"). The owner was told "the cleaner re-raises"; corrected in chat.

Owner's summary of the split (2026-12-13), matching point 6: three layers. (1) The retro: the quality of the static part - rules, agents, skills. (2) The docs cleanup: each project's own docs, their values and paths that lead somewhere (links, paths, placeholders), incl. a broken link or path inside a rule file. (3) The project's logic - code, files, data, and comments inside code - belongs to the project's own sessions; the cleanup never edits code, a docs-vs-code mismatch becomes an item for a Manager. Write this three-layer split into both feature files as the accepted rule of point 1/6.

## Build (in «M: retro build», with plans/discuss-retro-review.md, 2026-12-13)

Built: `rules-kit docs-finding` (and `--from-item`); docs-run items come first, need no repeat, never expire, stay out
of the weekly cap, replay on good parts only; a project's default rule set holds folder `CLAUDE.md` files and
`docs/standards/` with «May change itself» word/sentence rows (no project had its own subscription file, so no other
repository was edited); the docs run hands rule text to the `retro` slot; `waiting:` lines, `old` marks and a free-text
status flagged by `dev-kit-docs items`; `dev-kit-docs items --task` is the Lead's merge check for `M: Docs`; the
judgment checks of (d) in the skill and the mechanical ones in `check_docs.py` (all warnings); old profile options
ignored silently; the profile scans `plugins/agent-kit/docs`.
Move of open docs items about rule text: none of the 4 open items (Job 2, Prishch 2) is rule text, all kept; the Zhratva
item with a free-text status set to `open` with a `waiting:` line.
Open: `messages.md` and `claude-facts.md` are not scanned by the docs check (a `scan` row names only a folder, and
`plugins/dev-kit` would read every skill with false hits); needs a single-file `scan` row.
