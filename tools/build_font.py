"""Build the Korean FONT.GF: draw Korean characters into the cells of the kanji
chosen by charmap.py.

usage: build_font.py <charmap.json> <out FONT.GF> [ttf] [px]
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fontgf, dxt5enc, hangul_render, charmap

ROOT = charmap.ROOT
DEFAULT_TTF = os.path.join(ROOT, 'assets', 'fonts', 'NanumSquareRoundB.ttf')
DEFAULT_PX = 26
KADV = 28          # the engine advances full-width glyphs by a fixed 28 px whatever the table says
XSCALE = 1.12      # Hangul ink is ~21 px wide at 26 px vs ~26 px for kanji: widen it a little


def build(cmap, out, ttf=DEFAULT_TTF, px=DEFAULT_PX, src=charmap.FONT_SRC):
    F = fontgf.read(src)
    gm = {g[0]: g for g in F['glyphs']}
    font = hangul_render.load(ttf, px)
    dirty = [np.zeros((fontgf.H, fontgf.W), bool) for _ in F['pages']]
    missing = []
    for ko, kj in cmap.items():
        g = gm[ord(kj)]
        c, p, x, y, w, h = g
        cell = hangul_render.render_cell(ko, font, size=max(w, h), xscale=XSCALE)[:h, :w]
        if not cell.any():
            missing.append(ko)
        img = F['pages'][p]['img']
        img[y:y + h, x:x + w, :3] = 255
        img[y:y + h, x:x + w, 3] = cell
        dirty[p][y:y + h, x:x + w] = True
    if missing:
        raise SystemExit(f'font {os.path.basename(ttf)} has no glyph for: {"".join(missing)}')
    raw = F['raw']
    for i, p in enumerate(F['pages']):
        if not dirty[i].any():
            continue
        o = 128 + i * (fontgf.PAGE_HDR + fontgf.W * fontgf.H)  # pages are contiguous after the 0x80 header
        orig = raw[o + fontgf.PAGE_HDR:o + fontgf.PAGE_HDR + fontgf.W * fontgf.H]
        p['dxt'] = dxt5enc.encode(np.flipud(p['img']).copy(), orig, np.flipud(dirty[i]).copy())
    for i, p in enumerate(F['pages']):
        if 'dxt' not in p:
            o = 128 + i * (fontgf.PAGE_HDR + fontgf.W * fontgf.H)
            p['dxt'] = raw[o + fontgf.PAGE_HDR:o + fontgf.PAGE_HDR + fontgf.W * fontgf.H]
    fontgf.write(out, F, None)
    return F


if __name__ == '__main__':
    cmap = json.load(open(sys.argv[1], encoding='utf-8'))
    ttf = sys.argv[3] if len(sys.argv) > 3 else DEFAULT_TTF
    px = int(sys.argv[4]) if len(sys.argv) > 4 else DEFAULT_PX
    build(cmap, sys.argv[2], ttf, px)
    print('wrote', sys.argv[2], len(cmap), 'glyphs')
