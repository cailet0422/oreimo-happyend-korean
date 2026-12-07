"""Chat (MEETING) name plates.

The chat screen spells each member's name with letter tiles cut from
RESOURCE.DAT/script_character.dat/typography.dds.phyre (1088x376 ARGB8):
  plain tiles, 53x53: a double outline and a dark glyph on transparent (the screen behind
    shows through), at u = 4 + 54k, v = 1 + 54r;
  coloured tiles, 71x73: a tilted square in the character's colour with a white inner line
    and a white glyph, for the first letter of the given name.
env/env_typography.dat holds the layouts:
  u16 1, u32 plate count (27), then per plate u32 n and n 18-byte records
    u16 flag, u16 x, u16 y, u16 u, u16 v, u16 w, u16 h, u16 draw w, u16 draw h.
Slots step 57 px from x = 15 (right edge 1265 for 京介, who sits on the right); a coloured
tile is centred on its slot (10 px up and left). Two-row plates start 59 px higher.

atlas(img, env) / env_table(env): the same plates in Korean, family name, a small gap, then
the given name; each coloured tile keeps its original colour and tilt.
"""
import math, os, struct, sys
import numpy as np
import cv2
from PIL import Image
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tex_patch as tp

PATH = 'RESOURCE.DAT/script_character.dat/typography.dds.phyre'
ENV = 'env_typography.dat'
# one per plate, in table order: ' ' = gap between family and given name, '*' = the next
# letter is the coloured one, '|' = second row
NAMES = [
    '코우사카 *쿄우스케', '코우사카 *키리노', '고코우 *루리', '아라가키 *아야세', '쿠루스 *카나코',
    '타무라 *마나미', '마키시마 *사오리', '아카기 *세나', '아카기 *코우헤이', '코우사카 *다이스케',
    '코우사카 *요시노', '*브리짓|에반스', '고코우 *히나타', '고코우 *타마키', '타무라 *이와오',
    '*할아버지', '쿠루스 *카나타', '후지마 *미사키', '미카가미 *코우키', '카케이 *사야카',
    '미우라 *겐노스케', '마카베 *카에데', '이오리·|F·*세츠나', '사쿠라이 *아키미', '마키시마 *카오리',
    '고코우 *루리', '고코우 *루리',
]
RIGHT = {0}
STEP, GAP = 57, 12
X0, X1, Y1, Y2 = 15, 1265, 183, 124
TW, HW, HH = 53, 71, 73
INK = (46, 22, 31)


def parse(env):
    n = struct.unpack_from('<I', env, 2)[0]
    o, out = 6, []
    for _ in range(n):
        k = struct.unpack_from('<I', env, o)[0]
        out.append([struct.unpack_from('<9H', env, o + 4 + 18 * j) for j in range(k)])
        o += 4 + 18 * k
    assert o == len(env), (o, len(env))
    return out


def _glyph_parts(alpha, frame_frac=0.8):
    """Components of `alpha` that are not the tile's frame lines (whose bbox spans most of
    the tile)."""
    lab, n = ndimage.label(alpha)
    h, w = alpha.shape
    keep = np.zeros_like(alpha, bool)
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        if sl[0].stop - sl[0].start < frame_frac * h or sl[1].stop - sl[1].start < frame_frac * w:
            keep |= lab == i
    return keep


def plain_template(atlas):
    t = atlas[1:1 + TW, 4:4 + TW].copy()
    glyph = ndimage.binary_dilation(_glyph_parts(t[:, :, 3] > 10), iterations=1)
    t[glyph] = 0
    return t


def coloured_template(atlas, u, v):
    """(tile with its glyph removed, bg colour, tilt in degrees clockwise)."""
    t = atlas[v:v + HH, u:u + HW].copy()
    solid = t[:, :, 3] > 200
    bg = np.median(t[solid][:, :3], axis=0)
    # the white inner line runs 3-5 px inside the edge: everything further in is glyph or bg
    inner = ndimage.binary_erosion(solid, iterations=6)
    t[inner, :3] = bg.astype(np.uint8)
    pts = np.argwhere(t[:, :, 3] > 128)[:, ::-1].astype(np.float32)
    box = cv2.boxPoints(cv2.minAreaRect(pts))
    top = box[np.argmin(box[:, 1])]
    right = box[np.argmax(box[:, 0])]
    tilt = math.degrees(math.atan2(right[1] - top[1], right[0] - top[0]))
    return t, tuple(int(c) for c in bg), tilt


