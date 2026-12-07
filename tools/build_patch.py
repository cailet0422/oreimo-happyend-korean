"""Build the Korean patch into build/BLJS10238 (an extracted copy of the original disc).

  python tools/build_patch.py [--game build/BLJS10238]

Steps: translations -> charmap -> Font.gf -> scripts (resource.dat/script.dat)
       -> name plates (resource.dat/main.dat + env/env_message_window.dat) -> first.dat seekmap.
"""
import argparse, glob, gzip, json, mmap, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import charmap, build_font, build_names, build_textures, csv_text, env_text, gpda, phyre_tex, script_text, seekmap, sfo, wrap

ROOT = charmap.ROOT
SRC_USRDIR = os.path.join(ROOT, 'work', 'game_jp', 'PS3_GAME', 'USRDIR')
SCRIPTS_JP = os.path.join(ROOT, 'work', 'scripts_jp')
TR_SRC = os.path.join(ROOT, 'translation', 'source')
TR_KO = os.path.join(ROOT, 'translation', 'ko')
RESOURCE_SIZE = 2198863872

DOT = re.compile(r'《DOT》(.*?)《/DOT》')


def expand_dots(s):
    def rep(m):
        return ''.join(c if c == ' ' else f'《RUBY》{c}《RT》・《/RUBY》' for c in m.group(1))
    return DOT.sub(rep, s)


def read_tsv(path):
    out = {}
    for n, line in enumerate(open(path, encoding='utf-8-sig'), 1):
        line = line.rstrip('\r\n')
        if not line.strip() or line.startswith('#'):
            continue
        if '\t' in line:
            k, v = line.split('\t', 1)
        else:
            k, v = line.split(' ', 1)
        out[k.strip()] = v
    return out


def load_translations():
    """Returns ({script: {id: korean}}, {script: {id: op}}, problems, tm).

    Lines without their own translation reuse the translation of an identical Japanese line
    (scripts and CSV tables share this memory; csv_text.build() gets `tm` too)."""
    tr = {}
    ops = {}
    srcs = {}
    problems = []
    for fn in sorted(glob.glob(os.path.join(TR_SRC, '*.tsv'))):
        name = os.path.splitext(os.path.basename(fn))[0]
        src = srcs[name] = {}
        ops[name] = {}
        for line in open(fn, encoding='utf-8'):
            i, op, jp = line.rstrip('\n').split('\t', 2)
            src[i] = jp
            ops[name][i] = op
    tm = {}
    for fn in sorted(glob.glob(os.path.join(TR_KO, '*.tsv'))):
        name = os.path.splitext(os.path.basename(fn))[0]
        ko = read_tsv(fn)
        src = srcs[name]
        for k in ko:
            if k not in src:
                problems.append(f'{name}: unknown id {k}')
        tr[name] = {k: v for k, v in ko.items() if k in src}
        for k, v in tr[name].items():
            tm.setdefault(src[k], v)
    for (arc, path), t in csv_text.translations().items():
        src = dict(csv_text.source(arc, path))
        for k, v in t.items():
            if k in src:
                tm.setdefault(src[k], v)
    for name, src in srcs.items():
        for k, jp in src.items():
            if jp in tm and k not in tr.get(name, {}):
                tr.setdefault(name, {})[k] = tm[jp]
    tr = {n: {k: expand_dots(v) for k, v in d.items()} for n, d in tr.items()}
    return tr, ops, problems, tm


def korean_chars(tr):
    s = set()
    for d in tr.values():
        for v in d.values():
            s.update(c for c in charmap.normalize(v) if charmap.is_korean(c))
    return s


def open_resource():
    f = open(os.path.join(SRC_USRDIR, 'RESOURCE.DAT'), 'rb')
    buf = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    raw = {o: r for o, fl, sz, r in seekmap.entries_raw(buf)}
    top = {}
    for e in gpda.parse(buf):
        e['raw'] = raw[e['off']].decode('cp932')
        top[e['name']] = e
    return buf, top


