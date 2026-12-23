# Translator brief (template)

Give this to every translating agent. Adjust language, limits and paths.

Input `src/<name>.txt`: `id|string|string|...` per line.
Output `tr/<name>.<n>.txt`: same id, same number of fields, translated, about 100
ids per file. Translate by hand: no translation services, no scripts, no further
helpers. Put corrections in `tr/<name>.fix.txt`.

Record layouts:
- 5 fields: question, CORRECT answer, wrong, wrong, wrong. Keep the order.
  Ordering rounds: the instruction, then 4 items in the correct order.
  Alphabetical order: put the 4 items in the order of the TRANSLATED words.
- 2 fields: fact-or-fiction statement, explanation.
- 1 field: comparison question.

Rules:
- ALL CAPS, with the correct diacritics on every word that needs them.
- Natural quiz-show language, correct grammar, not word for word.
- Limits used for Mega Quiz: question 100 characters, answer 40, statement 111,
  explanation 95, comparison 90.
- Keep original titles of songs, albums, films, shows, bands and people. Lyrics
  stay in the original language.
- Facts stay the same: the correct answer stays correct, wrong ones stay wrong.
  Do not replace questions.
- Wordplay: find an equivalent. If spelling or letters matter, keep the original
  word and translate the rest.
- Fields that need no change: write `=`.
- Never use `|` inside a field.
- UI strings: keep `%` codes, line markers and button names, about the original
  length.

Finish by running the validator until it reports 0 problems, and list the ids you
were unsure about.
