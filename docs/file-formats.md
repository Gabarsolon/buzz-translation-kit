# File formats

Worked out from the PAL discs of the two games here. Other Buzz! titles may differ.

## Disc
ISO 9660. `.PAK` files are zip archives with stored (uncompressed) entries. The
game streams from fixed sectors, so files must keep their positions. Both discs
have a run of unused zero sectors where a grown PAK can be moved
(`toolkit/iso.py` reads and rewrites directory records).

## String tables
`.hdr`
- u16 BE `0x00FF`
- u32 BE string count
- u32 BE total symbols (characters plus one terminator per string)
- records of u16 LE character code + u32 BE frequency, ascending by (frequency, code)
- u16 BE `0x00FE`

`.hst`: each string Huffman coded on its own, ended by symbol `0xFEFE`, padded
to a byte boundary, MSB first. The tree is the classic two-smallest merge in
`.hdr` order; the first node popped takes bit 0.

`.str` (where present): UTF-16LE with BOM, CRLF separated.

`.ndx`: `<signed 32-bit hash> <1-based index>` lines. Keys do not change when
translating.

Implementation: `toolkit/relentless.py`.

## Fonts (`Font_EUR.rp2`, in `MITEVIRW.PAK`)
RenderWare texture dictionary followed by five named fonts, each bound to one
atlas: `Default`, `GeneralLarge`, `ExtraLarge`, `RoundInstructionsSmall`,
`RoundInstructionsLarge`.

- Font data starts at signature `2d 00 02 1c 01 00 00 01`; declared chunk sizes
  are not reliable.
- Glyph metrics are unaligned 21-byte records: `f32 u0, v0, u1, v1, aspect; u8`.
- PSMT8 atlases use the standard PS2 swizzle. PSMT4 uses the same pattern on
  nibbles, low nibble first.
- 256-entry palettes are tiled: in each block of 32, entries 8-15 and 16-23 swap.
  Alpha runs 0..128.
- `RoundInstructionsLarge` can only address U+00A1..U+00DF.

- A glyph drawn into the slot of a wider letter needs its `u1` and `aspect` reduced, or a gap shows
  after it in running text. Clear the pixels between the new and the old width, or the edge of the old
  letter shows as a thin line beside the new one.

Implementation: `toolkit/rwfont.py`, `toolkit/fontmap.py`, `toolkit/patch_font.py`.

## Speech (`*SPEAK.PAK`, `.vgp` clips)
Seen on the two discs here. PS-ADPCM, mono, 22,050 Hz, no file header.

- Blocks of 2336 bytes: 2304 bytes of 16-byte ADPCM frames (flag byte 0), then 16 little-endian
  int16: the last decoded sample before this block, the one before it, 12 zeros, the number of valid
  samples if this is the last block (else 0), and 278. A player that treats those 32 bytes as audio
  produces a click every block.
- The archive is a stored zip. Every clip's data starts on a sector boundary, and the padding comes
  **before** the local header, whose extra field is empty. The game reads at header offset + 30 + name
  length: padding through the local extra field (the usual alignment trick) gives loud noise in game.
- A packer should rebuild the retail archive byte for byte when nothing is replaced.
- A grown archive can be moved into free sectors by changing its directory record only (confirmed in
  game on the Schools Quiz).

Implementation: `toolkit/vgp.py`.
