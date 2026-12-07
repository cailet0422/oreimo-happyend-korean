"""Compiled script (.obj) parser for OreImo Happy End."""
import struct
def parse(d):
    n, start = struct.unpack('<II', d[:8])
    p = start; ins = []
    for i in range(n):
        sz = struct.unpack('<I', d[p:p+4])[0]
        op = struct.unpack('<H', d[p+4:p+6])[0]
        ins.append([p, sz, op, d[p+6:p+sz]])
        p += sz
    return d[:start], ins, d[p:]
def find_strings(pl):
    """heuristic: list of (offset, length_chars, str) in payload"""
    out = []; q = 0
    while q + 4 <= len(pl):
        L = struct.unpack('<I', pl[q:q+4])[0]
        if 0 < L < 2000 and q + 4 + 2*L <= len(pl):
            try:
                s = pl[q+4:q+4+2*L].decode('utf-16-le')
            except UnicodeDecodeError:
                q += 2; continue
            if all(0x20 <= ord(c) < 0xfffe for c in s) and any(ord(c) > 0x3000 or c.isalnum() or c in '-?' for c in s):
                out.append((q, L, s)); q += 4 + 2*L; continue
        q += 2
    return out
