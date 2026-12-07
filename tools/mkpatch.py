"""Build the patch used by the one-click patchers (patcher/OreImoKoPatcher.exe, the APK).

  python tools/mkpatch.py [--verify]

The patchers turn the original game (decrypted or Redump ISO, or an extracted game folder)
into a patched game folder: every file is copied, PS3_UPDATE is left out, and the files
listed in the patch are rebuilt from the original file and the patch data.

Format (little endian):
  magic b'OIHEKO01', u32 block size, u32 file count
  per file: u16 path length, UTF-8 path (relative to the game folder, e.g.
            PS3_GAME/USRDIR/resource.dat; matched case-insensitively),
            u64 original size, 20B original SHA-1, u64 new size, 20B new SHA-1,
            u32 op count, ops (u8 kind, u32 count, u32 arg):
              kind 0: copy `count` blocks from original block `arg`
              kind 1: take `count` blocks from the data stream
              kind 2: `count` zero blocks
  then one raw-deflate stream with the data blocks of all files, in file order.
The last block of a file may be short; its length follows from the new size.
"""
import hashlib
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ps3disc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(ROOT, 'Ore no Imouto ga Konnani Kawaii Wake ga Nai. Happy End (Japan)',
                    'Ore no Imouto ga Konnani Kawaii Wake ga Nai. Happy End (Japan).iso')
NEW = os.path.join(ROOT, 'build', 'BLJS10238')
OUT = os.path.join(ROOT, 'patcher', 'oihe_ko.patch')
MAGIC = b'OIHEKO01'
B = 2048
SKIP = ('ps3_update/',)          # not needed by a game folder


def sha1_iter(chunks):
    h = hashlib.sha1()
    for b in chunks:
        h.update(b)
    return h.digest()


def blocks(chunks):
    """Re-chunk an iterator of bytes into B-byte blocks (the last may be short)."""
    buf = b''
    for c in chunks:
        buf += c
        n = len(buf) // B * B
        for i in range(0, n, B):
            yield buf[i:i + B]
        buf = buf[n:]
    if buf:
        yield buf


def changed_files(src):
    """[(path, original size)] of the game files the build changed."""
    out = []
    for p, sz in sorted(src.list()):
        if p.lower().startswith(SKIP):
            continue
        new = os.path.join(NEW, p)
        if not os.path.exists(new):
            raise SystemExit(f'missing in build: {p}')
        if os.path.getsize(new) != sz:
            out.append((p, sz))
            continue
        with open(new, 'rb') as f:
            if sha1_iter(src.open(p)) != sha1_iter(iter(lambda: f.read(1 << 22), b'')):
                out.append((p, sz))
    return out


def file_ops(src, path, comp, data):
    index = {}
    for i, b in enumerate(blocks(src.open(path))):
        if len(b) == B:
            index.setdefault(hashlib.sha1(b).digest(), i)
    ops = []

    def add(kind, arg):
        if ops:
            k, c, a = ops[-1]
            if k == kind and (kind != 0 or a + c == arg):
                ops[-1] = (k, c + 1, a)
                return
        ops.append((kind, 1, arg))
    orig = blocks(src.open(path))
    with open(os.path.join(NEW, path), 'rb') as f:
        for i, b in enumerate(iter(lambda: f.read(B), b'')):
            ob = next(orig, None)
            if len(b) == B and not any(b):
                add(2, 0)
            elif ob == b:
                add(0, i)
            elif len(b) == B and hashlib.sha1(b).digest() in index:
                add(0, index[hashlib.sha1(b).digest()])
            else:
                add(1, 0)
                data.write(comp.compress(b))
    return ops


