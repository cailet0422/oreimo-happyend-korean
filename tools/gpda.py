"""GPDA64BY archive tool (PhyreEngine-based OreImo Happy End PS3)."""
import struct, sys, os, gzip, zlib

def parse(buf):
    assert buf[:8] == b'GPDA64BY', buf[:8]
    total = struct.unpack('<Q', buf[8:16])[0]
    count = struct.unpack('<I', buf[0x14:0x18])[0]
    ents = []
    for i in range(count):
        o = 0x18 + i*32
        off, flag, size, noff = struct.unpack('<QQQQ', buf[o:o+32])
        nl = struct.unpack('<I', buf[noff:noff+4])[0]
        name = bytes(buf[noff+4:noff+4+nl]).decode('cp932').rstrip(' \x00')
        ents.append(dict(off=off, flag=flag, size=size, noff=noff, name=name))
    return ents

def get_data(buf, e):
    d = bytes(buf[e['off']:e['off']+e['size']])
    if e['flag'] & 1:
        d = gzip.decompress(d)
    return d

def walk(buf, prefix, cb, depth=0):
    for e in parse(buf):
        d = get_data(buf, e)
        p = prefix + '/' + e['name']
        cb(p, d, e, depth)
        if d[:8] == b'GPDA64BY':
            walk(d, p, cb, depth+1)

if __name__ == '__main__':
    cmd = sys.argv[1]
    src = sys.argv[2]
    import mmap
    _f = open(src, 'rb'); buf = mmap.mmap(_f.fileno(), 0, access=mmap.ACCESS_READ)
    if cmd == 'list':
        def cb(p, d, e, depth):
            print(f"{'  '*depth}{p}  size={e['size']} flag={e['flag']} dec={len(d)} magic={d[:8]!r}")
        walk(buf, '', cb)
    elif cmd == 'extract':
        out = sys.argv[3]
        def cb(p, d, e, depth):
            if d[:8] == b'GPDA64BY': return
            dst = os.path.join(out, p.lstrip('/'))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'wb').write(d)
        walk(buf, '', cb)


ALIGN = 2048
GZ_HEAD = b'\x1f\x8b\x08\x00\x00\x00\x00\x00\x02\x0b'


def gzip_game(data, level=9):
    """gzip stream in the same style as the game's files (mtime 0, XFL 2, OS 11)."""
    c = zlib.compressobj(level, zlib.DEFLATED, -15, 9)
    body = c.compress(data) + c.flush()
    return GZ_HEAD + body + struct.pack('<II', zlib.crc32(data) & 0xffffffff, len(data) & 0xffffffff)


def rebuild(orig, repl):
    """Rebuild a GPDA archive, replacing entries by name.
    repl: {name: data} with data as seen by get_data() (archive-level gzip applied here)."""
    ents = parse(orig)
    first = min(e['off'] for e in ents)
    out = bytearray(orig[:first])
    new = {}
    for e in sorted(ents, key=lambda e: e['off']):
        if e['name'] in repl:
            d = repl[e['name']]
            if e['flag'] & 1:
                d = gzip_game(d)
        else:
            d = bytes(orig[e['off']:e['off'] + e['size']])
        out += b'\0' * ((-len(out)) % ALIGN)
        new[e['name']] = (len(out), len(d))
        out += d
    out += b'\0' * ((-len(out)) % ALIGN)
    for i, e in enumerate(ents):
        o = 0x18 + i * 32
        off, size = new[e['name']]
        struct.pack_into('<Q', out, o, off)
        struct.pack_into('<Q', out, o + 16, size)
    struct.pack_into('<Q', out, 8, len(out))
    return bytes(out)


def append_replace(path, orig_size, name, data):
    """Top-level in-place patch for huge archives (RESOURCE.DAT): keep every original byte,
    append `data` at the end and point entry `name` at it. `path` must be a copy of the original
    (possibly already patched by this function: it is truncated back to orig_size first)."""
    with open(path, 'r+b') as f:
        f.truncate(orig_size)
        head = bytearray(f.read(0x18))
        count = struct.unpack_from('<I', head, 0x14)[0]
        f.seek(0)
        table = bytearray(f.read(0x18 + count * 32))
        idx = None
        for i in range(count):
            noff = struct.unpack_from('<Q', table, 0x18 + i * 32 + 24)[0]
            f.seek(noff)
            nl = struct.unpack('<I', f.read(4))[0]
            nm = f.read(nl).decode('cp932').rstrip(' \x00')
            if nm == name:
                idx = i
        assert idx is not None, name
        f.seek(0, 2)
        end = f.tell()
        pad = (-end) % ALIGN
        f.write(b'\0' * pad)
        off = end + pad
        f.write(data)
        f.write(b'\0' * ((-len(data)) % ALIGN))
        total = f.tell()
        struct.pack_into('<Q', table, 0x18 + idx * 32, off)
        struct.pack_into('<Q', table, 0x18 + idx * 32 + 16, len(data))
        struct.pack_into('<Q', table, 8, total)
        f.seek(0)
        f.write(table)
    return off, total


def append_replace_many(path, src, orig_size, repl):
    """Like append_replace for several top-level entries at once.
    `path` is a copy of `src` (possibly patched before): it is truncated back to orig_size,
    its entry table is restored from `src`, then every repl[name] (stored bytes) is appended.
    Returns ({name: (off, size)}, total)."""
    with open(src, 'rb') as s:
        head = s.read(0x18)
        count = struct.unpack_from('<I', head, 0x14)[0]
        s.seek(0)
        table = bytearray(s.read(0x18 + count * 32))
        names = {}
        for i in range(count):
            noff = struct.unpack_from('<Q', table, 0x18 + i * 32 + 24)[0]
            s.seek(noff)
            nl = struct.unpack('<I', s.read(4))[0]
            names[s.read(nl).decode('cp932').rstrip(' \x00')] = i
    out = {}
    with open(path, 'r+b') as f:
        f.truncate(orig_size)
        f.seek(0, 2)
        for name, data in repl.items():
            idx = names[name]
            end = f.tell()
            pad = (-end) % ALIGN
            f.write(b'\0' * pad)
            off = end + pad
            f.write(data)
            struct.pack_into('<Q', table, 0x18 + idx * 32, off)
            struct.pack_into('<Q', table, 0x18 + idx * 32 + 16, len(data))
            out[name] = (off, len(data))
        f.write(b'\0' * ((-f.tell()) % ALIGN))
        total = f.tell()
        struct.pack_into('<Q', table, 8, total)
        f.seek(0)
        f.write(table)
    return out, total


def rebuild_tree(orig, repl):
    """rebuild() for nested archives: repl keys are '/'-separated paths below `orig`."""
    groups = {}
    direct = {}
    for path, data in repl.items():
        head, _, rest = path.partition('/')
        if rest:
            groups.setdefault(head, {})[rest] = data
        else:
            direct[head] = data
    ents = {e['name']: e for e in parse(orig)}
    for head, sub in groups.items():
        direct[head] = rebuild_tree(get_data(orig, ents[head]), sub)
    return rebuild(orig, direct)
