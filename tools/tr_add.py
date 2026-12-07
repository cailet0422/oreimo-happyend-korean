"""Append translations read from stdin.

  python tools/tr_add.py <SCRIPT>            < lines
  python tools/tr_add.py csv <tsv name>      < lines
  python tools/tr_add.py env <tsv name>      < lines

Each input line is "<id> <text>" (first run of whitespace separates them). Ids are checked
against the source; every character must exist in the game font or be Hangul that the
Korean TTF can draw. Existing ids are replaced.
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import charmap
from PIL import ImageFont

T = os.path.join(charmap.ROOT, 'translation')
TTF = os.path.join(charmap.ROOT, 'assets', 'fonts', 'NanumSquareRoundB.ttf')
TAGS = re.compile(r'《/?(RUBY|RT|DOT|FONT[^》]*)》')


def main():
    sys.stdin.reconfigure(encoding='utf-8')
    a = sys.argv[1:]
    if a[0] in ('csv', 'env'):
        src = os.path.join(T, f'{a[0]}_source', a[1])
        dst = os.path.join(T, f'{a[0]}_ko', a[1])
    else:
        src = os.path.join(T, 'source', a[0] + '.tsv')
        dst = os.path.join(T, 'ko', a[0] + '.tsv')
    ids = [l.split('\t', 1)[0] for l in open(src, encoding='utf-8')]
    font = set(chr(c) for c in charmap.font_codes())
    ttf = ImageFont.truetype(TTF, 24)
    have = {}
    if os.path.exists(dst):
        for l in open(dst, encoding='utf-8-sig'):
            l = l.rstrip('\r\n')
            if l and not l.startswith('#'):
                k, v = l.split('\t', 1)
                have[k] = v
    bad = 0
    n = 0
    for line in sys.stdin:
        line = line.rstrip('\r\n')
        if not line.strip():
            continue
        m = re.match(r'(\S+)\s+(.*)$', line)
        if not m:
            print('?? ', line); bad += 1; continue
        k, v = m.group(1), m.group(2)
        if k not in ids:
            print('unknown id', k); bad += 1; continue
        for ch in charmap.normalize(TAGS.sub('', v)):
            if charmap.is_korean(ch):
                if not ttf.getmask(ch).getbbox():
                    print(f'{k}: no Hangul glyph for {ch!r}'); bad += 1
            elif ch not in font:
                print(f'{k}: character {ch!r} U+{ord(ch):04X} not in font'); bad += 1
        # obj.find_strings only recognises a string holding a char > U+3000, an alnum or '-?'
        if not any(ord(c) > 0x3000 or c.isalnum() or c in '-?' for c in charmap.normalize(TAGS.sub('', v))):
            print(f'{k}: punctuation-only text {v!r} would not be found again in the script; add a letter'); bad += 1
            continue
        have[k] = v
        n += 1
    order = {k: i for i, k in enumerate(ids)}
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, 'w', encoding='utf-8', newline='\n') as f:
        for k in sorted(have, key=lambda k: order.get(k, 1e9)):
            f.write(f'{k}\t{have[k]}\n')
    print(f'{n} added, {len(have)}/{len(ids)} in {os.path.basename(dst)}' + (f', {bad} problems' if bad else ''))


if __name__ == '__main__':
    main()
