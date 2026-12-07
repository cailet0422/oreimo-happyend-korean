"""Display text in the game's Shift-JIS CSV tables.

  python tools/csv_text.py dump      # write translation/csv_source/*.tsv from the original disc

Each table is addressed as "<archive>:<path inside it>", archive being RESOURCE.DAT or
FIRST.DAT. Only the columns listed in SPECS are translated, and only on data rows (rows whose
first field is "ON" or empty and that are not header rows). Translation ids are
"<line number>.<column>" (both 0-based).

Fields are plain comma separated (no quoting in data rows), so a half-width comma in a
translation is written as a full-width one.
"""
import fnmatch, gzip, mmap, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import charmap, env_text, gpda

ROOT = charmap.ROOT
USRDIR = os.path.join(ROOT, 'work', 'game_jp', 'PS3_GAME', 'USRDIR')
SRC_DIR = os.path.join(ROOT, 'translation', 'csv_source')
KO_DIR = os.path.join(ROOT, 'translation', 'csv_ko')
JP = re.compile(r'[぀-ヿ一-鿿！-～]')

# (archive, glob of the path inside it, translated columns, header marker in those columns)
SPECS = [
    ('RESOURCE.DAT', 'sns.dat/*/sns_tweet_[a-f]*.csv', [5]),
    ('RESOURCE.DAT', 'sns.dat/*/sns_tweet_i_bevent.csv', [5]),
    ('RESOURCE.DAT', 'sns.dat/*/sns_tweet_k_saevent.csv', [5]),
    ('RESOURCE.DAT', 'sns.dat/*/sns_tweet_m_exevent.csv', [5]),
    ('RESOURCE.DAT', 'sns.dat/*/sns_tweet_l_saevent_table.csv', [10]),
    ('RESOURCE.DAT', 'weekly_result.dat/comment_csv.dat/sns_comment_*.csv', [4]),
    ('RESOURCE.DAT', 'extra.dat/free_photo_csv.dat/free_photo_stage.csv', [2]),
    ('RESOURCE.DAT', 'extra.dat/free_photo_csv.dat/free_photo_costume.csv', [3]),
    ('FIRST.DAT', 'text.dat/scene_list.csv', [2, 3, 4, 5]),
]

# boxes the engine wraps per character (mid-word for Korean): (glob, column) -> text width in
# px at which to word-wrap with '＿' at build time (lines after a '＿' get wrap.INDENT px
# less: the engine counts the break character at the start of the next line). Measured in
# RPCS3 on first lines: the monthly comment box keeps 406 px and wraps at 420 (after a break
# "오타쿠 같은 댓글을 달게 된단", 392 px, wrapped while 14 bare Hangul fit on the first line);
# an SNS timeline tweet keeps 728 and wraps at 756 (a full-width comma, which the tables
# need, is 28 px).
WRAP = {
    ('weekly_result.dat/comment_csv.dat/sns_comment_*.csv', 4): 406,
    ('sns.dat/*/sns_tweet_*.csv', 5): 728,
    ('sns.dat/*/sns_tweet_l_saevent_table.csv', 10): 728,
    ('text.dat/scene_list.csv', 5): 560,                  # SCENE LIST tips: 560 fits, 588 wraps
}


def wrap_limit(path, col):
    """(width,) for the column, or None."""
    for (pat, c), limit in WRAP.items():
        if c == col and fnmatch.fnmatch(path, pat):
            return (limit,)


def tsv_name(arc, path):
    return arc.split('.')[0].lower() + '~' + path.replace('/', '~') + '.tsv'


def _walk(buf, prefix=''):
    for e in gpda.parse(buf):
        d = gpda.get_data(buf, e)
        p = prefix + e['name']
        if d[:8] == b'GPDA64BY':
            yield from _walk(d, p + '/')
        else:
            yield p, d


def open_archive(arc):
    f = open(os.path.join(USRDIR, arc), 'rb')
    return mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)


