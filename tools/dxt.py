import numpy as np
def _c565(c):
    r = ((c >> 11) & 31) * 255 // 31; g = ((c >> 5) & 63) * 255 // 63; b = (c & 31) * 255 // 31
    return np.stack([r, g, b], -1)
def decode_dxt5(data, w, h):
    nb = (w // 4) * (h // 4)
    b = np.frombuffer(data[:nb * 16], dtype=np.uint8).reshape(nb, 16)
    a0 = b[:, 0].astype(np.int32); a1 = b[:, 1].astype(np.int32)
    abits = np.zeros(nb, dtype=np.uint64)
    for i in range(6): abits |= b[:, 2 + i].astype(np.uint64) << np.uint64(8 * i)
    pal = np.zeros((nb, 8), dtype=np.int32)
    pal[:, 0] = a0; pal[:, 1] = a1
    big = a0 > a1
    for i in range(1, 7):
        pal[:, 1 + i] = np.where(big, ((7 - i) * a0 + i * a1) // 7, 0)
    for i in range(1, 5):
        pal[:, 1 + i] = np.where(~big, ((5 - i) * a0 + i * a1) // 5, pal[:, 1 + i])
    pal[:, 6] = np.where(~big, 0, pal[:, 6]); pal[:, 7] = np.where(~big, 255, pal[:, 7])
    aidx = np.stack([((abits >> np.uint64(3 * k)) & np.uint64(7)).astype(np.int32) for k in range(16)], 1)
    alpha = np.take_along_axis(pal, aidx, 1)
    c0 = b[:, 8].astype(np.int32) | (b[:, 9].astype(np.int32) << 8)
    c1 = b[:, 10].astype(np.int32) | (b[:, 11].astype(np.int32) << 8)
    cb = b[:, 12].astype(np.uint32) | (b[:, 13].astype(np.uint32) << 8) | (b[:, 14].astype(np.uint32) << 16) | (b[:, 15].astype(np.uint32) << 24)
    p0 = _c565(c0); p1 = _c565(c1)
    cpal = np.stack([p0, p1, (2 * p0 + p1) // 3, (p0 + 2 * p1) // 3], 1)
    cidx = np.stack([((cb >> (2 * k)) & 3).astype(np.int32) for k in range(16)], 1)
    rgb = np.take_along_axis(cpal, cidx[:, :, None].repeat(3, 2), 1)
    rgba = np.concatenate([rgb, alpha[:, :, None]], 2).astype(np.uint8)  # nb,16,4
    rgba = rgba.reshape(h // 4, w // 4, 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(h, w, 4)
    return rgba
