"""PhyreEngine (PS3) single-texture .dds.phyre files: ARGB8 swizzled / DXT5 linear.

ARGB8 pixels are stored PS3-swizzled (Morton order: x bit, then y bit, extra high bits of the
longer side on top), 4 bytes per pixel in B,G,R,A order, rows bottom-up.
`decode` returns an upright HxWx4 RGBA uint8 array; `encode` is its inverse.
"""
import struct
import numpy as np


def info(d):
    i = d.find(b'PTexture2D\x00')
    if i < 0:
        raise ValueError('not a PTexture2D phyre')
    fmt = d[i + 11:d.index(b'\x00', i + 11)].decode()
    return fmt


def _morton(w, h):
    """index[y, x] -> linear swizzled pixel index."""
    xs = np.arange(w, dtype=np.int64)
    ys = np.arange(h, dtype=np.int64)
    lw, lh = w.bit_length() - 1, h.bit_length() - 1
    m = min(lw, lh)
    ix = np.zeros(w, np.int64)
    iy = np.zeros(h, np.int64)
    for b in range(m):
        ix |= ((xs >> b) & 1) << (2 * b)
        iy |= ((ys >> b) & 1) << (2 * b + 1)
    for b in range(m, lw):
        ix |= ((xs >> b) & 1) << (m + b)
    for b in range(m, lh):
        iy |= ((ys >> b) & 1) << (m + b)
    return iy[:, None] | ix[None, :]


def decode_argb8(d, w, h):
    n = w * h * 4
    raw = np.frombuffer(d[len(d) - n:], np.uint8).reshape(-1, 4)
    img = raw[_morton(w, h)]            # h, w, 4 (B,G,R,A) bottom-up
    img = img[:, :, [2, 1, 0, 3]]
    return np.flipud(img).copy()


def encode_argb8(d, img):
    h, w, _ = img.shape
    n = w * h * 4
    px = np.flipud(img)[:, :, [2, 1, 0, 3]]
    raw = np.empty((w * h, 4), np.uint8)
    raw[_morton(w, h).ravel()] = px.reshape(-1, 4)
    return bytes(d[:len(d) - n]) + raw.tobytes()
