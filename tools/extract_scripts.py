import sys, os, gzip, mmap
sys.path.insert(0, os.path.dirname(__file__))
import gpda
src, out = sys.argv[1], sys.argv[2]
f = open(src, 'rb'); buf = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
top = {e['name']: e for e in gpda.parse(buf)}
sd = gpda.get_data(buf, top['script.dat'])
os.makedirs(out, exist_ok=True)
for e in gpda.parse(sd):
    d = gpda.get_data(sd, e)
    for e2 in gpda.parse(d):
        if e2['name'].endswith('.gz'):
            dd = gzip.decompress(gpda.get_data(d, e2))
            open(os.path.join(out, e2['name'][:-3]), 'wb').write(dd)
print('done')
