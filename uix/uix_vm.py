#!/usr/bin/env python3
"""UIX WP10 10586 对象区字节码 —— 最小栈式 VM + 轨迹 tracer。

依赖同目录的：
  uix_disasm.py            线性反汇编（操作数长度表，到 objectEnd 精确收尾）
  uix_opcode_semantics.py  WP opcode -> 语义 / 字段 / 栈效果（本轮新增）
  uix_sections.py          头 + DataTable（共享名字池）

用法：
  python3 uix_vm.py startmenu/uib_01.bin          # 打印 trace
  python3 uix_vm.py --summary                     # 全部 startmenu/*.bin 的摘要
  python3 uix_vm.py --file X.bin --no-names       # 不打 DataTable 候选名
  python3 uix_vm.py --selftest                    # 41/47 个文件各跑一遍并自检

重要限制（写死在输出里）：
  * 对象区的**入口偏移表**（Zune 的 TypeExport.Initialize*Offset / MethodOffset 之类）
    在 WP 的「对象区之前/之后」的那堆未解表里，这里没解出来 -> 本 VM 只能
    「从偏移 0 起、按控制流做覆盖式扫描」，把每个 ReturnValue/ReturnVoid 当作块尾。
    真实解释器是「按入口表逐个方法跑」，两者在栈上来看等价，但调用次序不同。
  * TypeImports / PropertyImports / MethodImports / 常量表 / 符号表 的**表本体**
    还没解出来（在 uib 里 objectStart 之前、uix_sections 说的 unknown 区）。
    所以：
      - 名字解析只是**候选**：把操作数当 DataTable(共享 3173 名) 的下标去查，
        命中就显示，标注 '?' 视为未证实（不是所有表都是这个下标空间，见 README）。
      - 属性值/类型体系一律当「不透明值」：VM 不真做类型运算。
"""

import os
import struct
import sys
from dataclasses import dataclass, field as dc_field

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from uix_disasm import disasm, load_layouts                       # noqa: E402
from uix_opcode_semantics import (FIELDS, SEM, UNARY_OPS, OPERATION_NAMES,  # noqa: E402
                                  is_terminator, is_jump)
from uix_sections import load_datatable, parse_uib              # noqa: E402

# --------------------------------------------------------------------------- #
# 名字解析（2026-12-18 另一 agent 刚解出的三张表）
#   TypeImports : uib_47 的 478 条变长表  ->  typeIndex => 类型名（+ dependent）
#   members     : uib_47 的 1317 条并行表 ->  memberIndex => 成员名（+ 属主 typeIndex）
#   symbolBlocks: 每个 uib 自己的块       ->  块内下标 => 符号名（Width/Height ...）
#   constants   : op37 的 u16 —— 还是猜：先当 DataTable 下标给候选
# --------------------------------------------------------------------------- #
_IMPORTS = None


def load_imports():
    """(typeNames[478], memberNames[1317], ownerTypeOfMember[1317])"""
    global _IMPORTS
    if _IMPORTS is None:
        u47, _ = parse_uib(os.path.join(HERE, "startmenu", "uib_47.bin"))
        ti = [r["name"] for r in u47["typeImports"]["records"]]
        ti_dep = [r.get("dependent") for r in u47["typeImports"]["records"]]
        # dep==0xFFFE 的 478 条里那 150 条：第二字段是 UIXGlobal type id（不是 DataTable
        # 下标）—— 用 uix_typeids.NAMES[id] 换真名（17=Boolean, 199=Single, 122=Int32 …）
        try:
            import uix_consts as _uc
            _recs = _uc.default_table().type_imports()
            if len(_recs) == len(ti):
                ti = [r.get("name") for r in _recs]
        except Exception:
            pass
        mm = u47["sharedImports"]["members"]
        _IMPORTS = (ti, ti_dep, [m["name"] for m in mm],
                    [m["typeIndex"] for m in mm])
    return _IMPORTS


