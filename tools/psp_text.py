"""Extract text from PSP OreImo .obj scripts (recovered)."""
import sys, glob, os, struct, re, json
sys.path.insert(0, os.path.dirname(__file__)); import obj
def strings_any(pl):
    out = []; q = 0
    while q + 4 <= len(pl):
        L = struct.unpack('<I', pl[q:q+4])[0]
        if 0 < L < 2000 and q + 4 + 2*L <= len(pl):
            try: s = pl[q+4:q+4+2*L].decode('utf-16-le')
            except UnicodeDecodeError: q += 1; continue
            if all(0x20 <= ord(c) < 0xfffe for c in s) and re.search(r'[가-힣぀-ヿ一-鿿]', s):
                out.append(s); q += 4 + 2*L; continue
        q += 1
    return out
res = []
for d_in in sys.argv[2:]:
    for fn in sorted(glob.glob(d_in + '/*.bin')):
        d = open(fn, 'rb').read()
        if d[4:8] != b'\x30\x00\x00\x00': continue
        try: h, ins, t = obj.parse(d)
        except Exception: continue
        lines = []
        for i, (p, sz, op, pl) in enumerate(ins):
            for s in strings_any(pl):
                lines.append([i, op, s])
        if lines: res.append({'file': d_in + '/' + os.path.basename(fn), 'lines': lines})
json.dump(res, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
n = sum(len(r['lines']) for r in res); print('files', len(res), 'lines', n)
