#!/usr/bin/env python3
"""Scan UIB pre-object area for per-class export records (WP10).

Record shape (verified on uib_31 @88 / uib_10 @1613):
    ff ff ff ff | u32 A | u32 B | [4a padding] | u32 0 | u32 n | n * u32
Offsets are RELATIVE TO objectStart (same as jump targets) -- verified:
uib_31 A=1032 B=854 -> +906 = 1760/1938 both land on instruction boundaries;
its 7 array values also 7/7 land on boundaries.
"""
import struct, sys, glob, os
from uix_disasm import disasm

def scan(fn):
    d = open(fn, 'rb').read()
    os_, oe_ = struct.unpack_from('<II', d, 9)
    ins, _ = disasm(d, os_, oe_)
    rel = {o - os_ for o, _, _, _ in ins}
    out = []
    for i in range(0, os_ - 20):
        if d[i:i+4] != b'\xff\xff\xff\xff':
            continue
        A, B = struct.unpack_from('<II', d, i + 4)
        if not (A == 0xffffffff or A in rel):
            continue
        if not (B == 0xffffffff or B in rel):
            continue
        if A == 0xffffffff and B == 0xffffffff:
            continue
        j = i + 12
        while j < os_ and d[j] == 0x4a:
            j += 1
        z, n = struct.unpack_from('<II', d, j)
        if z != 0 or n > 64:
            continue
        if n == 0:
            out.append((i, A, B, 0))
            continue
        vals = struct.unpack_from('<%dI' % n, d, j + 8)
        if all(v in rel for v in vals):
            out.append((i, A, B, n))
    return out

if __name__ == '__main__':
    files = sys.argv[1:] or sorted(glob.glob('startmenu/uib_*.bin'))
    tot = 0
    for fn in files:
        r = scan(fn)
        if r:
            print(f'{os.path.basename(fn):16s} {len(r):2d}  ' + ' '.join(f'@{i}(n={n})' for i, _, _, n in r))
            tot += len(r)
    print('total', tot)
