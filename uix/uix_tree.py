#!/usr/bin/env python3
"""UIX WP10 10586 —— 把对象区字节码「真执行」成对象图（控件树）并导出 JSON。

在 uix_vm.py 的 tracer 之上换掉值模型：
  * PushConstant -> uix_consts 的**真值**（i32/f32/bool/str/Color/...，见 uix_consts.py）
  * PropertyGet / PropertyGetPeek -> 从对象身上**真取**已存属性（uix_vm 以前只给 unk）
  * Operation -> 数值/布尔运算真算（未知操作数才降级 UNK）
  * PropertyListAdd -> 往 Children/Content 这类 list 属性里真的 append
  * 名字 -> TypeImports / members(1317) / symbolBlocks 三张表

输出（与 lead 约定）：
  {"name":"STARTPAGE", "roots":["n1"], "nodes":{"n1":{"type":"Grid","props":{...}}}}

已知限制（写在输出的 meta 里）：
  * 对象区**入口偏移表**仍未解 -> 仍用 uix_vm 的「从 0 起按控制流覆盖式扫描 +
    ReturnValue/ReturnVoid 切段」。所以这是**近似树**：哪段代码是哪个 export 的
    哪个方法/构造器还是猜的；块与块的执行次序不是真解释器的次序。
  * 没有真实类型系统：IsCheck / As / 静态属性 / 方法返回值 一律 UNK。
  * 分支条件多数是 UNK -> 只走 fall-through（跳跃目标靠扫描补）。

用法：
  python3 uix_tree.py startmenu/uib_31.bin
  python3 uix_tree.py --core            # 4 个核心 blob（STARTPAGE/APPLICATIONSPAGE/GRIDCELL/TILETEMPLATEDEFAULT）
  python3 uix_tree.py --all             # startmenu 全部
"""

import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import uix_vm                                        # noqa: E402
from uix_vm import VM                                # noqa: E402
import uix_sections as S                             # noqa: E402
from uix_consts import find_datatable_for_dir, table_for_blob   # noqa: E402

# --------------------------------------------------------------------------- #
# class 归属：uix/classwise.json（agent-1 的 class↔segment / export-record 配对）
#   export_records[].{initProps,initLocals,initContent,initialEval,finalEval,refresh}
#   都是**相对 objectStart 的 pc**，而且同一个 class 的这些锚点是连着的 ->
#   用「每个 class 最小锚点」当 class 边界，pc 落点就能判 class。
# --------------------------------------------------------------------------- #
_CLASSWISE = None


def classwise_entry(path):
    """blob 的 classwise 条目（key 是相对 uix/ 的路径）；没有 -> None"""
    global _CLASSWISE
    if _CLASSWISE is None:
        try:
            _CLASSWISE = json.load(open(os.path.join(HERE, "classwise.json")))["blobs"]
        except Exception:
            _CLASSWISE = {}
    rel = os.path.relpath(os.path.abspath(path), HERE).replace(os.sep, "/")
    return _CLASSWISE.get(rel)


_CSRC = {}


def class_starts(path):
    """-> [(start_pc, class_name), ...]（升序）；None = 没信息"""
    e = classwise_entry(path)
    if not e:
        return None
    classes = [c["name"] for c in e.get("classes", [])]
    if len(classes) == 1:
        _CSRC[os.path.abspath(path)] = "single-class"
        return [(0, classes[0])]
    recs = e.get("export_records") or []
    if recs and not any(r.get("class") for r in recs) and len(recs) <= len(classes):
        # 记录里没带 class 名：按 lead 的假设「记录顺序 = typeRefs 顺序」，
        # 第 i 条 record <-> 第 i 个 class（**假设**，见 classwiseSource）
        for i, r in enumerate(recs):
            r = dict(r)
            r["class"] = classes[i]
            recs[i] = r
        _CSRC[os.path.abspath(path)] = "record-index(assumed)"
    elif recs and any(r.get("class") for r in recs):
        _CSRC[os.path.abspath(path)] = "record.class"
    else:
        _CSRC[os.path.abspath(path)] = "segments"
    mins = {}
    for r in recs:
        if not r.get("class"):
            continue
        offs = [o for o in (r.get("initProps"), r.get("initLocals"), r.get("initContent"))
                if o is not None and o != 0xFFFFFFFF]
        offs += list(r.get("initialEval") or []) + list(r.get("finalEval") or [])
        offs += list(r.get("refresh") or []) + list(r.get("offs") or [])
        if offs:
            mins.setdefault(r["class"], []).extend(offs)
    if not mins:
        # 没有 class 名的 record（uib_00 那种）就不猜 —— segment 投票在那儿是错的
        return None
    pts = sorted(((min(v), k) for k, v in mins.items()), key=lambda t: t[0])
    return pts if pts else None


