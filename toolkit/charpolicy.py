# -*- coding: utf-8 -*-
"""Character policy: how Romanian text is encoded for the PS2 font.

Font_EUR.rp2 has no A-breve, S-comma or T-comma, and its largest face
(RoundInstructionsLarge / UnivB26) can only address U+00A1..U+00DF, so those
codepoints could never be added to its table.  Instead patch_font.py repaints
three Latin-1 glyphs that Romanian never needs, and the text is encoded onto
them.  All five codepoints below are confirmed present in all five faces.

    A-breve   -> U+00C3  A-tilde
    S-comma   -> U+00C7  C-cedilla
    T-comma   -> U+00DD  Y-acute
    A-circ    -> U+00C2  unchanged, real glyph
    I-circ    -> U+00CE  unchanged, real glyph

Cost: A-tilde, C-cedilla and Y-acute no longer render correctly. They appear
only in the other-language strings PRLTEXT keeps for non-Romanian console
settings, which this build does not target.
"""
ENCODE = {
    'Ă': 'Ã', 'ă': 'Ã',
    'Ș': 'Ç', 'ș': 'Ç', 'Ş': 'Ç', 'ş': 'Ç',
    'Ț': 'Ý', 'ț': 'Ý', 'Ţ': 'Ý', 'ţ': 'Ý',
    'â': 'Â', 'î': 'Î',
}

# Added on top of the retail charmaps: the donors plus I-circumflex, which the
# retail GBR text never uses but every face provides.
EXTRA_ALLOWED = {'Ã', 'Ç', 'Ý', 'Â', 'Î'}

def allowed_set(*charmap_paths):
    s = set()
    for p in charmap_paths:
        s |= set(open(p, 'rb').read().decode('utf-16-le').lstrip('﻿'))
    return s | EXTRA_ALLOWED

def fold(text):
    """Uppercase (the retail UI is all-caps and the font has no lowercase),
    then map Romanian diacritics onto the donor codepoints."""
    return ''.join(ENCODE.get(c, c) for c in text.upper())

# The donor codepoints as they appear in foreign words (FRANCAISE, SAO PAULO):
# they would now draw as S-comma / A-breve / T-comma, so source text drops the
# accent instead.  Apply to authored text only, never to folded text.
_DONORS = str.maketrans({'Ç': 'C', 'ç': 'c', 'Ã': 'A', 'ã': 'a', 'Ý': 'Y', 'ý': 'y'})

def plain(text):
    return text.translate(_DONORS)

def display(text):
    """Inverse of fold(), for logging: donor codepoints back to Romanian."""
    back = {'Ã': 'Ă', 'Ç': 'Ș', 'Ý': 'Ț'}
    return ''.join(back.get(c, c) for c in text)