def build_scripts(tr, ops, enc, buf, top):
    e = top['script.dat']
    sd = bytes(buf[e['off']:e['off'] + e['size']])
    inner = {x['name']: x for x in gpda.parse(sd)}
    repl = {}
    errors = []
    for name, d in sorted(tr.items()):
        if not d:
            continue
        objb = open(os.path.join(SCRIPTS_JP, name + '.obj'), 'rb').read()
        r = {}
        for k, v in d.items():
            if ops[name][k] == '64':
                v = wrap.wrap(charmap.normalize(v), METRICS, charmap.is_korean)
            try:
                r[k] = enc(v, f'{name}:{k}')
            except ValueError as ex:
                errors.append(str(ex))
        newobj = script_text.insert(objb, r)
        # sanity: re-extract and compare
        chk = {x['id']: x['jp'] for x in script_text.extract(newobj)}
        for k, v in r.items():
            if chk.get(k) != v:
                errors.append(f'{name}:{k}: reinsert mismatch')
        sub = inner[name + '.dat']
        subd = gpda.get_data(sd, sub)
        repl[name + '.dat'] = gpda.rebuild(subd, {name + '.obj.gz': gpda.gzip_game(newobj)})
    if errors:
        for x in errors[:50]:
            print('ERROR', x)
        raise SystemExit(f'{len(errors)} errors')
    newsd = gpda.rebuild(sd, repl)
    print(f'scripts: {len(repl)} files patched, script.dat {len(newsd)} bytes')
    return newsd


def build_nameplates(buf, top, game):
    """Korean speaker name plates: a001common atlas in main.dat + env_message_window.dat."""
    e = top['main.dat']
    main = bytes(buf[e['off']:e['off'] + e['size']])
    mi = {x['name']: x for x in gpda.parse(main)}
    mci = gpda.get_data(main, mi['main_common_image.dat'])
    ci = {x['name']: x for x in gpda.parse(mci)}
    tex = gpda.get_data(mci, ci['a001common.dds.phyre'])
    atlas = phyre_tex.decode_argb8(tex, 2048, 1024)
    env = open(os.path.join(SRC_USRDIR, 'ENV', 'ENV_MESSAGE_WINDOW.DAT'), 'rb').read()
    atlas, env, placed = build_names.build(atlas, env)
    atlas = build_textures.apply('RESOURCE.DAT/main.dat/main_common_image.dat/a001common.dds.phyre', atlas)
    newtex = phyre_tex.encode_argb8(tex, atlas)
    newmci = gpda.rebuild(mci, {'a001common.dds.phyre': newtex})
    newmain = gpda.rebuild(main, {'main_common_image.dat': newmci})
    print(f'name plates: {len(placed)} images, main.dat {len(newmain)} bytes')
    return newmain, env


def patch_resource(game, top, repl):
    res = os.path.join(game, 'PS3_GAME', 'USRDIR', 'resource.dat')
    stored = {}
    for name, data in repl.items():
        stored[name] = gpda.gzip_game(data) if top[name]['flag'] & 1 else data
    placed, total = gpda.append_replace_many(res, os.path.join(SRC_USRDIR, 'RESOURCE.DAT'),
                                              RESOURCE_SIZE, stored)
    moved = {n: (placed[n][0], stored[n], top[n]) for n in stored}
    for n, (off, d, _) in moved.items():
        print(f'resource.dat: {n} -> {off} ({len(d)} bytes)')
    return moved, total