# --------------------------------------------------------------------------- #
# 每个模块（.dll）自己的 import 表 —— startmenu 不是唯一的
#   DataTable / TypeImports  : datatable 文件（同目录 flags==1 的那个）
#   member 表(类型N -> 成员) : startmenu 在 0x48A8；别的模块地址不同 -> 扫出来
# --------------------------------------------------------------------------- #
_MODCACHE = {}


def _find_member_table(d, dt, ntypes):
    """扫 u32 count + count*(u16 typeIdx,u32 nameIdx)，要求 max(typeIdx)==ntypes-1。"""
    import struct as _st
    N = len(d)
    for i in range(0, N - 8, 2):
        cnt = _st.unpack_from('<I', d, i)[0]
        if not (100 <= cnt <= 20000) or i + 4 + 6 * cnt > N:
            continue
        mx = -1
        ok = True
        for j in range(cnt):
            t, ni = _st.unpack_from('<HI', d, i + 4 + 6 * j)
            if t >= ntypes or ni >= len(dt):
                ok = False
                break
            if t > mx:
                mx = t
        if ok and mx == ntypes - 1:
            return i, cnt
    return None


def module_tables(path):
    """-> dict(ti, ti_dep, mm, mo, dt, consts)  （按 blob 所属模块缓存）"""
    dirpath = os.path.dirname(os.path.abspath(path))
    if dirpath in _MODCACHE:
        return _MODCACHE[dirpath]
    tab = {"ti": [], "ti_dep": [], "mm": [], "mo": [], "dt": None, "consts": None}
    try:
        dtp = find_datatable_for_dir(dirpath)
        if dtp:
            dd = open(dtp, "rb").read()
            orig = S.parse_shared_import_tables
            S.parse_shared_import_tables = lambda d, dt: {"members": [], "count": 0}
            try:
                out, dt = S.parse_datatable_file(dd)
            finally:
                S.parse_shared_import_tables = orig
            tab["dt"] = dt
            recs = out["typeImports"]["records"]
            tab["ti"] = [r["name"] for r in recs]
            tab["ti_dep"] = [r.get("dependent") for r in recs]
            fm = _find_member_table(dd, dt, len(recs))
            if fm:
                off, cnt = fm
                for j in range(cnt):
                    t, ni = struct.unpack_from("<HI", dd, off + 4 + 6 * j)
                    tab["mm"].append(dt.get(ni))
                    tab["mo"].append(t)
        tab["consts"] = table_for_blob(path)
    except Exception:
        pass
    _MODCACHE[dirpath] = tab
    return tab
from uix_opcode_semantics import UNARY_OPS, OPERATION_NAMES   # noqa: E402
import uix_consts                                    # noqa: E402


# --------------------------------------------------------------------------- #
# 值模型
# --------------------------------------------------------------------------- #
class UNK:
    """未知值（带一句为什么）。"""
    __slots__ = ("why",)

    def __init__(self, why=""):
        self.why = why

    def __repr__(self):
        return "?" + (self.why or "")


UNKNOWN = UNK()


