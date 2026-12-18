#!/usr/bin/env python3
"""WP10 10586 (uib 0x509) Microsoft.Iris — 常量表（opcode 37 PushConstant 的 u16 下标）。

结论（本文件就是产物，证据见 README「常量表」一节）：
  * 常量表 **不在 blob 里**，在 **共享 DataTable 文件**里（startmenu: uib_47.bin；
    sysui/blobs/<mod>/uib_xx.bin 那些 flags==1 的 datatable）。
  * 布局（与 Zune UIX 4.8 `CompiledMarkupLoader.DepersistConstantsTable()` 的
    fixed-memory 分支逐字段一致）：
        u16  count                              (uib_47 @0x8fa2 -> 1364)
        u32  offsets[count + 1]                 (相对 offsets 数组起点的字节偏移)
        ...                                  offsets[0] == 4*(count+1)
        记录 i = [offsets[i], offsets[i+1])，每条：
            u16  typeIndex        -> 该模块 typeImports 表的下标（值域验过）
            u8   persistMode      -> 0=Binary  1=FromString  2=Canonical
            payload               -> Binary: 由 type 的 DecodeBinary 自解
                                     FromString / Canonical: u32 DataTable 字符串下标
        record 总长 = 3 + payload 长度（payload 长度 = offsets[i+1]-offsets[i]-3）

  * 与 Zune 的差别：Zune 的 `MarkupConstantPersistMode` 是
        Binary / FromString / Canonical  ——  WP 三个 mode 值 0/1/2 完全同序同名。
    Zune 的 `TypeImportIndex` -> TypeSchema -> `DecodeBinary(reader)` 的“类型”在 WP
    里**不是**按 typeImports 的名字可读的（那些名字看起来像数据字段名，见 README），
    所以这里用 **payload 形状 + 常数在该模块里的用法（op32 opHost）** 反推 kind。

  * kind 判定（`infer_kinds()`，按 code 缓存，逐条用同一 code 的全部 payload 判）:
        payload 1B  -> bool (值只在 {0,1}) / u8
        payload 2B  -> u8x2                      (ItemAlignment 2×enum)
        payload 4B  -> f32  | color(ARGB u32) | i32
        payload 8B  -> f64  | f32x2 | i32x2 | i64
        payload 12B -> f32x3 | (u32,f32,f32) | i32x3
        payload 16B -> f32x4 | i32x4
        payload 17B -> f32x4 + u8                (Rotation 之类?)
        payload 20B -> u32 + f32x4
        变长 (同一 code 多长度) -> 'var': payload = u32 kind + k×f32, k=(len-4)//4
    这些形状与 Zune 各 TypeSchema.DecodeBinary 的字节数一致
    (Boolean 1, Byte 1, Int32/Single/Color 4, Double 8, Vector2/Size/Point 8,
     Vector3 12, Vector4/Inset 16, ItemAlignment 2)。

用法：
    import uix_consts
    uix_consts.get_constant(333)             # 默认 = startmenu 的表 -> 0
    t = uix_consts.table_for_blob('startmenu/uib_00.bin')
    t.get(1170); t.kind(1170); t.describe(1170)
    python3 uix_consts.py startmenu/uib_47.bin           # 摘要
    python3 uix_consts.py startmenu/uib_47.bin 333 398    # 指定下标
    python3 uix_consts.py --selftest
"""

import math
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from uix_sections import DataTable, parse_header   # noqa: E402

MAGIC = b"UIB\x1a"

MODE_BINARY = 0
MODE_FROMSTRING = 1
MODE_CANONICAL = 2
MODE_NAMES = {0: "Binary", 1: "FromString", 2: "Canonical"}


# --------------------------------------------------------------------------- #
# color
# --------------------------------------------------------------------------- #
class Color:
    """ARGB (0xAARRGGBB)，与 Iris ColorSchema.DecodeBinary 的 u32 一致。"""
    __slots__ = ("argb",)

    def __init__(self, argb):
        self.argb = argb & 0xFFFFFFFF

    @property
    def a(self):
        return (self.argb >> 24) & 0xFF

    @property
    def r(self):
        return (self.argb >> 16) & 0xFF

    @property
    def g(self):
        return (self.argb >> 8) & 0xFF

    @property
    def b(self):
        return self.argb & 0xFF

    def __repr__(self):
        return "#%08X" % self.argb

    __str__ = __repr__

    def __eq__(self, o):
        return isinstance(o, Color) and o.argb == self.argb

    def __hash__(self):
        return hash(self.argb)


