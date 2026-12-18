# Retro report: the cause first, then the solution

## The owner's words (chat of the Lead, 2026-12-18, after he read the weekly report)

«У формування ретро потрібно додати трошки стандартизації шаблону. Зараз більш-менш воно непогано, але ще додай, типу,
спочатку причина, потім рішення. І, типу, жирним причина, жирним рішення, і по їхні тексти.»

## What he gets

Each numbered change of the weekly report (`rules-kit report`) has one fixed form: the cause first, then the solution,
each on its own line after its bold label, the same for every change:

    1. **Причина:** власник не бачив, скільки лишилось, і Lead не помічав зависання.
       **Рішення:** Manager звітує час, що лишився; Lead показує його у статусі.

- The lines must render as separate lines in Markdown.
- What is now «Ефект» (a saving) and «Лагодить» keeps its place after the solution in the same form; drop «Лагодить» when
  it only names an internal thing and tells the owner nothing.
- A change with no recorded cause: only the solution line, never an empty label.
- Both texts are whole plain sentences in his words, starting with a capital letter.

## Places

`plugins/rules-kit/scripts/retro_spend.py` (the function that writes one change), the docstring of
`plugins/rules-kit/scripts/retro.py` ("report"), `tools/tests/test_retro.py`, `docs/features/fix-agent-problems-in-the-retro.md`,
and the retro skill where it tells how the cause and the change are worded when recorded.

## Success criterion

The affected tests pass, and a report rebuilt for this project (`rules-kit report --project <main checkout> --days 7.2
--out <scratch file>`) shows every numbered change in the form above. Give the Lead that file's path.
