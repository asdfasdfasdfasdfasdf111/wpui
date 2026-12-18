#!/usr/bin/env python3
"""WP10 10586 uixn.dll — 对象区 opcode 语义表（uix_vm.py 的语义层）。

来源：uixn FUN_10067450（interpreter 主循环）的反编译文本 /tmp/uix_dec11.log
（case 1..61 == opcode 1..61），以及 Zune UIX 4.8 的 MarkupEncoder.cs / Interpreter.cs
（同一套栈式字节码语法，但 WP 有 61 条、Zune 只有 47 条，编号不能直接照搬）。

每一条目：
    mnem         WP 语义名（能对上 Zune 就写 Zune 名，新指令加 NEW:）
    fields       [(字段名, 'u16'|'u8'|'u32'), ...]，按读游标顺序
    pop / push   栈效果（静态已知；按位/按操作数的在 stack_effect() 里算）
    conf         high / med / low —— 证据强度
    ev           证据（一句话）

注意（重要）：
  * 16 PropertyAssign 在 WP 是**弹 2 个**（父对象 + 值）；Zune 只弹父对象、值留在栈上。
    见 dec11 case 0x10 里连续两次 `*(iVar7+0x14) -= 1`。
  * 24..28 的最后一个字节是 `(bit7 = 不收返回值而回推最后一个实参) | (低 7 位 = 实参个数)`。
  * 跳转 target 一律是「相对 objectStart 的字节偏移」（3121 个 target 全部落在指令边界上）。
  * 46 JumpIfDictionaryContains 只有 (u16 symbolRef, u32 target)；被查的字典 = 栈顶，
    key = local_4c0[symbolRef] 的符号名（Zune 是 (u16 prop, u16 keyIdx, u32 target)）。
"""

# --------------------------------------------------------------------------- #
# 字段表（顺序 == 读游标顺序）
# --------------------------------------------------------------------------- #
FIELDS = {
    1:  [("type", "u16")],
    2:  [("type", "u16")],
    3:  [("type", "u16"), ("ctor", "u16"), ("paramCount", "u8")],
    4:  [("type", "u16"), ("string", "u16")],
    5:  [("type", "u16")],                       # 后面是 typeSchema 自解的长 blob
    6:  [("type", "u16")],
    7:  [],
    8:  [("symbol", "u16")],
    9:  [("symbol", "u16")],
    10: [("symbol", "u16")],
    11: [("symbol", "u16")],
    12: [("property", "u16")],
    13: [("property", "u16")],
    14: [("property", "u16")],
    15: [("property", "u16"), ("key", "u16")],
    16: [("property", "u16")],
    17: [("property", "u16")],
    18: [("property", "u16")],
    19: [("property", "u16")],
    20: [("property", "u16")],
    21: [("property", "u16")],
    22: [("property", "u16")],
    23: [("type", "u16"), ("symbol", "u16"), ("c", "u16")],
    24: [("method", "u16"), ("paramByte", "u8")],
    25: [("method", "u16"), ("paramByte", "u8")],
    26: [("method", "u16"), ("paramByte", "u8")],
    27: [("method", "u16"), ("paramByte", "u8")],
    28: [("method", "u16"), ("paramByte", "u8")],
    29: [("method", "u16")],
    30: [("type", "u16")],
    31: [("toType", "u16"), ("fromType", "u16")],
    32: [("type", "u16"), ("operation", "u8")],
    33: [("type", "u16")],
    34: [("type", "u16")],
    35: [("type", "u16")],
    36: [],
    37: [("constant", "u16")],
    38: [],
    39: [],
    40: [],
    41: [],
    42: [("target", "u32")],
    43: [("target", "u32")],
    44: [("target", "u32")],
    45: [("target", "u32")],
    46: [("symbol", "u16"), ("target", "u32")],
    47: [("target", "u32")],
    48: [("target", "u32")],
    49: [("listenerCount", "u16")],
    50: [("listenerIndex", "u16"), ("listenerType", "u8"),
         ("watchIndex", "u16"), ("handlerOffset", "u32")],
    51: [("a", "u16"), ("b", "u16")],
    52: [("listenerIndex", "u16"), ("listenerType", "u8"),
         ("watchIndex", "u16"), ("handlerOffset", "u32"), ("refreshOffset", "u32")],
    53: [("breakpoint", "u32")],
    54: [("line", "u16")],
    55: [("symbol", "u16")],
    56: [("kind", "u8"), ("target", "u32")],
    57: [("value", "u32")],
    58: [],
    59: [("type", "u16"), ("member", "u16")],
    60: [("type", "u16"), ("member", "u16")],
    61: [("type", "u16"), ("symbol", "u16"), ("paramCount", "u8")],
}

