"""Minimal ISO 9660 reader/patcher, enough to relocate-or-resize a few files
inside the retail Buzz! image while leaving every other sector untouched."""
import struct

SECTOR = 2048

def _both32(b):  return struct.unpack('<I', b[:4])[0]

class DirRec:
    __slots__ = ('vd', 'rec_off', 'lba', 'size', 'name', 'is_dir')
    def __init__(self, vd, rec_off, lba, size, name, is_dir):
        self.vd, self.rec_off, self.lba, self.size = vd, rec_off, lba, size
        self.name, self.is_dir = name, is_dir
    def __repr__(self):
        return f'<{self.name} lba={self.lba} size={self.size} vd={self.vd}>'

class Iso:
    def __init__(self, path, mode='rb'):
        self.f = open(path, mode)
        self.vds = []                     # (type, lba_of_descriptor, root_lba, root_size, joliet)
        for i in range(16, 40):
            self.f.seek(i * SECTOR); s = self.f.read(SECTOR)
            if s[1:6] != b'CD001': break
            t = s[0]
            if t == 255: break
            if t in (1, 2):
                joliet = (t == 2 and s[88:91] in (b'%/@', b'%/C', b'%/E'))
                root = s[156:190]
                self.vds.append((t, i, _both32(root[2:10]), _both32(root[10:18]), joliet))

    def read(self, lba, n):
        self.f.seek(lba * SECTOR); return self.f.read(n)

    def _walk(self, vdi, lba, size, prefix, joliet, out):
        data = self.read(lba, size)
        off = 0
        while off < len(data):
            ln = data[off]
            if ln == 0:
                off = (off // SECTOR + 1) * SECTOR
                if off >= len(data): break
                continue
            rec = data[off:off+ln]
            ext_lba = _both32(rec[2:10]); ext_len = _both32(rec[10:18])
            flags = rec[25]; nlen = rec[32]; raw = rec[33:33+nlen]
            if nlen == 1 and raw in (b'\x00', b'\x01'):
                name = None
            else:
                name = raw.decode('utf-16-be' if joliet else 'ascii', 'replace')
            if name is not None:
                full = prefix + '/' + name
                is_dir = bool(flags & 2)
                out.append(DirRec(vdi, lba*SECTOR+off, ext_lba, ext_len, full, is_dir))
                if is_dir:
                    self._walk(vdi, ext_lba, ext_len, full, joliet, out)
            off += ln
        return out

    def entries(self):
        out = []
        for i, (t, vdlba, rlba, rsize, jol) in enumerate(self.vds):
            self._walk(i, rlba, rsize, '', jol, out)
        return out

    def find(self, name):
        """All directory records (across every volume descriptor) for a file."""
        key = name.upper().lstrip('/')
        return [e for e in self.entries()
                if not e.is_dir and e.name.upper().lstrip('/').split(';')[0].endswith(key)]

    def allocation_limit(self, entry, all_entries):
        """Bytes available at entry.lba before the next allocated extent starts."""
        starts = sorted({e.lba for e in all_entries if e.lba > entry.lba})
        nxt = starts[0] if starts else (self.size_sectors())
        return (nxt - entry.lba) * SECTOR

    def size_sectors(self):
        self.f.seek(0, 2); return self.f.tell() // SECTOR

    def write_extent(self, lba, data, pad_to):
        self.f.seek(lba * SECTOR)
        self.f.write(data)
        if pad_to > len(data): self.f.write(b'\x00' * (pad_to - len(data)))

    def set_record(self, rec, lba, size):
        self.f.seek(rec.rec_off + 2)
        self.f.write(struct.pack('<I', lba) + struct.pack('>I', lba))
        self.f.write(struct.pack('<I', size) + struct.pack('>I', size))

    def close(self): self.f.close()
