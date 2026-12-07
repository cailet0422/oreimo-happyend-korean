"""Vectorised DXT5 (BC3) encoder tuned for font atlases (white glyphs on alpha)."""
import numpy as np


def _blocks(rgba):
    h, w, _ = rgba.shape
    return rgba.reshape(h // 4, 4, w // 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(-1, 16, 4)


def _alpha_block(a):
    """a: (n,16) int. Returns (n,8) uint8 encoded alpha blocks."""
    n = a.shape[0]
    amax = a.max(1); amin = a.min(1)
    # mode 8: a0 > a1, 8 interpolated values
    a0 = amax.copy(); a1 = amin.copy()
    same = a0 == a1
    a0 = np.where(same & (a0 < 255), a0 + 1, a0)
    a1 = np.where(same & (a0 == amax) & (amax == 255), a1 - 1, a1)
    a0 = np.where(same & (amax == 255), 255, a0)
    pal8 = np.zeros((n, 8), np.int32)
    pal8[:, 0] = a0; pal8[:, 1] = a1
    for i in range(1, 7):
        pal8[:, 1 + i] = ((7 - i) * a0 + i * a1) // 7
    d8 = np.abs(a[:, :, None] - pal8[:, None, :])
    i8 = d8.argmin(2); e8 = d8.min(2).sum(1)
    # mode 6: a0 <= a1, 6 interpolated + 0 and 255
    mid = np.where((a > 0) & (a < 255), a, -1)
    has = (mid >= 0).any(1)
    lo = np.where(has, np.where(mid >= 0, mid, 999).min(1), 0)
    hi = np.where(has, mid.max(1), 255)
    lo = np.minimum(lo, hi)
    pal6 = np.zeros((n, 8), np.int32)
    pal6[:, 0] = lo; pal6[:, 1] = hi
    for i in range(1, 5):
        pal6[:, 1 + i] = ((5 - i) * lo + i * hi) // 5
    pal6[:, 6] = 0; pal6[:, 7] = 255
    d6 = np.abs(a[:, :, None] - pal6[:, None, :])
    i6 = d6.argmin(2); e6 = d6.min(2).sum(1)
    use6 = e6 < e8
    idx = np.where(use6[:, None], i6, i8).astype(np.uint64)
    e0 = np.where(use6, lo, a0).astype(np.uint8)
    e1 = np.where(use6, hi, a1).astype(np.uint8)
    bits = np.zeros(n, np.uint64)
    for k in range(16):
        bits |= idx[:, k] << np.uint64(3 * k)
    out = np.zeros((n, 8), np.uint8)
    out[:, 0] = e0; out[:, 1] = e1
    for k in range(6):
        out[:, 2 + k] = ((bits >> np.uint64(8 * k)) & np.uint64(0xFF)).astype(np.uint8)
    return out


def _to565(c):
    return ((c[..., 0].astype(np.int32) * 31 + 127) // 255 << 11) | \
           ((c[..., 1].astype(np.int32) * 63 + 127) // 255 << 5) | \
           ((c[..., 2].astype(np.int32) * 31 + 127) // 255)


def _from565(v):
    r = ((v >> 11) & 31) * 255 // 31; g = ((v >> 5) & 63) * 255 // 63; b = (v & 31) * 255 // 31
    return np.stack([r, g, b], -1)


def _color_block(rgb):
    """rgb: (n,16,3) int. Returns (n,8) uint8 (4-colour mode, bounding-box endpoints)."""
    n = rgb.shape[0]
    cmax = rgb.max(1); cmin = rgb.min(1)
    c0 = _to565(cmax); c1 = _to565(cmin)
    swap = c0 < c1
    c0, c1 = np.where(swap, c1, c0), np.where(swap, c0, c1)
    p0 = _from565(c0); p1 = _from565(c1)
    pal = np.stack([p0, p1, (2 * p0 + p1) // 3, (p0 + 2 * p1) // 3], 1)  # n,4,3
    d = ((rgb[:, :, None, :] - pal[:, None, :, :]) ** 2).sum(3)
    idx = d.argmin(2).astype(np.uint32)
    idx = np.where((c0 == c1)[:, None], 0, idx)
    bits = np.zeros(n, np.uint32)
    for k in range(16):
        bits |= idx[:, k] << np.uint32(2 * k)
    out = np.zeros((n, 8), np.uint8)
    out[:, 0] = c0 & 0xFF; out[:, 1] = c0 >> 8
    out[:, 2] = c1 & 0xFF; out[:, 3] = c1 >> 8
    for k in range(4):
        out[:, 4 + k] = (bits >> np.uint32(8 * k)) & 0xFF
    return out


def encode_blocks(blocks):
    """blocks: (n,16,4) uint8 -> (n,16) uint8."""
    b = blocks.astype(np.int32)
    return np.concatenate([_alpha_block(b[:, :, 3]), _color_block(b[:, :, :3])], 1)


def encode(rgba, original=None, dirty=None):
    """Encode an HxWx4 image. If `original` (DXT5 bytes) and `dirty` (HxW bool) are given,
    only blocks touching dirty pixels are re-encoded; the rest keep their original bytes."""
    h, w, _ = rgba.shape
    blocks = _blocks(rgba)
    if original is None or dirty is None:
        return encode_blocks(blocks).tobytes()
    out = np.frombuffer(original[:blocks.shape[0] * 16], np.uint8).reshape(-1, 16).copy()
    dm = dirty.reshape(h // 4, 4, w // 4, 4).transpose(0, 2, 1, 3).reshape(-1, 16).any(1)
    if dm.any():
        out[dm] = encode_blocks(blocks[dm])
    return out.tobytes()