def tables():
    """Yield (arc, path, cols, bytes) for every table in SPECS, from the original disc."""
    for arc in sorted({s[0] for s in SPECS}):
        buf = open_archive(arc)
        specs = [s for s in SPECS if s[0] == arc]
        tops = {s[1].split('/')[0] for s in specs}
        for e in gpda.parse(buf):
            if e['name'] not in tops:
                continue
            d = gpda.get_data(buf, e)
            for p, data in _walk(d, e['name'] + '/'):
                for _, pat, cols in specs:
                    if fnmatch.fnmatch(p, pat):
                        yield arc, p, cols, data
                        break


def fields(data, cols):
    """[(id, text)] of translatable fields."""
    out = []
    for n, line in enumerate(data.decode('cp932').split('\r\n')):
        f = line.split(',')
        if f[0] not in ('ON', '') or '"' in line:
            continue
        for c in cols:
            if c < len(f) and JP.search(f[c]) and f[c] not in ('本文', 'タイトル', 'コメント', '服装', '場所'):
                out.append((f'{n}.{c}', f[c]))
    return out


def apply(data, tr, enc, where):
    lines = data.decode('cp932').split('\r\n')
    for k, v in tr.items():
        n, c = map(int, k.split('.'))
        f = lines[n].split(',')
        f[c] = enc(v.replace(',', '，'), f'{where}:{k}')
        lines[n] = ','.join(f)
    return '\r\n'.join(lines).encode('cp932')


def read_tsv(path):
    out = {}
    for line in open(path, encoding='utf-8-sig'):
        line = line.rstrip('\r\n')
        if line and not line.startswith('#'):
            k, v = line.split('\t', 1)
            out[k] = v
    return out


def dump():
    os.makedirs(SRC_DIR, exist_ok=True)
    total = 0
    for arc, p, cols, data in tables():
        fl = fields(data, cols)
        if not fl:
            continue
        with open(os.path.join(SRC_DIR, tsv_name(arc, p)), 'w', encoding='utf-8', newline='\n') as f:
            for k, v in fl:
                f.write(f'{k}\t{v}\n')
        total += len(fl)
    print('fields:', total)


def translations():
    """{(arc, path): {id: ko}} for every csv_ko file."""
    out = {}
    if not os.path.isdir(KO_DIR):
        return out
    for fn in os.listdir(KO_DIR):
        if fn.endswith('.tsv'):
            arc, path = fn[:-4].split('~', 1)
            out[(arc.upper() + '.DAT', path.replace('~', '/'))] = read_tsv(os.path.join(KO_DIR, fn))
    return out


def source(arc, path):
    """[(id, jp)] from translation/csv_source."""
    fn = os.path.join(SRC_DIR, tsv_name(arc, path))
    return list(read_tsv(fn).items()) if os.path.exists(fn) else []


def build(enc, tm=None):
    """{arc: {path inside archive: new bytes}} for every translated table.
    tm: {jp: ko} used for fields without their own translation."""
    tr = translations()
    tm = tm or {}
    out = {}
    for arc, p, cols, data in tables():
        src = dict(fields(data, cols))
        t = dict(tr.get((arc, p), {}))
        bad = [k for k in t if k not in src]
        if bad:
            raise SystemExit(f'{arc}:{p}: unknown ids {bad[:5]}')
        for k, jp in src.items():
            if k not in t and jp in tm:
                t[k] = tm[jp]
        for k in t:
            limit = wrap_limit(p, int(k.split('.')[1]))
            if limit:
                t[k] = env_text.wrap_box(t[k].replace(',', '，'), *limit)
        if t:
            out.setdefault(arc, {})[p] = apply(data, t, enc, f'{arc}:{p}')
    return out


def korean_chars():
    s = set()
    for t in translations().values():
        for v in t.values():
            s.update(c for c in charmap.normalize(v) if charmap.is_korean(c))
    return s


if __name__ == '__main__':
    if sys.argv[1] == 'dump':
        dump()
