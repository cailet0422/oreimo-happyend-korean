"""Helpers for editing the UI textures: decode/encode .dds.phyre, render Korean text, erase text.

Images are upright HxWx4 RGBA uint8 numpy arrays (as tex_dump.decode returns them).

  encode(orig_phyre_bytes, rgba)       -> new .dds.phyre bytes (ARGB8 swizzled or linear)
  text(s, size, ...)                   -> RGBA image of styled text (fill, outline, shadow)
  fit(s, w, h, ...)                    -> text() at the largest size that fits w x h
  paste(dst, src, x, y)                -> alpha-composite src onto dst in place
  place(dst, src, box, align)          -> paste centred / left / right in a box
  erase(dst, mask)                     -> clear masked pixels (alpha 0)
  inpaint(dst, mask, r)                -> rebuild an opaque background under a mask
  mask_box(img, box, pred, grow)       -> bool mask of pixels in box matching pred, dilated
"""
import os, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import charmap, phyre_tex, tex_dump

FONT_DIR = os.path.join(charmap.ROOT, 'assets', 'fonts')
FONTS = {'R': 'NanumSquareRoundR.ttf', 'B': 'NanumSquareRoundB.ttf', 'EB': 'NanumSquareRoundEB.ttf'}
SS = 4
_font_cache = {}


def font(weight, px):
    k = (weight, px)
    if k not in _font_cache:
        _font_cache[k] = ImageFont.truetype(os.path.join(FONT_DIR, FONTS[weight]), px)
    return _font_cache[k]


def encode(d, img):
    fmt, linear, w, h, mips = tex_dump.texinfo(d)
    assert img.shape == (h, w, 4), (img.shape, w, h)
    assert fmt == tex_dump.ARGB8 and mips == 1, 'only single-level ARGB8 textures are written'
    if not linear:
        return phyre_tex.encode_argb8(d, img)
    o = tex_dump.data_offset(d, fmt, w, h, mips)
    return bytes(d[:o]) + np.ascontiguousarray(np.flipud(img)[:, :, [2, 1, 0, 3]]).tobytes()


# ---------------------------------------------------------------- text

def _line_masks(s, f, tracking):
    """Supersampled glyph mask for one line; returns (mask L array, ascent offset)."""
    asc, desc = f.getmetrics()
    widths = []
    x = 0
    for ch in s:
        widths.append(x)
        x += f.getlength(ch) + tracking
    w = int(x - tracking) + 2 if s else 1
    im = Image.new('L', (max(1, w), asc + desc), 0)
    d = ImageDraw.Draw(im)
    for ch, cx in zip(s, widths):
        d.text((cx, 0), ch, font=f, fill=255)
    return np.array(im)


