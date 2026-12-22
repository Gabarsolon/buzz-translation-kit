"""Relentless Software (Buzz!) Huffman string-table codec.

Format (all verified byte-exact against the retail SCES-54941 disc):

  .hdr   u16 BE  0x00FF          marker
         u32 BE  stringCount
         u32 BE  totalSymbols    (content chars + one terminator per string)
         N x  {  u16 LE  charcode ; u32 BE  frequency  }   ascending by (freq, ...)
         u16 BE  0x00FE          end marker

  .hst   Each string Huffman-coded independently, terminated by symbol 0xFEFE,
         then padded with zero bits to a byte boundary. Strings stored in .str order.
         Bit order MSB-first. Tree = classic two-smallest merge over the .hdr order;
         first-popped subtree takes bit 0.

  .str   UTF-16LE + BOM, CRLF-separated, trailing CRLF.
  .ndx   UTF-8 + BOM, "<signed32 hash> <1-based index>" CRLF lines. Untouched by
         translation: keys stay the same, only values change.
"""
import struct, heapq

TERM = 0xFEFE

def parse_hdr(data):
    n_str = struct.unpack('>I', data[2:6])[0]
    n_sym = struct.unpack('>I', data[6:10])[0]
    recs, off = [], 10
    while off + 6 <= len(data) - 2:
        c = struct.unpack('<H', data[off:off+2])[0]
        f = struct.unpack('>I', data[off+2:off+6])[0]
        recs.append((c, f)); off += 6
    return n_str, n_sym, recs

def build_hdr(strings):
    """strings: list[str] -> .hdr bytes"""
    from collections import Counter
    cnt = Counter()
    for s in strings:
        cnt.update(s); cnt[chr(TERM)] += 1
    recs = sorted(((ord(c), f) for c, f in cnt.items()), key=lambda t: (t[1], t[0]))
    out = struct.pack('>H', 0x00FF) + struct.pack('>I', len(strings)) \
        + struct.pack('>I', sum(f for _, f in recs))
    for c, f in recs:
        out += struct.pack('<H', c) + struct.pack('>I', f)
    return out + struct.pack('>H', 0x00FE)

def _tree(recs):
    heap = [(f, i, ('L', c)) for i, (c, f) in enumerate(recs)]
    heapq.heapify(heap); k = len(recs)
    while len(heap) > 1:
        f1, _, n1 = heapq.heappop(heap)
        f2, _, n2 = heapq.heappop(heap)
        heapq.heappush(heap, (f1 + f2, k, ('I', n1, n2))); k += 1
    return heap[0][2]

def codebook(recs):
    """-> {charcode: bitstring}"""
    out = {}
    def walk(n, pre):
        if n[0] == 'L': out[n[1]] = pre or '0'
        else: walk(n[1], pre + '0'); walk(n[2], pre + '1')
    walk(_tree(recs), '')
    return out

def encode_hst(strings, recs):
    cb = codebook(recs)
    buf = bytearray()
    for s in strings:
        bits = ''.join(cb[ord(ch)] for ch in s) + cb[TERM]
        bits += '0' * (-len(bits) % 8)
        buf.extend(int(bits[i:i+8], 2) for i in range(0, len(bits), 8))
    return bytes(buf)

def decode_hst(data, recs, n_str):
    cb = codebook(recs); dec = {v: k for k, v in cb.items()}
    out, pos = [], 0
    for _ in range(n_str):
        cur, s = '', []
        while True:
            byte = data[pos // 8]
            bit = (byte >> (7 - (pos % 8))) & 1
            pos += 1; cur += str(bit)
            if cur in dec:
                if dec[cur] == TERM: break
                s.append(chr(dec[cur])); cur = ''
        pos = (pos + 7) // 8 * 8          # re-align to byte boundary
        out.append(''.join(s))
    return out

def read_str(data):
    txt = data.decode('utf-16-le').lstrip('﻿')
    lines = txt.split('\r\n')
    if lines and lines[-1] == '': lines = lines[:-1]
    return lines

def write_str(strings):
    return ('﻿' + ''.join(s + '\r\n' for s in strings)).encode('utf-16-le')
