#!/usr/bin/env python3
"""WP10 (uib version 0x509) Microsoft.Iris UIX `.uib` — table-section reader.

Scope: only the tables *outside* the object section.  The object section
(header.objectStart..objectEnd) is left untouched (byte-code stream).

Layouts below were derived by aligning Zune UIX 4.8 source
(UIX/Microsoft/Iris/Markup/CompiledMarkupLoader.cs) with the real bytes of
startmenu/uib_00..47.bin.  Every claim in this file is annotated with the
byte offsets it was verified against.

Header (13 bytes before the uri string, not 16 like Zune):
    0x00  u32  'UIB\\x1a' magic
    0x04  u32  version = 0x509            (Zune expects 1012 = 0x3f4)
    0x08  u8   flags                      (0 everywhere, 1 for uib_47 = DataTable)
    0x09  u32  objectStart
    0x0d  u32  objectEnd
    0x11  u32  id                         (0x80000000|n for most files, 0, …)
    0x15        ReadString uri            (u16 len, bit15=1 -> ASCII)
    if uri == NULL: u32 binaryDataTableOffset

Shared DataTable (uib_47, res://StartMenu!_DataTable.uib):
    off+0  u32  stringBlobSize   (75843 at off=53498)   -- NOT the string count
    off+4  u32  stringCount      (3173)
    off+8  u32  offsets[count+1] relative to off+8; offsets[count] == blobSize
           strings (ReadString) starting at off+8 + offsets[0], in order.

Table prefix that follows the header in every non-DataTable file:
    A) u16 n1; n1 * u32            (unidentified ids, values look like hashes)
    B) u16 n2; n2 * (u32 strIdx, u16 tag, u32 val)
       -> strIdx resolves through the shared DataTable to a type / symbol name
"""

import json
import os
import struct
import sys

MAGIC = b"UIB\x1a"
VERSION = 0x0509
DEFAULT_DATATABLE = "uib_47.bin"


# --------------------------------------------------------------------------- #
# primitives
# --------------------------------------------------------------------------- #
def read_string(d, p):
    """ByteCodeReader.ReadString (Zune): u16 n; 0xffff=>None; bit15=>ASCII."""
    n = struct.unpack_from("<H", d, p)[0]
    if n == 0xFFFF:
        return None, p + 2
    if n & 0x8000:
        n &= 0x7FFF
        return d[p + 2:p + 2 + n].decode("latin1"), p + 2 + n
    return d[p + 2:p + 2 + 2 * n].decode("utf-16le", "replace"), p + 2 + 2 * n


class DataTable:
    """uib_47 shared string table (WP10 layout, see module docstring)."""

    def __init__(self, data, offset):
        self.data = data
        self.offset = offset
        self.blob_size, self.count = struct.unpack_from("<II", data, offset)
        self.base = offset + 8
        self.offsets = [struct.unpack_from("<I", data, self.base + 4 * i)[0]
                        for i in range(self.count + 1)]
        self._cache = {}

    def __len__(self):
        return self.count

    def get(self, i):
        if i in self._cache:
            return self._cache[i]
        s = None
        if 0 <= i < self.count:
            s, _ = read_string(self.data, self.base + self.offsets[i])
        self._cache[i] = s
        return s

    def all(self):
        return [self.get(i) for i in range(self.count)]

    def check(self):
        """Consistency: last offset == blob size and all offsets sane."""
        return (self.offsets[self.count] == self.blob_size
                and all(self.offsets[i] <= self.blob_size for i in range(self.count + 1)))


# --------------------------------------------------------------------------- #
# header / DataTable file
# --------------------------------------------------------------------------- #
def parse_header(d):
    if d[0:4] != MAGIC:
        raise ValueError("not a UIB file")
    version = struct.unpack_from("<I", d, 4)[0]
    flags = d[8]
    obj_start, obj_end, ident = struct.unpack_from("<III", d, 9)
    uri, p = read_string(d, 0x15)
    hdr = {
        "magic": "UIB\\x1a",
        "version": version,
        "flags": flags,
        "objectStart": obj_start,
        "objectEnd": obj_end,
        "id": ident,
        "uri": uri,
    }
    if ident & 0x80000000:
        hdr["idIndex"] = ident & 0x7FFFFFFF
    if uri is None:
        hdr["binaryDataTableOffset"] = struct.unpack_from("<I", d, p)[0]
        p += 4
    hdr["headerEnd"] = p
    return hdr, p


