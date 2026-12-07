import struct, sys
ISO = sys.argv[1]
f = open(ISO, 'rb')
def sec(n, cnt=1):
    f.seek(n*2048); return f.read(2048*cnt)
pvd = sec(16)
# prefer Joliet? PS3 uses ISO9660 with long names in primary? check SVD
root = pvd[156:156+34]
def parse_dir(lba, size, path, out):
    data = sec(lba, (size+2047)//2048)
    i = 0
    while i < size:
        l = data[i]
        if l == 0:
            i = (i//2048+1)*2048; continue
        rec = data[i:i+l]
        elba = struct.unpack('<I', rec[2:6])[0]
        esz = struct.unpack('<I', rec[10:14])[0]
        flags = rec[25]
        nl = rec[32]; name = rec[33:33+nl]
        i += l
        if name in (b'\x00', b'\x01'): continue
        nm = name.decode('latin1').split(';')[0]
        if flags & 2:
            parse_dir(elba, esz, path+'/'+nm, out)
        else:
            out.append((elba, esz, path+'/'+nm, flags))
    return out
out = []
rl = struct.unpack('<I', root[2:6])[0]; rs = struct.unpack('<I', root[10:14])[0]
parse_dir(rl, rs, '', out)
for e in out:
    print(f"{e[0]:08x} {e[1]:12d} {e[2]} fl={e[3]}")
print('count', len(out), 'total', sum(e[1] for e in out))
