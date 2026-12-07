"""Hangul -> kanji-slot character map.

The game font (FONT.GF) has glyphs only for JIS X 0208 characters, and part of the
UI text is stored as Shift-JIS. We therefore draw every Korean character into the cell
of a rarely used kanji and write that kanji code instead of the Korean character
(both in the UTF-16 scripts and in the Shift-JIS CSV files).

Kanji are given away in order of increasing frequency in the original Japanese text,
so the most common kanji keep their glyphs.
"""
import json, os, re, struct, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_SRC = os.path.join(ROOT, 'work', 'game_jp', 'PS3_GAME', 'USRDIR', 'FONT.GF')
KANJI_FREQ = os.path.join(ROOT, 'tables', 'kanji_freq.json')

# characters translators may type that the font lacks but has a near equivalent for
NORMALIZE = {
    '·': '・', '‧': '・', '∙': '・',  # middle dots
    '—': '―', '―': '―', '─': '―',
    '…': '…', '〜': '～', '～': '～', '~': '～',
    '♥': '①', '♡': '①', '❤': '①',  # hearts -> heart glyph in font
    '《': '《', '》': '》',
    '‘': '‘', '’': '’', '“': '“', '”': '”',
}


def is_korean(ch):
    o = ord(ch)
    return 0xAC00 <= o <= 0xD7A3 or 0x3131 <= o <= 0x318E


def font_codes(path=FONT_SRC):
    f = open(path, 'rb').read()
    count = struct.unpack_from('<I', f, 8)[0]
    o, s = struct.unpack_from('<II', f, 16 + (count - 1) * 8)
    return [struct.unpack_from('<H', f, o + i * 10)[0] for i in range(s // 10)]


def normalize(text):
    return ''.join(NORMALIZE.get(c, c) for c in text)


# Assignments already released. The game copies some text into its save data (the player's
# name and the parameter names on the LOAD and MONTHLY CHECK screens) as kanji codes, so a
# Hangul character must keep its kanji from one patch version to the next: new characters
# only take free kanji, and nothing is ever taken back.
LOCK = os.path.join(ROOT, 'tables', 'charmap_lock.json')
# Hangul drawn over a particular kanji: the EBOOT formats dates as "%2d月%2d日" (LOAD screen)
# and "%2d月%d週"; with these glyphs they read "8월26일" / "8월4주" without touching the EBOOT.
PIN = {'월': '月', '일': '日', '주': '週'}


def build(korean_chars, freq=None, path=FONT_SRC, lock=LOCK):
    """Return {korean_char: kanji_char}; the lock file is extended with new characters."""
    codes = font_codes(path)
    kanji = [chr(c) for c in codes if 0x4E00 <= c <= 0x9FFF]
    if freq is None:
        freq = json.load(open(KANJI_FREQ, encoding='utf-8')) if os.path.exists(KANJI_FREQ) else {}
    kanji.sort(key=lambda k: (freq.get(k, 0), ord(k)))
    cmap = json.load(open(lock, encoding='utf-8')) if lock and os.path.exists(lock) else {}
    for k, v in PIN.items():
        assert cmap.get(k, v) == v and all(cmap[o] != v for o in cmap if o != k), (k, v)
        cmap[k] = v
    taken = set(cmap.values())
    free = (k for k in kanji if k not in taken)
    for k in sorted(set(korean_chars) - set(cmap)):
        try:
            cmap[k] = next(free)
        except StopIteration:
            raise SystemExit(f'too many Korean characters: no kanji slot left for {k}')
    if lock:
        save(dict(sorted(cmap.items())), lock)
    return cmap


class Encoder:
    def __init__(self, cmap, path=FONT_SRC):
        self.cmap = cmap
        self.font = set(chr(c) for c in font_codes(path))
        self.taken = set(cmap.values())

    def __call__(self, text, where=''):
        out = []
        for ch in normalize(text):
            if ch in self.cmap:
                out.append(self.cmap[ch])
            elif ch in self.taken:
                raise ValueError(f'{where}: kanji {ch!r} was given to Hangul; translate it: {text!r}')
            elif ch in self.font or ch in '\r\n':
                out.append(ch)
            else:
                raise ValueError(f'{where}: character {ch!r} (U+{ord(ch):04X}) not in font: {text!r}')
        return ''.join(out)


def save(cmap, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(cmap, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
