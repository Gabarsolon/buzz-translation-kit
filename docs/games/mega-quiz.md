# Buzz! The Mega Quiz (SCES-54505, En,Fr,Nl)

- Only the English slot (`INE`) is replaced, plus the English rows shown before
  language selection (`PRLTEXT.PAK`).
- UI strings: `INEROUND.PAK`, `default.hdr/.hst`.
- Questions: `*.pkg` zips inside `INEROUND.PAK`, each with `.hdr`, `.hst` and `.rnd`.
  There are no `.str` files.
- `.rnd` holds per-question data and is left as is. It has not been proven to be
  independent of the text.
- Record size: 5 strings, except `qfactfiction` (2) and `qcompare` (1).
- `Font_EUR.rp2` is byte-identical to the Schools Quiz one.

Status: built and verified on disc level. Played in game; questions only partly play-tested.
