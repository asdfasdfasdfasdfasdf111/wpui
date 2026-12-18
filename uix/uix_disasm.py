#!/usr/bin/env python3
"""UIX object-section (OpCode) linear disassembler for WP10 10586 uixn.dll.
Opcode table: opcode_layouts.json (61 opcodes; operand layouts recovered from uixn FUN_10067450 tbh table)."""
import struct, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
LAY = None

def load_layouts():
    global LAY
    if LAY is None:
        d = json.load(open(os.path.join(HERE, 'opcode_layouts.json')))
        LAY = {o['op']: o for o in d['opcodes']}
    return LAY

def operand_len(op, data, i):
    """return (length, note) or None if unknown"""
    lay = load_layouts()[op]
    ob = lay['operand_bytes']
    if isinstance(ob, int):
        return ob, ''
    s = str(ob)
    if op == 50:
        sel = data[i+2]
        return (11 if sel == 3 else 9), f'sel={sel}'
    if op == 52:
        sel = data[i+2+0+0+0] if False else data[i+2]
        return (15 if sel == 3 else 13), f'sel={sel}'
    if op == 5:
        return None, 'variable (typeSchema blob)'
    return None, s

def disasm(data, start, end=None, maxn=10000):
    end = len(data) if end is None else end
    i = start
    out = []
    while i < end and len(out) < maxn:
        op = data[i]
        if op < 1 or op > 61:
            out.append((i, op, None, 'BAD-OPCODE'))
            break
        ln, note = operand_len(op, data, i+1)
        if ln is None:
            out.append((i, op, None, 'UNKNOWN-LEN ' + note))
            break
        out.append((i, op, data[i+1:i+1+ln].hex(), note))
        i += 1 + ln
    return out, i

if __name__ == '__main__':
    import sys
    f = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'startmenu/uib_01.bin')
    d = open(f, 'rb').read()
    os_, oe_ = struct.unpack_from('<II', d, 9)
    print('object section', os_, oe_, 'len', oe_-os_)
    ins, p = disasm(d, os_, oe_)
    for off, op, opl, note in ins:
        g = load_layouts()[op]['name_guess'] if 1 <= op <= 61 else '?'
        print(f'{off:4d} op={op:<3} {g or "":30s} {opl or "":26s} {note}')
    print('end', p, 'of', oe_, 'OK' if p == oe_ else 'MISMATCH')
