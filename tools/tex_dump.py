"""Find and decode the PhyreEngine textures of the UI archives, to look for Japanese text.

  python tools/tex_dump.py [out dir]     # default work/tex_jp; writes <archive path>.png + index.tsv

Every *.phyre holding one PTexture2D is decoded (ARGB8 swizzled or linear, DXT1/3/5) and saved
upright as RGBA PNG. index.tsv lists path, format, width, height, mip levels.
"""
import mmap, os, re, struct, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import charmap, dxt, gpda, phyre_tex

USRDIR = os.path.join(charmap.ROOT, 'work', 'game_jp', 'PS3_GAME', 'USRDIR')
# archives with 2D UI art (3D models, motions, voices, backgrounds and event CGs are skipped)
FIRST = ['image_sharing.dat', 'loading_image.dat', 'logo.dat', 'saveicon.dat']
RESOURCE = ['album.dat', 'character_icon.dat', 'chat.dat', 'dlc.dat', 'effect.dat', 'extra.dat',
            'free_view_acc_image.dat', 'free_view_acc_image_big.dat', 'free_view_image.dat',
            'graduate_data.dat', 'loading_image.dat', 'main.dat', 'photo_select.dat', 'pvss.dat',
            'skill.dat', 'sns.dat', 'speak.dat', 'status.dat', 'status_default_bg.dat',
            'status_frame.dat', 'title.dat', 'tutorial_texture.dat', 'weekly_result.dat']

# CellGcmTexture: format, mipmap, dimension (2), cubemap (0), remap, width, height, depth (1)
GCM = re.compile(rb'([\x81-\xbf])([\x01-\x0d])\x02\x00....(..)(..)\x00\x01', re.S)
ARGB8, DXT1, DXT3, DXT5 = 0x85, 0x86, 0x87, 0x88
LN = 0x20                      # linear (not swizzled) flag


def texinfo(d):
    """(format without LN flag, linear?, width, height, mips) or None."""
    if b'PTexture2D' not in d:
        return None
    m = None
    for m in GCM.finditer(d, 0, min(len(d), 0x4000)):
        pass
    if not m:
        return None
    f = m.group(1)[0]
    w, h = struct.unpack('>H', m.group(3))[0], struct.unpack('>H', m.group(4))[0]
    return f & ~LN & 0xff | 0x80, bool(f & LN), w, h, m.group(2)[0]


def level_sizes(fmt, w, h, mips):
    out = []
    for _ in range(mips):
        if fmt == ARGB8:
            out.append(w * h * 4)
        else:
            out.append(max(1, w // 4) * max(1, h // 4) * (8 if fmt == DXT1 else 16))
        w, h = max(1, w // 2), max(1, h // 2)
    return out


def decode_dxt1(data, w, h):
    nb = (w // 4) * (h // 4)
    b = np.frombuffer(data[:nb * 8], np.uint8).reshape(nb, 8)
    c0 = b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8)
    c1 = b[:, 2].astype(np.int32) | (b[:, 3].astype(np.int32) << 8)
    cb = b[:, 4].astype(np.uint32) | (b[:, 5].astype(np.uint32) << 8) | \
        (b[:, 6].astype(np.uint32) << 16) | (b[:, 7].astype(np.uint32) << 24)
    p0, p1 = dxt._c565(c0), dxt._c565(c1)
    four = (c0 > c1)[:, None]
    p2 = np.where(four, (2 * p0 + p1) // 3, (p0 + p1) // 2)
    p3 = np.where(four, (p0 + 2 * p1) // 3, 0)
    pal = np.stack([p0, p1, p2, p3], 1)
    a = np.stack([np.full(nb, 255), np.full(nb, 255), np.full(nb, 255),
                  np.where(c0 > c1, 255, 0)], 1)
    idx = np.stack([((cb >> (2 * k)) & 3).astype(np.int32) for k in range(16)], 1)
    rgb = np.take_along_axis(pal, idx[:, :, None].repeat(3, 2), 1)
    al = np.take_along_axis(a, idx, 1)
    rgba = np.concatenate([rgb, al[:, :, None]], 2).astype(np.uint8)
    return rgba.reshape(h // 4, w // 4, 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(h, w, 4)


def data_offset(d, fmt, w, h, mips):
    return len(d) - sum(level_sizes(fmt, w, h, mips))


def decode(d):
    """Upright RGBA array of the top mip level, or None."""
    ti = texinfo(d)
    if not ti:
        return None
    fmt, linear, w, h, mips = ti
    o = data_offset(d, fmt, w, h, mips)
    top = d[o:o + level_sizes(fmt, w, h, 1)[0]]
    if fmt == ARGB8:
        if linear:
            img = np.frombuffer(top, np.uint8).reshape(h, w, 4)[:, :, [2, 1, 0, 3]]
            return np.flipud(img).copy()
        return phyre_tex.decode_argb8(d[:o] + top, w, h)
    if fmt == DXT1:
        return decode_dxt1(top, w, h)
    if fmt == DXT5:
        return dxt.decode_dxt5(top, w, h)
    return None


def walk_archives():
    for arc, names in (('FIRST.DAT', FIRST), ('RESOURCE.DAT', RESOURCE)):
        f = open(os.path.join(USRDIR, arc), 'rb')
        buf = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        for e in gpda.parse(buf):
            if e['name'] not in names:
                continue
            found = []
            gpda.walk(gpda.get_data(buf, e), f'{arc}/{e["name"]}',
                      lambda p, d, ee, depth: found.append((p, d)))
            for p, d in found:
                if p.lower().endswith('.phyre'):
                    yield p, d


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(charmap.ROOT, 'work', 'tex_jp')
    os.makedirs(out, exist_ok=True)
    rows = []
    for p, d in walk_archives():
        ti = texinfo(d)
        if not ti:
            continue
        img = decode(d)
        fmt, linear, w, h, mips = ti
        rows.append(f'{p}\t{fmt:#x}{"L" if linear else ""}\t{w}\t{h}\t{mips}')
        if img is None:
            continue
        dst = os.path.join(out, p.replace('/', os.sep) + '.png')
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        Image.fromarray(img, 'RGBA').save(dst)
    open(os.path.join(out, 'index.tsv'), 'w', encoding='utf-8').write('\n'.join(rows) + '\n')
    print(len(rows), 'textures')


if __name__ == '__main__':
    main()