def text(s, size, weight='B', fill=(255, 255, 255), outline=0, outline_fill=(0, 0, 0),
         shadow=None, line_h=1.25, align='center', tracking=0.0, scale_x=1.0, vertical=False,
         pad=None, gradient=None, hgradient=None):
    """Styled text as RGBA.

    size      pixel size of the font (final resolution)
    outline   outline width in pixels (0 = none), outline_fill its colour (RGB or RGBA)
    shadow    (dx, dy, blur, (r, g, b, a)) drop shadow of the outlined shape
    line_h    line advance as a multiple of size, for '\\n' separated lines
    tracking  extra spacing between characters, in pixels
    scale_x   horizontal squeeze (<1) of the finished text
    vertical  one character per line (vertical Japanese-style labels)
    gradient  ((r,g,b), (r,g,b)) top-to-bottom fill gradient instead of `fill`
    hgradient [(r,g,b), ...] colour stops spread left to right over the inked width
    """
    f = font(weight, size * SS)
    lines = list(s) if vertical else s.split('\n')
    masks = [_line_masks(l, f, tracking * SS) for l in lines]
    adv = int(size * SS * line_h)
    asc, desc = f.getmetrics()
    W = max(m.shape[1] for m in masks)
    H = adv * (len(lines) - 1) + asc + desc
    o = int(outline * SS)
    sh = shadow or (0, 0, 0, (0, 0, 0, 0))
    p = (pad if pad is not None else int(outline + abs(sh[0]) + abs(sh[1]) + sh[2] * 2 + 2)) * SS
    canvas = np.zeros((H + 2 * p, W + 2 * p), np.uint8)
    for i, m in enumerate(masks):
        if align == 'center':
            x = (W - m.shape[1]) // 2
        elif align == 'right':
            x = W - m.shape[1]
        else:
            x = 0
        y = i * adv
        canvas[p + y:p + y + m.shape[0], p + x:p + x + m.shape[1]] = np.maximum(
            canvas[p + y:p + y + m.shape[0], p + x:p + x + m.shape[1]], m)
    # crop vertically to the inked rows plus padding, keep whole width
    rows = np.nonzero(canvas.max(1))[0]
    if len(rows):
        y0, y1 = max(0, rows[0] - p), min(canvas.shape[0], rows[-1] + 1 + p)
        canvas = canvas[y0:y1]
    fillm = canvas.astype(np.float32) / 255
    if o:
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * o + 1, 2 * o + 1))
        outm = cv2.dilate(canvas, k).astype(np.float32) / 255
    else:
        outm = fillm
    # downsample masks
    hh, ww = canvas.shape
    W2, H2 = -(-ww // SS), -(-hh // SS)
    pw, ph = W2 * SS - ww, H2 * SS - hh

    def down(m, sx=1.0):
        m = np.pad(m, ((0, ph), (0, pw)))
        r = cv2.resize(m, (W2, H2), interpolation=cv2.INTER_AREA)
        if sx != 1.0:
            r = cv2.resize(r, (max(1, int(round(W2 * sx))), H2), interpolation=cv2.INTER_AREA)
        return r
    fa, oa = down(fillm, scale_x), down(outm, scale_x)
    h2, w2 = fa.shape
    out = np.zeros((h2, w2, 4), np.float32)          # premultiplied
    if shadow:
        dx, dy, blur, col = shadow
        sm = oa.copy()
        if blur:
            sm = cv2.GaussianBlur(sm, (0, 0), blur)
        sm = np.roll(np.roll(sm, int(dy), 0), int(dx), 1)
        a = sm * (col[3] / 255 if len(col) > 3 else 1)
        out = _over(out, np.array(col[:3], np.float32) / 255, a)
    if o:
        oc = outline_fill
        a = oa * (oc[3] / 255 if len(oc) > 3 else 1)
        out = _over(out, np.array(oc[:3], np.float32) / 255, a)
    if gradient:
        t = np.linspace(0, 1, h2, dtype=np.float32)[:, None, None]
        c0, c1 = (np.array(c, np.float32) / 255 for c in gradient)
        col = c0 * (1 - t) + c1 * t
    elif hgradient:
        inked = np.nonzero(fa.max(0) > 0.05)[0]
        x0, x1 = (inked[0], inked[-1]) if len(inked) else (0, w2 - 1)
        t = np.clip((np.arange(w2, dtype=np.float32) - x0) / max(1, x1 - x0), 0, 1)
        stops = np.array(hgradient, np.float32) / 255
        pos = np.linspace(0, 1, len(stops))
        row = np.stack([np.interp(t, pos, stops[:, k]) for k in range(3)], 1)
        col = np.broadcast_to(row[None], (h2, w2, 3)).astype(np.float32)
    else:
        col = np.array(fill[:3], np.float32) / 255
    out = _over(out, col, fa * (fill[3] / 255 if len(fill) > 3 else 1))
    return _unpremul(out)


def _over(dst, rgb, a):
    a = a[:, :, None]
    src = np.concatenate([np.broadcast_to(rgb, dst.shape[:2] + (3,)) * a, a], 2)
    return src + dst * (1 - a)


def _unpremul(p):
    a = p[:, :, 3:4]
    rgb = np.where(a > 1e-6, p[:, :, :3] / np.maximum(a, 1e-6), 0)
    out = np.concatenate([rgb, a], 2)
    return np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)


def ink_bbox(img):
    ys, xs = np.nonzero(img[:, :, 3] > 8)
    if not len(xs):
        return 0, 0, 0, 0
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def fit(s, w, h, size, min_size=8, min_scale_x=0.75, **kw):
    """text() at the largest size <= `size` whose ink fits w x h; squeezes horizontally to
    min_scale_x before shrinking."""
    for px in range(size, min_size - 1, -1):
        img = text(s, px, **kw)
        x0, y0, x1, y1 = ink_bbox(img)
        iw, ih = x1 - x0, y1 - y0
        if ih <= h and iw <= w:
            return img
        if ih <= h and iw * min_scale_x <= w:
            return text(s, px, **dict(kw, scale_x=w / iw * kw.get('scale_x', 1.0)))
    return text(s, min_size, **kw)


