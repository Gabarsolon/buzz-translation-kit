# -*- coding: utf-8 -*-
"""Repaint Romanian diacritics into Font_EUR.rp2 (see charpolicy.py for the slots used).

    patch_font(original_font_bytes) -> patched bytes of the same length

Pixels change, plus the metric records of the glyphs that had to be narrowed (S-comma, T-comma,
I-circumflex) so that no gap shows after them inside a word.
"""
import struct
import numpy as np
import rwfont, fontmap, rodiacritics as RD


def patch_font(blob):
    blob = bytearray(blob)
    texs = {t.name: t for t in rwfont.textures(bytes(blob))}
    # each font's data region ends where the next font's begins
    starts = []
    for name, _ in fontmap.FONTS:
        starts.append(bytes(blob).find(name.encode() + b'\x00'))
    ends = [s for s in starts[1:]] + [len(blob)]

    for (name, texname), end in zip(fontmap.FONTS, ends):
        b = bytes(blob)
        hdr = fontmap.font_header(b, name)
        t = texs[texname]
        mb = fontmap.metrics_base(b, hdr, end, t.w, t.h)
        if mb is None: sys.exit(f'{name}: could not locate metrics')

        def box(cp):
            g = fontmap.glyph_of(b, hdr, cp)
            if g == 0xFFFF or g >= hdr['num_glyphs']: return None
            return fontmap.metric_box(b, mb, g, t.w, t.h)

        boxes = {'A': box(0x41), 'S': box(0x53), 'T': box(0x54), 'ced': box(0xC7),
                 'Abreve': box(0xC3), 'Scomma': box(0xC7), 'Tcomma': box(0xDD)}
        missing = [k for k, v in boxes.items() if v is None]
        if missing: sys.exit(f'{name}: missing glyph boxes for {missing}')

        # S-comma and T-comma live in the cells of wider letters (C-cedilla, Y-acute): narrow those
        # glyphs to the width of S and T, or a gap shows after them in running text.
        leftovers = []
        for new_key, letter, cp in (('Scomma', 'S', 0xC7), ('Tcomma', 'T', 0xDD)):
            x0, y0, x1, y1 = boxes[new_key]
            width = boxes[letter][2] - boxes[letter][0]
            if width < x1 - x0:
                leftovers.append((x0 + width, y0, x1, y1))
                boxes[new_key] = (x0, y0, x0 + width, y1)
                o = mb + fontmap.METRIC_STRIDE * fontmap.glyph_of(b, hdr, cp)
                u0, v0, u1, v1 = struct.unpack_from('<4f', blob, o)
                u1 -= (x1 - x0 - width) / t.w
                struct.pack_into('<5f', blob, o, u0, v0, u1, v1, (u1 - u0) * t.w / ((v1 - v0) * t.h))

        img, mode = t.indices(b)
        pal = t.palette(b)
        rep = {}
        RD.patch_atlas(img, pal, boxes, rep)
        # wipe the rest of the old wide letter, or its edge shows as a line beside the new one
        for x0, y0, x1, y1 in leftovers:
            img[y0:y1, x0:x1] = 0
        # I-circumflex is a real glyph but its hat makes it much wider than I in the instruction faces,
        # which shows as a gap inside a word: squeeze the hat over a plain I and narrow the glyph.
        i_box, ic_box = box(0x49), box(0xCE)
        x0, y0, x1, y1 = ic_box
        width = i_box[2] - i_box[0]
        if x1 - x0 > width:
            alpha = pal[:, 3]
            plain_i = img[i_box[1]:i_box[3], i_box[0]:i_box[2]].copy()
            top = int(np.flatnonzero((alpha[plain_i] > 0).any(axis=1))[0])
            hat = img[y0:y0 + top, x0:x1].copy()
            cols = np.flatnonzero((alpha[hat] > 0).any(axis=0))
            hat = hat[:, np.round(np.linspace(cols[0], cols[-1], width)).astype(int)]
            plain_i[:top] = np.where(alpha[hat] > 0, hat, plain_i[:top])
            img[y0:y1, x0:x1] = 0
            img[y0:y1, x0:x0 + width] = plain_i
            o = mb + fontmap.METRIC_STRIDE * fontmap.glyph_of(b, hdr, 0xCE)
            u0, v0, u1, v1 = struct.unpack_from('<4f', blob, o)
            u1 -= (x1 - x0 - width) / t.w
            struct.pack_into('<5f', blob, o, u0, v0, u1, v1, (u1 - u0) * t.w / ((v1 - v0) * t.h))

        packed = t.pack(img, mode)
        assert len(packed) == t.pix_len
        blob[t.pix_off:t.pix_off + t.pix_len] = packed
        print(f'  {name:24s} -> {texname:13s} baseline={rep["baseline"]:2d} '
              f'mark_rows={rep["mark_rows"]}')
    return bytes(blob)
