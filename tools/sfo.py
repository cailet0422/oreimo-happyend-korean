"""Minimal PARAM.SFO string editor."""
import struct


def read(data):
    """[(key, fmt, len, max_len, data offset)]"""
    magic, ver, kt, dt, n = struct.unpack_from('<4sIIII', data, 0)
    assert magic == b'\0PSF', magic
    out = []
    for i in range(n):
        ko, fmt, ln, mx, do = struct.unpack_from('<HHIII', data, 20 + i * 16)
        key = data[kt + ko:data.index(b'\0', kt + ko)].decode()
        out.append((key, fmt, ln, mx, dt + do))
    return out


def get_str(data, key):
    for k, fmt, ln, mx, off in read(data):
        if k == key:
            return data[off:off + ln].rstrip(b'\0').decode('utf-8')
    raise KeyError(key)


def set_str(data, key, value):
    data = bytearray(data)
    for i, (k, fmt, ln, mx, off) in enumerate(read(data)):
        if k == key:
            assert fmt == 0x0204, (key, hex(fmt))
            b = value.encode('utf-8') + b'\0'
            assert len(b) <= mx, (key, len(b), mx)
            data[off:off + mx] = b + b'\0' * (mx - len(b))
            struct.pack_into('<I', data, 20 + i * 16 + 4, len(b))
            return bytes(data)
    raise KeyError(key)