def build_first(game, moved, res_total, repl=None):
    """Regenerate first.dat/seekmap.dat for the moved resource.dat entries and rebuild first.dat.
    repl: extra {path inside first.dat: bytes} (e.g. text.dat/scene_list.csv)."""
    src = open(os.path.join(SRC_USRDIR, 'FIRST.DAT'), 'rb').read()
    ents = {x['name']: x for x in gpda.parse(src)}
    txt = gzip.decompress(gpda.get_data(src, ents['seekmap.dat'])).decode('cp932')
    top = f'resource.dat 0 {res_total} 0 0 40 '
    for name, (off, data, e) in moved.items():
        lines = [f"	{e['raw']} {off} {len(data)} {seekmap.crc_mpeg2(data)} {e['flag']} {len(seekmap.entries_raw(data))} "]
        lines += seekmap.lines_for(data, off, 2)
        txt = seekmap.patch(txt, top, name.strip(), lines)
    first = gpda.rebuild_tree(src, dict(repl or {}, **{'seekmap.dat': gpda.gzip_game(txt.encode('cp932'))}))
    open(os.path.join(game, 'PS3_GAME', 'USRDIR', 'first.dat'), 'wb').write(first)
    print(f'first.dat: seekmap updated ({len(first)} bytes)')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', default=os.path.join(ROOT, 'build', 'BLJS10238'))
    a = ap.parse_args()
    global METRICS
    METRICS = wrap.Metrics(charmap.FONT_SRC, build_font.KADV)
    tr, ops, problems, tm = load_translations()
    for p in problems:
        print('WARN', p)
    ko = korean_chars(tr) | env_text.korean_chars() |         {c for v in tm.values() for c in charmap.normalize(v) if charmap.is_korean(c)}
    cmap = charmap.build(ko)
    charmap.save(cmap, os.path.join(ROOT, 'build', 'charmap.json'))
    print(f'charmap: {len(cmap)} Korean characters')
    for c in env_text.clashes(set(cmap.values())):
        print('WARN env text left in Japanese uses a kanji now drawn as Hangul:', c)
    build_font.build(cmap, os.path.join(a.game, 'PS3_GAME', 'USRDIR', 'Font.gf'))
    enc = charmap.Encoder(cmap)
    buf, top = open_resource()
    newmain, msgwin = build_nameplates(buf, top, a.game)
    repl = {'script.dat': build_scripts(tr, ops, enc, buf, top), 'main.dat': newmain}
    tex = build_textures.build()
    print(f"textures: {sum(len(v) for v in tex.values())} images, sprite records in "
          f"{', '.join(sorted(build_textures.ENV_PATCHES))}")
    envs = build_textures.env_overrides({'env_message_window.dat': msgwin})
    envs.setdefault('env_message_window.dat', msgwin)
    print(f"env: {env_text.build(enc, a.game, envs)} files translated")
    tables = csv_text.build(enc, tm)
    res_tables = {}
    for path, data in list(tables.get('RESOURCE.DAT', {}).items()) + list(tex.get('RESOURCE.DAT', {}).items()):
        head, _, rest = path.partition('/')
        res_tables.setdefault(head, {})[rest] = data
    for head, sub in res_tables.items():
        e = top[head]
        repl[head] = gpda.rebuild_tree(gpda.get_data(buf, e), sub)
    print(f"csv: {sum(len(v) for v in tables.values())} tables")
    moved, total = patch_resource(a.game, top, repl)
    build_first(a.game, moved, total, dict(tables.get('FIRST.DAT', {}), **tex.get('FIRST.DAT', {})))
    build_xmb(a.game)


# XMB / game list title (TITLE_00 is the Japanese-language entry, TITLE the fallback)
XMB_TITLE = '내 여동생이 이렇게 귀여울 리가 없어. 해피엔드'


def build_xmb(game):
    src = os.path.dirname(SRC_USRDIR)
    dst = os.path.join(game, 'PS3_GAME')
    sfo_data = open(os.path.join(src, 'PARAM.SFO'), 'rb').read()
    for key in ('TITLE', 'TITLE_00'):
        sfo_data = sfo.set_str(sfo_data, key, XMB_TITLE)
    open(os.path.join(dst, 'PARAM.SFO'), 'wb').write(sfo_data)
    from PIL import Image
    Image.fromarray(build_textures.xmb_icon(os.path.join(src, 'ICON0.PNG'))).save(
        os.path.join(dst, 'ICON0.PNG'), optimize=True)
    print('xmb: PARAM.SFO title, ICON0.PNG')


if __name__ == '__main__':
    main()
