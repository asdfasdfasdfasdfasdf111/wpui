#!/usr/bin/env python3
"""UIX (Microsoft.Iris Markup) UIB reader — WP10 build (version 0x509).
Format reference: ZuneDev/MicrosoftIris (UIX/Microsoft/Iris/Markup/CompiledMarkupLoader.cs, ByteCodeReader.cs)."""
import struct, sys, os

SH = os.path.join(os.path.dirname(__file__), 'startmenu')

class ByteCode:
    def __init__(self, d, pos=0):
        self.d = d; self.p = pos
    def u8(self):
        v = self.d[self.p]; self.p += 1; return v
    def u16(self):
        v = struct.unpack_from('<H', self.d, self.p)[0]; self.p += 2; return v
    def i32(self):
        v = struct.unpack_from('<i', self.d, self.p)[0]; self.p += 4; return v
    def u32(self):
        v = struct.unpack_from('<I', self.d, self.p)[0]; self.p += 4; return v
    def string(self):
        n = self.u16()
        if n == 0xffff: return None
        if n & 0x8000:
            n &= 0x7fff
            s = self.d[self.p:self.p+n].decode('latin1'); self.p += n
        else:
            s = self.d[self.p:self.p+n*2].decode('utf-16le', 'replace'); self.p += n*2
        return s

class DataTable:
    """uib_47: the shared string table (res://StartMenu!_DataTable.uib)"""
    def __init__(self, path=None):
        path = path or os.path.join(SH, 'uib_47.bin')
        d = open(path, 'rb').read()
        self.d = d
        bc = ByteCode(d, 21)
        uri = bc.string()          # NULL
        assert uri is None
        off = bc.u32()             # binaryDataTableOffset
        self.off = off
        self.count = struct.unpack_from('<i', d, off)[0]
        self.base = off + 4        # offset array base
        self.cache = {}
    def offsets(self, i):
        return struct.unpack_from('<I', self.d, self.base + i*4)[0]
    def raw(self, i):
        o = self.offsets(i)
        return self.base + o
    def get(self, i):
        if i in self.cache: return self.cache[i]
        p = self.raw(i)
        for delta in (0, 4, 2):
            try:
                s = ByteCode(self.d, p+delta).string()
            except Exception:
                continue
            if s and all(31 < ord(c) < 0x3000 for c in s[:20]) and '\ufffd' not in s:
                self.cache[i] = s; return s
        s = None
        self.cache[i] = s; return s

if __name__ == '__main__':
    dt = DataTable()
    print('count', dt.count, 'base', dt.base)
    for i in (0, 1, 2, 3, 1301, 0x541, 0x558):
        print(i, repr(dt.get(i)))
