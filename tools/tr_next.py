"""Show what is left to translate.

  python tools/tr_next.py status                 # per-group progress
  python tools/tr_next.py <SCRIPT> [count]       # next untranslated script lines (id, op, jp)
  python tools/tr_next.py csv <tsv name> [count] # next untranslated CSV fields
  python tools/tr_next.py env <tsv name> [count] # next untranslated env strings

Lines covered by the translation memory (identical Japanese already translated) are skipped.
"""
import glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import charmap

ROOT = charmap.ROOT
T = os.path.join(ROOT, 'translation')


def read(path, cols=2):
    out = {}
    if os.path.exists(path):
        for line in open(path, encoding='utf-8-sig'):
            line = line.rstrip('\r\n')
            if line and not line.startswith('#'):
                p = line.split('\t', cols - 1)
                out[p[0]] = p[1:] if cols > 2 else p[1]
    return out


def memory():
    tm = set()
    for fn in glob.glob(os.path.join(T, 'source', '*.tsv')):
        ko = read(os.path.join(T, 'ko', os.path.basename(fn)))
        for k, (op, jp) in read(fn, 3).items():
            if k in ko:
                tm.add(jp)
    for d in ('csv', 'env'):
        for fn in glob.glob(os.path.join(T, f'{d}_source', '*.tsv')):
            ko = read(os.path.join(T, f'{d}_ko', os.path.basename(fn)))
            for k, jp in read(fn).items():
                if k in ko:
                    tm.add(jp)
    return tm


def pending(kind, name, tm):
    if kind == 'script':
        src = {k: v for k, v in read(os.path.join(T, 'source', name + '.tsv'), 3).items()}
        ko = read(os.path.join(T, 'ko', name + '.tsv'))
        return [(k, op, jp) for k, (op, jp) in src.items() if k not in ko and jp not in tm]
    src = read(os.path.join(T, f'{kind}_source', name))
    ko = read(os.path.join(T, f'{kind}_ko', name))
    return [(k, '', jp) for k, jp in src.items() if k not in ko and jp not in tm]


def status():
    tm = memory()
    groups = {}
    for fn in sorted(glob.glob(os.path.join(T, 'source', '*.tsv'))):
        name = os.path.basename(fn)[:-4]
        g = re.sub(r'\d+[AB]?$', '', name)
        tot = len(read(fn, 3))
        left = len(pending('script', name, tm))
        a, b = groups.get(g, (0, 0))
        groups[g] = (a + tot, b + left)
    for kind in ('csv', 'env'):
        for fn in sorted(glob.glob(os.path.join(T, f'{kind}_source', '*.tsv'))):
            name = os.path.basename(fn)
            g = kind + ':' + re.sub(r'(csv0\d_\w+\.dat~|_\w+\.csv|\.dat\.tsv)', '', name.split('~', 1)[-1])[:30]
            tot = len(read(fn))
            left = len(pending(kind, name, tm))
            a, b = groups.get(g, (0, 0))
            groups[g] = (a + tot, b + left)
    ta = tb = 0
    for g, (a, b) in groups.items():
        print(f'{g:32s} {a - b:6d}/{a:6d}')
        ta += a
        tb += b
    print(f'{"TOTAL":32s} {ta - tb:6d}/{ta:6d}')


def main():
    a = sys.argv[1:]
    if a[0] == 'status':
        return status()
    if a[0] in ('csv', 'env'):
        kind, name, rest = a[0], a[1], a[2:]
    else:
        kind, name, rest = 'script', a[0], a[1:]
    n = int(rest[0]) if rest else 120
    for k, op, jp in pending(kind, name, memory())[:n]:
        print(f'{k}\t{op}\t{jp}' if op else f'{k}\t{jp}')


if __name__ == '__main__':
    main()
