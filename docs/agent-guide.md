# Translating a Buzz! PS2 game with AI coding agents

This is the workflow behind both translations here. It works with any coding agent
that can read files, run Python and spawn helpers (Claude Code, Codex and similar).
The prompts are examples; adapt them.

## What you need
- Your own ISO dump of the game.
- Python 3.8+ (`numpy` for the font step).
- PCSX2 with your own BIOS.
- An agent running in a workspace folder with 10+ GB free.

Work in one folder per game. Keep the original ISO read-only, and let the agent
write notes there so a new session can continue where the last one stopped.

## 1. Inventory the disc
> Here is my dump of <game>. Do not modify it. List the files on the disc, find
> where the text and fonts are, and tell me what format they are in. Do not
> translate anything yet.

Expect `.PAK` files (stored zips). Language folders or slots (`GBR`, `INE`, ...)
tell you which one to replace.

## 2. Prove the codec before touching anything
> Decode every string table with `toolkit/relentless.py`. Then re-encode the
> untouched strings and show that they decode back identically.

`toolkit/dump_strings.py` does the decoding. If a game differs, have the agent
work out the difference and prove it on retail data.

## 3. Fonts and diacritics
The fonts have no Ă, Ș or Ț, and the largest face cannot take new codepoints.
The solution here repaints three unused glyphs (Ã, Ç, Ý) and encodes the text
onto them (`toolkit/charpolicy.py`, `toolkit/rodiacritics.py`). For another
language:
> Which characters does my language need that the font lacks? Which existing
> glyphs does it never use? Repaint those, changing pixels only, and show me a
> picture of the atlas before and after.

## 4. Extract, group, deduplicate
> Group the strings into question records (question, correct answer, three wrong
> ones), remove duplicates, and split them into chunk files of equal size.

Deduplicate by whole record, not by single string: the same answer can need a
different translation next to a different question. Mega Quiz shares records
between rounds heavily, so this saves most of the work.

## 5. Write the brief and the validator first
Start from [translator-brief.md](translator-brief.md). Ask for a validator that
checks every id is present, field counts match, lengths fit, every character has
a glyph, and placeholders such as `%d` survive.

For UI length limits, use the longest of the game's own localisations of the same
string. Those are known to fit on screen.

## 6. Translate in parallel
> Start one agent per chunk. Each reads the brief, translates its chunk by hand,
> runs the validator until it reports no problems, and lists what it was unsure of.

Then run checks across all chunks:
- two answer options that became identical;
- long sentences with no diacritics at all;
- words that need context (Romanian `va` / `vă`, `ca` / `că`): never add
  diacritics with a word list alone.

Read the "unsure" lists. Wordplay, spelling questions and picture questions are
where mistakes hide, and agents cannot see the pictures.

## 7. Build
> Rebuild the PAKs and write them into a copy of the original ISO. Keep every
> other sector where it is. If a PAK no longer fits, move it into unused zero
> sectors and rewrite only its directory record. Read everything back and verify.

## 8. Test
See [testing.md](testing.md). Build a partial image early, with a few records
translated, so format mistakes show up before the bulk of the work.

## 9. Publish a patch, not an ISO
```sh
python patcher/make_patch.py original.iso translated.iso patcher/patches/name.bzp --game "Name" --serial SCES-00000
python patcher/patcher.py original.iso -o test.iso && cmp test.iso translated.iso
```

## Things that cost us days
- A repacked, tightly packed ISO boots to a black screen: the game seeks
  hardcoded sectors.
- In Schools Quiz the readable `.str` files are ignored; only `.hdr`/`.hst` count.
- A wrong table gives no error, just a black screen or wrong text. Verify every
  step with an assert.