# --------------------------------------------------------------------------- #
# 语义表
#   conf: high = 反编译 case 直接读出 / Zune 一一对应且被流验证
#         med  = 读序列 + 流上下文能对上，但细节（类型/枚举）未证
#         low  = 只知道操作数形状
# --------------------------------------------------------------------------- #
SEM = {
    1:  ("ConstructObject",            "high", "Zune 1 同形；dec case 1 读 u16 + TypeImports 边界检查"),
    2:  ("ConstructObjectIndirect",    "high", "Zune 2 同形"),
    3:  ("ConstructObjectParam",       "high", "Zune 3 同形 + WP 多一个 u8 paramCount"),
    4:  ("ConstructFromString",        "high", "Zune 4 同形"),
    5:  ("ConstructFromBinary",        "high", "Zune 5 同形；u16 后 blob 长度由 typeSchema 决定（startmenu 里 0 次）"),
    6:  ("InitializeInstance",         "high", "Zune 6 同形"),
    7:  ("InitializeInstanceIndirect", "high", "Zune 7 同形（0 操作数）"),
    8:  ("LookupSymbol",               "high", "case 8 读 u16 -> local_4c0[sym] 带 tag 分派，push"),
    9:  ("WriteSymbol",                "high", "case 9 先 pop 再读 u16 -> local_4c0[sym]，写入"),
    10: ("WriteSymbolPeek",            "high", "同 9 但用 peek（case 0xa 不弹栈）"),
    11: ("WriteSymbol2",               "med",  "case 0xb 也 pop + 读 u16 -> local_4c0；走 IDictionary 分支，疑似另一种符号槽"),
    12: ("PropertyInitialize",         "high", "case 0xc: pop value/pop parent -> vtable+0x70 set -> push parent（Zune 12）"),
    13: ("PropertyInitializeIndirect", "high", "case 0xd: 多 pop 一个 parentType（Zune 13）"),
    14: ("PropertyListAdd",            "high", "Zune 14 同形，propertyIndex 可为 0xffff(-1)"),
    15: ("PropertyDictionaryAdd",      "high", "Zune 15 同形 (u16 prop, u16 keyIdx)"),
    16: ("PropertyAssign",             "high", "case 0x10: WP **pop parent + pop value** -> set（Zune 只 pop parent）"),
    17: ("PropertyAssignStatic",       "med",  "Zune 17 同形（静态属性，栈上只剩 value）"),
    18: ("PropertyGetDiscard",         "med",  "case 0x12: pop parent -> vtable+0x70 取属性，结果**不 push**（WP 新增）"),
    19: ("PropertyGetPeekDiscard",     "low",  "case 0x13: peek parent -> 取属性，不 push（startmenu 里 0 次）"),
    20: ("PropertyGet",                "med",  "case 0x14: pop parent + push（巨大 case，带类型强转分支）"),
    21: ("PropertyGetPeek",            "high", "case 0x15: peek parent -> vtable+0x6c 取属性 -> push；"
                                              "流上恒定出现在 ForEach 骨架里的 0x74 (=116)"),
    22: ("PropertyGetStatic",          "high", "case 0x16: parent=0 的取属性 -> push"),
    23: ("SymbolThing",                "low",  "case 0x17: (u16 type, u16 local_4c0 idx, u16) 3 字段；"
                                              "总紧随 WriteSymbol 后、紧跟 JumpIfDictionaryContains 前"),
    24: ("MethodInvoke",               "high", "case 0x18: u16 method + byte(bit7=不收结果, 低7位=实参个数)"),
    25: ("MethodInvokePeek",           "high", "case 0x19: 目标对象 peek（不弹）"),
    26: ("MethodInvokeStatic",         "high", "case 0x1a: 无 parent（传 0）"),
    27: ("MethodInvokePushLastParam",  "high", "case 0x1b: 弹 parent + 实参，回推最后一个实参"),
    28: ("MethodInvokeStaticPushLastParam", "high", "case 0x1c: 静态版 push-last-param"),
    29: ("PushMethodObject",           "med",  "case 0x1d: u16 methodIdx -> 取 method 描述对象 -> push"),
    30: ("VerifyTypeCast",             "high", "case 0x1e: u16 type；peek 栈顶做 is-assignable 检查，不动栈"),
    31: ("ConvertType",                "high", "case 0x1f: (toType, fromType) pop -> 转换 -> push"),
    32: ("Operation",                  "high", "case 0x20: (u16 opHostType, u8 OperationType)。unary={15,16,17,18}"),
    33: ("IsCheck",                    "high", "case 0x21: u16 type; pop -> push bool"),
    34: ("As",                         "high", "case 0x22: u16 type; peek；不匹配则 pop+push null"),
    35: ("TypeOf",                     "high", "case 0x23: u16 type -> push TypeSchema"),
    36: ("PushNull",                   "high", "case 0x24: push 0"),
    37: ("PushConstant",               "high", "case 0x25: u16 constantIndex -> push"),
    38: ("PushThis",                   "high", "case 0x26: push local_4d0(instance)"),
    39: ("DiscardValue",               "high", "case 0x27: pop 丢"),
    40: ("ReturnValue",                "high", "case 0x28: pop 作为返回值"),
    41: ("ReturnVoid",                 "high", "case 0x29: 结束该方法块"),
    42: ("JumpIfFalse",                "high", "case 0x2a: 读 u32；pop bool，false 则跳"),
    43: ("JumpIfTrue",                 "high", "case 0x2b: 读 u32；pop，true 则跳（WP 新增 pop 版）"),
    44: ("JumpIfFalsePeek",            "high", "case 0x2c: 读 u32；peek，false 则跳"),
    45: ("JumpIfTruePeek",             "high", "case 0x2d: 读 u32；peek，true 则跳"),
    46: ("JumpIfDictionaryContains",   "high", "case 0x2e: (u16 local_4c0 symbolRef, u32 target)；"
                                              "字典=栈顶 peek，key=该 symbolRef 的名字，包含则跳"),
    47: ("JumpIfNullPeek",             "high", "case 0x2f: u32; peek==0 则跳"),
    48: ("Jump",                       "high", "case 0x30: u32 无条件跳"),
    49: ("ConstructListenerStorage",   "med",  "case 0x31: u16 count -> instance vtable+0x20"),
    50: ("Listen",                     "high", "case 0x32: (u16 idx,u8 type,u16 watch,u32 handler) + type==3 时多 1 个 u16"),
    51: ("NEW51",                      "low",  "case 0x33: (u16,u16) -> FUN_100b6340(instance,a,b)；"
                                              "总紧跟 ReturnVoid 之后（902/902 次），a==b 很常见"),
    52: ("DestructiveListen",          "high", "case 0x34: 同 50 多一个 u32 refreshOffset"),
    53: ("EnterDebugState",            "high", "case 0x35: 读 u32 后丢弃"),
    54: ("LineNumber",                 "med",  "case 0x36: u16；仅调试开关(DAT_101cbb48)打开时才有副作用"),
    55: ("SetObjectName",              "med",  "case 0x37: u16 local_4c0 symbolRef -> 写进栈顶对象的 +0x38 (短整型)"),
    56: ("BranchOnState",              "low",  "case 0x38: (u8 kind,u32 target) -> FUN_100121cc(state,kind)==0 则跳"),
    57: ("DebugHook",                  "low",  "case 0x39: u32 -> FUN_100c9124"),
    58: ("VerifyBool",                 "low",  "case 0x3a: pop -> 转 bool -> FUN_100c8d98（像断言/调试）"),
    59: ("MemberLookup",               "low",  "case 0x3b: (u16 type,u16 memberIdx) pop -> push"),
    60: ("MemberOp",                   "low",  "case 0x3c: (u16 type,u16 memberIdx) pop1/peek1 -> FUN_100905ec；startmenu 未出现"),
    61: ("ListenerThing",              "low",  "case 0x3d: (u16 type,u16 symbol,u8) -> 造对象 push -> FUN_100805c4"),
}

