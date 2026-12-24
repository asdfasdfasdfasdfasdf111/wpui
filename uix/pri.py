#!/usr/bin/env python3
"""Minimal reader for Windows resource PRI files (magic `mrm_pri2`).

Reversed layout (verified against Microsoft.WindowsCalculator.Stub.pri,
Comms.Apps.Calls.pri, Microsoft.Music.pri, systemsettings.phone.pri):

  file header (32 bytes)
    +0x00  8s  'mrm_pri2'
    +0x08  u16 minor?  u16 1
    +0x0c  u32 file size
    +0x10  u32 section table offset (0x20)
    +0x14  u32 data base (all section data offsets are relative to it)
    +0x18  u16 section count
    +0x1a  u16 0xffff
    +0x1c  u32 0

  section table: count * 32 bytes
    +0x00  16s  name  ('[mrm_dataitem] ', '[mrm_hschemaex] ', ...)
    +0x10  u32 0, u32 0
    +0x18  u32 data offset (relative to header +0x14)
    +0x1c  u32 data size

  [mrm_dataitem] section
    +0x00  16s  '[mrm_dataitem] '
    +0x10  u32 0, u32 0, u32 section size, u32 0
    +0x20  u32 0
    +0x24  u16 item count, u16 flags
    +0x28  u32 data size
    +0x2c  u16 0
    +0x2e  count * (u16 offset, u16 length)   -> relative to data start
    data start = O + 0x2c + 4*count

  Each item is either the bytes of a string (UTF-8 or UTF-16LE, both occur),
  or a (u32 offset, u32 length) pointer into the same dataitem (Music/Video).

Usage:
    python3 uix/pri.py <file.pri>          # dump dataitem strings
"""
import struct
import sys


def sections(d):
    hdr = struct.unpack_from('<8sHHII IHH I', d, 0)
    if hdr[0] != b'mrm_pri2':
        raise ValueError('not a PRI file')
    tbl, base, cnt = hdr[4], hdr[5], hdr[6]
    out = []
    for i in range(cnt):
        off = tbl + i * 32
        name = d[off:off + 16].rstrip(b'\0 ').decode('ascii', 'ignore')
        _a, _b, o, s = struct.unpack_from('<IIII', d, off + 16)
        out.append((name, base + o, s))
    return out


def dataitems(d):
    """-> list of (section offset, size, [(offset, length)]) for each [mrm_dataitem]."""
    res = []
    for name, O, S in sections(d):
        if name != '[mrm_dataitem]':
            continue
        try:
            count = struct.unpack_from('<H', d, O + 0x24)[0]
            if count == 0 or count > 5000:
                continue
            pairs = [struct.unpack_from('<HH', d, O + 0x2c + 4 * j) for j in range(count)]
            data = O + 0x2c + 4 * count
            if data + max(o + l for o, l in pairs) > O + S + 2:
                continue
            res.append((O, S, pairs))
        except Exception:
            continue
    return res


def _bad(s):
    return ('\ufffd' in s) or any(ord(c) < 0x20 and c not in '\t\n\r' for c in s)


def _decode(b):
    """Decode one item: UTF-8 if valid and control-char-free; else UTF-16LE (even length);
    else best effort. (UTF-16LE CJK like '自动规则' = ea 81 a8 52 c4 89 19 52 is valid UTF-8
    but contains control chars, so the control check catches it.)"""
    b = b.rstrip(b'\0')
    if not b:
        return ''
    u = None
    try:
        u = b.decode('utf-8')
        if not _bad(u):
            return u
    except Exception:
        u = None
    if len(b) % 2 == 0:
        w = b.decode('utf-16le', 'ignore')
        if not _bad(w):
            return w
    if u is not None:
        return u
    return b.decode('utf-8', 'replace')


def strings(d):
    """-> list of blocks; each block is a list of decoded strings."""
    out = []
    for O, S, pairs in dataitems(d):
        data = O + 0x2c + 4 * len(pairs)
        blk = []
        for o, l in pairs:
            raw = d[data + o:data + o + l]
            # pointer item (Music/Video style): 8 bytes = u32 offset,u32 length into O
            if len(raw) == 8:
                a, b = struct.unpack('<II', raw)
                if 0 < a < S and 0 < b <= S and a + b <= S:
                    raw = d[O + a:O + a + b]
            blk.append(_decode(raw))
        out.append(blk)
    return out


def main():
    d = open(sys.argv[1], 'rb').read()
    for i, name in enumerate(('sections',)):
        pass
    for name, O, S in sections(d):
        print(name, hex(O), hex(S))
    for bi, blk in enumerate(strings(d)):
        print('== dataitem block', bi, 'strings', len(blk))
        for si, s in enumerate(blk):
            print('  %d %r' % (si, s))


if __name__ == '__main__':
    main()