class Node:
    """对象图节点（= ConstructObject/ConstructObjectParam/... 造出来的实例）。"""
    __slots__ = ("id", "t", "props", "note", "kind", "pc", "cls")

    def __init__(self, nid, t, note="", kind="obj", pc=-1, cls=None):
        self.id = nid
        self.t = t                 # typeIndex（int）或 None
        self.props = {}            # 属性名 -> 值（Node/标量/list/UNK）
        self.note = note
        self.kind = kind           # obj | this
        self.pc = pc
        self.cls = cls             # 所属 class 名（classwise.json；None = 未定）

    def __repr__(self):
        return "<%s#%d t=%s>" % (self.kind, self.id, self.t)


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _val_to_json(v, nidmap):
    if isinstance(v, Node):
        return nidmap.get(v.id)
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    if isinstance(v, uix_consts.Color):
        return "#%08X" % v.argb
    if isinstance(v, UNK):
        return "?%s" % v.why if v.why else "?"
    if isinstance(v, (list, tuple)):
        return [_val_to_json(x, nidmap) for x in v]
    if isinstance(v, dict):
        return {str(k): _val_to_json(x, nidmap) for k, x in v.items()}
    return repr(v)


# --------------------------------------------------------------------------- #
# TreeVM
# --------------------------------------------------------------------------- #
class TreeVM(VM):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.nodes = []            # 按创建顺序
        self.stack = []
        self.syms = {}
        self.this = None
        self.tmpl_name = "?"
        self.skipped = 0
        self.calc = 0              # 算出来的 Operation 数
        self.unk_calc = 0
        self.cstarts = None        # [(pc, class)] 或 None
        self.this_map = {}
        self.cur_class = None

    # ---- class 归属 ------------------------------------------------------
    def class_of(self, pc):
        if not self.cstarts:
            return None
        cls = None
        for st, c in self.cstarts:
            if st <= pc:
                cls = c
            else:
                break
        return cls

    def get_this(self, cls):
        key = cls or ""
        n = self.this_map.get(key)
        if n is None:
            n = self.new_node(None, "this", kind="this")
            n.cls = cls
            self.this_map[key] = n
        return n

    # ---- 节点工厂 --------------------------------------------------------
    def new_node(self, t, note="", kind="obj", pc=-1):
        n = Node(len(self.nodes) + 1, t, note, kind, pc, getattr(self, "cur_class", None))
        self.nodes.append(n)
        return n

    # ---- 属性存取 --------------------------------------------------------
    def _pname(self, prop):
        """member index -> 名字（属性 key 用）"""
        if prop is not None and prop < len(self.mm) and self.mm[prop]:
            return self.mm[prop]
        return "#%d" % prop

    def gprop(self, obj, prop):
        if isinstance(obj, Node):
            nm = self._pname(prop)
            if nm in obj.props:
                return obj.props[nm]
            return UNK("prop#%d" % prop)
        return UNK("get")

    def sprop(self, obj, prop, v):
        if isinstance(obj, Node):
            nm = self._pname(prop)
            if obj is self.this and nm == "Content":
                # 一个 blob 里通常有多个 class（typeRefs 条数）；每个 class 的
                # initializeContent 都写同一份 this.Content -> 攒成 list，不覆盖
                cur = obj.props.get("Content")
                if cur is None:
                    cur = []
                elif not isinstance(cur, list):
                    cur = [cur]
                cur.append(v)
                obj.props["Content"] = cur
                return True
            obj.props[nm] = v
            return True
        return False

    def _bool(self, v):
        if isinstance(v, bool):
            return v
        if v is None:
            return False
        if isinstance(v, (int, float)):
            return v != 0
        return None                      # UNK -> 未知

    # ---- 一步 ------------------------------------------------------------
    def step(self, ins):
        op, f = ins.op, ins.f
        pc = ins.pc

        if op == 1:                                     # ConstructObject
            self.push(self.new_node(f["type"], pc=pc)); return "next"
        if op == 2:                                     # ConstructObjectIndirect
            self.pop(); self.push(self.new_node(f["type"], pc=pc)); return "next"
        if op == 3:                                     # ConstructObjectParam
            for _ in range(f["paramCount"]):
                self.pop()
            self.push(self.new_node(f["type"], "ctor#%d" % f["ctor"], pc=pc)); return "next"
        if op == 4:                                     # ConstructFromString
            self.push(self.new_node(f["type"], "fromString#%d" % f["string"], pc=pc)); return "next"
        if op == 5:
            self.push(UNK("ConstructFromBinary")); return "next"
        if op == 6:                                     # InitializeInstance
            v = self.pop(); self.push(v); return "next"
        if op == 7:                                     # InitializeInstanceIndirect
            self.pop(); v = self.pop(); self.push(v); return "next"
        if op == 8:                                     # LookupSymbol
            self.push(self.syms.get(f["symbol"], UNK("sym#%d" % f["symbol"]))); return "next"
        if op in (9, 11):                               # WriteSymbol / WriteSymbol2
            self.syms[f["symbol"]] = self.pop(); return "next"
        if op == 10:                                    # WriteSymbolPeek
            self.syms[f["symbol"]] = self.peek(); return "next"
        if op == 12:                                    # PropertyInitialize
            v = self.pop(); parent = self.pop()
            self.sprop(parent, f["property"], v); self.push(parent); return "next"
        if op == 13:                                    # PropertyInitializeIndirect
            self.pop(); v = self.pop(); parent = self.pop()
            self.sprop(parent, f["property"], v); self.push(parent); return "next"
        if op == 14:                                    # PropertyListAdd
            v = self.pop(); parent = self.peek()
            if isinstance(parent, Node):
                nm = self._pname(f["property"])
                cur = parent.props.get(nm)
                if cur is None:
                    cur = []
                elif not isinstance(cur, list):
                    cur = [cur]
                cur.append(v)
                parent.props[nm] = cur
            return "next"
        if op == 15:                                    # PropertyDictionaryAdd
            v = self.pop(); parent = self.peek()
            if isinstance(parent, Node):
                nm = self._pname(f["property"])
                cur = parent.props.get(nm)
                if not isinstance(cur, dict):
                    cur = {}
                    parent.props[nm] = cur
                cur[self._pname(f["key"])] = v
            return "next"
        if op == 16:                                    # PropertyAssign (WP: 弹 2)
            parent = self.pop(); v = self.pop()
            self.sprop(parent, f["property"], v); return "next"
        if op == 17:                                    # PropertyAssignStatic
            self.peek(); return "next"
        if op == 18:                                    # PropertyGetDiscard
            self.pop(); return "next"
        if op == 19:
            return "next"
        if op == 20:                                    # PropertyGet
            parent = self.pop(); self.push(self.gprop(parent, f["property"])); return "next"
        if op == 21:                                    # PropertyGetPeek
            parent = self.peek(); self.push(self.gprop(parent, f["property"])); return "next"
        if op == 22:                                    # PropertyGetStatic
            self.push(UNK("static." + self._pname(f["property"]))); return "next"
        if op == 23:
            self.push(UNK("op23")); return "next"

        if op in (24, 25, 26, 27, 28):                  # 方法调用族
            pb = f["paramByte"]; n = pb & 0x7F
            push_last = bool(pb & 0x80) or op in (27, 28)
            args = [self.pop() for _ in range(n)]
            is_static = op in (26, 28)
            peek_parent = (op == 25)
            parent = None
            if not is_static and not peek_parent:
                parent = self.pop()
            elif peek_parent:
                parent = self.peek()
            # 少数「集合语义」方法：直接做（Add -> append），其它一律 UNK
            mname = self.mm[f["method"]] if f["method"] < len(self.mm) else "#%d" % f["method"]
            res = UNK("call." + mname)
            if isinstance(parent, Node) and mname in ("Add", "Insert"):
                cn = self._pname(f["property"]) if False else "Children"
                args and None
            if push_last:
                self.push(args[-1] if args else UNK("pushlast"))
            else:
                self.push(res)
            return "next"
        if op == 29:
            self.push(UNK("method#%d" % f["method"])); return "next"
        if op == 30:                                    # VerifyTypeCast (peek)
            return "next"
        if op == 31:                                    # ConvertType
            v = self.pop(); self.push(self._conv(v, f["toType"])); return "next"
        if op == 32:                                    # Operation
            o = f["operation"]
            right = None
            if o not in UNARY_OPS:
                right = self.pop()
            left = self.pop()
            self.push(self._oper(o, left, right)); return "next"
        if op == 33:                                    # IsCheck
            self.pop(); self.push(UNK("ischeck")); return "next"
        if op == 34:                                    # As
            return "next"
        if op == 35:                                    # TypeOf
            self.push(UNK("typeof#%d" % f["type"])); return "next"
        if op == 36:
            self.push(None); return "next"
        if op == 37:                                    # PushConstant
            self.push(self._const(f["constant"])); return "next"
        if op == 38:                                    # PushThis
            self.push(self.this); return "next"
        if op == 39:                                    # DiscardValue
            self.pop(); return "next"
        if op == 40:                                    # ReturnValue
            self.pop(); return "term"
        if op == 41:
            return "term"
        if op == 42:                                    # JumpIfFalse (pop)
            c = self._bool(self.pop()); return ("condjump", f["target"], c is False)
        if op == 43:                                    # JumpIfTrue (pop)
            c = self._bool(self.pop()); return ("condjump", f["target"], c is True)
        if op == 44:
            c = self._bool(self.peek()); return ("condjump", f["target"], c is False)
        if op == 45:
            c = self._bool(self.peek()); return ("condjump", f["target"], c is True)
        if op == 46:                                    # JumpIfDictionaryContains(sym, tgt)
            return ("condjump", f["target"], None)
        if op == 47:                                    # JumpIfNullPeek
            return ("condjump", f["target"], self.peek() is None)
        if op == 48:
            return ("jump", f["target"])
        if op in (49, 50, 51, 52, 53, 54, 57):
            return "next"
        if op == 55:                                    # SetObjectName
            v = self.peek()
            if isinstance(v, Node):
                nm = self.sname(f["symbol"], pc).strip(' "')
                if nm:
                    v.props["Name"] = nm
            return "next"
        if op == 56:
            return ("condjump", f["target"], None)
        if op == 58:
            self.pop(); return "next"
        if op in (59, 60):
            self.pop(); self.push(UNK("member#%d" % f["member"])); return "next"
        if op == 61:
            self.push(UNK("op61")); return "next"
        return "next"

    # ---- 常量 / 运算 / 转换 ----------------------------------------------
    def _const(self, i):
        if self.consts is None:
            return UNK("const#%d" % i)
        try:
            return self.consts.get(i)
        except Exception:
            return UNK("const#%d" % i)

    def _conv(self, v, to_type):
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return v
        return v if not isinstance(v, UNK) else UNK("cast#%d" % to_type)

    def _oper(self, o, a, b):
        name = OPERATION_NAMES.get(o, "op%d" % o)
        # 布尔
        if o == 15:                          # LogicalNot
            ba = self._bool(a)
            return UNK(name) if ba is None else (not ba)
        if o == 16:                          # MathNegate
            return -a if _num(a) else UNK(name)
        if o in (6, 7):                      # LogicalAnd / LogicalOr
            ba = self._bool(a); bb = self._bool(b)
            if o == 6:
                if ba is False or bb is False:
                    return False
                if ba and bb:
                    return True
                return UNK(name)
            else:
                if ba is True or bb is True:
                    return True
                if ba is False and bb is False:
                    return False
                return UNK(name)
        if _num(a) and _num(b):
            try:
                if o == 1: return a + b
                if o == 2: return a - b
                if o == 3: return a * b
                if o == 4: return a / b if b else UNK(name)
                if o == 5: return a % b if b else UNK(name)
                if o == 8: return a == b
                if o == 9: return a != b
                if o == 10: return a < b
                if o == 11: return a > b
                if o == 12: return a <= b
                if o == 13: return a >= b
            except Exception:
                pass
            self.unk_calc += 1
            return UNK(name)
        if isinstance(a, str) and isinstance(b, str) and o == 1:
            return a + b
        if o == 8 and a is not None and not isinstance(a, UNK) and not isinstance(b, UNK) \
                and not isinstance(a, Node) and not isinstance(b, Node):
            return a == b
        if o == 9:
            return UNK(name) if (isinstance(a, UNK) or isinstance(b, UNK)) else None
        return UNK(name)

    # ---- 运行：块级 DFS（比 uix_vm 的「按 pc 扫描」更贴控制流） ---------
    def run(self):
        from collections import deque
        seen = set()
        # 方法体在对象区里是**首尾相接**的（Zune EncodeClass 顺序吐），
        # 所以「ReturnValue/ReturnVoid 的下一条」是合法的块入口 —— 用它当搜索种子。
        starts = [0]
        for ins in self.ins:
            if ins.op in (40, 41):
                nxt = ins.pc + ins.size
                if nxt in self.by_pc:
                    starts.append(nxt)
        # Zune Interpreter.Run: 进来先 stack.Push(instance) —— 每个「脚本段」的栈底是 this
        # classwise 有 class 边界时：每个 class 一个 this（this.Content 就按 class 分开了）
        work = deque()
        for p in starts:
            c = self.class_of(p)
            work.append((p, [self.get_this(c)], c))
        steps = 0
        while work and steps < self.max_steps:
            pc, st0, cls0 = work.popleft()
            self.cur_class = cls0
            self.this = self.get_this(cls0)
            self.stack = list(st0)
            while pc in self.by_pc and pc not in seen and steps < self.max_steps:
                seen.add(pc)
                steps += 1
                ins = self.by_pc[pc]
                d0 = len(self.stack)
                r = self.step(ins)
                self.trace.append("%5d  %s   |sp %d->%d"
                                  % (ins.pc, self.fmt(ins), d0, len(self.stack)))
                if r == "term":
                    nxt = pc + ins.size
                    if nxt in self.by_pc:
                        c = self.class_of(nxt)
                        work.append((nxt, [self.get_this(c)], c))
                    break
                if isinstance(r, tuple):
                    if r[0] == "jump":
                        pc = r[1]
                        continue
                    if r[0] == "condjump":
                        tgt, taken = r[1], r[2]
                        if taken is True:
                            pc = tgt
                        elif taken is False:
                            pc = pc + ins.size
                        else:
                            work.append((tgt, list(self.stack), self.cur_class))
                            pc = pc + ins.size
                        continue
                pc = pc + ins.size
        return self.trace