def rich(line, size, weight='B', color=(0, 0, 0), accent=(255, 0, 0), outline=0,
         outline_fill=(255, 255, 255), scale_x=1.0):
    """One line where [brackets] switch to the accent colour. Returns RGBA cropped to the
    font's line box (ascent + descent), so lines of one size share a baseline."""
    f = font(weight, size * SS)
    segs = []
    on = False
    buf = ''
    for ch in line:
        if ch in '[]':
            if buf:
                segs.append((buf, accent if on else color))
            buf = ''
            on = ch == '['
        else:
            buf += ch
    if buf:
        segs.append((buf, accent if on else color))
    asc, desc = f.getmetrics()
    o = int(outline * SS)
    W = int(sum(f.getlength(s) for s, _ in segs)) + 2 * o + 2 * SS
    H = asc + desc + 2 * o
    W = -(-W // SS) * SS
    H = -(-H // SS) * SS
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = o + SS
    if o:
        for s, _ in segs:
            d.text((x, o), s, font=f, fill=tuple(outline_fill[:3]) + (255,), stroke_width=o,
                   stroke_fill=tuple(outline_fill[:3]) + (255,))
            x += f.getlength(s)
        x = o + SS
    for s, c in segs:
        d.text((x, o), s, font=f, fill=tuple(c[:3]) + (255,))
        x += f.getlength(s)
    a = np.array(im).astype(np.float32) / 255
    a[:, :, :3] *= a[:, :, 3:4]
    w2 = max(1, int(round(W // SS * scale_x)))
    a = cv2.resize(a, (w2, H // SS), interpolation=cv2.INTER_AREA)
    return _unpremul(a)


# ---------------------------------------------------------------- compositing

def paste(dst, src, x, y):
    """Alpha-composite src (RGBA) onto dst (RGBA) at x, y, in place (clipped)."""
    H, W = dst.shape[:2]
    h, w = src.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    if x0 >= x1 or y0 >= y1:
        return dst
    s = src[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32) / 255
    d = dst[y0:y1, x0:x1].astype(np.float32) / 255
    sa, da = s[:, :, 3:4], d[:, :, 3:4]
    oa = sa + da * (1 - sa)
    rgb = (s[:, :, :3] * sa + d[:, :, :3] * da * (1 - sa)) / np.maximum(oa, 1e-6)
    dst[y0:y1, x0:x1] = np.clip(np.concatenate([rgb, oa], 2) * 255 + 0.5, 0, 255).astype(np.uint8)
    return dst


def place(dst, src, box, align='center', valign='center', ink=True):
    """Paste src so its ink box is aligned inside box = (x0, y0, x1, y1)."""
    bx0, by0, bx1, by1 = box
    ix0, iy0, ix1, iy1 = ink_bbox(src) if ink else (0, 0, src.shape[1], src.shape[0])
    iw, ih = ix1 - ix0, iy1 - iy0
    if align == 'center':
        x = bx0 + ((bx1 - bx0) - iw) // 2
    elif align == 'right':
        x = bx1 - iw
    else:
        x = bx0
    if valign == 'center':
        y = by0 + ((by1 - by0) - ih) // 2
    elif valign == 'bottom':
        y = by1 - ih
    else:
        y = by0
    return paste(dst, src, x - ix0, y - iy0)


def mask_box(img, box, pred, grow=1):
    """Pixels inside box where pred(img_crop) is true, dilated by `grow`."""
    x0, y0, x1, y1 = box
    m = np.zeros(img.shape[:2], bool)
    m[y0:y1, x0:x1] = pred(img[y0:y1, x0:x1])
    if grow:
        m = ndimage.binary_dilation(m, iterations=grow)
    return m


def rect_mask(shape, *boxes):
    m = np.zeros(shape[:2], bool)
    for x0, y0, x1, y1 in boxes:
        m[y0:y1, x0:x1] = True
    return m


def erase(dst, mask):
    dst[mask] = (255, 255, 255, 0)
    return dst


def inpaint(dst, mask, r=4):
    """Rebuild masked pixels from their surroundings (cv2 Telea), alpha included."""
    m = mask.astype(np.uint8) * 255
    rgb = cv2.inpaint(np.ascontiguousarray(dst[:, :, :3]), m, r, cv2.INPAINT_TELEA)
    a = cv2.inpaint(np.ascontiguousarray(dst[:, :, 3]), m, r, cv2.INPAINT_TELEA)
    dst[:, :, :3] = np.where(mask[:, :, None], rgb, dst[:, :, :3])
    dst[:, :, 3] = np.where(mask, a, dst[:, :, 3])
    return dst


def fill_rect(dst, box, rgba):
    x0, y0, x1, y1 = box
    dst[y0:y1, x0:x1] = rgba
    return dst
