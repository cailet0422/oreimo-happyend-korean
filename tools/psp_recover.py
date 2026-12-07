"""Recover gzip-compressed files from a partially reconstructed ISO (source copies zeroed)."""
import mmap, zlib, sys, os, re
src, outdir = sys.argv[1], sys.argv[2]
os.makedirs(outdir, exist_ok=True)
f = open(src, 'rb'); m = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
n = 0; ok = 0
cands = set()
for off in range(0, len(m), 0x800):
    h = m[off:off+11]
    if h[9:10] == b'\x0a' and (h[:3] == b'\x1f\x8b\x08' or h[:9].count(0) >= 6):
        cands.add(off)
for x in re.finditer(rb'\x1f\x8b\x08', m):
    cands.add(x.start())
for off in sorted(cands):
    z = zlib.decompressobj(-15)
    try:
        out = z.decompress(m[off+10:off+10+16*1024*1024])
    except Exception as e:
        continue
    if len(out) < 16: continue
    n += 1
    open(os.path.join(outdir, f'{off:09x}.bin'), 'wb').write(out)
    ok += z.eof
print('streams', n, 'complete', ok)
