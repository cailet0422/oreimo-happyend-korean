"""Render Hangul glyphs into 28x28 alpha cells matching the game's font metrics."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

def render_cell(ch, font, size=28, scale=4, dy=0, stroke=0, xscale=1.0):
    """xscale > 1 widens the glyph (Hangul is narrower than the font's kanji)."""
    S = size * scale
    im = Image.new('L', (S * 2, S), 0)
    d = ImageDraw.Draw(im)
    bb = d.textbbox((0, 0), ch, font=font)
    w = bb[2] - bb[0]
    x = (S * 2 - w) / 2 - bb[0]
    y = font._oy + dy * scale  # baseline-independent fixed offset
    d.text((x, y), ch, font=font, fill=255, stroke_width=stroke, stroke_fill=255)
    a = np.asarray(im)
    cols = np.nonzero(a.max(0))[0]
    out = Image.new('L', (S, S), 0)
    if len(cols):
        ink = im.crop((cols[0], 0, cols[-1] + 1, S))
        nw = min(S, round(ink.width * xscale))
        ink = ink.resize((nw, S), Image.LANCZOS)
        out.paste(ink, ((S - nw) // 2, 0))
    out = out.resize((size, size), Image.LANCZOS)
    return np.asarray(out)

def load(path, px, scale=4):
    f = ImageFont.truetype(path, px * scale)
    # vertical placement: center the box of '한' within the cell
    im = Image.new('L', (10, 10)); d = ImageDraw.Draw(im)
    bb = d.textbbox((0, 0), '한', font=f)
    S = 28 * scale
    f._oy = (S - (bb[3] - bb[1])) / 2 - bb[1]
    return f
