#!/usr/bin/env python3
"""最小 REGF(hive) 读取器（W10M 的 SOFTWARE/SYSTEM hive；cell 偏移相对 0x1000）。

用法:
  python3 uix/regdump.py <hive> --find NAME     # 按值名全字节扫描（快，不必走全树）
  python3 uix/regdump.py <hive> --path 'A\\B\\C'  # 从根走到 key，打印其所有值
"""
import sys, struct

BASE = 0x1000

class Hive:
    def __init__(self, path):
        self.d = open(path, 'rb').read()

    def cell(self, off):
        o = BASE + off
        sz = struct.unpack_from('<i', self.d, o)[0]
        if sz > 0:
            return None
        return self.d[o + 4: o + 4 - sz]

    def nk(self, off):
        c = self.cell(off)
        nlen = struct.unpack_from('<H', c, 0x48)[0]
        return (c[0x4c:0x4c + nlen].decode('latin1'),
                struct.unpack_from('<I', c, 0x14)[0],
                struct.unpack_from('<I', c, 0x1c)[0],
                struct.unpack_from('<I', c, 0x24)[0],
                struct.unpack_from('<I', c, 0x28)[0])

    def subkeys(self, sl):
        c = self.cell(sl); sig = c[:2]; out = []
        if sig in (b'lf', b'lh'):
            n = struct.unpack_from('<H', c, 2)[0]
            for i in range(n):
                out.append(struct.unpack_from('<I', c, 4 + 8 * i)[0])
        elif sig == b'li':
            n = struct.unpack_from('<H', c, 2)[0]
            for i in range(n):
                out.append(struct.unpack_from('<I', c, 4 + 4 * i)[0])
        elif sig == b'ri':
            n = struct.unpack_from('<H', c, 2)[0]
            for i in range(n):
                out += self.subkeys(struct.unpack_from('<I', c, 4 + 4 * i)[0])
        return out

    def vk_at_rec(self, rec):
        """rec = 记录起点（文件偏移，指向 'vk' 的 size 字段之后）"""
        c = self.d[rec: rec + 0x40]
        nlen = struct.unpack_from('<H', c, 2)[0]
        dsz = struct.unpack_from('<i', c, 4)[0]
        doff = struct.unpack_from('<I', c, 8)[0]
        typ = struct.unpack_from('<I', c, 0xc)[0]
        name = c[0x14:0x14 + nlen].decode('latin1')
        if dsz & 0x80000000:
            data = c[8: 8 + (dsz & 0x7fffffff)]
        else:
            data = (self.cell(doff) or b'')[:dsz] if dsz > 0 else b''
        return name, typ, data

    def find_value(self, name):
        b = name.encode(); out = []
        i = self.d.find(b)
        while i >= 0:
            rec = i - 0x14
            try:
                if struct.unpack_from('<H', self.d, rec + 2)[0] == len(b):
                    out.append(self.vk_at_rec(rec))
            except Exception:
                pass
            i = self.d.find(b, i + 1)
        return out

def main():
    h = Hive(sys.argv[1])
    if '--find' in sys.argv:
        name = sys.argv[sys.argv.index('--find') + 1]
        for n, typ, data in h.find_value(name):
            print('%s type=%d size=%d %s' % (n, typ, len(data), data[:64].hex()))
    elif '--path' in sys.argv:
        path = sys.argv[sys.argv.index('--path') + 1].split('\\')
        off = 0x20
        for comp in path:
            nm, ns, sl, nv, vl = h.nk(off)
            hit = None
            for so in h.subkeys(sl):
                if h.nk(so)[0].lower() == comp.lower():
                    hit = so; break
            if hit is None:
                print('not found', comp); return
            off = hit
        nm, ns, sl, nv, vl = h.nk(off)
        print('key', nm, 'values', nv)
        if nv and vl != 0xffffffff:
            c = h.cell(vl)
            for i in range(nv):
                rec = BASE + struct.unpack_from('<I', c, 4 * i)[0]
                n, typ, data = h.vk_at_rec(rec)
                print(' %-40s type=%d %s' % (n, typ, data[:64].hex()))
    else:
        print(__doc__)

if __name__ == '__main__':
    main()
