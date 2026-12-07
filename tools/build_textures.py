"""Korean versions of the UI textures that carry Japanese text.

  python tools/build_textures.py preview [filter]   # writes work/tex_ko/<path>.png (+ _jp.png)

build() -> {'FIRST.DAT': {path below first.dat: bytes}, 'RESOURCE.DAT': {path below resource.dat: bytes}}
apply(path, rgba) -> edited rgba (used by build_patch for the a001common atlas, which the
name-plate step edits too).

Every edit is a function registered with @edit(path, ...) that receives the upright RGBA of the
original texture (and the path) and returns the new image. Text is drawn with NanumSquareRound
(OFL, assets/fonts); hand-lettered titles come from assets/logo (generated with Codex).
"""
import mmap, os, sys
import numpy as np
import cv2
from PIL import Image
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import charmap, gpda, tex_dump
import tex_patch as tp

USRDIR = tex_dump.USRDIR
LOGO = os.path.join(charmap.ROOT, 'assets', 'logo')
EDITS = {}
SEPARATE = {'RESOURCE.DAT/main.dat/main_common_image.dat/a001common.dds.phyre'}   # done by build_patch


def edit(*paths):
    def reg(fn):
        for p in paths:
            EDITS[p] = fn
        return fn
    return reg


def apply(path, img):
    return EDITS[path](img.copy(), path)


# ------------------------------------------------------------------ title logo

TITLE = 'RESOURCE.DAT/title.dat/title_unique_image.dat/title_logo_%d.dds.phyre'
TITLE_COLORS = [(254, 119, 172), (185, 152, 226), (128, 189, 231), (254, 132, 119), (164, 199, 84)]
ROMAJI = '■ore no imouto ga konnani kawaii wake ga nai happy end.'


def _lettering(path, gaps=()):
    """Bool mask of a hand-lettered line (black on white PNG), cropped; gaps = [(x, extra px)]."""
    m = np.array(Image.open(path).convert('L')) < 128
    ys, xs = np.nonzero(m)
    m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    for x, extra in sorted(gaps, reverse=True):
        m = np.concatenate([m[:, :x], np.zeros((m.shape[0], extra), bool), m[:, x:]], 1)
    return m


def crayon(mask, w, h, color, outline=4.5, shadow=(2, 3, 1.6, 0.45)):
    """Logo-style lettering: `color` fill, white outline, soft dark shadow. Returns (rgba, pad)."""
    ss = tp.SS
    big = cv2.resize(mask.astype(np.float32), (w * ss, h * ss), interpolation=cv2.INTER_AREA)
    big = (big > 0.5).astype(np.uint8) * 255
    pad = int(outline + 6) * ss
    big = np.pad(big, pad)
    o = int(outline * ss)
    outl = cv2.dilate(big, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * o + 1, 2 * o + 1)))

    def down(m):
        return cv2.resize(m.astype(np.float32) / 255, (big.shape[1] // ss, big.shape[0] // ss),
                          interpolation=cv2.INTER_AREA)
    fa, oa = down(big), down(outl)
    dx, dy, blur, alpha = shadow
    sh = np.roll(np.roll(cv2.GaussianBlur(oa, (0, 0), blur), dy, 0), dx, 1) * alpha
    out = np.zeros(fa.shape + (4,), np.float32)
    out = tp._over(out, np.array([0.08, 0.08, 0.08], np.float32), sh)
    out = tp._over(out, np.array([1, 1, 1], np.float32), oa)
    out = tp._over(out, np.array(color, np.float32) / 255, fa)
    return tp._unpremul(out), pad // ss


def happyend_layer(a):
    """The 'HappyenD' block of the original logo with its outline and shadow; the Japanese
    lettering (a separate opaque component) and its shadow are dropped."""
    lab, n = ndimage.label(a[:, :, 3] > 64)
    objs = ndimage.find_objects(lab)
    sizes = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1))
    hid = 1 + max((i for i in range(n) if objs[i][1].start > 150), key=lambda i: sizes[i])
    _, (iy, ix) = ndimage.distance_transform_edt(lab == 0, return_indices=True)
    keep = lab[iy, ix] == hid
    keep[:176, 520:640] = False          # the い。 of the Japanese title touching the D
    out = a.copy()
    out[~keep] = (255, 255, 255, 0)
    return out


def scale_rgba(img, s):
    """Resize RGBA by s (premultiplied, area filter)."""
    p = img.astype(np.float32) / 255
    p[:, :, :3] *= p[:, :, 3:4]
    p = cv2.resize(p, (max(1, round(img.shape[1] * s)), max(1, round(img.shape[0] * s))),
                   interpolation=cv2.INTER_AREA)
    return tp._unpremul(p)


def lettering_layer(col, s=1.0, outline=4.5, shadow=(2, 3, 1.6, 0.45), romaji=ROMAJI, romaji_outline=2):
    """The two Korean title lines and the romaji line, laid out as on the 704 x 364 title logo
    and drawn at scale s (no HappyenD block)."""
    l1 = _lettering(os.path.join(LOGO, 'title_line1.png'))
    l2 = _lettering(os.path.join(LOGO, 'title_line2.png'), gaps=[(910, 40), (1518, 40)])
    out = np.zeros((int(364 * s) + 1, int(704 * s) + 1, 4), np.uint8)
    w1 = 575 * s
    im, p = crayon(l1, round(w1), round(l1.shape[0] * w1 / l1.shape[1]), col, outline * s,
                   shadow[:2] + (shadow[2] * s, shadow[3]))
    tp.paste(out, im, round(12 * s) - p, round(4 * s) - p)
    h2 = 106 * s
    im, p = crayon(l2, round(l2.shape[1] * h2 / l2.shape[0]), round(h2), col, outline * s,
                   shadow[:2] + (shadow[2] * s, shadow[3]))
    tp.paste(out, im, round(14 * s) - p, round(130 * s) - p)
    kw = dict(weight='EB', fill=col, outline=romaji_outline, outline_fill=(255, 255, 255))
    r = tp.text(romaji, 12, **kw)
    x0, _, x1, _ = tp.ink_bbox(r)
    width = 405 * len(romaji) / len(ROMAJI)
    r = tp.text(romaji, 12, scale_x=width / (x1 - x0), **kw)
    if s != 1:
        r = scale_rgba(r, s)
    tp.place(out, r, tuple(round(c * s) for c in (158, 117, 566, 133)), align='left')
    return out


@edit(*[TITLE % i for i in range(1, 6)])
def title_logo(a, path):
    out = np.zeros_like(a)
    tp.paste(out, lettering_layer(TITLE_COLORS[int(path[-11]) - 1]), 0, 0)
    return tp.paste(out, happyend_layer(a), 0, 0)


_JP_TITLE = {}


def jp_title(k):
    """Bool masks of the original title_logo_k: (Japanese lettering incl. outline/shadow,
    HappyenD block)."""
    if k not in _JP_TITLE:
        a = tex_dump.decode(originals([TITLE % k])[TITLE % k])
        hap = happyend_layer(a)[:, :, 3]
        _JP_TITLE[k] = (a[:, :, 3] > 0) & (hap == 0), hap > 128
    return _JP_TITLE[k]


