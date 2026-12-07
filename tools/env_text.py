"""UI strings in env/env_*.dat (UTF-16LE, u32 character count prefix).

  python tools/env_text.py dump     # translation/env_source/<file>.tsv

The game reads these files sequentially, so strings may change length (verified in RPCS3
with env_system_menu.dat). The UI clips text to each element's width though: keep
translations about as long as the Japanese.

Translation ids are the hex offset of the string's length field in the original file.
Some strings are lookup keys (costume / stage / character names matched against CSV
tables); those are simply left out of translation/env_ko.
"""
import os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import charmap

ROOT = charmap.ROOT
ENV_SRC = os.path.join(ROOT, 'work', 'game_jp', 'PS3_GAME', 'USRDIR', 'ENV')
SRC_DIR = os.path.join(ROOT, 'translation', 'env_source')
KO_DIR = os.path.join(ROOT, 'translation', 'env_ko')
JP = re.compile(r'[぀-ヿ一-鿿！-～]')
# characters real UI text is made of (binary data sometimes decodes as rare CJK / Cyrillic)
TEXT = re.compile(r'^[ -~　-ヿ一-鿿！-～‐-‧※‥…≪≫①-⑳♪☆★○●◎□■△▲▽▼◇◆→←↑↓《》「」『』【】]+$')


# one-character strings are too ambiguous to find by scanning (binary data often looks
# like one), so the displayed ones are listed by file and offset
SINGLE = {
    'env_catch_copy_data.dat': {0x1632, 0x1640, 0x1674, 0x17c2, 0x1880, 0x18a2, 0x1922, 0x1a3a, 0x1ffc},
    'env_player_first_status.dat': {0x5a},
}


def strings(d, single=()):
    """[(offset, nchars, text)] of length-prefixed UTF-16 strings containing Japanese.
    single: offsets where a one-character string is accepted too."""
    out = []
    q = 0
    n = len(d)
    while q + 6 <= n:
        L = struct.unpack_from('<I', d, q)[0]
        if 0 < L < 1000 and q + 4 + 2 * L <= n:
            try:
                s = d[q + 4:q + 4 + 2 * L].decode('utf-16-le')
            except UnicodeDecodeError:
                s = None
            if s and (L > 1 or q in single) and JP.search(s) and TEXT.match(s):
                out.append((q, L, s))
                q += 4 + 2 * L
                continue
        q += 1
    return out


def env_files():
    return sorted(f for f in os.listdir(ENV_SRC) if f.upper().endswith('.DAT'))


def dump():
    os.makedirs(SRC_DIR, exist_ok=True)
    total = 0
    for fn in env_files():
        ss = strings(open(os.path.join(ENV_SRC, fn), 'rb').read(), SINGLE.get(fn.lower(), ()))
        if not ss:
            continue
        with open(os.path.join(SRC_DIR, fn.lower() + '.tsv'), 'w', encoding='utf-8', newline='\n') as f:
            for q, L, s in ss:
                f.write(f'{q:05x}\t{s}\n')
        total += len(ss)
    print('strings:', total)


def read_tsv(path):
    out = {}
    for line in open(path, encoding='utf-8-sig'):
        line = line.rstrip('\r\n')
        if line and not line.startswith('#'):
            k, v = line.split('\t', 1)
            out[k] = v
    return out


def translations():
    out = {}
    if os.path.isdir(KO_DIR):
        for fn in os.listdir(KO_DIR):
            if fn.endswith('.tsv'):
                out[fn[:-4]] = read_tsv(os.path.join(KO_DIR, fn))
    return out


# strings the game hands to the PS3 system (save data title / subtitle / detail shown in the
# XMB and the system save dialog): plain Unicode, not mapped onto the game font's kanji
RAW = {'env_global.dat': {'00018', '0004e', '0005e', '0006e', '000b8'}}


def apply(d, tr, enc, where):
    ss = {f'{q:05x}': (q, L, s) for q, L, s in strings(d, SINGLE.get(where, ()))}
    bad = [k for k in tr if k not in ss]
    if bad:
        raise SystemExit(f'{where}: unknown ids {bad[:5]}')
    out = bytearray()
    last = 0
    for k in sorted(tr, key=lambda k: ss[k][0]):
        q, L, s = ss[k]
        e = (tr[k] if k in RAW.get(where, ()) else enc(tr[k], f'{where}:{k}')).encode('utf-16-le')
        out += d[last:q] + struct.pack('<I', len(e) // 2) + e
        last = q + 4 + 2 * L
    out += d[last:]
    return bytes(out)


# message boxes that the engine wraps per character (mid-word for Korean): their text gets
# word-wrapped at build time with the game's line break '＿'. Box text width in px, measured
# in RPCS3 (the Saori tutorial box: a 658 px line fits, 672 px wraps).
WRAP = {'env_tutorial.dat': 658}
_METRICS = None


def metrics():
    global _METRICS
    if _METRICS is None:
        import build_font, wrap
        _METRICS = wrap.Metrics(charmap.FONT_SRC, build_font.KADV)
    return _METRICS


def wrap_box(text, limit, indent=None):
    import wrap
    return wrap.wrap_box(text, metrics(), charmap.is_korean, limit, charmap.normalize,
                         wrap.INDENT if indent is None else indent)


def build(enc, game, overrides=None):
    """Write every env file into <game>/PS3_GAME/USRDIR/env/: the original (or overrides[name],
    e.g. env_message_window.dat from build_names) with its translation applied."""
    overrides = overrides or {}
    trs = translations()
    n = 0
    for src in env_files():
        name = src.lower()
        d = overrides.get(name) or open(os.path.join(ENV_SRC, src), 'rb').read()
        if trs.get(name):
            tr = trs[name]
            if name in WRAP:
                tr = {k: wrap_box(v, WRAP[name]) for k, v in tr.items()}
            d = apply(d, tr, enc, name)
            n += 1
        open(os.path.join(game, 'PS3_GAME', 'USRDIR', 'env', name), 'wb').write(d)
    return n


def clashes(taken):
    """Untranslated strings that use a kanji whose glyph now draws Hangul: if one of them is
    shown on screen it reads as nonsense, so translate it (lookup keys are harmless)."""
    trs = translations()
    out = []
    for fn in sorted(os.listdir(SRC_DIR)):
        name = fn[:-4]
        for k, v in read_tsv(os.path.join(SRC_DIR, fn)).items():
            if k not in trs.get(name, {}) and any(c in taken for c in v):
                out.append(f'{name}:{k} {v}')
    return out


def korean_chars():
    return {c for t in translations().values() for v in t.values()
            for c in charmap.normalize(v) if charmap.is_korean(c)}


if __name__ == '__main__':
    if sys.argv[1] == 'dump':
        dump()