def symbol_blocks(path):
    """该 uib 的 symbol 块 -> [ [name,...], ... ]（块内下标 = op8/9/11/46 的 u16）"""
    out, _ = parse_uib(path)
    return [[sy["name"] for sy in blk["symbols"]] for blk in out.get("symbolBlocks", [])]


# --------------------------------------------------------------------------- #
# 指令解码
# --------------------------------------------------------------------------- #
@dataclass
class Instr:
    pc: int                     # 相对 objectStart
    op: int
    f: dict                     # 字段名 -> int
    raw: bytes
    size: int


def _rd(b, off, kind):
    if kind == "u16":
        return struct.unpack_from("<H", b, off)[0], off + 2
    if kind == "u8":
        return b[off], off + 1
    if kind == "u32":
        return struct.unpack_from("<I", b, off)[0], off + 4
    raise ValueError(kind)


def decode_operands(op, b):
    """按 uix_opcode_semantics.FIELDS 解；op50/52 的 type==3 额外 u16 已在长度里。"""
    out = {}
    off = 0
    for name, kind in FIELDS.get(op, []):
        if off >= len(b):
            out[name] = None
            continue
        v, off = _rd(b, off, kind)
        out[name] = v
    if op in (50, 52) and out.get("listenerType") == 3 and off + 2 <= len(b):
        out["extra"] = struct.unpack_from("<H", b, off)[0]
    return out


def decode_object_section(data, obj_start, obj_end):
    ins, p = disasm(data, obj_start, obj_end, maxn=400000)
    out = []
    if p != obj_end:
        raise ValueError("disasm did not reach objectEnd (%d != %d)" % (p, obj_end))
    for off, op, opl, note in ins:
        raw = bytes.fromhex(opl) if opl else b""
        out.append(Instr(pc=off - obj_start, op=op, f=decode_operands(op, raw),
                         raw=raw, size=1 + len(raw)))
    return out


# --------------------------------------------------------------------------- #
# 值
# --------------------------------------------------------------------------- #
class Obj:
    """模拟出来的对象（没有真正的类型系统）。"""
    _n = 0

    def __init__(self, t, note=""):
        Obj._n += 1
        self.id = Obj._n
        self.t = t
        self.note = note
        self.props = {}     # propertyIndex -> Val
        self.name = None

    def __repr__(self):
        s = "obj@%d:type#%d" % (self.id, self.t)
        if self.name is not None:
            s += "[%s]" % self.name
        return s


class Val:
    __slots__ = ("kind", "v")

    def __init__(self, kind, v=None):
        self.kind = kind
        self.v = v

    def __repr__(self):
        if self.kind == "null":
            return "null"
        if self.kind == "obj":
            return repr(self.v)
        if self.kind == "const":
            return "const#%s" % (self.v,)
        if self.kind == "bool":
            return "bool(%s)" % self.v
        if self.kind == "method":
            return "method#%s" % (self.v,)
        if self.kind == "type":
            return "type#%s" % (self.v,)
        return "%s:%s" % (self.kind, self.v)


NULL = Val("null")


