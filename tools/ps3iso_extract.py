# Decrypt + extract files from a Redump PS3 ISO using the disc key.
import struct, sys, os
from Crypto.Cipher import AES
ISO, KEYHEX, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
only = sys.argv[4:]  # optional path filters
key = None if KEYHEX.lower()=="none" else bytes.fromhex(KEYHEX)
f = open(ISO, 'rb')
hdr = f.read(2048)
nreg = struct.unpack('>I', hdr[0:4])[0]
plain = []
for i in range(nreg):
    s, e = struct.unpack('>II', hdr[8+i*8:16+i*8])
    plain.append((s, e))
def is_plain(n):
    return any(s <= n <= e for s, e in plain)
def read_sectors(lba, cnt):
    f.seek(lba*2048); buf = bytearray(f.read(cnt*2048))
    for k in range(cnt):
        n = lba+k
        if key is not None and not is_plain(n):
            iv = n.to_bytes(16, 'big')
            buf[k*2048:(k+1)*2048] = AES.new(key, AES.MODE_CBC, iv).decrypt(bytes(buf[k*2048:(k+1)*2048]))
    return bytes(buf)
def sec(n, cnt=1): return read_sectors(n, cnt)
pvd = sec(16); root = pvd[156:190]
JOLIET = False
svd = sec(17)
if svd[0] == 2 and svd[1:6] == b'CD001' and svd[88:90] == b'%/':
    root = svd[156:190]; JOLIET = True  # Joliet tree has the real (case-sensitive) names
entries = {}
order = []
def parse_dir(lba, size, path):
    data = sec(lba, (size+2047)//2048); i = 0
    while i < size:
        l = data[i]
        if l == 0: i = (i//2048+1)*2048; continue
        rec = data[i:i+l]; i += l
        elba = struct.unpack('<I', rec[2:6])[0]; esz = struct.unpack('<I', rec[10:14])[0]
        flags = rec[25]; nl = rec[32]; name = rec[33:33+nl]
        if name in (b'\x00', b'\x01'): continue
        nm = (name.decode('utf-16-be') if JOLIET else name.decode('latin1')).split(';')[0]
        p = path+'/'+nm
        if flags & 2: parse_dir(elba, esz, p)
        else:
            if p not in entries: entries[p] = []; order.append(p)
            entries[p].append((elba, esz))
parse_dir(struct.unpack('<I', root[2:6])[0], struct.unpack('<I', root[10:14])[0], '')
CH = 4096
for p in order:
    if only and not any(p.startswith(o) or o in p for o in only): continue
    dst = os.path.join(OUT, p.lstrip('/'))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tot = sum(e[1] for e in entries[p])
    if os.path.exists(dst) and os.path.getsize(dst) == tot: continue
    with open(dst, 'wb') as o:
        for lba, sz in entries[p]:
            left = sz; cur = lba
            while left > 0:
                n = min(CH, (left+2047)//2048)
                d = read_sectors(cur, n)
                o.write(d[:min(left, n*2048)])
                left -= min(left, n*2048); cur += n
    print('extracted', p, tot, flush=True)
