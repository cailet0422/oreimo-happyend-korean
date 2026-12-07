"""FONT.GF (OreImo Happy End PS3) reader/writer.

Layout: "FONT" u32 total, u32 count, u32 0, then count x (u32 offset, u32 size) at 0x10.
Entries 0..count-2: PHYR texture pages (header 3994 bytes + DXT5 512x512, stored bottom-up).
Last entry: glyph table, 10 bytes per glyph: u16 code, u16 page, u16 x, u16 y, u8 w, u8 h
(sorted by code; x,y measured from the top of the page image).
"""
import struct, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from dxt import decode_dxt5

PAGE_HDR = 3994
W = H = 512


def read(path):
    f = open(path, 'rb').read()
    magic, total, count = struct.unpack_from('<4sII', f, 0)
    assert magic == b'FONT'
    ents = [struct.unpack_from('<II', f, 16 + i * 8) for i in range(count)]
    pages = []
    for o, s in ents[:-1]:
        raw = f[o:o + s]
        img = decode_dxt5(raw[PAGE_HDR:], W, H)
        pages.append({'hdr': raw[:PAGE_HDR], 'img': np.flipud(img).copy()})
    o, s = ents[-1]
    t = f[o:o + s]
    glyphs = [list(struct.unpack_from('<HHHHBB', t, i * 10)) for i in range(s // 10)]
    return {'head': f[:16 + count * 8], 'pages': pages, 'glyphs': glyphs, 'raw': f}


def write(path, font, encode):
    """encode: function(rgba HxWx4 uint8, top-down) -> DXT5 bytes (bottom-up handled here)."""
    count = len(font['pages']) + 1
    blobs = []
    for p in font['pages']:
        data = p.get('dxt')
        if data is None:
            data = encode(np.flipud(p['img']).copy())
        blobs.append(p['hdr'] + data)
    glyphs = sorted(font['glyphs'], key=lambda g: g[0])
    blobs.append(b''.join(struct.pack('<HHHHBB', *g) for g in glyphs))
    head_len = 16 + count * 8
    head_len = (head_len + 127) // 128 * 128  # original: first page at 0x80
    out = bytearray(head_len)
    off = head_len
    ents = []
    for b in blobs:
        ents.append((off, len(b)))
        out += b
        off += len(b)
    struct.pack_into('<4sII', out, 0, b'FONT', len(out), count)
    for i, (o, s) in enumerate(ents):
        struct.pack_into('<II', out, 16 + i * 8, o, s)
    open(path, 'wb').write(out)
