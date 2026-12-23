"""Buzz! speech clips (.vgp) and speech archives: decode, encode, repack. See docs/file-formats.md."""
import struct
import zipfile
import zlib

import numpy as np
from numba import njit

K = np.array([(0, 0), (60, 0), (115, -52), (98, -55), (122, -60)], dtype=np.int64)


def decode(b):
    """Clip bytes -> int16 samples (the last block is returned whole)."""
    a = c = 0
    out = []
    for o in range(0, len(b) - 15, 16):
        if o % 2336 >= 2304:  # 32 service bytes after every 2304 bytes of audio
            continue
        sh, f = b[o] & 15, min(b[o] >> 4, 4)
        k0, k1 = (int(v) for v in K[f])
        for byte in b[o + 2:o + 16]:
            for n in (byte & 15, byte >> 4):
                s = n << 12
                if s >= 32768:
                    s -= 65536
                s = (s >> sh) + ((a * k0 + c * k1 + 32) >> 6)
                s = 32767 if s > 32767 else -32768 if s < -32768 else s
                c, a = a, s
                out.append(s)
    return np.array(out, dtype=np.int16)


@njit(cache=False)
def encode_samples(x, K):
    """x: int16 samples, length a multiple of 4032. Returns ADPCM bytes and decoder history per block."""
    frames = len(x) // 28
    out = np.zeros(frames * 16, dtype=np.uint8)
    hist = np.zeros((len(x) // 4032, 2), dtype=np.int16)
    s1 = 0
    s2 = 0
    nib = np.zeros(28, dtype=np.int64)
    best_nib = np.zeros(28, dtype=np.int64)
    for f in range(frames):
        if f % 144 == 0:
            hist[f // 144, 0] = s1
            hist[f // 144, 1] = s2
        best_err = 1e30
        best_f = best_sh = best_s1 = best_s2 = 0
        for flt in range(5):
            k0 = K[flt, 0]
            k1 = K[flt, 1]
            # smallest step that still covers the largest prediction residual
            p1 = int(x[f * 28 - 1]) if f else 0
            p2 = int(x[f * 28 - 2]) if f else 0
            peak = 0
            for i in range(28):
                v = int(x[f * 28 + i])
                r = v - ((p1 * k0 + p2 * k1 + 32) >> 6)
                peak = max(peak, abs(r))
                p2 = p1
                p1 = v
            sh = 12
            while sh > 0 and (7 << (12 - sh)) < peak:
                sh -= 1
            for shift in range(max(sh - 1, 0), min(sh + 1, 12) + 1):
                a = s1
                c = s2
                err = 0.0
                step = 1 << (12 - shift)
                for i in range(28):
                    v = int(x[f * 28 + i])
                    pred = (a * k0 + c * k1 + 32) >> 6
                    q = int(np.floor((v - pred) / step + 0.5))
                    q = min(max(q, -8), 7)
                    s = ((q << 12) >> shift) + pred
                    s = min(max(s, -32768), 32767)
                    err += float(v - s) * float(v - s)
                    nib[i] = q & 15
                    c = a
                    a = s
                    if err >= best_err:
                        break
                if err < best_err:
                    best_err = err
                    best_f = flt
                    best_sh = shift
                    best_s1 = a
                    best_s2 = c
                    best_nib[:] = nib[:]
        o = f * 16
        out[o] = (best_f << 4) | best_sh
        for i in range(14):
            out[o + 2 + i] = best_nib[2 * i] | (best_nib[2 * i + 1] << 4)
        s1 = best_s1
        s2 = best_s2
    return out, hist


def to_vgp(x):
    """int16 mono 22,050 Hz -> the game's clip format."""
    n = len(x)
    blocks = max(1, (n + 4031) // 4032)
    padded = np.zeros(blocks * 4032, dtype=np.int16)
    padded[:n] = x
    data, hist = encode_samples(padded, K)
    out = bytearray()
    for b in range(blocks):
        valid = n - b * 4032 if b == blocks - 1 else 0
        out += data[b * 2304:(b + 1) * 2304].tobytes()
        out += struct.pack('<16h', int(hist[b, 0]), int(hist[b, 1]), *([0] * 12), valid, 278)
    return bytes(out)


def build_archive(source, path, replacements):
    """Rewrite a speech archive with the retail layout. replacements: {entry name: clip bytes}.

    With no replacements the output is byte for byte the source. Returns how many clips were replaced.
    """
    src = zipfile.ZipFile(source)
    central, new = [], 0
    with open(path, 'wb') as out:
        for info in src.infolist():
            data = replacements.get(info.filename)
            if data is None:
                data = src.read(info)
            else:
                new += 1
            name = info.filename.encode('ascii')
            crc = zlib.crc32(data)
            # As the retail disc does it: the padding goes BEFORE the local header and the header has no extra
            # field. The game finds the data at header offset + 30 + name length.
            out.write(bytes(-(out.tell() + 30 + len(name)) % 2048))
            offset = out.tell()
            date = (info.date_time[0] - 1980) << 9 | info.date_time[1] << 5 | info.date_time[2]
            time = info.date_time[3] << 11 | info.date_time[4] << 5 | info.date_time[5] // 2
            out.write(struct.pack('<IHHHHHIIIHH', 0x04034b50, 20, 0, 0, time, date, crc, len(data), len(data),
                                  len(name), 0) + name + data)
            central.append(struct.pack('<IHHHHHHIIIHHHHHII', 0x02014b50, 20, 20, 0, 0, time, date, crc,
                                       len(data), len(data), len(name), 0, 0, 0, info.internal_attr, info.external_attr,
                                       offset) + name)
        # the retail archive leaves the same run of zeros between the last clip and the central directory
        last = src.infolist()[-1]
        out.write(bytes(src.start_dir - (last.header_offset + 30 + len(last.filename) + last.file_size)))
        start = out.tell()
        out.write(b''.join(central))
        size = out.tell() - start
        out.write(struct.pack('<IHHHHIIH', 0x06054b50, 0, 0, len(central), len(central), size, start, 0))
    return new
