"""Read the files of a PS3 game, either a disc ISO or an extracted game folder.

ISO: ISO 9660 with a Joliet tree (whose names keep their case, as the game expects them).
Large files are stored as several extents. Sector 0 holds the disc's region table: sectors
outside the listed plain regions are AES-128-CBC encrypted on a Redump image (key = the disc
key, IV = the sector number big endian); a decrypted image keeps the table but its data is
plain, which is told apart by the first sector of a known file (EBOOT.BIN starts "SCE\\0").
"""
import os
import struct

SECTOR = 2048


class Iso:
    def __init__(self, path, key=None):
        self.f = open(path, 'rb')
        hdr = self._raw(0, 1)
        n = struct.unpack_from('>I', hdr, 0)[0]
        self.plain = [struct.unpack_from('>II', hdr, 8 + 8 * i) for i in range(n)]
        self.key = None
        self.files = {}          # lower-case path -> (path, size, [(lba, size)])
        svd = self._raw(17, 1)
        if not (svd[0] == 2 and svd[1:6] == b'CD001' and svd[88:91] in (b'%/@', b'%/C', b'%/E')):
            raise ValueError('no Joliet tree')
        root = svd[156:190]
        self._walk(struct.unpack_from('<I', root, 2)[0], struct.unpack_from('<I', root, 10)[0], '')
        self.encrypted = not self.read_head('PS3_GAME/USRDIR/EBOOT.BIN', 4) == b'SCE\0'
        if self.encrypted:
            if key is None:
                raise KeyError('encrypted image: the disc key is needed')
            from Crypto.Cipher import AES
            self.key, self._aes = key, AES
            if self.read_head('PS3_GAME/USRDIR/EBOOT.BIN', 4) != b'SCE\0':
                raise ValueError('wrong disc key')

    def _raw(self, lba, n):
        self.f.seek(lba * SECTOR)
        return self.f.read(n * SECTOR)

    def _is_plain(self, lba):
        return any(s <= lba <= e for s, e in self.plain)

    def sectors(self, lba, n):
        b = self._raw(lba, n)
        if self.key is None:
            return b
        out = bytearray(b)
        for k in range(n):
            s = lba + k
            if not self._is_plain(s):
                c = self._aes.new(self.key, self._aes.MODE_CBC, s.to_bytes(16, 'big'))
                out[k * SECTOR:(k + 1) * SECTOR] = c.decrypt(bytes(out[k * SECTOR:(k + 1) * SECTOR]))
        return bytes(out)

    def _walk(self, lba, size, path):
        data = self._raw(lba, (size + SECTOR - 1) // SECTOR)
        i = 0
        while i < size:
            ln = data[i]
            if ln == 0:
                i = (i // SECTOR + 1) * SECTOR
                continue
            rec = data[i:i + ln]
            i += ln
            elba, esz = struct.unpack_from('<I', rec, 2)[0], struct.unpack_from('<I', rec, 10)[0]
            flags, nl = rec[25], rec[32]
            name = rec[33:33 + nl]
            if name in (b'\0', b'\1'):
                continue
            p = (path + '/' if path else '') + name.decode('utf-16-be').split(';')[0]
            if flags & 2:
                self._walk(elba, esz, p)
            else:
                e = self.files.setdefault(p.lower(), [p, 0, []])
                e[1] += esz
                e[2].append((elba, esz))

    def list(self):
        return [(p, sz) for p, sz, _ in self.files.values()]

    def read_head(self, path, n):
        p, sz, ext = self.files[path.lower()]
        return self.sectors(ext[0][0], 1)[:n]

    def read_at(self, path, off, n):
        """n bytes of the file from offset off (fewer at its end)."""
        p, sz, ext = self.files[path.lower()]
        out = []
        base = 0
        for lba, esz in ext:
            if n <= 0:
                break
            if off < base + esz:
                o = off - base
                k = min(n, esz - o)
                s0 = o // SECTOR
                cnt = (o + k + SECTOR - 1) // SECTOR - s0
                b = self.sectors(lba + s0, cnt)
                out.append(b[o - s0 * SECTOR:o - s0 * SECTOR + k])
                off += k
                n -= k
            base += esz
        return b''.join(out)

    def open(self, path, chunk=1 << 22):
        """Iterator over the file's bytes."""
        p, sz, ext = self.files[path.lower()]
        per = chunk // SECTOR
        for lba, esz in ext:
            left = esz
            while left > 0:
                n = min(per, (left + SECTOR - 1) // SECTOR)
                b = self.sectors(lba, n)[:min(left, n * SECTOR)]
                yield b
                lba += n
                left -= len(b)


class Folder:
    def __init__(self, root):
        if not os.path.isdir(os.path.join(root, 'PS3_GAME')):
            raise ValueError('no PS3_GAME folder')
        self.root = root
        self.files = {}
        for dp, dn, fn in os.walk(root):
            for f in fn:
                full = os.path.join(dp, f)
                rel = os.path.relpath(full, root).replace(os.sep, '/')
                self.files[rel.lower()] = [rel, os.path.getsize(full), full]

    def list(self):
        return [(p, sz) for p, sz, _ in self.files.values()]

    def read_at(self, path, off, n):
        with open(self.files[path.lower()][2], 'rb') as f:
            f.seek(off)
            return f.read(n)

    def open(self, path, chunk=1 << 22):
        with open(self.files[path.lower()][2], 'rb') as f:
            for b in iter(lambda: f.read(chunk), b''):
                yield b


def source(path, key=None):
    return Folder(path) if os.path.isdir(path) else Iso(path, key)