def parse_datatable(data, off):
    dt = DataTable(data, off)
    return dt, {
        "offset": off,
        "stringBlobSize": dt.blob_size,
        "stringCount": dt.count,
        "offsetsBase": dt.base,
        "firstStringOffset": dt.base + dt.offsets[0],
        "consistent": dt.check(),
    }


def parse_datatable_file(d):
    """uib_47: header(uri NULL) -> binaryDataTableOffset, then deps + member table."""
    hdr, p = parse_header(d)
    out = {"size": len(d), "header": hdr, "uri": None}
    off = hdr["binaryDataTableOffset"]
    dt, info = parse_datatable(d, off)
    info["strings"] = dt.all()
    out["dataTable"] = info

    # --- dependencies: u16 count + count * u32 string index -----------------
    dep_off = p
    n = struct.unpack_from("<H", d, p)[0]
    p += 2
    deps = []
    for _ in range(n):
        deps.append(dt.get(struct.unpack_from("<I", d, p)[0]))
        p += 4
    out["dependencies"] = {
        "offset": dep_off, "count": n, "end": p,
        "uris": deps,
    }

    # --- 3 zero u16, then u16 count = 478, then 478 variable records --------
    # record: u16 typeIdx; if typeIdx == 0xfffe -> u16 nameIdx, else u32 nameIdx
    zero_off = p
    z = struct.unpack_from("<HHH", d, p)
    p += 6
    m = struct.unpack_from("<H", d, p)[0]
    p += 2
    recs = []
    for _ in range(m):
        t = struct.unpack_from("<H", d, p)[0]
        p += 2
        if t == 0xFFFE:
            ni = struct.unpack_from("<H", d, p)[0]
            p += 2
            wide = False
        else:
            ni = struct.unpack_from("<I", d, p)[0]
            p += 4
            wide = True
        recs.append({"typeIdx": t, "nameIdx": ni, "name": dt.get(ni),
                     "wide": wide})
    out["typeImports"] = {
        "zeroHeader": list(z), "offset": zero_off + 8, "count": m,
        "end": p, "records": recs,
    }
    # 478 records = Zune's TypeImportTable: (u16 dependentIndex -> dep uri,
    # or 0xfffe == MarkupSystem.UIXGlobal), then the type name (DataTable string,
    # stored u16-wide when dependent is UIXGlobal, u32-wide otherwise).
    deps_list = deps
    for rec in recs:
        t = rec["typeIdx"]
        rec["dependent"] = ("UIXGlobal" if t == 0xFFFE
                            else deps_list[t] if t < len(deps_list) else None)
    out["memberImports"] = out["typeImports"]   # alias (older name, same dict)

    # padding 0x4a up to a 4-byte boundary (observed 0xb79 -> 0xb7c)
    pad = 0
    while p < len(d) and d[p] == 0x4A:
        p += 1
        pad += 1
    out["memberImports"]["pad4a"] = pad

    # ---- shared import tables (WP10): two parallel 1317-entry arrays ---------
    out["sharedImports"] = parse_shared_import_tables(d, dt)

    # everything else is not decoded yet: report raw bytes in two windows
    out["unknown"] = []
    if p < off:
        out["unknown"].append(_unknown_block(d, p, off, "after-memberImports"))
    blob_end = dt.base + dt.offsets[0] - (dt.offsets[0] - dt.blob_size)  # = base+blob_size
    blob_end = dt.base + dt.blob_size           # == 129349 == header a/b/c for uib_47
    if blob_end < len(d):
        out["unknown"].append(_unknown_block(d, blob_end, len(d), "after-dataTable"))
        # observed: u32 count (=46), count * u32 absolute offsets, first one ends
        # exactly at blob_end + 4 + 4*count  (0x1fa01).  Not decoded further.
        try:
            n_off = struct.unpack_from("<I", d, blob_end)[0]
            offs = list(struct.unpack_from("<%dI" % n_off, d, blob_end + 4))
            out["trailerOffsetTable"] = {
                "offset": blob_end, "count": n_off, "offsets": offs,
                "end": blob_end + 4 + 4 * n_off,
                "plausible": all(blob_end <= o < len(d) for o in offs),
            }
        except Exception:
            pass
    return out, dt