# --------------------------------------------------------------------------- #
# VM
# --------------------------------------------------------------------------- #
class VM:
    def __init__(self, data, obj_start, obj_end, dt=None, names=True,
                 max_steps=60000, type_names=None, type_deps=None,
                 member_names=None, member_owner=None, sym_blocks=None,
                 consts=None):
        self.ins = decode_object_section(data, obj_start, obj_end)
        self.by_pc = {i.pc: i for i in self.ins}
        self.pcs = [i.pc for i in self.ins]
        self.end = obj_end - obj_start
        self.dt = dt
        self.names = names
        self.max_steps = max_steps
        self.consts = consts    # uix_consts.ConstantsTable | None（op37 常量表）
        self.trace = []
        self.facts = {"construct": [], "prop_set": [], "listen": [], "calls": [],
                      "writes": [], "ops": 0, "forks": 0}
        self.stack = []
        self.syms = {}          # symbolIndex -> Val
        self.this = None
        self.ti = type_names or []
        self.ti_dep = type_deps or []
        self.mm = member_names or []
        self.mo = member_owner or []
        self.sym_blocks = sym_blocks or []
        self.warnings = []      # 表一致性警告（属主类型对不上等）

        # 符号块归属：把对象区按 ReturnValue/ReturnVoid 切成 chunk，再按顺序把
        # symbol 块派给 chunk：该块的下标全用满了 -> 换下一块；下标超界 -> 也换。
        # uib_01: chunk[0..26]->CellSize(Width,Height) -> [27..53]->CellLocation(X,Y)
        #         -> [54..]->CellRectangle(Left,Top,Right,Bottom)  （与 lead 的验证一致）
        self.chunk_of = {}
        self.chunk_block = []
        cid = -1
        prev_term = True
        for ins in self.ins:
            if prev_term:
                cid += 1
            self.chunk_of[ins.pc] = cid
            prev_term = is_terminator(ins.op)

        maxsym = {}
        for ins in self.ins:
            v = ins.f.get("symbol")
            if v is not None:
                c = self.chunk_of[ins.pc]
                maxsym[c] = max(maxsym.get(c, -1), v)

        nb = len(self.sym_blocks)
        blk = 0
        used = set()
        for c in range(cid + 1):
            need = maxsym.get(c, -1)
            # 超界就往后换块
            while blk + 1 < nb and need >= len(self.sym_blocks[blk]):
                blk += 1
                used = set()
            self.chunk_block.append(blk)
            if need >= 0 and blk < nb:
                used |= set(range(need + 1))
                if len(used) >= len(self.sym_blocks[blk]) and blk + 1 < nb:
                    blk += 1
                    used = set()
        self._prev_term = False

    # -- 名字解析 ----------------------------------------------------------
    def tname(self, i):
        if not self.names or i is None or i >= len(self.ti):
            return ""
        dep = self.ti_dep[i] if i < len(self.ti_dep) else None
        d = "" if not dep or dep == "UIXGlobal" else (" @%s" % dep.split("!")[-1].replace(".uix", ""))
        return ' "%s"%s' % (self.ti[i], d)

    def mname(self, i, expect_type=None):
        """成员名（成员表 1317 条）。expect_type: 若给，检查属主类型并记 warning。"""
        if not self.names or i is None or i >= len(self.mm):
            return ""
        owner = self.mo[i] if i < len(self.mo) else None
        if expect_type is not None and owner is not None and owner != expect_type:
            self.warnings.append("member#%d(%s) owner=%d != object type %d"
                                 % (i, self.mm[i], owner, expect_type))
        return ' "%s"' % self.mm[i] if self.mm[i] else ""

    def sname(self, i, pc=None):
        """符号名：uib 自己的 symbol 块（块内下标）。
        pc 给了就按 chunk 归属选块；否则给全部候选。"""
        if not self.names or i is None or not self.sym_blocks:
            return ""
        if pc is not None and pc in self.chunk_of:
            c = self.chunk_of[pc]
            b = self.chunk_block[c] if c < len(self.chunk_block) else 0
            if b < len(self.sym_blocks) and i < len(self.sym_blocks[b]):
                return ' "%s"' % self.sym_blocks[b][i]
        hits = [b[i] for b in self.sym_blocks if i < len(b)]
        if not hits:
            return ""
        return ' "%s"' % "/".join(sorted(set(hits)))

    def nm(self, i):
        """DataTable 直查（常量/未知空间的候选）。"""
        if not self.names or self.dt is None or i is None:
            return ""
        try:
            s = self.dt.get(i)
        except Exception:
            return ""
        if s is None:
            return ""
        return ' "%s"?' % s

    def cval(self, i):
        """op37 常量值（uix_consts.ConstantsTable）；没接上就返回 ''。"""
        if self.consts is None or i is None:
            return ""
        try:
            return " = %r (%s)" % (self.consts.get(i), self.consts.kind(i))
        except Exception:
            return ""

    def fmt(self, ins):
        op = ins.op
        name = SEM.get(op, ("op%d" % op, "?", ""))[0]
        f = ins.f
        parts = []
        for k, _ in FIELDS.get(op, []):
            v = f.get(k)
            if v is None or k == "paramByte":
                continue
            if k in ("type", "toType", "fromType"):
                parts.append("%s=#%d%s" % (k, v, self.tname(v)))
            elif k == "property":
                parts.append("prop=#%d%s" % (v, self.mname(v)))
            elif k == "method":
                pbyte = f.get("paramByte")
                if pbyte is None:
                    parts.append("meth=#%d%s" % (v, self.mname(v)))
                else:
                    parts.append("meth=#%d%s(args=%d%s)" % (
                        v, self.mname(v), pbyte & 0x7F,
                        ",pushLast" if pbyte & 0x80 else ""))
            elif k == "symbol":
                parts.append("sym=#%d%s" % (v, self.sname(v, ins.pc)))
            elif k == "constant":
                parts.append("const=#%d%s" % (v, self.cval(v)))
            elif k == "key":
                parts.append("key=#%d%s" % (v, self.nm(v)))
            elif k == "operation":
                parts.append("op=%d(%s)" % (v, OPERATION_NAMES.get(v, "?")))
            elif k == "listenerType":
                parts.append("ltype=%d" % v)
            elif k == "target":
                parts.append("->0x%x" % v)
            elif k == "paramByte":
                parts.append("pb=%d(args=%d%s)" % (v, v & 0x7F, ",pushLast" if v & 0x80 else ""))
            else:
                parts.append("%s=%d" % (k, v))
        if op in (50, 52) and "extra" in f:
            parts.append("extra=%d" % f["extra"])
        return "%-30s %s" % (name, " ".join(parts))

    # -- 栈 ----------------------------------------------------------------
    def pop(self):
        if not self.stack:
            return Val("unk", "underflow")
        return self.stack.pop()

    def peek(self):
        if not self.stack:
            return Val("unk", "underflow")
        return self.stack[-1]

    def push(self, v):
        self.stack.append(v)

    # -- 一条指令的语义 ----------------------------------------------------
    # 返回: ('next'|'jump', target) ; 条件跳同时返回 cond（True/False/None=未知）
    def step(self, ins):
        op, f = ins.op, ins.f

        if op == 1:                                   # ConstructObject
            o = Obj(f["type"]); self.push(Val("obj", o))
            self.facts["construct"].append((ins.pc, f["type"], self.tname(f["type"])))
            return "next"
        if op == 2:                                   # ConstructObjectIndirect
            self.pop()
            o = Obj(f["type"]); self.push(Val("obj", o)); return "next"
        if op == 3:                                   # ConstructObjectParam
            n = f["paramCount"]
            for _ in range(n):
                self.pop()
            o = Obj(f["type"], "ctor#%d" % f["ctor"]); self.push(Val("obj", o)); return "next"
        if op == 4:                                   # ConstructFromString
            self.push(Val("obj", Obj(f["type"], "fromString#%d" % f["string"]))); return "next"
        if op == 5:
            self.push(Val("unk", "ConstructFromBinary")); return "next"
        if op == 6:                                   # InitializeInstance
            self.push(self.pop()); return "next"
        if op == 7:
            self.pop(); self.push(self.pop()); return "next"
        if op == 8:                                   # LookupSymbol
            self.push(self.syms.get(f["symbol"], Val("unk", "sym#%d" % f["symbol"]))); return "next"
        if op in (9, 11):                             # WriteSymbol / WriteSymbol2
            v = self.pop(); self.syms[f["symbol"]] = v
            self.facts["writes"].append((ins.pc, f["symbol"], self.sname(f["symbol"], ins.pc)))
            return "next"
        if op == 10:                                  # WriteSymbolPeek
            self.syms[f["symbol"]] = self.peek(); return "next"
        if op == 12:                                  # PropertyInitialize
            v = self.pop(); parent = self.pop()
            self._setprop(ins, parent, f["property"], v)
            self.push(parent); return "next"
        if op == 13:                                  # PropertyInitializeIndirect
            self.pop(); v = self.pop(); parent = self.pop()
            self._setprop(ins, parent, f["property"], v)
            self.push(parent); return "next"
        if op == 14:                                  # PropertyListAdd
            v = self.pop(); parent = self.peek()
            if parent.kind == "obj":
                parent.v.props.setdefault(("list", f["property"]), []).append(v)
            self._record_prop(ins, parent, f["property"], v, "add")
            return "next"
        if op == 15:                                  # PropertyDictionaryAdd
            v = self.pop(); parent = self.peek()
            if parent.kind == "obj":
                parent.v.props[("dict", f["property"], f["key"])] = v
            self._record_prop(ins, parent, f["property"], v, "dictadd")
            return "next"
        if op == 16:                                  # PropertyAssign (WP: 弹 2 个)
            parent = self.pop(); v = self.pop()
            self._setprop(ins, parent, f["property"], v); return "next"
        if op == 17:                                  # PropertyAssignStatic
            v = self.peek(); self._record_prop(ins, None, f["property"], v, "static-assign")
            return "next"
        if op == 18:                                  # PropertyGetDiscard
            self.pop(); return "next"
        if op == 19:
            return "next"
        if op == 20:                                  # PropertyGet
            parent = self.pop()
            self.push(Val("unk", "prop#%d(<-%r)" % (f["property"], parent))); return "next"
        if op == 21:                                  # PropertyGetPeek
            parent = self.peek()
            self.push(Val("unk", "prop#%d(<-%r)" % (f["property"], parent))); return "next"
        if op == 22:                                  # PropertyGetStatic
            self.push(Val("unk", "staticprop#%d" % f["property"])); return "next"
        if op == 23:
            self.push(Val("unk", "op23")); return "next"

        if op in (24, 25, 26, 27, 28):                # 方法调用族
            pb = f["paramByte"]
            n = pb & 0x7F
            push_last = bool(pb & 0x80) or op in (27, 28)
            args = [self.pop() for _ in range(n)]
            is_static = op in (26, 28)
            peek_parent = (op == 25)
            if not is_static and not peek_parent:
                self.pop()
            self.facts["calls"].append((ins.pc, op, f["method"], n, self.mname(f["method"])))
            if push_last:
                self.push(args[-1] if args else Val("unk", "pushlast"))
            else:
                self.push(Val("unk", "call#%d" % f["method"]))
            return "next"
        if op == 29:
            self.push(Val("method", f["method"])); return "next"
        if op == 30:                                  # VerifyTypeCast (peek)
            return "next"
        if op == 31:                                  # ConvertType
            self.pop(); self.push(Val("unk", "cast#%d" % f["toType"])); return "next"
        if op == 32:                                  # Operation
            o = f["operation"]
            if o not in UNARY_OPS:
                self.pop()
            l = self.pop()
            self.facts["ops"] += 1
            self.push(Val("unk", "%s(%r)" % (OPERATION_NAMES.get(o, "op%d" % o), l)))
            return "next"
        if op == 33:                                  # IsCheck
            self.pop(); self.push(Val("bool", None)); return "next"
        if op == 34:                                  # As
            return "next"
        if op == 35:                                  # TypeOf
            self.push(Val("type", f["type"])); return "next"
        if op == 36:
            self.push(NULL); return "next"
        if op == 37:                                  # PushConstant
            self.push(Val("const", f["constant"])); return "next"
        if op == 38:
            self.push(self.this if self.this is not None else Val("unk", "this")); return "next"
        if op == 39:
            self.pop(); return "next"
        if op == 40:                                  # ReturnValue
            self.pop(); return "term"
        if op == 41:                                  # ReturnVoid
            return "term"

        if op == 42:                                  # JumpIfFalse (pop)
            c = self._bool(self.pop())
            return ("condjump", f["target"], c is False)
        if op == 43:                                  # JumpIfTrue (pop)
            c = self._bool(self.pop())
            return ("condjump", f["target"], c is True)
        if op == 44:                                  # JumpIfFalsePeek
            c = self._bool(self.peek())
            return ("condjump", f["target"], c is False)
        if op == 45:                                  # JumpIfTruePeek
            c = self._bool(self.peek())
            return ("condjump", f["target"], c is True)
        if op == 46:                                  # JumpIfDictionaryContains(sym, target)
            d = self.peek()
            self.facts["forks"] += 1
            return ("condjump", f["target"], None)    # 条件未知 -> 两边都走
        if op == 47:                                  # JumpIfNullPeek
            v = self.peek()
            return ("condjump", f["target"], v.kind == "null")
        if op == 48:
            return ("jump", f["target"])
        if op == 49:
            self.facts["listen"].append((ins.pc, "storage", f["listenerCount"]))
            return "next"
        if op in (50, 52):
            self.facts["listen"].append((ins.pc, "listen" if op == 50 else "destructive",
                                         f["listenerIndex"], f["listenerType"],
                                         f["watchIndex"], self.mname(f["watchIndex"])))
            return "next"
        if op == 51:
            return "next"
        if op == 53:
            return "next"
        if op == 54:
            return "next"
        if op == 55:                                  # SetObjectName
            v = self.peek()
            if v.kind == "obj":
                v.v.name = self.sname(f["symbol"], ins.pc).strip(' "') or ("sym#%d" % f["symbol"])
            return "next"
        if op == 56:
            self.facts["forks"] += 1
            return ("condjump", f["target"], None)
        if op == 57:
            return "next"
        if op == 58:
            self.pop(); return "next"
        if op in (59, 60):
            self.pop(); self.push(Val("unk", "member#%d" % f["member"])); return "next"
        if op == 61:
            self.push(Val("unk", "op61")); return "next"
        return "next"

    def _bool(self, v):
        if v.kind == "bool":
            return v.v
        if v.kind == "null":
            return False
        return None

    def _setprop(self, ins, parent, prop, v):
        if parent is not None and parent.kind == "obj":
            parent.v.props[prop] = v
            if prop < len(self.mo) and self.mo[prop] != parent.v.t:
                self.warnings.append(
                    "pc=%d: prop#%d(%s) owner type=%d %r != object type=%d %r"
                    % (ins.pc, prop, self.mm[prop] if prop < len(self.mm) else "?",
                       self.mo[prop], self.ti[self.mo[prop]] if self.mo[prop] < len(self.ti) else "?",
                       parent.v.t, self.ti[parent.v.t] if parent.v.t < len(self.ti) else "?"))
        self._record_prop(ins, parent, prop, v, "set")

    def _record_prop(self, ins, parent, prop, v, how):
        pobj = parent.v if (parent is not None and parent.kind == "obj") else None
        self.facts["prop_set"].append(
            (ins.pc, pobj, prop, v, how, self.mname(prop)))

    # -- 运行（覆盖式扫描：从 0 起、按控制流跳，块尾不重置） ---------------
    def run(self):
        seen = set()
        pc = 0
        steps = 0
        while steps < self.max_steps:
            if pc not in self.by_pc:
                break
            if pc in seen:
                pc = self._next_unseen(seen)
                if pc is None:
                    break
                continue
            seen.add(pc)
            ins = self.by_pc[pc]
            steps += 1
            depth_before = len(self.stack)
            r = self.step(ins)
            line = "%5d  %s" % (ins.pc, self.fmt(ins))
            self.trace.append("%s   |sp %d->%d" % (line, depth_before, len(self.stack)))
            if r == "term":
                # 块尾：按 Zune 语义栈应清空；这里只记账
                self.stack = []
                pc = pc + ins.size
                continue
            if isinstance(r, tuple):
                kind = r[0]
                if kind == "jump":
                    pc = r[1]
                    continue
                if kind == "condjump":
                    tgt, taken = r[1], r[2]
                    if taken is True:
                        pc = tgt
                    elif taken is False:
                        pc = pc + ins.size
                    else:
                        # 条件未知：线性走 fall-through，target 留给后面扫
                        pc = pc + ins.size
                    continue
            pc = pc + ins.size
        return self.trace

    def _next_unseen(self, seen):
        for p in self.pcs:
            if p not in seen:
                return p
        return None


