"""RenderWare PS2 font reader/writer for Buzz!'s Font_EUR.rp2 / Font_RUS.rp2.

Each TextureNative holds an 8bpp or 4bpp GS-swizzled atlas:
    raster Struct -> [ info Struct (64B) ][ data Struct ]
    data = 80B DMA/GIF header + pixels, then 80B header + palette
Pixel counts come from info[12] (pixel block incl. header) and info[13] (palette
block incl. header); the palette itself starts 80 bytes into its block.
256-entry palettes are GS-tiled: within each block of 32, entries 8..15 and
16..23 are swapped.  Alpha is 0..128, not 0..255.
"""
import struct
import numpy as np

def unswizzle8(data, w, h):
    y, x = np.meshgrid(np.arange(h), np.arange(w), indexing='ij')
    block = (y & ~0xF) * w + (x & ~0xF) * 2
    swap  = (((y + 2) >> 2) & 1) * 4
    ypos  = ((((y & ~3) >> 1) + (y & 1)) & 7)
    col   = ypos * w * 2 + ((x + swap) & 7) * 4
    bsel  = ((y >> 1) & 1) + ((x >> 2) & 2)
    src = (block + col + bsel).ravel()
    out = np.zeros(w * h, dtype=np.uint8)
    out[(y * w + x).ravel()] = np.asarray(data, dtype=np.uint8)[src]
    return out.reshape(h, w), src            # src = linear->swizzled index map

def untile_palette(p):
    q = p.copy()
    for i in range(0, len(p), 32):
        q[i+8:i+16], q[i+16:i+24] = p[i+16:i+24].copy(), p[i+8:i+16].copy()
    return q

class Texture:
    def __init__(self, blob, base):
        self.base = base
        t, sz, _ = struct.unpack('<3I', blob[base:base+12])
        off, end = base + 12, base + 12 + sz
        self.name = None; raster = None
        while off < end:
            ct, cs, _ = struct.unpack('<3I', blob[off:off+12])
            if ct == 2 and self.name is None:
                self.name = blob[off+12:off+12+cs].split(b'\x00')[0].decode()
            if ct == 1 and cs > 64: raster = off + 12
            off += 12 + cs
        self.info = struct.unpack('<16I', blob[raster+12:raster+12+64])
        self.w, self.h, self.depth = self.info[0], self.info[1], self.info[2]
        data = raster + 12 + 64 + 12
        self.pix_off = data + 80
        self.pix_len = self.info[12] - 80
        self.pal_off = data + self.info[12] + 80
        self.pal_len = 64 if self.depth == 4 else 1024

    def palette(self, blob):
        n = self.pal_len // 4
        p = np.frombuffer(blob[self.pal_off:self.pal_off+self.pal_len],
                          dtype=np.uint8).reshape(n, 4).copy()
        if n == 256: p = untile_palette(p)
        p = p.astype(np.uint16)
        p[:, 3] = np.clip(p[:, 3] * 255 // 128, 0, 255)
        return p.astype(np.uint8)

    def indices(self, blob):
        """-> (h,w) uint8 palette indices, plus what's needed to write back."""
        raw = np.frombuffer(blob[self.pix_off:self.pix_off+self.pix_len], dtype=np.uint8)
        if self.depth == 8:
            img, src = unswizzle8(raw, self.w, self.h)
            return img, ('8', src)
        # PSMT4 uses the *same* swizzle pattern as PSMT8 but the unit is a
        # nibble, not a byte: expand low-nibble-first, unswizzle at full width.
        n = np.empty(raw.size * 2, dtype=np.uint8)
        n[0::2] = raw & 0x0F
        n[1::2] = raw >> 4
        img, src = unswizzle8(n, self.w, self.h)
        return img, ('4', src)

    def pack(self, img, mode):
        """Inverse of indices(): (h,w) indices -> swizzled bytes."""
        kind, src = mode
        lin = img.reshape(-1)
        out = np.zeros(lin.size, dtype=np.uint8)
        out[src] = lin
        if kind == '8':
            return out.tobytes()
        return ((out[1::2] << 4) | (out[0::2] & 0x0F)).astype(np.uint8).tobytes()

    def rgba(self, blob):
        img, _ = self.indices(blob)
        return self.palette(blob)[img]

def textures(blob):
    """Locate every TextureNative (0x15) inside the leading TextureDictionary."""
    t, sz, _ = struct.unpack('<3I', blob[0:12])
    off, end, out = 12, 12 + sz, []
    while off < end:
        ct, cs, _ = struct.unpack('<3I', blob[off:off+12])
        if ct == 0x15: out.append(Texture(blob, off))
        off += 12 + cs
    return out