def _unknown_block(d, start, end, name):
    raw = d[start:end]
    return {
        "name": name,
        "offset": start,
        "length": end - start,
        "hex": raw.hex(),
        "hex_preview": raw[:64].hex(),
    }


# --------------------------------------------------------------------------- #
# uib_47 shared import tables (WP10)
# --------------------------------------------------------------------------- #
SHARED_MEMBER_OFF = 0x48A8   # u32 count=1317 ; 1317 x (u16 typeIdx, u32 nameIdx)
SHARED_TYPEID_OFF = 0xC00    # u32 count=1317 ; 1317 x (u32 typeIdx, u32 id/val)
                             #   same typeIdx sequence as the member table


def parse_shared_import_tables(d, dt):
    """uib_47's 1317-entry member (property-ish) table and its parallel id array.

    record @0x48a8 : u16 typeIdx, u32 nameIdx  (name -> DataTable string)
    record @0xc00  : u32 typeIdx, u32 id       (id: 0x80000000|n or a small value)
    """
    n = struct.unpack_from("<I", d, SHARED_MEMBER_OFF)[0]
    members = []
    for i in range(n):
        t, ni = struct.unpack_from("<HI", d, SHARED_MEMBER_OFF + 4 + 6 * i)
        members.append({"typeIndex": t, "nameIdx": ni,
                        "name": dt.get(ni) if dt else None})
    n2 = struct.unpack_from("<I", d, SHARED_TYPEID_OFF)[0]
    ids = []
    for i in range(n2):
        t, v = struct.unpack_from("<II", d, SHARED_TYPEID_OFF + 4 + 8 * i)
        ids.append({"typeIndex": t, "value": v})
    parallel = (n == n2 and all(members[i]["typeIndex"] == ids[i]["typeIndex"]
                                for i in range(n)))
    return {"memberOffset": SHARED_MEMBER_OFF, "count": n,
            "members": members,
            "typeIdOffset": SHARED_TYPEID_OFF, "typeIdCount": n2,
            "typeIds": ids, "typeIndexParallel": parallel}


class SharedImports:
    """Access helper for uib_47's shared import tables.

        imp = SharedImports(parse_uib('startmenu/uib_47.bin')[0])
        imp.members[i]  -> {'typeIndex': int, 'nameIdx': int, 'name': str}
        imp.ids[i]      -> {'typeIndex': int, 'value': int}
        imp.resolve(i)  -> (typeIndex, name)
    """

    def __init__(self, uib47_out):
        si = uib47_out["sharedImports"]
        self.count = si["count"]
        self.members = si["members"]
        self.ids = si["typeIds"]
        self.typeIndexParallel = si["typeIndexParallel"]

    def __len__(self):
        return self.count

    def resolve(self, i):
        m = self.members[i]
        return m["typeIndex"], m["name"]


# --------------------------------------------------------------------------- #
# per-export symbol blocks (uib_01: 0x84 / 0x12c / 0x1d4)
# --------------------------------------------------------------------------- #
def scan_symbol_blocks(d, lo, hi, dt, max_n=300):
    """Find the WP10 symbol block:

        u32 n
        n x (u16 index (0..n-1), u16 origin)     -- origin 1 == SymbolOrigin.Properties
        u32 byteLen  (== 6*n)
        n x (u32 nameIdx, u16 0x0100)            -- symbol names (DataTable strings)

    uib_01: 0x84 -> 2 syms [Width,Height] (CellSize), 0x12c -> [X,Y] (CellLocation),
            0x1d4 -> 4 syms [Left,Top,Right,Bottom] (CellRectangle).
    """
    out = []
    p = lo
    while p < hi - 8:
        n = struct.unpack_from("<I", d, p)[0]
        if 1 <= n <= max_n and p + 4 + 4 * n + 4 + 6 * n <= hi:
            ok = True
            for i in range(n):
                a, b = struct.unpack_from("<HH", d, p + 4 + 4 * i)
                if a != i or b > 9:
                    ok = False
                    break
            if ok and struct.unpack_from("<I", d, p + 4 + 4 * n)[0] == 6 * n:
                q = p + 8 + 4 * n
                syms = []
                for i in range(n):
                    ni, fl = struct.unpack_from("<IH", d, q + 6 * i)
                    syms.append({"index": i,
                                 "origin": struct.unpack_from("<H", d, p + 6 + 4 * i)[0],
                                 "nameIdx": ni, "flag": fl,
                                 "name": dt.get(ni) if dt else None})
                out.append({"offset": p, "count": n, "symbols": syms,
                            "end": q + 6 * n})
                p = q + 6 * n
                continue
        p += 1
    return out