# --------------------------------------------------------------------------- #
# 便捷入口
# --------------------------------------------------------------------------- #
def load(path, dt=None, names=True):
    data = open(path, "rb").read()
    obj_start, obj_end = struct.unpack_from("<II", data, 9)
    if dt is None:
        try:
            dt, _ = load_datatable(HERE)
        except Exception:
            dt = None
    ti = td = mm = mo = sb = None
    try:
        ti, td, mm, mo = load_imports()
    except Exception:
        pass
    try:
        sb = symbol_blocks(path)
    except Exception:
        sb = []
    consts = None
    try:                                     # op37 常量表（在共享 DataTable 里）
        import uix_consts
        consts = uix_consts.table_for_blob(path)
    except Exception:
        consts = None
    vm = VM(data, obj_start, obj_end, dt=dt, names=names,
            type_names=ti, type_deps=td, member_names=mm, member_owner=mo,
            sym_blocks=sb, consts=consts)
    return vm


def trace_file(path, dt=None, names=True, out=sys.stdout):
    vm = load(path, dt, names)
    vm.run()
    print("### %s  object[%d..%d] %d insns" %
          (os.path.basename(path), 0, vm.end, len(vm.ins)), file=out)
    for t in vm.trace:
        print(t, file=out)
    print("### facts: constructed=%d props=%d calls=%d listens=%d writes=%d ops=%d"
          % (len(vm.facts["construct"]), len(vm.facts["prop_set"]),
             len(vm.facts["calls"]), len(vm.facts["listen"]),
             len(vm.facts["writes"]), vm.facts["ops"]), file=out)
    return vm


