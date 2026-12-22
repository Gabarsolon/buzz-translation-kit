"""Make a .bzp delta between an original disc image and its translated build.

    python make_patch.py original.iso translated.iso out.bzp --game "Name" --serial SCES-00000

The delta holds copy instructions that reuse bytes of the user's own image plus
the bytes that are actually new, so it carries no usable game data by itself.
"""
import argparse, hashlib, json, lzma, os, struct, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'toolkit'))
import iso

SECTOR, BLOCK, STEP, CHUNK = 2048, 32, 16, 1 << 20


def changed_regions(a, b):
    """Sector-aligned (offset, length) runs where the two images differ."""
    out = []
    with open(a, 'rb') as fa, open(b, 'rb') as fb:
        base = 0
        while True:
            x, y = fa.read(CHUNK), fb.read(CHUNK)
            if not x:
                break
            if x != y:
                for o in range(0, len(x), SECTOR):
                    if x[o:o+SECTOR] != y[o:o+SECTOR]:
                        at = base + o
                        if out and out[-1][0] + out[-1][1] == at:
                            out[-1][1] += SECTOR
                        else:
                            out.append([at, SECTOR])
            base += len(x)
    return out


def source_extents(a, b):
    """Retail extents of every file whose size, place or contents changed."""
    ia, ib = iso.Iso(a), iso.Iso(b)
    new = {e.name: e for e in ib.entries() if not e.is_dir}
    out = []
    for e in ia.entries():
        if e.is_dir or not e.name.upper().split(';')[0].endswith('.PAK'):
            continue
        n = new[e.name]
        if (n.lba, n.size) != (e.lba, e.size) or ia.read(e.lba, e.size) != ib.read(n.lba, n.size):
            out.append([e.lba * SECTOR, e.size])
    ia.close(); ib.close()
    return out


def merge(ranges):
    out = []
    for o, n in sorted(ranges):
        if out and o <= out[-1][0] + out[-1][1]:
            out[-1][1] = max(out[-1][1], o + n - out[-1][0])
        else:
            out.append([o, n])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('original'); ap.add_argument('translated'); ap.add_argument('out')
    ap.add_argument('--game', required=True); ap.add_argument('--serial', required=True)
    a = ap.parse_args()
    assert os.path.getsize(a.original) == os.path.getsize(a.translated), 'image sizes differ'

    regions = changed_regions(a.original, a.translated)
    sources = merge(regions + source_extents(a.original, a.translated))
    src, starts = bytearray(), []
    with open(a.original, 'rb') as f:
        for o, n in sources:
            f.seek(o)
            starts.append((len(src), o))
            src += f.read(n)
    src = bytes(src)
    index = {}
    for i in range(0, len(src) - BLOCK, STEP):
        index.setdefault(src[i:i+BLOCK], i)

    def to_iso(i):
        """Position in `src` -> (image offset, bytes left in that source run)."""
        for k in range(len(starts) - 1, -1, -1):
            if i >= starts[k][0]:
                d = i - starts[k][0]
                return starts[k][1] + d, sources[k][1] - d

    ops, literal_total = bytearray(), 0

    def literal(data):
        nonlocal literal_total
        if data:
            ops.extend(b'D' + struct.pack('<I', len(data)) + data)
            literal_total += len(data)

    with open(a.translated, 'rb') as f:
        for off, length in regions:
            f.seek(off)
            t = f.read(length)
            ops.extend(b'W' + struct.pack('<QI', off, length))
            i = lit = 0
            while i < length:
                j = index.get(t[i:i+BLOCK]) if i + BLOCK <= length else None
                if j is None:
                    i += 1
                    continue
                at, room = to_iso(j)
                n = BLOCK
                limit = min(room, length - i)
                while n + 256 <= limit and t[i+n:i+n+256] == src[j+n:j+n+256]:
                    n += 256
                while n < limit and t[i+n] == src[j+n]:
                    n += 1
                if n < BLOCK or limit < BLOCK:
                    i += 1
                    continue
                literal(t[lit:i])
                ops.extend(b'C' + struct.pack('<QI', at, n))
                i += n
                lit = i
            literal(t[lit:])

    def digest(path, ranges):
        h = hashlib.sha256()
        with open(path, 'rb') as f:
            for o, n in ranges:
                f.seek(o)
                h.update(f.read(n))
        return h.hexdigest()

    head = json.dumps({
        'game': a.game, 'serial': a.serial, 'size': os.path.getsize(a.original),
        'sources': sources, 'source_sha256': digest(a.original, sources),
        'regions': regions, 'result_sha256': digest(a.translated, regions),
    }).encode()
    with open(a.out, 'wb') as f:
        f.write(b'BZP1' + struct.pack('<I', len(head)) + head + lzma.compress(bytes(ops), preset=9))
    print('%s: %d regions, %.0f KB changed, %.0f KB new data, patch %.0f KB' % (
        os.path.basename(a.out), len(regions), sum(n for _, n in regions) / 1024,
        literal_total / 1024, os.path.getsize(a.out) / 1024))


if __name__ == '__main__':
    main()