# --------------------------------------------------------------------------- #
# normal (shared-DataTable) uib file
# --------------------------------------------------------------------------- #
def parse_uib_file(d, dt, name=""):
    hdr, p = parse_header(d)
    out = {"size": len(d), "header": hdr, "uri": hdr["uri"]}
    out["sections"] = {}

    # --- A: u16 n1; n1 * u32  (unknown ids; kept raw) -----------------------
    n1 = struct.unpack_from("<H", d, p)[0]
    p += 2
    ids = list(struct.unpack_from("<%dI" % n1, d, p)) if n1 else []
    p += 4 * n1
    out["sections"]["idTable"] = {"count": n1, "ids": ids,
                                  "idsHex": [hex(x) for x in ids]}

    # --- B: u16 n2; n2 * (u32 strIdx, u16 tag, u32 val) ---------------------
    n2 = struct.unpack_from("<H", d, p)[0]
    p += 2
    refs = []
    for _ in range(n2):
        idx, tag, val = struct.unpack_from("<IHI", d, p)
        p += 10
        refs.append({"nameIdx": idx, "name": dt.get(idx) if dt else None,
                     "tag": tag, "val": val})
    out["sections"]["typeRefs"] = {"count": n2, "records": refs}

    # --- per-export symbol blocks (found by shape; e.g. uib_01 x3) ------------
    out["symbolBlocks"] = scan_symbol_blocks(d, p, hdr["objectStart"], dt)

    # --- uib_32 only: u32 ?, u16 21, 21 * 11-byte template records ----------
    #   rec = u32 strIdx | u16 k (1..n, == dependency index) | u32 strIdx | u8 1
    tmpl = _try_template_table(d, p, dt, name)
    if tmpl is not None:
        out["sections"]["templateTable"] = tmpl
        p = tmpl["end"]

    out["sectionsEnd"] = p
    if p < hdr["objectStart"]:
        out["unknown"] = [_unknown_block(d, p, hdr["objectStart"],
                                         "before-objectStart")]
    else:
        out["unknown"] = []
    return out


def _try_template_table(d, p, dt, name):
    """Detect the uib_32-style 11-byte template record table (validated shape)."""
    if p + 6 > len(d):
        return None
    x = struct.unpack_from("<I", d, p)[0]
    n = struct.unpack_from("<H", d, p + 4)[0]
    if n == 0 or p + 6 + 11 * n > len(d):
        return None
    for i in range(n):
        a, k, b, fl = struct.unpack_from("<IHIB", d, p + 6 + 11 * i)
        if not (a == b and fl == 1 and 1 <= k <= n and (dt is None or a < len(dt))):
            return None
    recs = []
    for i in range(n):
        a, k, b, fl = struct.unpack_from("<IHIB", d, p + 6 + 11 * i)
        recs.append({"nameIdx": a, "name": dt.get(a) if dt else None,
                     "index": k, "nameIdx2": b, "flag": fl})
    return {"prefixU32": x, "count": n, "offset": p + 6, "end": p + 6 + 11 * n,
            "records": recs}


# --------------------------------------------------------------------------- #
# convenience entry point
# --------------------------------------------------------------------------- #
def load_datatable(uix_dir=None):
    """Return (DataTable, info) for startmenu/uib_47.bin."""
    uix_dir = uix_dir or os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(uix_dir, "startmenu", DEFAULT_DATATABLE)
    with open(path, "rb") as f:
        out, dt = parse_datatable_file(f.read())
    return dt, out


