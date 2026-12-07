import sys, os, re, mmap, collections
sys.path.insert(0, os.path.dirname(__file__)); import gpda
SKIP = ('.phyre', '.hca', '.obj.gz', '.dat.gz', '.vol', '.gim', '.usm', '.awb', '.acb')
jp16 = re.compile(rb'(?:[\x41-\x9f\xa0-\xff][\x30\x4e-\x9f]|[\x00-\xff]\xff){2,}')
res = []
def cb(p, d, e, depth):
    if d[:8] == b'GPDA64BY' or p.lower().endswith(SKIP): return
    n16 = 0
    for m in re.finditer(rb'(?:[\x00-\xff][\x30-\x30\x4e-\x9f\xff]){3,}', d):
        s = m.group()
        try: t = s.decode('utf-16-le')
        except: continue
        if re.search(r'[぀-ヿ一-鿿]{2,}', t): n16 += 1
    try:
        t = d.decode('cp932'); nsj = len(re.findall(r'[぀-ヿ一-鿿]{2,}', t))
    except UnicodeDecodeError:
        t2 = d.decode('cp932', 'ignore'); nsj = len(re.findall(r'[぀-ヿ一-鿿]{3,}', t2)) if len(d) < 200000 else 0
    if n16 or nsj: res.append((p, len(d), n16, nsj, d[:12]))
for src in sys.argv[1:]:
    f = open(src, 'rb'); buf = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    gpda.walk(buf, os.path.basename(src), cb)
for r in res: print(r)