def relogo(a, k, s, ox, oy, col=None, grow=3, radius=5, fill=None, **kw):
    """Swap the Japanese title lettering of logo k, placed in `a` at scale s and offset
    (ox, oy), for the Korean one (its HappyenD stays). col: fill colour, default sampled;
    the old lettering is inpainted, or painted `fill` (RGBA) on plain backgrounds."""
    jm, hm = jp_title(k)
    M = np.float32([[s, 0, ox], [0, s, oy]])

    def warp(mask):
        return cv2.warpAffine(mask.astype(np.uint8) * 255, M, (a.shape[1], a.shape[0]),
                              flags=cv2.INTER_LINEAR) > 32
    m = warp(jm)
    if col is None:
        px = a[m & (a[:, :, 3] > 200)][:, :3].astype(int)
        sat = px.max(1) - px.min(1)
        col = tuple(int(c) for c in np.median(px[sat > 0.6 * sat.max()], 0))
    m = ndimage.binary_dilation(m, iterations=grow) & ~warp(hm)
    if fill is None:
        tp.inpaint(a, m, radius)
    else:
        a[m] = fill
    lay = lettering_layer(col, s, **kw)
    return tp.paste(a, lay, round(ox), round(oy))


STATUS_BG = 'RESOURCE.DAT/status_default_bg.dat/bg0%d_%s.dds.phyre'
MOVIE = 'RESOURCE.DAT/extra.dat/movie.dat/thumbnail0%d_%s.dds.phyre'
CHARA = ['kirino', 'kuroneko', 'ayase', 'kanako', 'manami']


@edit(*[STATUS_BG % (k + 1, c) for k, c in enumerate(CHARA)])
def status_bg(a, path):
    # the faded title logo of the status screens: logo k at scale 1, offset (483, 175)
    k = CHARA.index(path.split('_')[-1].split('.')[0]) + 1
    return relogo(a, k, 1.0, 483, 175, col=TITLE_COLORS[k - 1])