def parse_uib(path, datatable=None):
    """Parse one .uib; returns a plain dict (JSON-serialisable except DataTable)."""
    with open(path, "rb") as f:
        d = f.read()
    hdr, _ = parse_header(d)
    if hdr["uri"] is None:
        out, dt = parse_datatable_file(d)
        out["file"] = os.path.basename(path)
        return out, dt
    if datatable is None:
        datatable, _ = load_datatable(os.path.dirname(os.path.dirname(os.path.abspath(path))))
    out = parse_uib_file(d, datatable, os.path.basename(path))
    out["file"] = os.path.basename(path)
    return out, datatable


def _summary(out):
    h = out["header"]
    lines = ["%s  (%d bytes)  version=0x%x flags=%d object=%d..%d id=%s"
             % (out.get("file", "?"), out["size"], h["version"], h["flags"],
                h["objectStart"], h["objectEnd"], hex(h["id"]))]
    lines.append("  uri = %r" % (h["uri"],))
    if "dataTable" in out:
        dt = out["dataTable"]
        lines.append("  dataTable: off=%d blobSize=%d stringCount=%d consistent=%s"
                     % (dt["offset"], dt["stringBlobSize"], dt["stringCount"], dt["consistent"]))
    if "dependencies" in out:
        lines.append("  dependencies: %d" % out["dependencies"]["count"])
    if "typeImports" in out:
        ti = out["typeImports"]
        lines.append("  typeImports: %d records, end=%#x, pad4a=%d"
                     % (ti["count"], ti["end"], ti["pad4a"]))
        for i in (0, 4, 21, 232):
            if i < ti["count"]:
                r = ti["records"][i]
                lines.append("      [%d] %r  <- %s" % (i, r["name"], r["dependent"]))
    if "sharedImports" in out:
        si = out["sharedImports"]
        lines.append("  sharedImports: %d members @%#x, %d ids @%#x, parallel=%s"
                     % (si["count"], si["memberOffset"], si["typeIdCount"],
                        si["typeIdOffset"], si["typeIndexParallel"]))
        for m in si["members"][:6]:
            lines.append("      [%d] type=%d %r" % (si["members"].index(m),
                                                    m["typeIndex"], m["name"]))
    sec = out.get("sections", {})
    if "idTable" in sec:
        lines.append("  idTable: %d ids %s" % (sec["idTable"]["count"],
                                              sec["idTable"]["idsHex"][:6]))
    if "typeRefs" in sec:
        tr = sec["typeRefs"]
        lines.append("  typeRefs: %d" % tr["count"])
        for r in tr["records"][:12]:
            lines.append("      %#06x %-32r tag=%#06x val=%#x"
                         % (r["nameIdx"], r["name"], r["tag"], r["val"]))
    if out.get("symbolBlocks"):
        for sb in out["symbolBlocks"]:
            lines.append("  symbolBlock @%#x: %d symbols %s"
                         % (sb["offset"], sb["count"],
                            [x["name"] for x in sb["symbols"]][:12]))
    if "templateTable" in sec:
        tt = sec["templateTable"]
        lines.append("  templateTable: %d (prefixU32=%#x)" % (tt["count"], tt["prefixU32"]))
        for r in tt["records"][:25]:
            lines.append("      %-26r idx=%d" % (r["name"], r["index"]))
    for u in out.get("unknown", []):
        lines.append("  unknown[%s]: off=%#x len=%d hex=%s…"
                     % (u["name"], u["offset"], u["length"], u["hex_preview"][:64]))
    return "\n".join(lines)


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    files = sys.argv[1:]
    if not files:
        files = sorted(os.path.join(here, "startmenu", f)
                       for f in os.listdir(os.path.join(here, "startmenu"))
                       if f.startswith("uib_") and f.endswith(".bin"))
    dt = None
    for f in files:
        out, dt = parse_uib(f, dt)
        if dt is None:
            dt, _ = load_datatable(here)
        print(_summary(out))
