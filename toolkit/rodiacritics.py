# -*- coding: utf-8 -*-
"""Draw Romanian A-breve / S-comma / T-comma into a Buzz! PS2 font atlas.

Three Latin-1 glyphs Romanian never needs are repurposed in every face (see
charpolicy.py for why new codepoints were impossible):

    U+00C3  A-tilde   -> A-breve
    U+00C7  C-cedilla -> S-comma
    U+00DD  Y-acute   -> T-comma

Letter ink is copied from the font's own A / S / T so stroke weight and the
metallic gradient of the Univers faces survive.  The mark below the baseline is
lifted from the face's own C-cedilla, but is re-centred on the target letter's
ink: in C-cedilla it hangs under the right of the bowl, so copying it in place
leaves it visibly off to the right under an S or a T.  Only the breve is
synthesised, quantised against the palette entries the donor's own accent used.
"""
import numpy as np

DONOR = {'Abreve': 0x00C3, 'Scomma': 0x00C7, 'Tcomma': 0x00DD}

def ink_rows(cell, alpha):
    """(first, last) row of `cell` carrying ink, or (None, None)."""
    r = np.flatnonzero((alpha[cell] > 0).max(axis=1))
    return (int(r[0]), int(r[-1])) if r.size else (None, None)

def ink_cols(cell, alpha):
    c = np.flatnonzero((alpha[cell] > 0).max(axis=0))
    return (int(c[0]), int(c[-1])) if c.size else (None, None)

def _quantise(cov, pal, pool):
    """coverage 0..1 -> palette index, chosen from `pool` by nearest alpha."""
    pa = pal[:, 3].astype(np.int32)
    pool = np.asarray(sorted(pool))
    tgt = np.clip((cov * 255).round().astype(np.int32), 0, 255)
    d = np.abs(pa[pool][None, :] - tgt.reshape(-1, 1))
    return pool[d.argmin(axis=1)].reshape(cov.shape).astype(np.uint8)

def _breve(w, h, thick):
    """Anti-aliased breve (shallow U arc) of size w x h, 4x supersampled."""
    S = 4
    ys, xs = np.mgrid[0:h*S, 0:w*S]
    x = (xs + 0.5) / S; y = (ys + 0.5) / S
    r = np.sqrt(((x - w/2.0)/max(w*0.46, .5))**2 + (y/max(h*0.92, .5))**2)
    band = (np.abs(r - 1.0) < (thick / (2.0*max(h*0.92, .5)))) & (y > h*0.15)
    return band.reshape(h, S, w, S).mean(axis=(1, 3))

def patch_atlas(img, pal, boxes, report=None):
    """img: (h,w) palette indices, modified in place.
    boxes: {'A','S','T','ced','Abreve','Scomma','Tcomma': (x0,y0,x1,y1)}"""
    alpha = pal[:, 3]
    def sub(b): x0, y0, x1, y1 = b; return img[y0:y1, x0:x1]

    A, S, T = sub(boxes['A']), sub(boxes['S']), sub(boxes['T'])
    baseline = ink_rows(T, alpha)[1]      # T has a flat bottom
    cap_top  = ink_rows(A, alpha)[0]      # rows above this are free for a mark

    # --- lift the mark out of C-cedilla BEFORE its cell gets overwritten -----
    ced = sub(boxes['ced'])
    rows = [r for r in range(baseline + 1, ced.shape[0]) if (alpha[ced[r]] > 0).any()]
    mark, mark_top = None, None
    if rows:
        strip = ced[rows[0]:rows[-1] + 1]
        c0, c1 = ink_cols(strip, alpha)
        if c0 is not None:
            mark, mark_top = strip[:, c0:c1 + 1].copy(), rows[0]

    def paste_letter(dst_box, src):
        d = sub(dst_box); d[:] = 0
        h = min(d.shape[0], src.shape[0]); w = min(d.shape[1], src.shape[1])
        xo = (d.shape[1] - w)//2; xs = (src.shape[1] - w)//2
        d[:h, xo:xo + w] = src[:h, xs:xs + w]
        return d

    def add_mark(d):
        """Centre the mark under the letter's own ink."""
        if mark is None: return
        c0, c1 = ink_cols(d[:baseline + 1], alpha)
        if c0 is None: return
        x0 = (c0 + c1)//2 - mark.shape[1]//2
        x0 = max(0, min(x0, d.shape[1] - mark.shape[1])) if d.shape[1] >= mark.shape[1] else 0
        region = d[mark_top:mark_top + mark.shape[0], x0:x0 + mark.shape[1]]
        src = mark[:region.shape[0], :region.shape[1]]
        m = src > 0
        region[m] = src[m]

    add_mark(paste_letter(boxes['Scomma'], S))
    add_mark(paste_letter(boxes['Tcomma'], T))

    # --- A-breve: paste A, synthesise the breve in the free rows above -------
    donor_before = sub(boxes['Abreve']).copy()
    dA = paste_letter(boxes['Abreve'], A)
    if cap_top >= 2:
        pool = set(np.unique(donor_before[:cap_top])[1:].tolist()) \
            or set(np.unique(A)[1:].tolist()) or {len(pal) - 1}
        bw = max(3, int(round(dA.shape[1]*0.62)))
        bh = max(2, cap_top - 1)
        cov = _breve(bw, bh, max(1.0, cap_top/2.6))
        q = _quantise(cov, pal, pool); q[cov < 0.06] = 0
        xo = (dA.shape[1] - bw)//2
        top = max(0, cap_top - 1 - bh)
        region = dA[top:top + bh, xo:xo + bw]
        region[q > 0] = q[q > 0]

    if report is not None:
        report.update(baseline=baseline, cap_top=cap_top,
                      mark_rows=rows, mark_w=(0 if mark is None else mark.shape[1]))
    return img