@edit('RESOURCE.DAT/extra.dat/movie.dat/thumbnail01_op.dds.phyre')
def movie_op(a, path):
    # opening movie thumbnail: the anime's green title (no HappyenD) on pink paper, 480 x 270 used
    r = a[:, :, :3].astype(int)
    green = r[:, :, 1] - np.maximum(r[:, :, 0], r[:, :, 2]) > 25
    tp.inpaint(a, ndimage.binary_dilation(green, iterations=2), 4)
    lay = lettering_layer((139, 198, 29), 0.705, outline=0, shadow=(0, 0, 1, 0), romaji_outline=0,
                          romaji='■ore no imouto ga konnani kawaii wake ga nai.')
    x0, y0, x1, y1 = tp.ink_bbox(lay)
    return tp.paste(a, lay, (480 - (x1 - x0)) // 2 - x0, (270 - (y1 - y0)) // 2 - y0)


@edit(*[MOVIE % (k + 2, c) for k, c in enumerate(CHARA)])
def movie_logo(a, path):
    # ending movie thumbnails: flat logo in the heroine's colour, scale 0.445 at (96.2, 69)
    k = CHARA.index(path.split('_')[-1].split('.')[0]) + 1
    return relogo(a, k, 0.445, 96.215, 68.995, outline=0, shadow=(0, 0, 1, 0), romaji_outline=0,
                  grow=2, fill=(255, 255, 255, 255))


@edit('RESOURCE.DAT/weekly_result.dat/common_image.dat/common_1.dds.phyre')
def weekly_logo(a, path):
    # small flat logo (white outline, no shadow) on transparent, scale 0.352 at (787.4, 0.8)
    return relogo(a, 1, 0.352, 787.424, 0.832, shadow=(0, 0, 1, 0), grow=2, fill=(255, 255, 255, 0))


# ------------------------------------------------------------------ sprite records in env files
# UI sprites are cut from the textures by records in env/*.dat:
#   u16 0, u16 screen x, u16 screen y, u16 u, u16 v, u16 w, u16 h, u16 draw w, u16 draw h
# (offsets below are of the leading 0, in the original files; text translation runs afterwards).
ENV_SRC = os.path.join(USRDIR, 'ENV')
ENV_PATCHES = {}
ENV_TABLES = {}       # env name -> fn(original bytes) -> new bytes (whole-table rewrites)


def sprite(env, off, expect, new, dx=0, dy=0):
    """Queue a record rewrite: expect = original (u, v, w, h), new = (u, v, w, h);
    dx, dy move the screen position (e.g. to keep a resized sprite centred)."""
    ENV_PATCHES.setdefault(env, {})[off] = (expect, new, dx, dy)


def env_overrides(base=None):
    """{env name: bytes} with the queued sprite rewrites applied on top of `base` overrides."""
    import struct
    base = base or {}
    out = {}
    for name, recs in ENV_PATCHES.items():
        d = bytearray(base.get(name) or open(os.path.join(ENV_SRC, name.upper()), 'rb').read())
        for off, (expect, new, dx, dy) in recs.items():
            got = struct.unpack_from('<4H', d, off + 6)
            assert struct.unpack_from('<H', d, off)[0] == 0 and got == expect, (name, hex(off), got, expect)
            u, v, w, h = new
            struct.pack_into('<6H', d, off + 6, u, v, w, h, w, h)
            x, y = struct.unpack_from('<2H', d, off + 2)
            struct.pack_into('<2H', d, off + 2, max(0, x + dx), max(0, y + dy))
        out[name] = bytes(d)
    for name, fn in ENV_TABLES.items():
        out[name] = fn(base.get(name) or open(os.path.join(ENV_SRC, name.upper()), 'rb').read())
    return out


def label(s, h, color, size=13, weight='EB', outline=1.5, outline_fill=(255, 255, 255), **kw):
    """Single-line label exactly h px tall (ink centred vertically), cropped to its ink width."""
    img = tp.text(s, size, weight, fill=color, outline=outline, outline_fill=outline_fill, **kw)
    x0, y0, x1, y1 = tp.ink_bbox(img)
    img = img[y0:y1, x0:x1]
    if img.shape[0] > h:
        img = cv2.resize(img, (img.shape[1], h), interpolation=cv2.INTER_AREA)
    top = (h - img.shape[0]) // 2
    return np.pad(img, ((top, h - img.shape[0] - top), (0, 0), (0, 0)))


def squeeze(img, w):
    return cv2.resize(img, (w, img.shape[0]), interpolation=cv2.INTER_AREA)


def row_labels(a, env, recs, texts, color, row_end, h=16, gap=2, **kw):
    """Replace the labels cut by sprite records `recs` [(offset, (u, v, w, h))] with Korean
    `texts`, laid out left to right from the first label's u (squeezed to end before row_end)."""
    for _, (u, v, w, hh) in recs:
        a[v:v + hh, u:u + w] = (255, 255, 255, 0)
    imgs = [label(s, h, color, **kw) for s in texts]
    u0, v0 = recs[0][1][0], recs[0][1][1]
    total = sum(i.shape[1] for i in imgs) + gap * (len(imgs) - 1)
    if u0 + total > row_end:
        f = (row_end - u0 - gap * (len(imgs) - 1)) / sum(i.shape[1] for i in imgs)
        imgs = [squeeze(i, max(1, int(i.shape[1] * f))) for i in imgs]
    x = u0
    for (off, orig), img in zip(recs, imgs):
        w = img.shape[1]
        a[v0:v0 + h, x:x + w] = 0
        tp.paste(a, img, x, v0)
        sprite(env, off, orig, (x, v0, w, h))
        x += w + gap
    return a


# ------------------------------------------------------------------ SNS (sns.dat)

SNS = 'RESOURCE.DAT/sns.dat/sns_unique_image.dat/sns_common_%d.dds.phyre'
# side panel "Lv." + three parameter names per heroine: env_sns.dat records, Korean names as in
# env_player_first_status
SNS_LABELS = {
    0: ([(0x503, (407, 385, 16, 16)), (0x515, (425, 385, 42, 16)), (0x527, (469, 385, 30, 16))],
        ['여동생', '오타쿠', '교육'], (255, 120, 170), 511),
    1: ([(0x54f, (36, 32, 30, 15)), (0x561, (68, 32, 44, 16)), (0x573, (114, 32, 30, 16))],
        ['중2', '가정파', '천사'], (88, 11, 82), 272),
    2: ([(0x59b, (35, 32, 27, 16)), (0x5ad, (64, 32, 44, 16)), (0x5bf, (110, 32, 44, 16))],
        ['프로', '청순파', '반짝 스타'], (0, 161, 233), 272),
    3: ([(0x5e7, (36, 32, 43, 16)), (0x5f9, (81, 32, 42, 16)), (0x60b, (125, 32, 58, 16))],
        ['이중성', '내리막', '세계 진출'], (247, 49, 65), 272),
    4: ([(0x633, (36, 32, 58, 17)), (0x645, (96, 32, 44, 16)), (0x657, (142, 32, 40, 15))],
        ['디바', '힐링계', '레트로'], (99, 140, 11), 272),
}


@edit(*[SNS % i for i in range(5)])
def sns_common(a, path):
    i = int(path[-11])
    recs, texts, col, end = SNS_LABELS[i]
    row_labels(a, 'env_sns.dat', recs, texts, col, end)
    # 既読 (read) next to the reply arrow, same place in every heroine's sheet
    a[226:240, 391:422] = (255, 255, 255, 0)
    tp.place(a, label('읽음', 14, (149, 149, 149), size=13, weight='B', outline=0), (392, 226, 422, 240))
    return a


# parameter names on the shared sheet (SNS level-up popup, status radar, weekly result):
# (u, v, w, h) -> Korean; every one is cut by a record in each of these env files
@edit('RESOURCE.DAT/sns.dat/sns_common_image.dat/SNSpara_1.dds.phyre')
def sns_para(a, path):
    # level-up popup words: プロフェッショナル (pink) and スキルポイント (cut by env_sns 0x151a at
    # (704, 42, 182, 39)), heavy type with a white outline and a soft shadow
    a[0:82, 703:] = 0
    kw = dict(weight='EB', outline=2, outline_fill=(255, 255, 255), shadow=(2, 2, 1.5, (0, 0, 0, 150)))
    tp.place(a, tp.fit('프로페셔널', 300, 28, 27, fill=(249, 126, 174), **kw), (706, 3, 1020, 34), align='left')
    tp.place(a, tp.fit('스킬 포인트', 172, 28, 27, fill=(46, 22, 31), **kw), (706, 45, 882, 77), align='left')
    return a


PARAM_ENVS = {
    'env_sns.dat': [0x17be, 0x17d0, 0x17e2, 0x182e, 0x1840, 0x1852, 0x18c2, 0x18b0, 0x189e,
                    0x190e, 0x1920, 0x1932, 0x197e, 0x1990, 0x19a2],
    'env_status_menu.dat': [0x87c, 0x88e, 0x8a0, 0x8ec, 0x8fe, 0x910, 0x95c, 0x96e, 0x980,
                            0x9cc, 0x9de, 0x9f0, 0xa3c, 0xa4e, 0xa60],
    'env_weekly_result.dat': [0x720, 0x732, 0x744, 0x790, 0x7a2, 0x7b4, 0x800, 0x812, 0x824,
                              0x870, 0x882, 0x894, 0x8e0, 0x8f2, 0x904],
}
PARAM_LABELS = [   # in the order of the PARAM_ENVS offsets; colour by column
    ((2, 562, 40, 40), '여동생'), ((44, 562, 62, 40), '교육'), ((110, 562, 86, 38), '오타쿠'),
    ((2, 604, 64, 38), '중2'), ((68, 604, 62, 40), '천사'), ((132, 604, 86, 40), '가정파'),
    ((2, 646, 230, 38), '프로페셔널'), ((2, 686, 86, 38), '반짝 스타'), ((90, 686, 86, 38), '청순파'),
    ((2, 726, 86, 40), '이중성'), ((90, 726, 110, 40), '세계 진출'), ((202, 726, 84, 38), '내리막'),
    ((2, 768, 132, 40), '디바'), ((136, 768, 82, 38), '레트로'), ((220, 768, 88, 38), '힐링계'),
]
PARAM_COLORS = [(249, 126, 174), (11, 164, 233), (238, 157, 23)]
PARAM_ROWS = [(562, 2, 194), (604, 2, 310), (646, 2, 310), (686, 2, 310), (726, 2, 310),
              (768, 2, 310), (828, 2, 310), (866, 2, 310)]   # free strips of the sheet (v, u0, u1)


def pack_rows(imgs, rows, gap=4):
    """Greedy left-to-right placement of images into row strips; returns [(u, v)]."""
    pos = []
    r = 0
    x = rows[0][1]
    for img in imgs:
        while x + img.shape[1] > rows[r][2]:
            r += 1
            x = rows[r][1]
        pos.append((x, rows[r][0]))
        x += img.shape[1] + gap
    return pos


@edit('RESOURCE.DAT/sns.dat/sns_common_image.dat/common0_3.dds.phyre',
      'RESOURCE.DAT/weekly_result.dat/common_image.dat/common0_3.dds.phyre',
      'RESOURCE.DAT/status.dat/st_2.dds.phyre',
      'RESOURCE.DAT/sns.dat/sns_common_image.dat/status_2.dds.phyre')
def param_sheet(a, path):
    keep = a[562:594, 196:240].copy()                 # the » marker sits in the label block
    a[561:808, 0:312] = (255, 255, 255, 0)
    a[562:594, 196:240] = keep
    imgs = []
    for i, ((u, v, w, h), s) in enumerate(PARAM_LABELS):
        img = tp.text(s, 26, 'EB', fill=PARAM_COLORS[i % 3], outline=3, outline_fill=(255, 255, 255),
                      shadow=(2, 2, 1.5, (0, 0, 0, 170)), pad=4)
        x0, y0, x1, y1 = tp.ink_bbox(img)
        img = img[:, max(0, x0 - 1):x1 + 1]
        assert img.shape[0] <= 40, img.shape
        top = (h - img.shape[0]) // 2
        imgs.append(np.pad(img, ((max(0, top), max(0, h - img.shape[0] - top)), (0, 0), (0, 0)))[:h])
    for (orig, _), img, (u, v) in zip(PARAM_LABELS, imgs, pack_rows(imgs, PARAM_ROWS)):
        h, w = img.shape[:2]
        tp.paste(a, img, u, v)
        if path.startswith('RESOURCE.DAT/sns.dat'):    # one set of record edits for all copies
            for env, offs in PARAM_ENVS.items():
                off = offs[[p[0] for p in PARAM_LABELS].index(orig)]
                sprite(env, off, orig, (u, v, w, h), dx=(orig[2] - w) // 2)
    if path.endswith('status_2.dds.phyre'):          # older copy of the sheet, no HELP boxes
        return a
    # HELP boxes
    for (y0, y1), s in (((250, 282), '메시지 선택'), ((348, 380), '답글 선택')):
        a[y0:y1, 762:950] = (107, 71, 83, 230)
        tp.place(a, label(s, 22, (255, 255, 255), size=18, weight='B', outline=0), (767, y0, 950, y1),
                 align='left')
    return a


# ------------------------------------------------------------------ title menu / EXTRA

RAINBOW = [(144, 60, 136), (68, 104, 156), (0, 152, 180), (0, 168, 140), (40, 174, 84),
           (200, 200, 40), (240, 180, 40), (234, 110, 90), (228, 48, 132)]
EXTRA_LABELS = [   # env_extra.dat records keep their boxes: each label is centred inside its own
    ((146, 2, 591, 73), '프리 포토 세션'), ((740, 2, 227, 72), '시어터'),
    ((146, 78, 263, 73), 'CG 리스트'), ((412, 78, 326, 74), '뮤직'),
    ((740, 78, 278, 72), '스테이터스'), ((146, 154, 329, 73), '씬 리스트'),
    ((2, 778, 419, 73), 'CG 라이브러리'),
]


@edit('RESOURCE.DAT/title.dat/title_common_image.dat/omake_new_1.dds.phyre')
def extra_menu(a, path):
    for (u, v, w, h), s in EXTRA_LABELS:
        a[v:v + h, u:u + w] = (255, 255, 255, 0)
        img = tp.fit(s, w - 8, h - 4, 48, weight='EB', hgradient=RAINBOW, outline=5,
                     outline_fill=(255, 255, 255), shadow=(3, 3, 2.5, (40, 40, 40, 140)))
        tp.place(a, img, (u, v, u + w, v + h))
    return a


# ------------------------------------------------------------------ name tiles

TILE_DARK = (46, 22, 31)
HEROINES = [   # surname, given name, colour of the highlighted tile
    ('코우사카', '키리노', (233, 110, 156)), ('고코우', '루리', (88, 11, 82)),
    ('아라가키', '아야세', (0, 161, 233)), ('쿠루스', '카나코', (230, 0, 18)),
    ('타무라', '마나미', (99, 140, 11)),
]


def tile(ch, size, color=None, angle=0.0):
    """One name tile: white rounded square with a dark double border and dark glyph, or (color)
    a filled tile with white inner border and white glyph, rotated by `angle` degrees."""
    from PIL import ImageDraw
    ss = tp.SS
    S = size * ss
    pad = int(size * 0.25) * ss
    im = Image.new('RGBA', (S + 2 * pad, S + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = int(S * 0.13)
    o = pad
    if color:
        d.rounded_rectangle((o, o, o + S - 1, o + S - 1), r, fill=color + (255,))
        i = int(S * 0.07)
        d.rounded_rectangle((o + i, o + i, o + S - 1 - i, o + S - 1 - i), max(1, r - i),
                            outline=(255, 255, 255, 255), width=max(ss, int(S * 0.025)))
        fg = (255, 255, 255, 255)
    else:
        lw = max(ss, int(S * 0.022))
        d.rounded_rectangle((o, o, o + S - 1, o + S - 1), r, outline=TILE_DARK + (255,), width=lw)
        i = int(S * 0.065)
        d.rounded_rectangle((o + i, o + i, o + S - 1 - i, o + S - 1 - i), max(1, r - i),
                            fill=(255, 255, 255, 255), outline=TILE_DARK + (255,), width=lw)
        fg = TILE_DARK + (255,)
    f = tp.font('B' if size < 32 else 'R', int(S * 0.62))
    x0, y0, x1, y1 = d.textbbox((0, 0), ch, font=f)
    d.text((o + (S - (x1 - x0)) / 2 - x0, o + (S - (y1 - y0)) / 2 - y0), ch, font=f, fill=fg)
    if angle:
        im = im.rotate(angle, resample=Image.BICUBIC)
    a = np.array(im).astype(np.float32) / 255
    # premultiplied downsample
    a[:, :, :3] *= a[:, :, 3:4]
    W, H = im.width // ss, im.height // ss
    a = cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA)
    return tp._unpremul(a), pad // ss


def name_strip(sur, given, color, w, h=74):
    """Surname in small tiles over the given name in big tiles (first given-name tile
    highlighted, as in the Japanese strips), left-aligned in a w x h box."""
    out = np.zeros((h, w, 4), np.uint8)
    small, big = 24, 42
    for k, ch in enumerate(sur):
        t, p = tile(ch, small)
        tp.paste(out, t, 3 + k * (small + 2) - p, 2 - p)
    y = 2 + small + 4
    for k, ch in enumerate(given):
        t, p = tile(ch, big, color if k == 0 else None, angle=-10 if k == 0 else 0)
        tp.paste(out, t, 3 + k * (big + 3) - p, y - p)
    assert 3 + len(given) * (big + 3) <= w and 3 + len(sur) * (small + 2) <= w
    return out


@edit('RESOURCE.DAT/photo_select.dat/album_new_1.dds.phyre', 'RESOURCE.DAT/status.dat/album_new_1.dds.phyre',
      'RESOURCE.DAT/album.dat/album_1.dds.phyre', 'RESOURCE.DAT/status.dat/st_album_1.dds.phyre')
def album_names(a, path):
    # env_album.dat cuts the strips at (2, 2 + 76k), 224 wide (Kirino, Kuroneko) or 282 wide
    for k, (sur, given, col) in enumerate(HEROINES):
        w = 224 if k < 2 else 282
        v = 2 + 76 * k
        a[v:v + 74, 2:2 + w] = 0
        tp.paste(a, name_strip(sur, given, col, w), 2, v)
    return a


# heroine tabs (scene list, status menu): white names cut from the atlas by env records; the
# Korean names are wider, so they move to free atlas space and the records follow them
NICK = ['키리노', '쿠로네코', '아야세', '카나코', '마나미']
NAME_RECS = [(2, 26, 47, 24), (2, 52, 48, 23), (2, 88, 71, 23), (76, 88, 72, 24), (150, 88, 71, 24)]
NAME_ENVS = {'title.dat': ('env_scene_list.dat', [0x23a, 0x24c, 0x25e, 0x270, 0x282]),
             'status.dat': ('env_status_menu.dat', [0x308, 0x31a, 0x32c, 0x33e, 0x350])}


@edit('RESOURCE.DAT/title.dat/title_common_image.dat/scene_1.dds.phyre',
      'RESOURCE.DAT/status.dat/status_position_1.dds.phyre',
      'RESOURCE.DAT/weekly_result.dat/common_image.dat/status_position_1.dds.phyre')
def name_labels(a, path):
    for u, v, w, h in NAME_RECS:
        a[v:v + h, u:u + w] = 0
    x0, y, x1 = (100, 356, 512) if 'scene_1' in path else (714, 358, 1022)
    env = NAME_ENVS.get(path.split('/')[1])
    x = x0
    for i, (s, orig) in enumerate(zip(NICK, NAME_RECS)):
        img = label(s, 24, (255, 255, 255), size=22, weight='B', outline=0)
        w = img.shape[1]
        if x + w > x1:
            x, y = x0, y + 28
        assert not a[y:y + 24, x:x + w, 3].any(), (path, s)
        tp.paste(a, img, x, y)
        if env:
            sprite(env[0], env[1][i], orig, (x, y, w, 24), dx=(orig[2] - w) // 2, dy=(orig[3] - 24) // 2)
        x += w + 4
    return a


@edit('RESOURCE.DAT/status.dat/name_1.dds.phyre')
def name_tiles(a, path):
    # 108 px coloured tiles (white inner border 5 px in), two rows of the five heroines
    for k, x0 in enumerate((9, 133, 257, 381, 505)):
        for y0 in (2, 136):
            a[y0 + 8:y0 + 100, x0 + 8:x0 + 100, :3] = a[y0 + 20, x0 + 20, :3]
            tp.place(a, tp.fit(NICK[k], 82, 28, 24, weight='B'), (x0 + 8, y0 + 8, x0 + 100, y0 + 100))
    return a


# the weekly result stamps the leading parameter as a slanted brush word next to the photo:
# env_weekly_result.dat records (offset, original u, v, w, h) and the Codex brush lettering
# (assets/brush/wNN.png, black on white, one vertical column)
WEEK_WORDS = [
    [(0x4a4, (634, 2, 112, 121), 'w01'), (0x492, (634, 126, 98, 127), 'w02'),     # 오타쿠 교육
     (0x480, (634, 256, 103, 101), 'w03')],                                        # 여동생
    [(0x4de, (634, 2, 116, 152), 'w04'), (0x4cc, (634, 156, 109, 133), 'w05'),    # 가정파 천사
     (0x4ba, (634, 292, 110, 133), 'w06')],                                        # 중2
    [(0x4f4, (634, 2, 116, 154), 'w07'), (0x506, (634, 158, 110, 135), 'w08'),    # 청순파 반짝스타
     (0x518, (634, 296, 144, 158), 'w09')],                                        # 프로페셔널
    [(0x552, (634, 2, 112, 147), 'w10'), (0x52e, (634, 152, 112, 151), 'w11'),    # 내리막 이중성
     (0x540, (634, 306, 147, 144), 'w12')],                                        # 세계진출
    [(0x58c, (634, 2, 120, 150), 'w13'), (0x57a, (634, 154, 100, 127), 'w14'),    # 힐링계 레트로
     (0x568, (634, 284, 116, 151), 'w15')],                                        # 디바
]
WEEK_RED = (230, 0, 18)


def brush_word(name, glyph_w=58, max_h=205, angle=-10):
    """A brush word column leaning right like the Japanese stamps: red, white outline, shadow."""
    m = _lettering(os.path.join(charmap.ROOT, 'assets', 'brush', name + '.png'))
    h = min(max_h, int(m.shape[0] * glyph_w / m.shape[1]))
    w = int(m.shape[1] * h / m.shape[0])
    pad = m.shape[0] // 4
    im = Image.fromarray(np.pad(m, pad).astype(np.uint8) * 255).rotate(angle, Image.BICUBIC, expand=True)
    r = np.array(im) > 127
    ys, xs = np.nonzero(r)
    r = r[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    f = h / m.shape[0]
    img, _ = crayon(r, int(r.shape[1] * f), int(r.shape[0] * f), WEEK_RED, outline=2.2,
                    shadow=(-2, 2, 1.2, 0.5))
    x0, y0, x1, y1 = tp.ink_bbox(img)
    return img[max(0, y0 - 1):y1 + 1, max(0, x0 - 1):x1 + 1]


@edit(*['RESOURCE.DAT/weekly_result.dat/unipue_image.dat/week_end_%d.dds.phyre' % i for i in range(1, 6)])
def week_end(a, path):
    k = int(path[-11]) - 1
    sur, given, col = HEROINES[k]
    w = 224 if k < 2 else 281
    a[754:828, 2:2 + w] = 0
    tp.paste(a, name_strip(sur, given, col, w), 2, 754)
    a[:740, 632:] = 0
    v = 2
    for off, orig, name in WEEK_WORDS[k]:
        img = brush_word(name)
        h, w = img.shape[:2]
        assert v + h <= 740 and 634 + w <= a.shape[1], (name, v, h, w)
        tp.paste(a, img, 634, v)
        sprite('env_weekly_result.dat', off, orig, (634, v, w, h),
               dx=(orig[2] - w) // 2, dy=(orig[3] - h) // 2)
        v += h + 4
    return a


# ------------------------------------------------------------------ theater sign (extra theater)
# "きりりん&くろにゃん ～劇場～" on the marquee plaque of the theater stage background, also seen in
# the three theater movie thumbnails (screenshots of that stage at 0.375 scale)
SIGN_BOX = (527, 163, 756, 249)


def plaque_fill(a, box, mask):
    """Repaint the plaque (its pure-red pixels) and mask with a quadratic fit of its gradient."""
    x0, y0, x1, y1 = box
    r = a[y0:y1, x0:x1, :3].astype(np.float64)
    m = mask[y0:y1, x0:x1]
    ref = (r[:, :, 1] <= 8) & (r[:, :, 0] > 0) & ~ndimage.binary_dilation(m, iterations=6)
    yy, xx = np.mgrid[0:y1 - y0, 0:x1 - x0].astype(np.float64)
    basis = np.stack([np.ones_like(xx), xx, yy, xx * xx, xx * yy, yy * yy], -1)
    coef = np.linalg.lstsq(basis[ref], r[ref][:, 0], rcond=None)[0]
    red = np.clip(basis @ coef, 0, 255)
    # the glyphs' drop shadows are plaque-red too, only darker: repaint the whole plaque
    m = m | ((r[:, :, 1] <= 8) & (r[:, :, 0] > 0))
    sub = a[y0:y1, x0:x1]
    sub[m] = np.stack([red, np.zeros_like(red), np.zeros_like(red), np.full_like(red, 255)], -1)[m].astype(np.uint8)
    return a


SIGN_STYLE = dict(weight='EB', gradient=((255, 252, 222), (248, 186, 74)), outline=2.5,
                  outline_fill=(112, 44, 12), shadow=(2, 3, 1.2, (50, 0, 0, 230)))


@edit('RESOURCE.DAT/title.dat/title_common_image.dat/omake_bg_1.dds.phyre')
def theater_sign(a, path):
    x0, y0, x1, y1 = 505, 140, 775, 262      # wider than the plaque: its frame touches the border
    lab, n = ndimage.label(a[y0:y1, x0:x1, 1] > 8)
    m = np.zeros(a.shape[:2], bool)
    h, w = y1 - y0, x1 - x0
    for i, (sy, sx) in enumerate(ndimage.find_objects(lab), 1):
        if sy.start > 0 and sx.start > 0 and sy.stop < h and sx.stop < w:   # glyphs, not the frame
            m[y0:y1, x0:x1] |= lab == i
    plaque_fill(a, (x0, y0, x1, y1), ndimage.binary_dilation(m, iterations=4))
    tp.place(a, tp.fit('키리린&쿠로냥', 218, 36, 34, **SIGN_STYLE), (529, 168, 751, 208))
    tp.place(a, tp.text('~극장~', 28, **SIGN_STYLE), (560, 210, 720, 244))
    return a


THEATER_THUMB = 'RESOURCE.DAT/extra.dat/movie.dat/thumbnail0%d_Inst0%d.dds.phyre'


@edit(*[THEATER_THUMB % (k + 7, k + 1) for k in range(3)])
def theater_thumb(a, path):
    bg = 'RESOURCE.DAT/title.dat/title_common_image.dat/omake_bg_1.dds.phyre'
    jp = tex_dump.decode(originals([bg])[bg])
    ko = theater_sign(jp.copy(), bg)
    x0, y0, x1, y1 = SIGN_BOX
    s = 0.375
    tmpl = scale_rgba(jp[y0 - 4:y1 + 4, x0 - 4:x1 + 4], s)[:, :, :3]
    r = cv2.matchTemplate(np.ascontiguousarray(a[:, :, :3]), np.ascontiguousarray(tmpl), cv2.TM_CCOEFF_NORMED)
    _, v, _, (tx, ty) = cv2.minMaxLoc(r)
    assert v > 0.8, (path, v)
    new = scale_rgba(ko[y0 - 4:y1 + 4, x0 - 4:x1 + 4], s)
    old = scale_rgba(jp[y0 - 4:y1 + 4, x0 - 4:x1 + 4], s)
    ch = np.abs(new.astype(int) - old.astype(int)).max(2) > 6
    h, w = ch.shape
    sub = a[ty:ty + h, tx:tx + w]
    sub[ch] = new[ch]
    return a


# ------------------------------------------------------------------ Manami's SNS plate (first.dat)
# the other heroines' plates are English; Manami's is hand-lettered: まなみ, 田村麻奈実 and a
# vertical おふぃしゃる / えすえぬえす. The Korean lettering is from Codex (assets/plate).
PLATE_GREEN = (99, 140, 11)


def mask_paint(mask, w, h, color, shadow=None):
    """Bool lettering mask scaled to w x h in `color`, with an optional hard drop shadow
    (dx, dy, rgb). Returns RGBA with a 3 px margin."""
    ss = tp.SS
    big = cv2.resize(mask.astype(np.float32), (w * ss, h * ss), interpolation=cv2.INTER_AREA)
    m = 3 * ss
    big = np.pad(big, m)
    fa = cv2.resize(big, (w + 6, h + 6), interpolation=cv2.INTER_AREA)
    out = np.zeros(fa.shape + (4,), np.float32)
    if shadow:
        dx, dy, col = shadow
        out = tp._over(out, np.array(col, np.float32) / 255, np.roll(np.roll(fa, dy, 0), dx, 1))
    out = tp._over(out, np.array(color, np.float32) / 255, fa)
    return tp._unpremul(out)


@edit('FIRST.DAT/image_sharing.dat/plate_1.dds.phyre')
def manami_plate(a, path):
    r = a[:, :, :3].astype(int)
    off_green = np.abs(r - PLATE_GREEN).sum(2) > 60
    m = np.zeros(a.shape[:2], bool)
    for x0, y0, x1, y1 in [(282, 176, 442, 241), (286, 242, 437, 277)]:
        m[y0:y1, x0:x1] = off_green[y0:y1, x0:x1]
    m = ndimage.binary_dilation(m, iterations=1)
    m[178:280, 434:492] |= ndimage.binary_dilation(r[178:280, 434:492].min(2) > 150, iterations=2)  # white words
    tp.inpaint(a, m, 3)
    name = _lettering(os.path.join(charmap.ROOT, 'assets', 'plate', 'manami.png'))
    h = 54
    img = mask_paint(name, int(name.shape[1] * h / name.shape[0]), h, (255, 247, 153), (2, 3, (67, 69, 23)))
    tp.place(a, img, (284, 179, 440, 238))
    full = _lettering(os.path.join(charmap.ROOT, 'assets', 'plate', 'manami_full.png'))
    w = 140
    tp.place(a, mask_paint(full, w, int(full.shape[0] * w / full.shape[1]), (67, 69, 23)), (288, 244, 434, 274))
    for x, word in [(478, '오피셜'), (453, '에스엔에스')]:
        img = tp.text(word, 13, 'B', fill=(255, 255, 255), vertical=True, line_h=1.05)
        x0, y0, x1, y1 = tp.ink_bbox(img)
        tp.paste(a, img, x - (x0 + x1) // 2, (186 if word == '오피셜' else 196) - y0)
    return a


# ------------------------------------------------------------------ NOW LOADING: the PSP games' logos
# env_nowloading.dat shows "俺の妹が…ないポータブル" at (2, 2, 223, 138) and "…ポータブルが続くわけ
# がない" at (228, 2, 212, 124) of this atlas: slanted crayon titles with a ポータブル badge.
def badge(word, col, w, h, size, angle):
    from PIL import ImageDraw
    ss = tp.SS
    im = Image.new('RGBA', (w * ss, h * ss), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w * ss - 1, h * ss - 1), h * ss // 4, fill=col + (255,))
    a = np.array(im).astype(np.float32) / 255
    a[:, :, :3] *= a[:, :, 3:4]
    a = tp._unpremul(cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA))
    tp.place(a, tp.text(word, size, 'EB', fill=(255, 255, 255)), (0, 0, w, h))
    return np.array(Image.fromarray(a).rotate(angle, Image.BICUBIC, expand=True))


def portable_logo(col, sequel):
    out = np.zeros((480, 760, 4), np.uint8)
    tp.paste(out, lettering_layer(col, 1.0, outline=0, shadow=(0, 0, 1, 0), romaji_outline=0,
                                  romaji='■ore no imouto ga konnani kawaii wake ga nai portable'), 0, 0)
    ys, xs = np.nonzero(out[130:240, :, 3] > 64)
    end = xs.max()
    tp.paste(out, badge('포터블', col, 190, 74, 46, 12), end + 8, 112)
    if sequel:
        x, y = 150, 262
        for word, circle in [('이 ', False), ('계', True), ('속', True), ('될 리가 없어', False)]:
            img = tp.text(word, 50, 'EB', fill=(255, 255, 255) if circle else col)
            x0, y0, x1, y1 = tp.ink_bbox(img)
            if circle:
                from PIL import ImageDraw
                c = Image.new('RGBA', (66 * tp.SS, 66 * tp.SS), (0, 0, 0, 0))
                ImageDraw.Draw(c).ellipse((0, 0, 66 * tp.SS - 1, 66 * tp.SS - 1), fill=(142, 197, 85, 255))
                c = np.array(c).astype(np.float32) / 255
                c[:, :, :3] *= c[:, :, 3:4]
                c = tp._unpremul(cv2.resize(c, (66, 66), interpolation=cv2.INTER_AREA))
                tp.paste(out, c, x - 4, y - 8)
                tp.place(out, img, (x - 4, y - 8, x + 62, y + 58))
                x += 64
            else:
                tp.paste(out, img, x - x0, y + 25 - (y0 + y1) // 2)
                x += x1 - x0 + 6
        tp.paste(out, scale_rgba(tp.text('ga tsuzuku wake ga nai', 12, 'EB', fill=col), 1.6), 520, 236)
    rot = np.array(Image.fromarray(out).rotate(17, Image.BICUBIC, expand=True))
    x0, y0, x1, y1 = tp.ink_bbox(rot)
    return rot[y0:y1, x0:x1]


@edit('FIRST.DAT/image_sharing.dat/common_loading_1.dds.phyre')
def loading_logos(a, path):
    for (u, v, w, h), col, sequel in [((2, 2, 223, 138), (89, 214, 0), False),
                                      ((228, 2, 212, 124), (228, 132, 37), True)]:
        a[v:v + h, u:u + w] = 0
        logo = portable_logo(col, sequel)
        f = min((w - 2) / logo.shape[1], (h - 2) / logo.shape[0])
        tp.place(a, scale_rgba(logo, f), (u, v, u + w, v + h))
    return a


# ------------------------------------------------------------------ EXTRA menu thumbnails
# The EXTRA carousel shows 640 x 360 screenshots of each screen. Those that a new save can open
# are replaced by RPCS3 screenshots (F12) of the Korean screens, kept in work/thumb_cap (game
# imagery: not in the repository); the others get their text swapped in place.
THUMB = 'RESOURCE.DAT/title.dat/title_common_image.dat/thumb_%s.dds.phyre'
CAPTURES = os.path.join(charmap.ROOT, 'work', 'thumb_cap')


def capture(name):
    p = os.path.join(CAPTURES, name + '.png')
    if not os.path.exists(p):
        print(f'WARN no screenshot {p}: thumb_{name} keeps its Japanese text')
        return None
    img = cv2.resize(np.array(Image.open(p).convert('RGB')), (640, 360), interpolation=cv2.INTER_AREA)
    return np.dstack([img, np.full(img.shape[:2], 255, np.uint8)])


@edit(*[THUMB % n for n in ('CGlist', 'music', 'scene_list', 'status')])
def thumb_capture(a, path):
    c = capture(path.split('thumb_')[1].split('.')[0])
    return a if c is None else c


@edit(THUMB % 'theater')
def thumb_theater(a, path):
    c = capture('theater')
    if c is None:
        return a
    # the first slot plays a movie preview: show the Korean opening thumbnail instead
    op = 'RESOURCE.DAT/extra.dat/movie.dat/thumbnail01_op.dds.phyre'
    ko = movie_op(tex_dump.decode(originals([op])[op]), op)[:270, :480]
    c[28:163, 53:293] = cv2.resize(ko, (240, 135), interpolation=cv2.INTER_AREA)
    return c


def swap_text(a, erase, s, size, color=(0, 0, 0), ink='dark', at=None, width=None, align='left'):
    """Inpaint the `ink` ('dark' or 'light') pixels inside box `erase`, then write s there
    (vertically centred; left edge at `at` or the box's, squeezed to `width`)."""
    x0, y0, x1, y1 = erase
    r = a[y0:y1, x0:x1, :3].astype(int)
    m = np.zeros(a.shape[:2], bool)
    m[y0:y1, x0:x1] = r.max(2) < 170 if ink == 'dark' else r.min(2) > 215
    tp.inpaint(a, ndimage.binary_dilation(m, iterations=1), 2)
    w = width or (x1 - x0)
    img = tp.fit(s, w, y1 - y0 + 2, size, min_scale_x=0.6, weight='B', fill=color)
    left = x0 if at is None else at
    tp.place(a, img, (left, y0 - 1, left + w, y1 + 1), align=align)
    return a


@edit(THUMB % 'CGlibrary')
def thumb_cglibrary(a, path):
    ko = capture('CGlist')
    if ko is not None:      # the instruction line sits exactly where the CG list has it
        a[195:214, 150:496] = ko[195:214, 150:496]
    swap_text(a, (197, 326, 399, 341), '다 같이 갓 이터', 14, width=200)
    for box, t in [((142, 345, 223, 358), '코멘터리 1 재생'), ((250, 345, 331, 358), '코멘터리 2 재생'),
                   ((358, 345, 404, 358), '전체 화면'), ((430, 345, 512, 358), '슬라이드 쇼 시작')]:
        swap_text(a, box, t, 10, width=box[2] - box[0] + 6)
    return a


@edit(THUMB % 'free_photo')
def thumb_free_photo(a, path):
    swap_text(a, (300, 10, 626, 22), '의상・배경 조합에 따라 선택할 수 있는 POSE 수가 달라집니다.', 12,
              width=326, align='right')
    swap_text(a, (130, 49, 236, 60), '촬영을 설정합니다.', 11, color=(255, 255, 255), ink='light')
    for y, t in zip((220, 242, 264, 286, 308), ('키리노', '여름 사복', '없음', '없음', '교실')):
        swap_text(a, (462, y - 1, 494, y + 10), t, 11, color=(64, 64, 64), width=80)
    for box, t in [((188, 345, 207, 358), '결정'), ((250, 345, 270, 358), '뒤로'),
                   ((312, 345, 367, 358), '랜덤 설정'), ((409, 345, 473, 358), '세션 시작')]:
        swap_text(a, box, t, 10, width=box[2] - box[0] + 8)
    return a


# ------------------------------------------------------------------ SNS advice scroll (Saori)

HELP_ROLL_ERASE = [(200, 165, 760, 207), (140, 243, 650, 276), (140, 274, 868, 370),
                   (140, 378, 860, 410), (140, 408, 800, 456), (140, 466, 600, 498),
                   (140, 497, 850, 547)]
# (vertical centre, kind, text); [..] = red
HELP_ROLL = [
    (186, 'title', '아이돌 활동 매니저 지침서'),
    (260, 'head', '그 첫째, SNS로 아이돌을 키우는 것이외다'),
    (283, 'body', '・글 선택에 따라 [세 가지 방향으로 성장]해 나가는 것이외다'),
    (308, 'body', '・개중에는 [이벤트가 발생하는 글]도 있소이다'),
    (333, 'body', '・성장하는 방향에 따라 [이야기가 변화]하는 것이외다'),
    (358, 'body', '・[VIEW 수가 오르면] 아이돌의 [레벨이 오르거나], [이야기에 영향]을 주기도 하외다'),
    (392, 'head', '그 둘째, 아이돌과 대화하면 호감도가 오르는 것이외다'),
    (420, 'body', '・아이돌과의 대화에서 [선택지가 나왔을 때]는 [호감도를 올릴] 찬스이외다'),
    (444, 'body', '・호감도에 따라 [이야기가 분기]하는 것이외다'),
    (481, 'head', '그 셋째, 앨범을 활용하는 것이외다'),
    (510, 'body', '・사진은 [20장]까지 보존할 수 있소이다. [HDD에 내보내는] 것도 가능하외다'),
    (535, 'body', '・좋은 사진을 SNS의 [배너에 등록]하면 [VIEW 수가 오르는] 것이외다'),
]


@edit('RESOURCE.DAT/sns.dat/sns_unique_image.dat/help_roll.dds.phyre')
def help_roll(a, path):
    m = np.zeros(a.shape[:2], bool)
    for x0, y0, x1, y1 in HELP_ROLL_ERASE:
        m[y0:y1, x0:x1] = a[y0:y1, x0:x1, :3].min(2) < 240
    tp.inpaint(a, ndimage.binary_dilation(m, iterations=2), 3)
    style = {'title': (32, 'EB'), 'head': (22, 'EB'), 'body': (16, 'B')}
    for yc, kind, s in HELP_ROLL:
        size, weight = style[kind]
        img = tp.rich(s, size, weight, color=(0, 0, 0), accent=(252, 0, 0))
        limit = 860 - 150
        if img.shape[1] > limit:
            img = tp.rich(s, size, weight, color=(0, 0, 0), accent=(252, 0, 0), scale_x=limit / img.shape[1])
        x0, y0, x1, y1 = tp.ink_bbox(img)
        x = 486 - (x1 + x0) // 2 if kind == 'title' else 150 - x0
        tp.paste(a, img, x, yc - (y0 + y1) // 2)
    return a


# ------------------------------------------------------------------ boot screens (first.dat logo.dat)

CERO_LINES = [
    '게임 소프트웨어를 권리자의 허락 없이',
    '인터넷을 통해 전송・배포하는 행위,',
    '또한 위법한 인터넷 전송임을 알면서',
    '다운로드하는 행위는 법률로 엄격히 금지되어 있습니다.',
    '여러분의 이해와 협조를 부탁드립니다.',
]


@edit('FIRST.DAT/logo.dat/cero.dds.phyre')
def attention(a, path):
    x0, y0, x1, y1 = 125, 315, 790, 536
    r = a[y0:y1, x0:x1, :3].astype(int)
    ink = (r.max(2) < 200) | ((r[:, :, 0] > 180) & (r[:, :, 1] < 120))
    m = np.zeros(a.shape[:2], bool)
    m[y0:y1, x0:x1] = ink
    tp.inpaint(a, ndimage.binary_dilation(m, iterations=2), 3)
    head = tp.rich('주의', 30, 'EB', color=(252, 0, 0))
    hx0, hy0, hx1, hy1 = tp.ink_bbox(head)
    tp.paste(a, head, 131 - hx0, 337 - (hy0 + hy1) // 2)
    for i, s in enumerate(CERO_LINES):
        img = tp.rich(s, 24, 'B', color=(100, 100, 100))
        ix0, iy0, ix1, iy1 = tp.ink_bbox(img)
        tp.paste(a, img, 131 - ix0, 379 + 34 * i - (iy0 + iy1) // 2)
    return a


@edit('FIRST.DAT/logo.dat/tt04_attention.dds.phyre')
def fiction(a, path):
    x0, y0, x1, y1 = 372, 324, 1196, 398
    r = a[y0:y1, x0:x1, :3].astype(int)
    ink = (r[:, :, 0] > 230) & (r[:, :, 1] < 175) & (r[:, :, 2] > 135) & (r[:, :, 2] < 205)
    m = np.zeros(a.shape[:2], bool)
    m[y0:y1, x0:x1] = ink
    tp.inpaint(a, ndimage.binary_dilation(m, iterations=6), 5)
    for i, s in enumerate(['이 이야기는 픽션이며,', '등장하는 단체・인물 등의 명칭은 모두 가공의 것입니다.']):
        img = tp.rich(s, 30, 'B', color=(252, 120, 168), outline=2)
        ix0, iy0, ix1, iy1 = tp.ink_bbox(img)
        tp.paste(a, img, 378 - ix0, 341 + 39 * i - (iy0 + iy1) // 2)
    return a


@edit('FIRST.DAT/image_sharing.dat/size_1.dds.phyre')
def screen_size(a, path):
    r = a[484:576, 0:321]
    r[(r[:, :, :3].min(2) > 180) & (r[:, :, 3] > 0)] = (255, 255, 255, 0)
    for i, s in enumerate(['화면 크기를 조정합니다.', '표시 영역이 화면 안에 들어오도록', '설정해 주세요.']):
        img = tp.rich(s, 20, 'B', color=(255, 255, 255))
        if img.shape[1] > 316:
            img = tp.rich(s, 20, 'B', color=(255, 255, 255), scale_x=316 / img.shape[1])
        x0, y0, x1, y1 = tp.ink_bbox(img)
        tp.paste(a, img, 160 - (x0 + x1) // 2, 494 + 34 * i - (y0 + y1) // 2)
    return a


# ------------------------------------------------------------------ main.dat a001common (option sliders)

SLIDER_GLYPHS = [   # ink box of the kanji at the slider ends -> Korean syllable
    ((1297, 565, 1317, 583), '저'), ((1323, 569, 1343, 588), '고'),       # 遅 速 (speed)
    ((1161, 586, 1180, 606), '소'), ((1187, 585, 1206, 604), '대'),       # 小 大 (volume)
    ((1214, 587, 1233, 607), '연'), ((1240, 587, 1259, 607), '진'),       # 薄 濃 (window)
    ((1527, 523, 1546, 542), '장'), ((1527, 548, 1546, 567), '단'),       # 長 短
]


# the same slider ends in the title screen's OPTION (first.dat image_sharing.dat option_1)
OPTION1_GLYPHS = [
    ((150, 214, 169, 231), '저'), ((176, 218, 195, 236), '고'),          # 遅 速
    ((14, 235, 32, 254), '소'), ((40, 234, 58, 252), '대'),             # 小 大
    ((67, 236, 85, 255), '연'), ((93, 236, 111, 255), '진'),            # 薄 濃
    ((380, 172, 398, 190), '장'), ((380, 197, 398, 215), '단'),         # 長 短
]
SLIDERS = {'RESOURCE.DAT/main.dat/main_common_image.dat/a001common.dds.phyre': SLIDER_GLYPHS,
           'FIRST.DAT/image_sharing.dat/option_1.dds.phyre': OPTION1_GLYPHS}


@edit(*SLIDERS)
def option_sliders(a, path):
    for (x0, y0, x1, y1), s in SLIDERS[path]:
        a[y0 - 4:y1 + 4, x0 - 4:x1 + 4] = (0, 0, 0, 0)      # glyph + its 3px outline
        img = tp.fit(s, x1 - x0 + 3, y1 - y0 + 3, 19, weight='EB', outline=2,
                     outline_fill=(0, 0, 0, 128))
        tp.place(a, img, (x0 - 2, y0 - 2, x1 + 2, y1 + 2))
    return a


# ------------------------------------------------------------------ pvss.dat camera_1 (photo session HUD)

CAMERA_HELP = [   # text box inside the HELP plate (flat (107,71,83,230) fill) -> Korean
    ((1499, 847, 1660, 877), '시선 받기'),            # 目線をもらう
    ((1794, 799, 1960, 826), '셔터'),                 # シャッター
    ((1771, 896, 1950, 922), '스킬 리스트 열기'),      # スキルリストを開く
]


@edit('RESOURCE.DAT/pvss.dat/pvss_image.dat/camera_1.dds.phyre')
def camera_help(a, path):
    for (x0, y0, x1, y1), s in CAMERA_HELP:
        a[y0:y1, x0:x1] = (107, 71, 83, 230)
        img = tp.fit(s, x1 - x0 - 4, y1 - y0, 20, weight='B', shadow=(1, 1, 1.0, (0, 0, 0, 200)))
        tp.place(a, img, (x0 + 3, y0, x1, y1), align='left')
    return a


# ------------------------------------------------------------------ chat (MEETING) name plates
import build_typography


@edit(build_typography.PATH)
def typography(a, path):
    return build_typography.atlas(a, open(os.path.join(ENV_SRC, build_typography.ENV.upper()), 'rb').read())


ENV_TABLES[build_typography.ENV] = build_typography.env_table


# ------------------------------------------------------------------ XMB icon (PS3_GAME/ICON0.PNG)

def xmb_icon(path):
    """The 320 x 176 XMB icon with the Korean title: the flat magenta lettering above
    HappyenD is tilted 13 degrees; HappyenD (whose letters reach below y 92) stays."""
    src = np.array(Image.open(path).convert('RGBA'))
    a = src.astype(int)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    pink = (r > 170) & (r - g > 40) & (b > 60)
    pink[:, :135] = False                         # Kirino's blush on the left
    lab, _ = ndimage.label(pink, np.ones((3, 3)))
    jp = np.isin(lab, [i + 1 for i, sl in enumerate(ndimage.find_objects(lab)) if sl[0].stop <= 92])
    m = ndimage.binary_dilation(jp, iterations=2) & ~ndimage.binary_dilation(pink & ~jp, iterations=1)
    out = src.copy()
    tp.inpaint(out, m, 4)
    col = tuple(int(c) for c in np.median(a[jp & (r - g > 120)][:, :3], 0))
    lay = lettering_layer(col, 1.0, outline=0, shadow=(0, 0, 1, 0), romaji_outline=0)
    x0, y0, x1, y1 = tp.ink_bbox(lay)
    lay = np.pad(lay[y0:y1, x0:x1], ((40, 40), (40, 40), (0, 0)))
    lay = np.array(Image.fromarray(lay).rotate(-13, Image.BICUBIC, expand=True))
    x0, y0, x1, y1 = tp.ink_bbox(lay)
    lay = scale_rgba(lay[y0:y1, x0:x1], 165 / (x1 - x0))
    return tp.paste(out, lay, 142, 4)


# ------------------------------------------------------------------ build

def _wanted():
    by_arc = {}
    for p in EDITS:
        if p in SEPARATE:
            continue
        arc, top, _ = p.split('/', 2)
        by_arc.setdefault(arc, {}).setdefault(top, set()).add(p)
    return by_arc


def originals(paths=None):
    """{path: original .phyre bytes} for the registered edits (or the given paths)."""
    want = set(paths or [p for p in EDITS if p not in SEPARATE])
    out = {}
    tops = {}
    for p in want:
        arc, top, _ = p.split('/', 2)
        tops.setdefault(arc, set()).add(top)
    for arc, names in tops.items():
        f = open(os.path.join(USRDIR, arc), 'rb')
        buf = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        for e in gpda.parse(buf):
            if e['name'] not in names:
                continue
            gpda.walk(gpda.get_data(buf, e), f'{arc}/{e["name"]}',
                      lambda p, d, ee, depth: out.__setitem__(p, d) if p in want else None)
    return out


def build():
    res = {}
    for path, d in sorted(originals().items()):
        img = apply(path, tex_dump.decode(d))
        arc, rest = path.split('/', 1)
        res.setdefault(arc, {})[rest] = tp.encode(d, img)
    return res


def preview(filt=''):
    out = os.path.join(charmap.ROOT, 'work', 'tex_ko')
    paths = [p for p in EDITS if filt in p]
    for path, d in sorted(originals(paths).items()):
        jp = tex_dump.decode(d)
        ko = apply(path, jp)
        assert tex_dump.decode(tp.encode(d, ko)).tobytes() == ko.tobytes(), path
        dst = os.path.join(out, path.replace('/', os.sep))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        Image.fromarray(ko).save(dst + '.png')
        print(path)


if __name__ == '__main__':
    if sys.argv[1:2] == ['preview']:
        preview(sys.argv[2] if len(sys.argv) > 2 else '')
