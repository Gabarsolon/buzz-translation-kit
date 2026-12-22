"""Decode every Relentless string table on a Buzz! PS2 disc into one JSON file.

    python dump_strings.py game.iso strings.json

Walks every .PAK (a stored zip), and .pkg zips nested inside them, and decodes
each .hdr/.hst pair. Keys are "PAK!path!inside". The output contains the game's
own text: keep it local, never commit it.
"""
import io, json, sys, zipfile

import iso
import relentless as R


def walk(blob, prefix, out):
    z = zipfile.ZipFile(io.BytesIO(blob))
    names = set(z.namelist())
    for n in z.namelist():
        if n.lower().endswith('.pkg'):
            walk(z.read(n), prefix + '!' + n, out)
        elif n.lower().endswith('.hdr') and n[:-4] + '.hst' in names:
            try:
                count, _, recs = R.parse_hdr(z.read(n))
                out[prefix + '!' + n[:-4]] = R.decode_hst(z.read(n[:-4] + '.hst'), recs, count)
            except Exception as e:                      # not a string table
                print('skipped %s!%s: %r' % (prefix, n, e), file=sys.stderr)


def main(path, out_path):
    disc = iso.Iso(path)
    out = {}
    for e in disc.entries():
        name = e.name.split(';')[0]
        if not e.is_dir and name.upper().endswith('.PAK'):
            blob = disc.read(e.lba, e.size)
            if blob[:2] == b'PK':
                walk(blob, name.lstrip('/'), out)
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('%d tables, %d strings' % (len(out), sum(map(len, out.values()))))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
