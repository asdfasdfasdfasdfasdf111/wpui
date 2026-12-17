# UIX 逆向夜班小结（2026-12-18 凌晨）

## 目标
把 WP10 的 UIX（Microsoft.Iris）壳层二进制解出来 → 开始屏 / 系统界面 / 动画 按 1:1 还原（不许手绘）。

## 已有成果
1. **格式参照**：GitHub `ZuneDev/MicrosoftIris`（Zune 的 UIX 4.8 完整源码，含 CompiledMarkupLoader / ByteCodeReader /
   OpCode 枚举 / Interpreter）。已 clone 到 /tmp/irisrepo。WP10 是 1289 版，字段与 1012 略有出入。
2. **UIB 头/TOC**（已对齐）：magic 'UIB\x1a' + version 0x509 + [objectStart, objectEnd, lineStart?] + uri 字符串
   （ReadString: u16 len，bit15 → ASCII）。uib_47 的 uri 为 NULL → 它就是共享 DataTable。
3. **字符串表** = uib_47：binaryDataTableOffset=53498，stringCount=75843，u32 偏移数组 + 4 字节前缀 + ReadString。
   `uix_parse.py` 的 `DataTable().get(index)` 可翻译下标（如 1301→ConvertTileSize、1345→Template_Flip_FlipDuration）。
4. **导出类型表**（uib_32，21 条）：TemplateDefault / TemplateSearch / TemplateAgileStore / TemplatePeopleModern /
   TemplateFolderBase / ConvertTileSize / … （11 字节/条）
5. **对象区 = OpCode 字节码流**：uib_01 里 0x2e/0x08/0x29/0x20/0x15… 与 Zune OpCode 编号 1..47 大体一致（低编号已验证）
6. **WP 的 opcode 跳转表**：uixn `FUN_10067450` @0x1006760e 有 `tbh [pc,r2]`，表在 0x10067614（u16，≥60 条，
   基准 0x10067612），index = opcode-1（index0 → ConstructObject 的处理代码，已核对）。

## 还没做
- 用跳转表把 60+ 个 opcode 的**操作数布局**逐个读出来 → 写出完整的对象区反汇编器
- 把「对象区指令流」还原成 UIX 控件树（Interface/Listener 结构），进而还原 Start 屏的 Grid/Cell 模板
- 系统界面（状态栏 / Action Center / 锁屏）在 shellchrome.dll 等；还没开始

## 工具
- 解析：`WPUI/uix/uix_parse.py`（DataTable/String/ByteCode）
- Ghidra 工程：/tmp/ghproj_uix（uixn）、/tmp/ghproj_uixmob（uixmobile）
- Ghidra 脚本：/tmp/uixs/*.java（UixDecomp*/UixInstr/UixHandlers/UixSwitch…）；改脚本要换类名
- 关键源码参照：/tmp/irisrepo/UIX/Microsoft/Iris/Markup/{CompiledMarkupLoader,ByteCodeReader,Interpreter,OpCode}.cs