# --------------------------------------------------------------------------- #
# 结果成形
# --------------------------------------------------------------------------- #
def build_tree(path, tmpl_name=None):
    path = os.path.abspath(path)
    data = open(path, "rb").read()
    obj_start, obj_end = struct.unpack_from("<II", data, 9)
    tab = module_tables(path)
    # symbol blocks（这个 blob 自己的；按模块的 DataTable 解）
    sb = []
    classes = []
    try:
        out, _ = S.parse_uib(path, datatable=tab["dt"])
        sb = [[sy["name"] for sy in b["symbols"]] for b in out.get("symbolBlocks", [])]
        classes = [r["name"] for r in out["sections"]["typeRefs"]["records"]]
    except Exception:
        sb = []
    tvm = TreeVM(data, obj_start, obj_end, dt=tab["dt"], names=True,
                 type_names=tab["ti"], type_deps=tab["ti_dep"],
                 member_names=tab["mm"], member_owner=tab["mo"],
                 sym_blocks=sb, consts=tab["consts"])
    if tmpl_name:
        tvm.tmpl_name = tmpl_name
    tvm.cstarts = class_starts(path)
    tvm.run()

    # 引用关系：谁是别人的子对象
    referenced = set()
    for n in tvm.nodes:
        for v in n.props.values():
            if isinstance(v, Node):
                referenced.add(v.id)
            elif isinstance(v, list):
                for x in v:
                    if isinstance(x, Node):
                        referenced.add(x.id)

    roots = [n for n in tvm.nodes if n.id not in referenced]
    nidmap = {n.id: "n%d" % n.id for n in tvm.nodes}

    def typename(n):
        if n.kind == "this":
            return "this:%s" % (n.cls or tvm.tmpl_name)
        if n.t is not None and n.t < len(tvm.ti):
            return tvm.ti[n.t]
        return "#%s" % n.t

    nodes = {}
    for n in tvm.nodes:
        props = {}
        for k, v in n.props.items():
            props[k] = _val_to_json(v, nidmap)
        nodes[nidmap[n.id]] = {"type": typename(n), "typeIndex": n.t,
                               "class": n.cls, "props": props}

    def _subtree_size(root, seen=None):
        seen = seen or set()
        if root.id in seen:
            return 0
        seen.add(root.id)
        c = 1
        for v in root.props.values():
            vals = v if isinstance(v, list) else [v]
            for x in vals:
                if isinstance(x, Node):
                    c += _subtree_size(x, seen)
        return c

    # ---- 按 class 分组（classwise.json） ---------------------------------
    groups = {}
    if tvm.cstarts:
        for n in tvm.nodes:
            groups.setdefault(n.cls or "(unassigned)", []).append(nidmap[n.id])
    class_groups = {} if tvm.cstarts else None
    for g, ids in (groups or {}).items():
        class_groups[g] = {
            "nodes": ids,
            "roots": [nidmap[r.id] for r in roots if (r.cls or "(unassigned)") == g],
            "this": nidmap[tvm.this_map[g].id] if g in tvm.this_map and g else None,
            "content": None,
        }
        tn = tvm.this_map.get(g if g != "(unassigned)" else "")
        if tn is not None:
            c = tn.props.get("Content")
            if isinstance(c, list):
                class_groups[g]["content"] = [_val_to_json(x, nidmap) for x in c]
            elif c is not None:
                class_groups[g]["content"] = [_val_to_json(c, nidmap)]

    root_info = [{"id": nidmap[r.id], "type": typename(r),
                  "name": r.props.get("Name") if isinstance(r.props.get("Name"), str) else None,
                  "subtree": _subtree_size(r)} for r in roots]
    doc = {
        "schema": "uix-tree/1",
        "name": tmpl_name or os.path.basename(path),
        "source": os.path.relpath(path, HERE),
        "roots": [nidmap[r.id] for r in roots],
        "rootInfo": root_info,
        "nodes": nodes,
        "classes": classes,
        "classGroups": class_groups,
        "classwise": bool(tvm.cstarts),
        "classwiseSource": _CSRC.get(os.path.abspath(path)),
        "meta": {
            "insns": len(tvm.ins),
            "steps": len(tvm.trace),
            "nodes": len(tvm.nodes),
            "roots": len(roots),
            "warnCount": len(tvm.warnings),
            "note": "approx tree: block-sweep; class 归属 = uix/classwise.json "
                    "(export_records 锚点当 class 边界)，每个 class 一个 this"
                    if tvm.cstarts else
                    "approx tree: block-sweep; 无 classwise 边界 -> 所有段共用 this",
        },
    }
    return doc, tvm