def _glyph(s, size, weight, fill):
    img = tp.text(s, size, weight, fill=fill)
    x0, y0, x1, y1 = tp.ink_bbox(img)
    return img[y0:y1, x0:x1]


def plain_tile(tpl, s):
    t = tpl.copy()
    g = _glyph(s, 40, 'R', INK)
    if g.shape[0] > 34 or g.shape[1] > 36:
        k = min(34 / g.shape[0], 36 / g.shape[1])
        g = cv2.resize(g, (max(1, round(g.shape[1] * k)), max(1, round(g.shape[0] * k))),
                       interpolation=cv2.INTER_AREA)
    tp.paste(t, g, (TW - g.shape[1]) // 2, (TW - g.shape[0]) // 2)
    return t


def coloured_tile(tpl, tilt, s):
    t = tpl.copy()
    g = _glyph(s, 42, 'B', (255, 255, 255))
    if g.shape[0] > 36 or g.shape[1] > 38:
        k = min(36 / g.shape[0], 38 / g.shape[1])
        g = cv2.resize(g, (max(1, round(g.shape[1] * k)), max(1, round(g.shape[0] * k))),
                       interpolation=cv2.INTER_AREA)
    pad = 12
    g = np.pad(g, ((pad, pad), (pad, pad), (0, 0)))
    g = np.array(Image.fromarray(g).rotate(-tilt, Image.BICUBIC))
    tp.paste(t, g, (HW - g.shape[1]) // 2, (HH - g.shape[0]) // 2 + 1)
    return t


def rows_of(name):
    """[[(letter, coloured, gap_before)]] for each row."""
    out = []
    for row in name.split('|'):
        cells, gap, hl = [], False, False
        for ch in row:
            if ch == ' ':
                gap = True
            elif ch == '*':
                hl = True
            else:
                cells.append((ch, hl, gap))
                gap = hl = False
        out.append(cells)
    return out


def layout(env):
    """(plates, tiles): the new tile records per plate, and {(u, v): (letter, source of the
    coloured tile's colour or None)} for the atlas."""
    old_plates = parse(env)
    assert len(old_plates) == len(NAMES)
    slots, tiles, n_plain, n_col = {}, {}, 0, 0
    plates = []
    for i, (name, old) in enumerate(zip(NAMES, old_plates)):
        src = [r[3:5] for r in old if r[5] == HW]
        assert len(src) == 1, i
        rows = rows_of(name)
        plate = []
        for ri, cells in enumerate(rows):
            y = Y1 if ri == len(rows) - 1 else Y2
            width = len(cells) * STEP - (STEP - TW) + GAP * sum(g for _, _, g in cells)
            x = X1 - width if i in RIGHT else X0
            for ch, hl, gap in cells:
                x += GAP if gap else 0
                key = (ch, src[0]) if hl else ch
                if key not in slots:
                    if hl:
                        uv = (4 + 72 * (n_col % 15), 110 + 74 * (n_col // 15))
                        n_col += 1
                    else:
                        uv = (4 + 54 * (n_plain % 20), 1 + 54 * (n_plain // 20))
                        n_plain += 1
                    slots[key] = uv
                    tiles[uv] = (ch, src[0] if hl else None)
                u, v = slots[key]
                if hl:
                    plate.append((0, x - 10, y - 10, u, v, HW, HH, HW, HH))
                else:
                    plate.append((0, x, y, u, v, TW, TW, TW, TW))
                x += STEP
        plates.append(plate)
    assert n_plain <= 40 and n_col <= 30, (n_plain, n_col)
    return plates, tiles


def atlas(img, env):
    """The Korean tile atlas, from the original atlas `img`."""
    plain = plain_template(img)
    out = np.zeros_like(img)
    for (u, v), (ch, src) in layout(env)[1].items():
        if src is None:
            out[v:v + TW, u:u + TW] = plain_tile(plain, ch)
        else:
            tpl, _, tilt = coloured_template(img, *src)
            tp.paste(out, coloured_tile(tpl, tilt, ch), u, v)
    return out


def env_table(env):
    e = bytearray(env[:6])
    for plate in layout(env)[0]:
        e += struct.pack('<I', len(plate))
        for r in plate:
            e += struct.pack('<9H', *r)
    return bytes(e)