# 单目 OperationType（Zune 4.8 同序：1..13 二元，15 LogicalNot / 16 MathNegate / 17..18 post inc/dec）
UNARY_OPS = {15, 16, 17, 18}

OPERATION_NAMES = {
    1: "MathAdd", 2: "MathSubtract", 3: "MathMultiply", 4: "MathDivide", 5: "MathModulus",
    6: "LogicalAnd", 7: "LogicalOr", 8: "RelationalEquals", 9: "RelationalNotEquals",
    10: "RelationalLessThan", 11: "RelationalGreaterThan", 12: "RelationalLessThanEquals",
    13: "RelationalGreaterThanEquals", 14: "RelationalIs", 15: "LogicalNot",
    16: "MathNegate", 17: "PostIncrement", 18: "PostDecrement",
}

LISTENER_TYPES = {0: "type0?", 1: "Property?", 2: "?", 3: "type3(带额外u16)"}


def is_terminator(op):
    return op in (40, 41)


def is_jump(op):
    return op in (42, 43, 44, 45, 46, 47, 48, 56)


def jump_target(op, f):
    """返回这一条指令里作为 target 的字段名（不是跳转则 None）。"""
    if op in (42, 43, 44, 45, 47, 48, 56):
        return "target"
    if op == 46:
        return "target"
    return None