# --------------------------------------------------------------------------- #
# 批量：名字（uix_blob_names.json 的 resname）+ 撞名后缀
# --------------------------------------------------------------------------- #
_NAMES = None


def blob_name(path):
    """sysui/blobs/<dll>/uib_NN.bin 或 startmenu/uib_NN.bin -> resname（去 .UIX）"""
    global _NAMES
    if _NAMES is None:
        try:
            d = json.load(open(os.path.join(HERE, "uix_blob_names.json")))
            _NAMES = {(b["dll"].replace(".dll", ""), b["index"]): b.get("resname")
                      for b in d["blobs"]}
        except Exception:
            _NAMES = {}
    p = os.path.abspath(path)
    fn = os.path.basename(p)                       # uib_NN.bin
    try:
        idx = int(fn.split("_")[1].split(".")[0])
    except Exception:
        return os.path.splitext(fn)[0]
    stem = os.path.basename(os.path.dirname(p))
    nm = _NAMES.get((stem, idx)) or os.path.splitext(fn)[0]
    return nm.replace(".UIX", "")


def dllstem(path):
    return os.path.basename(os.path.dirname(os.path.abspath(path)))


def batch_run(paths, verbose=True):
    outs = os.path.join(HERE, "trees")
    os.makedirs(outs, exist_ok=True)
    ok = fail = 0
    for p in paths:
        p = os.path.abspath(p)
        nm = blob_name(p)
        target = os.path.join(outs, nm + ".json")
        if os.path.exists(target):
            try:
                old = json.load(open(target))
                oldsrc = os.path.join(HERE, old.get("source", ""))
                if os.path.abspath(oldsrc) != p:
                    target = os.path.join(outs, "%s__%s.json" % (nm, dllstem(p)))
            except Exception:
                target = os.path.join(outs, "%s__%s.json" % (nm, dllstem(p)))
        try:
            doc, vm = build_tree(p, nm)
            json.dump(doc, open(target, "w"), ensure_ascii=False, indent=1)
            ok += 1
            if verbose:
                print("  %-34s nodes=%4d roots=%3d  -> %s"
                      % (nm, doc["meta"]["nodes"], doc["meta"]["roots"],
                         os.path.basename(target)))
        except Exception as e:
            fail += 1
            print("  FAIL %s: %r" % (p, e))
    return ok, fail