def summarise(path, dt=None, names=True):
    vm = load(path, dt, names)
    vm.run()
    cons = {}
    for pc, t, nm in vm.facts["construct"]:
        cons.setdefault(t, [0, nm])[0] += 1
    return {
        "file": os.path.basename(path),
        "insns": len(vm.ins),
        "construct": cons,
        "props": len(vm.facts["prop_set"]),
        "calls": len(vm.facts["calls"]),
        "listens": len(vm.facts["listen"]),
        "steps": len(vm.trace),
    }


if __name__ == "__main__":
    argv = sys.argv[1:]
    names = "--no-names" not in argv
    argv = [a for a in argv if a != "--no-names"]
    try:
        dt, _ = load_datatable(HERE)
    except Exception:
        dt = None

    if "--selftest" in argv:
        d = os.path.join(HERE, "startmenu")
        ok = bad = 0
        for fn in sorted(os.listdir(d)):
            if not (fn.startswith("uib_") and fn.endswith(".bin")):
                continue
            try:
                s = summarise(os.path.join(d, fn), dt, names)
                ok += 1
            except Exception as e:
                bad += 1
                print("FAIL %s: %s" % (fn, e))
        print("selftest: %d ok, %d fail" % (ok, bad))
        sys.exit(0 if bad == 0 else 1)

    if "--summary" in argv:
        d = os.path.join(HERE, "startmenu")
        for fn in sorted(os.listdir(d)):
            if not (fn.startswith("uib_") and fn.endswith(".bin")):
                continue
            s = summarise(os.path.join(d, fn), dt, names)
            top = sorted(s["construct"].items(), key=lambda kv: -kv[1][0])[:6]
            print("%-12s insns=%4d steps=%4d props=%4d calls=%4d listens=%3d  types=%s"
                  % (s["file"], s["insns"], s["steps"], s["props"], s["calls"],
                     s["listens"],
                     ", ".join("#%d%s x%d" % (t, nm, c) for t, (c, nm) in top)))
        sys.exit(0)

    args = [a for a in argv if not a.startswith("--")]
    path = args[0] if args else os.path.join(HERE, "startmenu", "uib_01.bin")
    trace_file(path, dt, names)
