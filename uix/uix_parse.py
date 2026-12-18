#!/usr/bin/env python3
"""UIX (Microsoft.Iris Markup) UIB reader — WP10 build (version 0x509).
Format reference: ZuneDev/MicrosoftIris (UIX/Microsoft/Iris/Markup/CompiledMarkupLoader.cs, ByteCodeReader.cs).

NOTE (2026-12 fix): the shared string table layout was wrong before.  At
binaryDataTableOffset the WP10 file stores

    u32 stringBlobSize      (byte length of the string blob; NOT the count)
    u32 stringCount         (3173 for startmenu/uib_47.bin)
    u32 offsets[count+1]    relative to off+8; offsets[count] == stringBlobSize
    ... ReadString payloads ...

(the old code read `count=75843` = stringBlobSize, and used base=off+4.)
See uix_sections.py for the other table sections and README §「对象区以外的表」.
"""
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
    """uib_47: the shared string table (res://StartMenu!_DataTable.uib).

    WP10 layout (corrected):  stringBlobSize u32, stringCount u32,
    offsets[count+1] u32 (relative to off+8), then the ReadString payloads.
    """
    def __init__(self, path=None):
        path = path or os.path.join(SH, 'uib_47.bin')
        d = open(path, 'rb').read()
        self.d = d
        bc = ByteCode(d, 21)       # header(21) ; uri is NULL for uib_47
        uri = bc.string()
        assert uri is None, uri
        off = bc.u32()             # binaryDataTableOffset
        self.off = off
        self.blob_size, self.count = struct.unpack_from('<II', d, off)
        self.base = off + 8        # offsets are relative to here
        self._offsets = [struct.unpack_from('<I', d, self.base + i*4)[0]
                         for i in range(self.count + 1)]
        self.cache = {}

    def offsets(self, i):
        return self._offsets[i]

    def raw(self, i):
        return self.base + self._offsets[i]

    def get(self, i):
        if i in self.cache: return self.cache[i]
        s = None
        if 0 <= i < self.count:
            try:
                s = ByteCode(self.d, self.raw(i)).string()
            except Exception:
                s = None
        self.cache[i] = s; return s

if __name__ == '__main__':
    dt = DataTable()
    print('blobSize', dt.blob_size, 'count', dt.count, 'check',
          dt.offsets(dt.count) == dt.blob_size)
    for i in (0, 1, 2, 3, 1301, 218, 219, 220):
        print(i, repr(dt.get(i)))