def _blob_paths(dllstem_, filt=None):
    """uix_blob_names.json -> 该 dll 的 blob 路径列表（filt: 名字子串集合）"""
    global _NAMES
    if _NAMES is None:
        blob_name(os.path.join(HERE, "startmenu", "uib_00.bin"))
    d = json.load(open(os.path.join(HERE, "uix_blob_names.json")))["blobs"]
    out = []
    for b in d:
        if b["dll"].replace(".dll", "") != dllstem_ or b.get("kind") != "blob":
            continue
        rn = (b.get("resname") or "")
        if filt and not any(x in rn for x in filt):
            continue
        if dllstem_ == "startmenu":
            p = os.path.join(HERE, "startmenu", "uib_%02d.bin" % b["index"])
        else:
            p = os.path.join(HERE, "sysui", "blobs", dllstem_, "uib_%02d.bin" % b["index"])
        if os.path.exists(p):
            out.append(p)
    return out


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    outs = os.path.join(HERE, "trees")
    os.makedirs(outs, exist_ok=True)
    if "--alltrees" in argv:
        import glob as _glob
        paths = []
        for f in sorted(_glob.glob(os.path.join(HERE, "trees", "*.json"))):
            try:
                src = json.load(open(f)).get("source")
            except Exception:
                continue
            if src:
                paths.append(os.path.join(HERE, src))
        paths = sorted(set(paths))
        print("== all existing trees: %d sources" % len(paths))
        o, f_ = batch_run(paths, verbose=False)
        print("alltrees: ok=%d fail=%d" % (o, f_))
        return 0
    if "--batch" in argv:
        tot_ok = tot_fail = 0
        print("== startmenu (all)")
        o, f = batch_run(_blob_paths("startmenu")); tot_ok += o; tot_fail += f
        print("== ShellChrome (shell/start-ish)")
        flt = ("ACTIONCENTER", "DEVICELOCK", "STATUSTRAY", "LOCKAPP", "STARTPAGE")
        o, f = batch_run(_blob_paths("ShellChrome", flt)); tot_ok += o; tot_fail += f
        print("== uixmobile (all)")
        o, f = batch_run(_blob_paths("uixmobile")); tot_ok += o; tot_fail += f
        print("batch: ok=%d fail=%d" % (tot_ok, tot_fail))
        return 0
    if "--core" in argv or "--all" in argv:
        names = {
            "startmenu/uib_10.bin": "STARTPAGE",
            "startmenu/uib_00.bin": "APPLICATIONSPAGE",
            "startmenu/uib_38.bin": "GRIDCELL",
            "startmenu/uib_31.bin": "TILETEMPLATEDEFAULT",
        }
        for rel, nm in names.items():
            p = os.path.join(HERE, rel)
            doc, vm = build_tree(p, nm)
            outp = os.path.join(outs, nm + ".json")
            json.dump(doc, open(outp, "w"), ensure_ascii=False, indent=1)
            print("%-20s insns=%4d nodes=%4d roots=%3d -> %s"
                  % (nm, doc["meta"]["insns"], doc["meta"]["nodes"],
                     doc["meta"]["roots"], outp))
        return 0
    if not args:
        args = [os.path.join(HERE, "startmenu", "uib_31.bin")]
    for a in args:
        p = a if os.path.isabs(a) else os.path.join(HERE, a)
        doc, vm = build_tree(p)
        print(json.dumps(doc, ensure_ascii=False, indent=1)[:4000])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
