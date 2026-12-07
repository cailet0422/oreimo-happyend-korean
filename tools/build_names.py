"""Speaker name plates.

The message window shows the speaker's name as a pre-rendered image cut from
main.dat/main_common_image.dat/a001common.dds.phyre (2048x1024 ARGB8).
env/env_message_window.dat holds the cut-out table at 0x294:
  u32 count (108), then 26-byte records indexed by the script speaker id:
    u8 plate (0 short, 1 long), 5 bytes 0,
    u16 screen x, u16 screen y, u16 u, u16 v, u16 w, u16 h, u16 draw w, u16 draw h,
    u8[4] RGBA name colour.
The name is centred on the plate: x + w/2 = 278 (short plate) or 312 (long plate).

build(atlas_rgba, env_bytes) -> (new_atlas, new_env): clears the old Japanese names,
renders the Korean ones into the free space of the name block and rewrites the table.
"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import charmap

TTF = os.path.join(charmap.ROOT, 'assets', 'fonts', 'NanumSquareRoundB.ttf')
TABLE = 0x294
REC = 26
REGION = (228, 556, 1118, 1024)        # x0, y0, x1, y1 of the name block in the upright atlas
CENTER = {0: 278, 1: 312}
SHORT_MAX = 116                         # widest name that still fits the short plate
PX = 22
H = 24
SS = 4

NAMES = [
    '쿄우스케', '키리노', '쿠로네코', '아야세', '카나코', '마나미', '사오리', '세나',
    '아카기', '다이스케', '요시노', '브리짓', '히나타', '타마키', '록', '할아버지',
    '카나타', '미사키', '미카가미', '사야카', '야미네코', '카미네코', '루리', '흑카나',
    '백카나', '스태프', '카메라맨', '심사위원', 'AD', '감독', '젊은이', '트레이너',
    '사회자', '오빠 역', '토모에', '남자아이', '남자아이 A', '남자아이 B', '여자아이', '여자아이 A',
    '여자아이 B', '겁먹은 아이', '아이들', '스태프 A', '스태프 B', '오타쿠 A', '오타쿠 B', '오타쿠들',
    '팬 일동', '점원', '사장', '사무소', '의상', '메이크업', '팬 A', '팬 B',
    '리포터', '행인 A', '행인 B', '편집자', '캐스터', 'MC', '연인 A', '연인 B',
    '행인 C', '행인 D', '관객', '배우', '선수 A', '선수 B', '선수 C', '두 사람',
    '세 사람', '모두', 'DJ', '매니저', '노래 언니', '팬클럽 일동', '팬클럽 회장', '인터뷰어',
    '장내 방송', '내레이터', '???', '루돌프', '쁘띠 키리노', '프로듀서', '구경꾼 A', '구경꾼 B',
    '구경꾼 C', '구경꾼 D', '구경꾼 E', '구경꾼 F', '미아', '목장 주인', '동급생 A', '동급생 B',
    '선생님', '경찰관 A', '경찰관 B', '동급생 B', '경찰관', '군중', '교사', '회장',
    '마츠오', '캐스트 A', '캐스트 B', '오타쿠 C',
]
# id 99 shares 警察官's image in the original although every line using it is 同級生Ｂ.


def parse(env):
    n = struct.unpack_from('<I', env, TABLE)[0]
    out = []
    for i in range(n):
        o = TABLE + 4 + i * REC
        r = dict(zip(('x', 'y', 'u', 'v', 'w', 'h', 'dw', 'dh'), struct.unpack_from('<8H', env, o + 6)))
        r['plate'] = env[o]
        r['pre'] = bytes(env[o:o + 6])
        r['col'] = bytes(env[o + 22:o + 26])
        out.append(r)
    return out


def render(text, rgb, font):
    """White (or `rgb`) anti-aliased text, H px tall, tight width."""
    big = Image.new('L', (len(text) * PX * SS * 2 + 8 * SS, H * SS), 0)
    d = ImageDraw.Draw(big)
    # vertical centring on a Hangul reference glyph
    t, b = font.getbbox('한')[1], font.getbbox('한')[3]
    oy = (H * SS - (b - t)) // 2 - t
    d.text((4 * SS, oy), text, font=font, fill=255)
    a = np.array(big)
    cols = np.nonzero(a.max(0))[0]
    a = a[:, cols[0]:cols[-1] + 1]
    w = -(-a.shape[1] // SS)
    a = np.pad(a, ((0, 0), (0, w * SS - a.shape[1])))
    al = np.array(Image.fromarray(a).resize((w, H), Image.LANCZOS))
    img = np.zeros((H, w, 4), np.uint8)
    img[:, :, :3] = rgb
    img[:, :, 3] = al
    return img


def _fits(occ, x, y, w, h):
    return not occ[y:y + h, x:x + w].any()


def build(atlas, env):
    atlas = atlas.copy()
    recs = parse(env)
    assert len(recs) == len(NAMES)
    font = ImageFont.truetype(TTF, PX * SS)
    # clear every referenced Japanese name: whole glyph components touching its rect
    # (a few glyphs overhang their rect by a pixel or two)
    x0, y0, x1, y1 = REGION
    lab, _ = ndimage.label(atlas[y0:y1, x0:x1, 3] > 0, np.ones((3, 3)))
    kill = np.zeros(atlas.shape[:2], bool)
    for r in recs:
        kill[r['v']:r['v'] + r['h'], r['u']:r['u'] + r['w']] = True
    ids = np.unique(lab[kill[y0:y1, x0:x1]])
    kill[y0:y1, x0:x1] |= np.isin(lab, ids[ids > 0])
    atlas[kill] = (255, 255, 255, 0)
    occ = np.ones(atlas.shape[:2], bool)
    occ[y0:y1, x0:x1] = False
    al = atlas[:, :, 3] > 0
    # dilate the remaining content by 2px so names never touch it
    dil = al.copy()
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            dil |= np.roll(np.roll(al, dy, 0), dx, 1)
    occ |= dil
    placed = {}
    out = bytearray(env)
    for i, (r, name) in enumerate(zip(recs, NAMES)):
        rgb = (0, 0, 0) if i == 21 else (255, 255, 255)
        key = (name, rgb)
        if key not in placed:
            img = render(name, rgb, font)
            h, w = img.shape[:2]
            pos = None
            for y in range(y0, y1 - h + 1, 2):
                for x in range(x0, x1 - w + 1, 2):
                    if _fits(occ, x, y, w, h):
                        pos = (x, y)
                        break
                if pos:
                    break
            if pos is None:
                raise SystemExit(f'name plate atlas full at {i} {name}')
            x, y = pos
            atlas[y:y + h, x:x + w] = img
            occ[max(0, y - 2):y + h + 2, max(0, x - 2):x + w + 2] = True
            placed[key] = (x, y, w, h)
        u, v, w, h = placed[key]
        plate = 0 if w <= SHORT_MAX else 1
        sx = CENTER[plate] - w // 2
        sy = 550
        o = TABLE + 4 + i * REC
        out[o] = plate
        struct.pack_into('<8H', out, o + 6, sx, sy, u, v, w, h, w, h)
    return atlas, bytes(out), placed


if __name__ == '__main__':
    a = np.array(Image.open(sys.argv[1]).convert('RGBA'))
    env = open(sys.argv[2], 'rb').read()
    na, ne, placed = build(a, env)
    Image.fromarray(na).save(sys.argv[3])
    for k, v in placed.items():
        print(k[0], v)
