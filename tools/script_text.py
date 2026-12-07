"""Extract / insert translatable text in OreImo Happy End compiled scripts (.obj).

Translatable strings:
  op 0x0064  message   -> last length-prefixed UTF-16 string (speaker「text」 or narration)
  op 0x0065  choices   -> every string containing Japanese
  op 0x02d1  dialog    -> every string containing Japanese
IDs are "<instruction index>.<string index within instruction>".
"""
import sys, os, re, struct, json, glob
sys.path.insert(0, os.path.dirname(__file__)); import obj

JP = re.compile(r'[぀-ヿ一-鿿！-～]')
TEXT_OPS = (0x64, 0x65, 0x2d1)

def strings_exact(pl):
    """Strings found by the heuristic scan, as (byte offset in payload, nchars, text)."""
    return obj.find_strings(pl)

def extract(d):
    h, ins, t = obj.parse(d)
    out = []
    for i, (p, sz, op, pl) in enumerate(ins):
        if op not in TEXT_OPS: continue
        ss = strings_exact(pl)
        if op == 0x64:
            if not ss: continue
            k = len(ss) - 1
            if JP.search(ss[k][2]) or True:
                out.append({'id': f'{i}.{k}', 'op': op, 'jp': ss[k][2]})
        else:
            for k, (q, L, s) in enumerate(ss):
                if JP.search(s):
                    out.append({'id': f'{i}.{k}', 'op': op, 'jp': s})
    return out

def insert(d, repl):
    """repl: {id: new_text}. Returns rebuilt .obj bytes."""
    h, ins, t = obj.parse(d)
    by_ins = {}
    for k, v in repl.items():
        i, j = k.split('.'); by_ins.setdefault(int(i), {})[int(j)] = v
    body = []
    for i, (p, sz, op, pl) in enumerate(ins):
        if i in by_ins:
            ss = strings_exact(pl)
            new = bytearray(); last = 0
            for j, (q, L, s) in enumerate(ss):
                if j in by_ins[i]:
                    ns = by_ins[i][j]
                    new += pl[last:q]
                    enc = ns.encode('utf-16-le')
                    new += struct.pack('<I', len(enc) // 2) + enc
                    last = q + 4 + 2 * L
            new += pl[last:]
            # strip old zero padding then re-pad to 16
            core = bytes(new)
            raw = struct.pack('<H', op) + core
            # keep payload semantics: original instructions are padded with zeros to 16 bytes
            raw = raw.rstrip(b'\x00') if False else raw
            total = 4 + len(raw)
            pad = (-total) % 16
            ins_bytes = struct.pack('<I', total + pad) + raw + b'\x00' * pad
        else:
            ins_bytes = d[p:p + sz]
        body.append(ins_bytes)
    return h + b''.join(body) + t

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'dump':
        src, out = sys.argv[2], sys.argv[3]
        os.makedirs(out, exist_ok=True)
        tot = 0
        for fn in sorted(glob.glob(os.path.join(src, '*.obj'))):
            ents = extract(open(fn, 'rb').read())
            ents = [e for e in ents if JP.search(e['jp'])]
            if not ents: continue
            name = os.path.splitext(os.path.basename(fn))[0]
            with open(os.path.join(out, name + '.tsv'), 'w', encoding='utf-8', newline='\n') as f:
                for e in ents:
                    f.write(f"{e['id']}\t{e['op']:x}\t{e['jp']}\n")
            tot += len(ents)
        print('entries', tot)
