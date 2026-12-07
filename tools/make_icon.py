"""App / page icon: the Korean title lettering (assets/logo) on a pink polka-dot tile.

  python tools/make_icon.py
Writes the APK launcher icons (patcher/android/app/src/main/res/mipmap-*/ic_launcher.png)
and docs/icon.png (512 px, also used as the page's favicon).
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_textures as bt
import tex_patch as tp

ROOT = bt.charmap.ROOT
PINK = (230, 35, 135)
FONT = os.path.join(ROOT, 'assets', 'fonts', 'NanumSquareRoundEB.ttf')
SIZES = {'mdpi': 48, 'hdpi': 72, 'xhdpi': 96, 'xxhdpi': 144, 'xxxhdpi': 192}


def tile(n=1024):
    img = Image.new('RGBA', (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = n * 0.18
    d.rounded_rectangle((n * 0.03, n * 0.03, n * 0.97, n * 0.97), r, fill=(255, 246, 250, 255),
                        outline=(246, 150, 196, 255), width=round(n * 0.022))
    dots = Image.new('RGBA', (n, n), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dots)
    step = n / 7
    for j in range(8):
        for i in range(8):
            x = i * step + (step / 2 if j % 2 else 0)
            y = j * step
            dd.ellipse((x - n * 0.028, y - n * 0.028, x + n * 0.028, y + n * 0.028), fill=(252, 200, 224, 255))
    mask = Image.new('L', (n, n), 0)
    ImageDraw.Draw(mask).rounded_rectangle((n * 0.06, n * 0.06, n * 0.94, n * 0.94), r * 0.85, fill=255)
    img.paste(dots, (0, 0), Image.composite(dots, Image.new('RGBA', (n, n)), mask))
    return img


def icon(n=1024):
    img = tile(n)
    lay = bt.lettering_layer(PINK, 2.0)
    x0, y0, x1, y1 = tp.ink_bbox(lay)
    lay = lay[y0:y1, x0:x1]
    f = n * 0.80 / lay.shape[1]
    lay = Image.fromarray(lay).resize((round(lay.shape[1] * f), round(lay.shape[0] * f)), Image.LANCZOS)
    img.alpha_composite(lay, ((n - lay.width) // 2, round(n * 0.22)))
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT, round(n * 0.105))
    text = '한국어 패치'
    w = d.textlength(text, font=font)
    y = round(n * 0.22) + lay.height + round(n * 0.06)
    d.text(((n - w) / 2, y), text, font=font, fill=(255, 255, 255, 255), stroke_width=round(n * 0.018),
           stroke_fill=PINK)
    return img


def main():
    big = icon()
    res = os.path.join(ROOT, 'patcher', 'android', 'app', 'src', 'main', 'res')
    for k, s in SIZES.items():
        d = os.path.join(res, 'mipmap-' + k)
        os.makedirs(d, exist_ok=True)
        big.resize((s, s), Image.LANCZOS).save(os.path.join(d, 'ic_launcher.png'), optimize=True)
    os.makedirs(os.path.join(ROOT, 'docs'), exist_ok=True)
    big.resize((512, 512), Image.LANCZOS).save(os.path.join(ROOT, 'docs', 'icon.png'), optimize=True)
    print('icons written')


if __name__ == '__main__':
    main()
