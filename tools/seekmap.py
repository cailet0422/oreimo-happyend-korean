"""first.dat/seekmap.dat: text index of resource.dat used by the game to seek files directly.

Line format (CP932, CRLF, tab-indented by depth):
  archive: "<raw name> <abs offset> <size> <crc> <flag> <child count> "
  file:    "<raw name> <abs offset> <size> <crc> "
<raw name> is the GPDA name including its trailing padding spaces.
crc = CRC-32/MPEG-2 (poly 04C11DB7, init FFFFFFFF, no reflection, no xorout) of the stored bytes.
"""
import struct, zlib

_REV = bytes(int(f'{i:08b}'[::-1], 2) for i in range(256))


def crc_mpeg2(data):
    r = zlib.crc32(bytes(data).translate(_REV)) ^ 0xFFFFFFFF
    return int(f'{r:032b}'[::-1], 2)


def entries_raw(buf):
    count = struct.unpack_from('<I', buf, 0x14)[0]
    out = []
    for i in range(count):
        off, flag, size, noff = struct.unpack_from('<QQQQ', buf, 0x18 + i * 32)
        nl = struct.unpack_from('<I', buf, noff)[0]
        raw = bytes(buf[noff + 4:noff + 4 + nl])
        out.append((off, flag, size, raw))
    return out


def lines_for(buf, base, depth, crc_cache=None):
    """Lines for the children of GPDA `buf` located at absolute offset `base`."""
    out = []
    for off, flag, size, raw in entries_raw(buf):
        data = buf[off:off + size]
        name = raw.decode('cp932')
        c = crc_mpeg2(data)
        ind = '\t' * depth
        if bytes(data[:8]) == b'GPDA64BY':
            sub = entries_raw(data)
            out.append(f'{ind}{name} {base + off} {size} {c} {flag} {len(sub)} ')
            out += lines_for(data, base + off, depth + 1)
        else:
            out.append(f'{ind}{name} {base + off} {size} {c} ')
    return out


def subtree_span(lines, idx):
    """Index range [idx, end) of the line at idx and all its descendants."""
    d = len(lines[idx]) - len(lines[idx].lstrip('\t'))
    end = idx + 1
    while end < len(lines) and (len(lines[end]) - len(lines[end].lstrip('\t'))) > d:
        end += 1
    return idx, end


def patch(text, top_line, name, new_lines):
    """Replace the subtree of top-level child `name` and the resource.dat header line."""
    lines = text.split('\r\n')
    lines[0] = top_line
    idx = next(i for i, l in enumerate(lines) if l.startswith('\t') and not l.startswith('\t\t')
               and l.strip().split(' ')[0] == name)
    a, b = subtree_span(lines, idx)
    lines[a:b] = new_lines
    return '\r\n'.join(lines)
