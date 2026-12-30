# Talk: what stays on in the saving modes

Session: «Discuss: Режими економії», started 2026-12-30. The build it is about: [economy-modes.md](economy-modes.md), by «M: Режими економії» on the branch
`c/economy-modes` (its files are not in main yet).

Owner, 2026-12-30, to the Lead's question whether to keep only these automatic starts in the saving mode: «Запусти окрему сесію по режиму економії, discussion, там про це поговоримо.»

The open question he answered so, as he saw it:

> Лишити в режимі економії тільки ці автоматичні запуски? (решта чекає до скидання ліміту)
> (раджу так, бо все вимкнене може почекати до скидання)
> - працює: готова робота, питання чи збій сесії будять її Lead
> - працює: продовження сесії після 5-годинного ліміту чи помилки Claude
> - працює: кастомний компакт сесії, що мовчить 50 хвилин або переповнена
> - працює: попередження про близький ліміт і пуш про сам режим
> - вимкнено: ретро, щотижневе прибирання документів, пошук вакансій за розкладом, таймери сесій
> - вимкнено: новини Claude, нагадування про питання без відповіді, перезапуск Lead на нову версію
> - у суперекономії вимкнено все, крім кастомного компакту сесій, які ти лишив

The Manager's estimates behind it (percent of the weekly limit per week, from the store of records, 10-24 December): all letters together ~7, sessions that
vanished or hung ~1.5, compacts ~2, limit warnings ~0.6; switched off: the retro ~8, weekly docs ~1, the vacancy schedule ~1, timers inside sessions ~1.

Success: he agrees what stays on and what is off in both modes, his decisions stand here under «Owner's approval», and the build follows them.

## Owner's approval

- **A lead's restart for a new plugin version** stays off in the saving mode, but the DevKit lead asks him whether to restart the leads. His words: «перезапуск лід
  заблочений, це правильно, але треба, щоб DevKit лід спитав, чи перезапустити, чи не треба, бо інколи є такі правки, які варто внести, а деякі нетермінові, то
  можуть чекати», then «я ж сам тобі сказав це зробити». So: it asks for a release marked `critical` in `releases.json`; a routine one waits for the reset with no
  question. On his yes the restart must work: today `restart-leads.ps1` refuses in every mode (`Test-AutostartStopped`), also by hand. Facts: December had 6
  critical releases among nearly 500.
- **Helpers in the saving mode:** every session knows the mode, and asks him before more than 5 helpers at once. His words: «всі розуміли, що вони в режимі економії
  і вони не можуть без дозволу створити там купу сабагентів [...] Це краще відкласти вже на потім або після апрува», then «в економії питати є сенс, якщо там більше 5,
  тобто реально багато роботи, нестандартно багато роботи». The super mode keeps its limit of 2. Why not 2 here too: he turned that down. This changes the
  row «Helpers: as always» of [economy-modes.md](economy-modes.md). The code is there for the super mode only: `helper_problem` of `saving_modes.py`; the notes say
  nothing of helpers in the saving mode.

- **The rest of the list above** stays as shown to him for the saving mode; the super mode stays as he approved it in [economy-modes.md](economy-modes.md). He said «Так» (2026-12-30) to «Режим економії має працювати саме так?», after an example: finished work
  wakes the lead, the retro and the docs wait for the reset, the two points above ask him.
- Chosen by the builder, told to him in the talk: a workflow always needs his yes (how many helpers it starts is not known); a restart he agrees to also loads the
  routine versions already out, since it costs no second restart.