def main():
    src = ps3disc.Iso(ORIG)
    files = changed_files(src)
    comp = zlib.compressobj(9, zlib.DEFLATED, -15)
    tmp = OUT + '.data'
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    head = bytearray(MAGIC + struct.pack('<II', B, len(files)))
    with open(tmp, 'wb') as data:
        for path, osz in files:
            ops = file_ops(src, path, comp, data)
            new = os.path.join(NEW, path)
            with open(new, 'rb') as f:
                nsha = sha1_iter(iter(lambda: f.read(1 << 22), b''))
            pb = path.encode('utf-8')
            head += struct.pack('<H', len(pb)) + pb
            head += struct.pack('<Q', osz) + sha1_iter(src.open(path))
            head += struct.pack('<Q', os.path.getsize(new)) + nsha
            head += struct.pack('<I', len(ops)) + b''.join(struct.pack('<BII', *o) for o in ops)
            print(f'{path}: {len(ops)} ops')
        data.write(comp.flush())
    with open(OUT, 'wb') as o, open(tmp, 'rb') as d:
        o.write(head)
        for chunk in iter(lambda: d.read(1 << 24), b''):
            o.write(chunk)
    os.remove(tmp)
    print(f'{len(files)} files, patch {os.path.getsize(OUT):,} bytes')


def read_patch(f):
    assert f.read(8) == MAGIC, 'not a patch'
    blk, n = struct.unpack('<II', f.read(8))
    files = []
    for _ in range(n):
        ln, = struct.unpack('<H', f.read(2))
        path = f.read(ln).decode('utf-8')
        osz, = struct.unpack('<Q', f.read(8)); osha = f.read(20)
        nsz, = struct.unpack('<Q', f.read(8)); nsha = f.read(20)
        k, = struct.unpack('<I', f.read(4))
        ops = [struct.unpack('<BII', f.read(9)) for _ in range(k)]
        files.append((path, osz, osha, nsz, nsha, ops))
    return blk, files


def apply(src, patch, out, log=print):
    """Reference implementation of the patchers: game folder `out` from `src` (a ps3disc
    source). Checks the originals, copies the other files, rebuilds and checks the patched."""
    with open(patch, 'rb') as p:
        blk, files = read_patch(p)
        have = {q.lower(): s for q, s in src.list()}
        for path, osz, osha, nsz, nsha, ops in files:
            if have.get(path.lower()) != osz or sha1_iter(src.open(path)) != osha:
                raise SystemExit(f'not the original file: {path}')
        patched = {f[0].lower() for f in files}
        for path, size in sorted(src.list()):
            if path.lower().startswith(SKIP) or path.lower() in patched:
                continue
            dst = os.path.join(out, path)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, 'wb') as o:
                for b in src.open(path):
                    o.write(b)
        dec = zlib.decompressobj(-15)
        pending = b''
        for path, osz, osha, nsz, nsha, ops in files:
            name = src.files[path.lower()][0]          # the source's spelling
            dst = os.path.join(out, name)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            h = hashlib.sha1()
            written = 0
            with open(dst, 'wb') as o:
                for k, c, a in ops:
                    left = min(c * blk, nsz - written)
                    off = a * blk
                    while left > 0:
                        n = min(left, 1 << 22)
                        if k == 0:
                            b = src.read_at(path, off, n)
                            off += n
                        elif k == 2:
                            b = bytes(n)
                        else:
                            while len(pending) < n:
                                more = p.read(1 << 20)
                                if not more:
                                    raise SystemExit('patch data truncated')
                                pending += dec.decompress(more)
                            b, pending = pending[:n], pending[n:]
                        o.write(b)
                        h.update(b)
                        written += len(b)
                        left -= len(b)
            if written != nsz or h.digest() != nsha:
                raise SystemExit(f'verify failed: {path}')
            log(f'patched {name}')


if __name__ == '__main__':
    if '--verify' not in sys.argv:
        main()
    else:
        # apply to the ISO into a scratch folder and compare with the build
        import shutil
        out = os.path.join(ROOT, 'work', 'verify_patch')
        shutil.rmtree(out, ignore_errors=True)
        src = ps3disc.Iso(ORIG)
        apply(src, OUT, out)
        bad = []
        for p, sz in src.list():
            if p.lower().startswith(SKIP):
                continue
            a, b = os.path.join(out, p), os.path.join(NEW, p)
            with open(a, 'rb') as fa, open(b, 'rb') as fb:
                if sha1_iter(iter(lambda: fa.read(1 << 22), b'')) != sha1_iter(iter(lambda: fb.read(1 << 22), b'')):
                    bad.append(p)
        shutil.rmtree(out, ignore_errors=True)
        print('verified' if not bad else f'MISMATCH {bad}')