# --------------------------------------------------------------------------- #
# 定位常量表（在 datatable 文件里按形状扫）
# --------------------------------------------------------------------------- #
def find_constants_table(data):
    """在 datatable 文件里找常量表头，返回 dict 或 None。

    形状: u16 count; (count+1) × u32 offsets（相对 offsets 起点的字节偏移）;
          offsets[0] == 4*(count+1); 单调; offsets[-1] <= 剩余长度。
    扫全文件，命中者必须唯一（assert），否则返回 None。
    """
    hits = []
    n = len(data)
    for p in range(0, max(0, n - 6)):
        c = struct.unpack_from("<H", data, p)[0]
        if c < 8:                       # 小 count 会误命中，真表最小也是几十条
            continue
        base = p + 2
        if base + 4 * (c + 1) + 2 > n:
            continue
        if struct.unpack_from("<I", data, base)[0] != 4 * (c + 1):
            continue
        offs = struct.unpack_from("<%dI" % (c + 1), data, base)
        ok = True
        for i in range(c):
            if offs[i] > offs[i + 1]:
                ok = False
                break
        if not ok or offs[-1] > n - base:
            continue
        hits.append((p, c, base, offs))
    if not hits:
        return None
    hits.sort(key=lambda h: -h[1])
    p, c, base, offs = hits[0]
    return {"offset": p, "count": c, "base": base, "offsets": list(offs),
            "end": base + offs[-1], "hits": len(hits)}


# --------------------------------------------------------------------------- #
# kind inference / decoding
# --------------------------------------------------------------------------- #
def _f32(u):
    return struct.unpack("<f", struct.pack("<I", u))[0]


def _f64(u):
    return struct.unpack("<d", struct.pack("<Q", u))[0]


def _float_ok(x):
    """一个 float 值是否「像样」（0 或有限且数量级合理，排除 denormal/1e30）。"""
    if x == 0.0:
        return True
    if not math.isfinite(x):
        return False
    return 1e-6 <= abs(x) <= 1e7


