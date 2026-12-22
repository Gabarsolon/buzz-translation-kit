"""Map codepoints -> atlas pixel cells for each named font in a Buzz! .rp2 font.

Font block layout (offsets found by signature, since the 0x199 chunk's declared
size is not trustworthy):
    <0x29 chunk: font name>  <0x199 chunk: font data>  ... <0x110 chunk: texture>
Font data begins with 0x01000001 and continues:
    u32 flags, u32 0, f32 lineHeight, f32 ?, u32 0, u32 numRanges,
    u32 rangeBase, u32 numGlyphs, u32 rangeCount, then u16[rangeCount] glyph ids
A second (ASCII) range table follows, padded with 0xFFFF.
Glyph index N is the Nth ink cell in the atlas, reading left-to-right then
top-to-bottom; blank glyphs (space, NBSP) occupy an index but leave no ink, so a
small constant offset is fitted per font and cross-checked on the A-variants,
which must all share a width.
"""
import struct
import numpy as np

SIG = bytes.fromhex('2d00021c01000001')
FONTS = [('Default', 'SynBol15.png'), ('GeneralLarge', 'SynBol18.png'),
         ('ExtraLarge', 'SynBla26.png'), ('RoundInstructionsSmall', 'UnivB14.png'),
         ('RoundInstructionsLarge', 'UnivB26.png')]

def font_header(blob, name):
    no = blob.find(name.encode() + b'\x00')
    p  = blob.find(SIG, no)
    data = p + 4
    a = struct.unpack('<9I', blob[data:data+36])
    return dict(name=name, data=data, line_height=struct.unpack('<f', blob[data+8:data+12])[0],
                base=a[6], num_glyphs=a[7], count=a[8], table=data+36)

def high_glyph(blob, hdr, cp):
    i = cp - hdr['base']
    if not (0 <= i < hdr['count']): return 0xFFFF
    o = hdr['table'] + 2*i
    return struct.unpack('<H', blob[o:o+2])[0]

def ascii_table(blob, hdr):
    """Second range (base U+0020). It begins at the first non-0xFFFF entry after
    the high table's padding; validated by requiring A-Z to map to consecutive
    glyph ids, since some fonts start the table with sparse entries."""
    start = hdr['table'] + 2*hdr['count']
    end = min(start + 4096, len(blob) - 2)
    for o in range(start, end, 2):
        if struct.unpack('<H', blob[o:o+2])[0] == 0xFFFF: continue
        az = [struct.unpack('<H', blob[o+2*(c-0x20):o+2*(c-0x20)+2])[0]
              for c in range(0x41, 0x5B) if o+2*(c-0x20)+2 <= len(blob)]
        if len(az) == 26 and all(b == a+1 for a, b in zip(az, az[1:])) and max(az) < 4096:
            return o
    return None

def ascii_glyph(blob, hdr, cp, base=0x20):
    o = ascii_table(blob, hdr)
    if o is None: return 0xFFFF
    i = cp - base
    if i < 0: return 0xFFFF
    return struct.unpack('<H', blob[o+2*i:o+2*i+2])[0]

def glyph_of(blob, hdr, cp):
    return high_glyph(blob, hdr, cp) if cp >= 0xA0 else ascii_glyph(blob, hdr, cp)

def cells(tex, blob, gap=1):
    """Ink cells in reading order. `gap` merges runs separated by <= gap blanks."""
    img, _ = tex.indices(blob)
    A = tex.palette(blob)[:, 3][img]
    ink_rows = A.max(axis=1) > 0
    bands, s = [], None
    for y, v in enumerate(ink_rows):
        if v and s is None: s = y
        if not v and s is not None: bands.append((s, y)); s = None
    if s is not None: bands.append((s, len(ink_rows)))
    out = []
    for y0, y1 in bands:
        cm = A[y0:y1].max(axis=0) > 0
        runs, x = [], None
        for i, v in enumerate(cm):
            if v and x is None: x = i
            if not v and x is not None: runs.append([x, i]); x = None
        if x is not None: runs.append([x, len(cm)])
        merged = []
        for r in runs:
            if merged and r[0] - merged[-1][1] <= gap: merged[-1][1] = r[1]
            else: merged.append(r)
        out += [(a, y0, b, y1) for a, b in merged]
    return out

def fit_offset(blob, hdr, cl):
    """Offset between glyph index and cell position, validated on A-variants."""
    ids = [glyph_of(blob, hdr, c) for c in (0xC2, 0xC3, 0xC4, 0xC5)]
    if any(v == 0xFFFF for v in ids): return None
    for off in range(0, 5):
        ws = [cl[i-off][2]-cl[i-off][0] for i in ids if 0 <= i-off < len(cl)]
        if len(ws) == 4 and max(ws) - min(ws) <= 1: return off
    return None

def resolve(blob, textures):
    """-> {font_name: (hdr, texture, cells, offset, gap)}"""
    out = {}
    for name, tex in FONTS:
        hdr = font_header(blob, name)
        t = textures[tex]
        for gap in (1, 2, 3, 0):
            cl = cells(t, blob, gap)
            off = fit_offset(blob, hdr, cl)
            if off is not None:
                out[name] = (hdr, t, cl, off, gap); break
        else:
            out[name] = (hdr, t, cells(t, blob, 1), None, 1)
    return out

def box(entry, blob, cp):
    hdr, tex, cl, off, gap = entry
    g = glyph_of(blob, hdr, cp)
    if g == 0xFFFF or off is None: return None
    i = g - off
    return cl[i] if 0 <= i < len(cl) else None

# ---- metrics -------------------------------------------------------------
# One record per glyph, 21 bytes, UNALIGNED: f32 u0,v0,u1,v1,aspect + u8.
# (Only every 4th record lands on a 4-byte boundary, which is why a naive
#  aligned scan appears to show an 84-byte stride.)
METRIC_STRIDE = 21

def metrics_base(blob, hdr, region_end, w=256, h=256):
    """First glyph record after the codepoint tables."""
    start = hdr['table'] + 2*hdr['count']
    for o in range(start, min(region_end, len(blob)-20), 4):
        try: u0, v0, u1, v1, a = struct.unpack('<5f', blob[o:o+20])
        except struct.error: break
        if not (0 <= u0 < u1 <= 1.0 and 0 <= v0 < v1 <= 1.0): continue
        vals = [u0*w-0.5, v0*h-0.5, u1*w-0.5, v1*h-0.5]
        if all(abs(v-round(v)) < 0.02 for v in vals) and (u1-u0)*w >= 2 and (v1-v0)*h >= 8:
            return o
    return None

def metric_box(blob, base, g, w, h):
    o = base + METRIC_STRIDE*g
    u0, v0, u1, v1, a = struct.unpack('<5f', blob[o:o+20])
    return (round(u0*w-0.5), round(v0*h-0.5), round(u1*w-0.5), round(v1*h-0.5))