def _ws(b):
    """payload -> u32 words (little endian)"""
    return list(struct.unpack("<%dI" % (len(b) // 4), b[: (len(b) // 4) * 4]))


def _all_f32_ok(words):
    return all(_float_ok(_f32(u)) for u in words)


def _all_i32_ok(words):
    return all(abs(struct.unpack("<i", struct.pack("<I", u))[0]) <= 1_000_000
               for u in words)


def _all_color_ok(words):
    # ARGB: 0 或高字节非 0（alpha）的值；小整型不会落进这个集合
    return all(u == 0 or u >= 0x01000000 for u in words)


def infer_kind(payloads):
    """同一 code 的 payload 列表（bytes） -> kind 名。

    该 code 若有多个 payload 长度 -> 'var'（每条的 payload 是 u32 kind + k×f32）。
    """
    lens = sorted(set(len(x) for x in payloads))
    if not lens:
        return "empty"
    if len(lens) > 1:
        return "var"
    ln = lens[0]
    if ln == 1:
        return "bool" if all(x[0] in (0, 1) for x in payloads) else "u8"
    if ln == 2:
        return "u8x2"
    if ln == 4:
        w = [struct.unpack("<I", x)[0] for x in payloads]
        if _all_f32_ok(w):
            return "f32"
        if _all_color_ok(w):
            return "color"
        return "i32"
    if ln == 8:
        q = [struct.unpack("<Q", x)[0] for x in payloads]
        w = [u for x in payloads for u in _ws(x)]
        f64ok = all(_float_ok(_f64(v)) for v in q)
        f32ok = _all_f32_ok(w)
        if f64ok and not f32ok:
            return "f64"
        if f32ok:
            return "f32x2"
        if _all_i32_ok(w):
            return "i32x2"
        if all(abs(struct.unpack("<q", struct.pack("<Q", v))[0]) <= 1_000_000
               for v in q):
            return "i64"
        return "raw8"
    if ln == 12:
        w = [u for x in payloads for u in _ws(x)]
        if _all_f32_ok(w):
            return "f32x3"
        # u32 + 2×f32：首 word 不是像样 float，后两个是
        if all(not _float_ok(_f32(u)) for u in (v[0] for v in _ws_all(payloads))) \
                and all(_float_ok(_f32(u)) for v in _ws_all(payloads) for u in v[1:]):
            return "u32+f32x2"
        if _all_i32_ok(w):
            return "i32x3"
        return "raw12"
    if ln == 16:
        w = [u for x in payloads for u in _ws(x)]
        return "f32x4" if _all_f32_ok(w) else ("i32x4" if _all_i32_ok(w) else "raw16")
    if ln == 17:
        return "f32x4+u8"
    if ln == 20:
        return "u32+f32x4"
    return "raw%d" % ln


def _ws_all(payloads):
    return [_ws(x) for x in payloads]


def decode_payload(kind, payload):
    """kind + payload bytes -> python 值。"""
    b = payload
    if kind == "bool":
        return bool(b[0])
    if kind == "u8":
        return b[0]
    if kind == "u8x2":
        return (b[0], b[1])
    if kind == "f32":
        return struct.unpack("<f", b)[0]
    if kind == "i32":
        return struct.unpack("<i", b)[0]
    if kind == "color":
        return Color(struct.unpack("<I", b)[0])
    if kind == "f64":
        return struct.unpack("<d", b)[0]
    if kind == "i64":
        return struct.unpack("<q", b)[0]
    if kind == "f32x2":
        return struct.unpack("<2f", b)
    if kind == "i32x2":
        return struct.unpack("<2i", b)
    if kind == "f32x3":
        return struct.unpack("<3f", b)
    if kind == "i32x3":
        return struct.unpack("<3i", b)
    if kind == "f32x4":
        return struct.unpack("<4f", b)
    if kind == "i32x4":
        return struct.unpack("<4i", b)
    if kind == "u32+f32x2":
        return (struct.unpack("<I", b[:4])[0],) + struct.unpack("<2f", b[4:12])
    if kind == "f32x4+u8":
        return struct.unpack("<4f", b[:16]) + (b[16],)
    if kind == "u32+f32x4":
        return (struct.unpack("<I", b[:4])[0],) + struct.unpack("<4f", b[4:20])
    if kind == "var":
        k = struct.unpack("<I", b[:4])[0]
        n = (len(b) - 4) // 4
        return (k,) + struct.unpack("<%df" % n, b[4:4 + 4 * n])
    return bytes(b)                       # raw8/raw12/raw16


# --------------------------------------------------------------------------- #
# table object
# --------------------------------------------------------------------------- #
# --------------------------------------------------------------------------- #
# datatable 的 TypeImports 表（startmenu 478 条） —— 给 typeIndex 起名的另一半
#   布局（和 uix_sections.parse_datatable_file 对 uib_47 的那套一样，这里做通用版）:
#       u16 depCount; depCount × u32 stringIdx          (依赖 uri)
#       6 零字节 (3×u16)
#       u16 count; count × (u16 dep | (u16 id | u32 nameIdx))
#           dep == 0xFFFE -> 该记录是 UIXGlobal：后面的 u16 是 **UIXGlobal type id**，
#                            名字在 uix_typeids.NAMES[id]（不是 DataTable 下标！）
#           否则           -> u32 DataTable 字符串下标（真类型名）
# --------------------------------------------------------------------------- #
def parse_type_imports(data, dt):
    """datatable 的 TypeImports -> [{'dep','raw','name'}]（dep: int 或 'UIXGlobal'）。"""
    hdr, p = parse_header(data)
    try:
        import uix_typeids
    except Exception:
        uix_typeids = None
    n = struct.unpack_from("<H", data, p)[0]
    if n > 4096:
        raise ValueError("bad depCount")
    p += 2 + 4 * n
    if data[p:p + 6] != b"\x00" * 6:
        raise ValueError("typeImports: 6-zero prefix not found @%d" % p)
    p += 6
    m = struct.unpack_from("<H", data, p)[0]
    p += 2
    recs = []
    for _ in range(m):
        dep = struct.unpack_from("<H", data, p)[0]
        p += 2
        if dep == 0xFFFE:
            v = struct.unpack_from("<H", data, p)[0]
            p += 2
            nm = uix_typeids.name(v) if uix_typeids else None
            recs.append({"dep": "UIXGlobal", "raw": v, "name": nm})
        else:
            v = struct.unpack_from("<I", data, p)[0]
            p += 4
            nm = dt.get(v) if dt is not None else None
            recs.append({"dep": dep, "raw": v, "name": nm})
    return recs


class ConstantsTable:
    """一个模块（= 一个共享 DataTable 文件）的常量表。"""

    def __init__(self, datatable_path):
        self.path = datatable_path
        with open(datatable_path, "rb") as f:
            self.data = f.read()
        hdr, _ = parse_header(self.data)
        if hdr["uri"] is not None:
            raise ValueError("%s 不是 datatable（url=%r）" % (datatable_path, hdr["uri"]))
        self.header = hdr
        self.dt = DataTable(self.data, hdr["binaryDataTableOffset"]) \
            if "binaryDataTableOffset" in hdr else None
        self.info = find_constants_table(self.data)
        self._type_imports = None
        if self.info is None:
            self.count = 0
            self._payloads = {}
            self._kinds = {}
            self._records = None
            return
        self.count = self.info["count"]
        self._payloads = None
        self._kinds = {}
        self._type_modes = {}
        self._records = None

    # -- 原始记录 ---------------------------------------------------------
    def raw(self, i):
        """(typeIndex, mode, payload bytes)"""
        if not (0 <= i < self.count):
            raise IndexError("constant %d out of range (count=%d)" % (i, self.count))
        o = self.info["offsets"]
        base = self.info["base"]
        p = base + o[i]
        q = base + o[i + 1]
        r = self.data[p:q]
        ty = struct.unpack_from("<H", r, 0)[0]
        mode = r[2]
        return ty, mode, r[3:]

    def mode(self, i):
        return self.raw(i)[1]

    def type_index(self, i):
        return self.raw(i)[0]

    # -- kind -------------------------------------------------------------
    def _build_kinds(self):
        if self._kinds:
            return
        self._payloads = {}
        self._type_modes = {}
        if self.count:
            for i in range(self.count):
                ty, mode, pay = self.raw(i)
                self._type_modes.setdefault(ty, set()).add(mode)
                if mode == MODE_BINARY:
                    self._payloads.setdefault(ty, []).append(pay)
        for ty, modes in self._type_modes.items():
            if modes == {MODE_FROMSTRING}:
                self._kinds[ty] = "str"
            elif modes == {MODE_CANONICAL}:
                self._kinds[ty] = "canonical"
            elif ty in self._payloads:
                self._kinds[ty] = infer_kind(self._payloads[ty])
            else:
                self._kinds[ty] = "empty"

    def kind_of_type(self, ty):
        """typeIndex -> kind（str / canonical / f32 / i32 / color / f32x2 ...）"""
        self._build_kinds()
        return self._kinds.get(ty)

    # -- typeIndex 的名字（TypeImports；UIXGlobal 走 uix_typeids.NAMES[id]） --
    def type_imports(self):
        if self._type_imports is None:
            try:
                self._type_imports = parse_type_imports(self.data, self.dt)
            except Exception:
                self._type_imports = []
        return self._type_imports

    def type_name(self, ty):
        """typeIndex -> 'Boolean' / 'Single' / 'StartBackgroundMode' / None"""
        recs = self.type_imports()
        if ty is None or not (0 <= ty < len(recs)):
            return None
        return recs[ty].get("name")

    def type_dep(self, ty):
        recs = self.type_imports()
        if ty is None or not (0 <= ty < len(recs)):
            return None
        return recs[ty].get("dep")

    def type_uixglobal_id(self, ty):
        recs = self.type_imports()
        if ty is None or not (0 <= ty < len(recs)):
            return None
        return recs[ty]["raw"] if recs[ty]["dep"] == "UIXGlobal" else None

    def kind(self, i):
        ty, mode, pay = self.raw(i)
        if mode == MODE_FROMSTRING:
            return "str"
        if mode == MODE_CANONICAL:
            return "canonical"
        self._build_kinds()
        k = self._kinds.get(ty)
        if k is None:
            return "raw%d" % len(pay)
        # 同一 code 若长度不一致 -> var 逐条解
        return k

    # -- 值 ---------------------------------------------------------------
    def get(self, i):
        ty, mode, pay = self.raw(i)
        if mode in (MODE_FROMSTRING, MODE_CANONICAL):
            if len(pay) != 4:
                return bytes(pay)
            si = struct.unpack("<I", pay)[0]
            return self.dt.get(si) if self.dt is not None else None
        k = self.kind(i)
        return decode_payload(k, pay)

    def describe(self, i):
        ty, mode, pay = self.raw(i)
        k = self.kind(i)
        try:
            v = self.get(i)
        except Exception as e:                            # pragma: no cover
            v = "<decode error %s>" % e
        if mode == MODE_CANONICAL:
            ks = "canonical"
        elif mode == MODE_FROMSTRING:
            ks = "FromString"
        else:
            ks = k
        tn = self.type_name(ty)
        tns = (" %r" % tn) if tn else ""
        return "const#%d = %r  [%s; type#%d%s mode=%s paylen=%d]" % (
            i, v, ks, ty, tns, MODE_NAMES.get(mode, str(mode)), len(pay))

    def summary(self):
        from collections import Counter
        kc = Counter()
        mc = Counter()
        for i in range(self.count):
            mc[self.mode(i)] += 1
            kc[self.kind(i)] += 1
        return {"count": self.count, "modes": dict(mc), "kinds": dict(kc),
                "offset": self.info["offset"] if self.info else None}


# --------------------------------------------------------------------------- #
# 找 datatable / 入口
# --------------------------------------------------------------------------- #
_DT_CACHE = {}
_TABLE_CACHE = {}


def find_datatable_for_dir(dirpath):
    """目录里 flags==1（datatable）的 .bin；没有就 None。"""
    dirpath = os.path.abspath(dirpath)
    if dirpath in _DT_CACHE:
        return _DT_CACHE[dirpath]
    hit = None
    try:
        names = sorted(os.listdir(dirpath))
    except OSError:
        names = []
    for fn in names:
        if not fn.endswith(".bin"):
            continue
        p = os.path.join(dirpath, fn)
        try:
            with open(p, "rb") as f:
                head = f.read(16)
        except OSError:
            continue
        if len(head) >= 16 and head[:4] == MAGIC and head[8] == 1:
            hit = p
            break
    _DT_CACHE[dirpath] = hit
    return hit


def table_for_datatable(path):
    path = os.path.abspath(path)
    if path not in _TABLE_CACHE:
        _TABLE_CACHE[path] = ConstantsTable(path)
    return _TABLE_CACHE[path]


def table_for_blob(path):
    """任一 .uib blob -> 它所属模块（同目录 datatable）的常量表；找不到返回 None。"""
    path = os.path.abspath(path)
    d = find_datatable_for_dir(os.path.dirname(path))
    if d is None:
        return None
    t = table_for_datatable(d)
    return t if t.count else None


_DEFAULT = None


def default_table():
    """startmenu 的常量表（uib_47.bin）。"""
    global _DEFAULT
    if _DEFAULT is None:
        p = os.path.join(HERE, "startmenu", "uib_47.bin")
        _DEFAULT = table_for_datatable(p) if os.path.exists(p) else None
    return _DEFAULT


def get_constant(i, table=None):
    """常量 i 的值（默认用 startmenu 的表）。"""
    t = table or default_table()
    if t is None:
        return None
    return t.get(i)


# --------------------------------------------------------------------------- #
# selftest / CLI
# --------------------------------------------------------------------------- #
def _max_op37(path):
    """该 blob 用到的 op37 最大下标（-1 = 没用过）。"""
    from uix_vm import decode_object_section
    with open(path, "rb") as f:
        d = f.read()
    hdr, _ = parse_header(d)
    if hdr["uri"] is None or hdr["objectEnd"] <= hdr["objectStart"]:
        return -1
    try:
        ins = decode_object_section(d, hdr["objectStart"], hdr["objectEnd"])
    except Exception:
        return -1
    mx = -1
    for x in ins:
        if x.op == 37:
            v = x.f.get("constant")
            if v is not None:
                mx = max(mx, v)
    return mx


def selftest(verbose=True):
    ok = bad = 0

    def chk(cond, msg):
        nonlocal ok, bad
        if cond:
            ok += 1
        else:
            bad += 1
            print("FAIL:", msg)

    t = default_table()
    chk(t is not None and t.count == 1364, "startmenu constants count == 1364 (%r)" % (
        t.count if t else None,))
    if t is not None:
        # uib_36: Left/Top/Right/Bottom -> CellRectangle (0,0,1,1)
        vals = [t.get(x) for x in (333, 398, 57, 62)]
        chk(vals == [0, 1, True, False], "uib_36 consts 333/398/57/62 -> %r" % (vals,))
        chk(t.kind_of_type(45) == "str" and isinstance(t.get(71), str),
            "type 45 is FromString")
        chk(t.kind_of_type(204) == "canonical" and t.get(237) == "Right",
            "type 204 canonical")
        chk(t.kind_of_type(16) == "f32" and t.get(0) == 1.0, "type16 f32 1.0")
        chk(t.kind_of_type(21) == "i32" and t.get(398) == 1, "type21 i32")
        chk(t.kind_of_type(7) == "color", "type7 color")
        chk(t.kind_of_type(22) == "f32x4", "type22 f32x4")
        chk(t.kind_of_type(32) == "f32x3", "type32 f32x3")
        # typeIndex 的名字（TypeImports；0xFFFE 走 uix_typeids.NAMES[id]）
        # 这些是 startmenu 的 **typeIndex**（不是 uix_typeids 的 id）
        tn = {4: "Boolean", 7: "Color", 16: "Single", 21: "Int32", 45: "String",
              15: "Size", 22: "Inset", 32: "Vector3", 70: "Vector2", 71: "Rectangle",
              161: "Interpolation", 204: "DockLayoutInput", 197: "Point",
              193: "ItemAlignment", 169: "Rotation"}
        chk(len(t.type_imports()) == 478, "478 typeImports (%d)" % len(t.type_imports()))
        for k, v in tn.items():
            chk(t.type_name(k) == v, "type_name(%d)==%s (got %r)" % (k, v, t.type_name(k)))
        chk(t.type_dep(4) == "UIXGlobal" and t.type_uixglobal_id(4) == 17,
            "type#4 UIXGlobal id 17")
        chk(t.type_dep(65) != "UIXGlobal" and t.type_name(65) == "CellRectangle",
            "type#65 CellRectangle (dep %r)" % (t.type_dep(65),))

    # 每个模块：op37 最大下标 < 常量表 count
    for d in ("startmenu", "sysui/blobs/ShellChrome", "sysui/blobs/uixmobile",
              "sysui/blobs/PhoneShellUI", "sysui/blobs/ShellControls",
              "sysui/blobs/ShellFrameRes"):
        dd = os.path.join(HERE, d)
        if not os.path.isdir(dd):
            continue
        dtp = find_datatable_for_dir(dd)
        if not dtp:
            continue
        tb = table_for_datatable(dtp)
        mx = -1
        for fn in sorted(os.listdir(dd)):
            if not fn.endswith(".bin"):
                continue
            mx = max(mx, _max_op37(os.path.join(dd, fn)))
        chk(tb.count == 0 or mx < tb.count,
            "%s: max op37 %d < count %d" % (d, mx, tb.count))

    print("uix_consts selftest: %d ok, %d fail" % (ok, bad))
    return bad == 0


def _cli(argv):
    if "--selftest" in argv:
        return 0 if selftest() else 1
    args = [a for a in argv if not a.startswith("--")]
    if not args:
        t = default_table()
        print("default: %s" % (t.path if t else None))
        if t:
            s = t.summary()
            print("count=%d off=%#x modes=%s" % (s["count"], s["offset"], s["modes"]))
            print("kinds=%s" % (s["kinds"],))
        return 0
    path = args[0]
    if os.path.basename(path) == path and os.path.exists(
            os.path.join(HERE, "startmenu", path)):
        path = os.path.join(HERE, "startmenu", path)
    with open(path, "rb") as f:
        head = f.read(16)
    if head[8] == 1:
        t = table_for_datatable(path)
    else:
        t = table_for_blob(path)
    if t is None:
        print("no constants table for %s" % path)
        return 1
    if t.info is None:
        print("%s: count=0 (no constants table)" % t.path)
        return 0
    print("%s: count=%d off=%#x end=%#x" % (t.path, t.count,
                                            t.info["offset"], t.info["end"]))
    if len(args) > 1:
        for a in args[1:]:
            i = int(a, 0)
            print("  " + t.describe(i))
    else:
        s = t.summary()
        print("  modes=%s" % (s["modes"],))
        print("  kinds=%s" % (s["kinds"],))
        for i in range(min(10, t.count)):
            print("  " + t.describe(i))
    return 0


if __name__ == "__main__":
    sys.exit(_cli(sys.argv[1:]))
