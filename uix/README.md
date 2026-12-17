# UIX —— WP 壳（Start / ShellChrome / Action Center）的资源格式

`Windows\System32` 里 129 个 dll 带 UIB（`UIB\x1a`）资源；主要：
- `ShellChrome.dll` (105 处 UIB)、`startmenu.dll` (48)、`uixmobile.dll` (50)、`uixn.dll`、`uixrender.dll`
- `PhoneShellUI.dll` (24)、`ShellControls.dll` (21)、`MobileUIRes.dll` (7)
- 资源位数：`*1080x1920.dll`（`PhoneShellUIRes1080x1920`、`UIXMobileAssets1080x1920`、`StartAssets1080x1920`、`ShellChromeAssets1080x1920`）

本目录是 3 个小 dll 的 PE 资源抽出来的原样 blob（PE resource 解析脚本见对话）：
- `10__CONSTANTS.UIX.bin` (OobeAssets) / `10__SPLASHSTRINGS.UIX.bin` (PhoneShellUIRes)
- `10___DATATABLE.UIB.bin`
- 其它 `MUI__1.bin` / `16__1.bin` 是顺便抽到的

格式：`UIB\x1a` 魔数 + 大端计数 + UTF-16 名表（大量 0x79 填充），**没有明文元素名** → 要解 WP8 时代 DirectUI/UIX 的二进制格式，暂时没做。
（当年 WP 的 XAML 不是这种；这套 UIX 是 shell 的旧 DirectUI 标记）

## startmenu.dll（开始屏幕）—— 挖到 UIX 模板名了（本轮）
`startmenu.dll` 的 .rsrc 开头就是 UTF-16 的模板名清单（304 个字符串）：
`TILETEMPLATEADAPTIVE.UIX`、`CELLADAPTER.UIX`、`GRID.UIX`、`GRIDCELL.UIX`、`GRIDDRAG.UIX`、
`GRIDDRAGMODEL.UIX`、`GRIDDROP.UIX`、`GRIDMODEL.UIX`、`GRIDSCROLL.UIX`、`FOLDERGRIDMODEL.UIX`、
`FOLDERGRIDCELL.UIX`、`FOLDERGRID.UIX`、`BITMDL2.TTF`、`_DATATABLE.UIB` …
→ 开始屏幕 = 一堆 UIX 模板（网格/单元格/拖拽/文件夹…）+ 数据表

- **48 个 UIB blob** 已按 `UIB\x1a` 魔数扫描出来 → `uix/startmenu/uib_00..47.bin`（24.7KB 最大）
- ⚠️ 该 dll 的 .rsrc 不是标准 PE 资源目录（开头直接是名字池），PE 资源解析失败 → 用魔数扫描代替
- 头部猜测（还差最后一步）：
  `55 49 42 1a | 09 05 00 00 | <u32 a> | <u32 b> | …`
  a/b 与 blob 长度同量级（例：uib_01 span=856，a=0x2d2=722，b=0x353=851 ≈ span-5）
  OobeAssets 的 CONSTANTS.UIX：a=b=0x250b=9483 = 文件长度
- 手机 WDP（192.168.1.40）本轮 ping 不通 → 拿不到真机截图做对照

## UIB 内部观察（本轮）
- 48 个 startmenu UIB 里只有一部分带 ASCII 名：
  - uib_10/12/25/26 = **Direct2D 效果图**（`ScreenColorElement.Color`、`ImageElem.Image`、`g_texImageElem0`、
    `g_Sampler0`、`DefaultImage.UVTransformMatrix`、`g_matUVTransformMatr1` …）→ 磁贴的着色/UV 变换
  - uib_21 = 常量（`MinimumPremierTileShowDuration` …）
  - uib_46 = 内嵌字体（`pOS/2`、`head`、`hmtx` 是 TTF 表）
  - uib_47 (219KB) = 位图/压缩图
- uib_32（312 B）里是「值 + 索引」表：`15 05 00 00 | 01 00 | 15 05 00 00 | 01 | 41 05 00 00 | 02 00 | …`
  → 结构像 (u32 value, u16 index 0..21) 的映射表
- 结论：UIX = 布局模板 + D2D 效果图 + 常量 + 字体的混合容器，
  **没有自描述属性名**（不像 XAML），要还原开始屏幕的布局还得把模板字节码（GRIDCELL/TILETEMPLATEADAPTIVE）解出来

## UIX 逆向计划（用户要求：全部逆向，不能手搓）
目标：把 UIX（旧 DirectUI markup）的 UIB 二进制解成布局树 + 动画，替掉现在的壳 mock。

### 已确认的线索
- UIB 头：`55 49 42 1a`（UIB\x1a）+ `09 05 00 00` + u32 ×2（≈ blob 长度, 例 uib_32: 0x134=308，文件 312）
  + `00 00 00 00` + 长度前缀 ASCII（`res://StartMenu!_DataTable.uib`，1 字节长度 0x1e）
  + 之后是 `01 00 fe ff 3f 00 00 00 e9 00 00 00 …`（尚未解）
- `uixn.dll` 里有一张 **属性名表**（已存 `uixn-schema-strings.txt`，约 250 个：
  `Keyframes / LayerScope / RotationAxis / EasingMode / Children / ColorMask / Orientation / …`）
  → UIB 里应该用索引引用这些名字
- `uixn.dll` 里还有 UIA 类型表（AppBar/Button/Calendar/...，疑似无障碍那套，不一定是 UIX 控件）
- 运行时 API 名：`UIXInitializeApplication / UIXRunApplication / CreateUixListFilterer / UIXGetSchemaFactory …`
- `uixrender.dll`：`SpUIXList*`（列表控件）、`UIXGetScriptProc`（有脚本！）
- 现状：`uix/startmenu/uib_00..47.bin`（48 个 blob，含 TILETEMPLATEADAPTIVE 等模板）

### 路线
1. 从 uixn.dll 找到「读 UIB」的解析函数（Ghidra/REA 反编译），对着 `uib_32.bin` 这种 312B 小样逐字段对；
2. 拿到「record 头 + 类型/属性表引用」的编码后写 Python 解析器 `uix_parse.py`；
3. 先解 `GRIDCELL` / `TILETEMPLATEADAPTIVE` 两种模板 → 生成开始屏（含按下动画 keyframes）；
4. 再解 `ShellChrome.dll` / `uixmobile.dll` 的壳模板（状态栏 / Action Center / 锁屏）

## Ghidra/REA 对 uixn.dll（本轮）
- `rea analyze uixn.dll` 成功：7 段、**8608 个函数**、4528 个字符串 → 快照 `re/uixn.snap.json`
  （镜像拷贝在 `re/uixn.dll`，sha256 8e56d758…）
- 之后 `rea search uib` 撞上 provider 的 **cleanup_incomplete** 老问题
  （Ghidra 进程属主 token 读不到 sysctl_errno_22）→ 该次查询没跑成；已手动 pkill 清掉残留
- 下一步：换一种调用方式（直接 analyzeHeadless + 脚本，或每次只跑一个 function 查询）避开 cleanup bug；
  目标：找到读 UIB 的函数（搜 "res://" 处理、0x0509 常量、`UIB\x1a` 魔数比较）

## Ghidra headless 打通（本轮）
- `analyzeHeadless` 直接跑 uixn.dll 成功（项目 `/tmp/ghproj_uix/uixn`，import 一次后可 `-process uixn.dll -noanalysis -postScript` 反复用）
- ⚠️ 本机 Ghidra **没有 PyGhidra**（Jython 不可用）→ 脚本必须写 **Java**（`GhidraScript` 子类，文件名=类名）
- ⚠️ Ghidra 会缓存脚本源路径：改过的同名脚本会报 "Failed to find script in any script directory" → **换个类名**再来
- 脚本产物（都在 /tmp/uixs）：UixFind.java（串→函数）、UixDecomp2.java（反编译）、UixMagic2.java（立即数扫描）
- 结果：
  - `uib`/`res://` 相关串：`UIBEncoder`、`UIX:Repeater`、`UIX:Scroller`、`UIX:Host`、
    `Resource not found: res://{0}!{1}`、`res://UIXn!AcquiringImage.png` 等 13 条；只有 1 个函数引用（FUN_100a6ae0 = 一大坨初始化，不是解析器）
  - 立即数扫 `0x1a424955`（'UIB\x1a'）→ **0 命中**；`0x509` → 4 个函数（FUN_10011d54 / 10072dc0 / 10092f20 / 100bdaf8），看反编译都像是别的错误码/上限判断，不像 UIB 解析
- 结论：解析器不是靠字面量比较魔数 → 得换思路（比如从 `UIXGetSchemaFactory` / 导出的 API 顺着找，或直接从资源加载路径 `res://` 入手）

## UIXLoadMarkup 这条链（本轮）
- uixn.dll 只有 9 个导出，关键：**UIXLoadMarkup @100a7395**（→ 记在 `uixn-exports.txt`）
- 反编译链条：
  - `UIXLoadMarkup(100a7395)` → `FUN_10088450(10088450)` → `FUN_10028ddc(10028ddc)` …
  - FUN_10028ddc 里已经在做对象/引用计数、`DAT_100291e0[0x17]` 之类全局、`FUN_10061bdc(handle,0)`
- 之前立即数扫：0x1a424955('UIB\x1a') / 0x4955 / 0x1a42 **都 0 命中** → 魔数不是直接比较的
  （可能是 memcmp 一段 data 常量，或根本不校验）
- 下一步：沿 FUN_10028ddc 往下拆（找它读 blob 字节/建表的地方），
  Ghidra 工程 /tmp/ghproj_uix/uixn 可秒级复查；脚本 /tmp/uixs/UixDecomp5.java

## FUN_10028ddc 的 callees（本轮）
24 个被调函数（地址 → 大小）：
`10002320(30) 1000312c(112) 100032a4(74) 10005d24(180) 1000b8b8(38) 10012150(86) 1001225c(36) 10029a28(80)
10029a78(106) 1002f72c(72) 100323d0(50) 10045234(128) 10059180(134) 1005f96c(24) 10061bdc(160) 1006507c(112)
100653e0(78) 1006d0dc(104) 10073984(56) 10076b20(68) 10077304(24) 1007b0f8(106) 10091e48(16) 101110b4(38) 1011bc7c(70)`
- 小的几个看过了（10091e48 / 10077304 / 1005f96c / 10002320 / 1001225c / 101110b4 / 1000b8b8）→ 都是引用计数/句柄工具，不是读字节的
- 还没看的中等函数：10005d24(180) 10061bdc(160) 10059180(134) 10045234(128) 1006507c(112) 1000312c(112)
  10029a78(106) 1007b0f8(106) 1006d0dc(104) 1002f72c(72) 10076b20(68) 10073984(56) 100323d0(50) 10029a28(80) 10012150(86) 100032a4(74) 1011bc7c(70)
- 下一步：优先看 10005d24 / 10061bdc（最大的两个）里有没有「读 u32/u16/偏移表」的循环

## 两个大 callee 也不像读字节（本轮）
- `10005d24`：句柄/引用计数 + 校验（FUN_10005ef4 / FUN_10029a78 / FUN_10005d94…），不是解析
- `10061bdc`：状态机上下文（写全局 `DAT_101c9b8c`、位标志、`FUN_1006d5f0` 队列），也不是读字节
- → 说明 UIXLoadMarkup 这条链更多是「对象/上下文管理」；真正的 markup 反序列化在别的导出/入口里（比如
  `UIXInitializeApplication` 之后的 schema 注册、或 `uixmobile.dll` 侧）

## UIB 头部数字规律（顺手）
- 头 3 个 u32 其实是 **错位 1 字节**的（从 offset 9 开始每 4 字节一个）：
  `field1 ≈ 0x?`、`field2 ≈ len-5`（如 uib_01: 722 / 851，len 856）、`field3 = 0x0, 0x100, 0x200 … 0x2f00`（**递增 0x100 = 资源序号**）
  例 uib_05: field1=0x2eb6(11958), field2=0x6449(25673), field3=0x500(5)
- 之后：`u8 len(0x1e) + 0x80 + "res://StartMenu!_DataTable.uib"` 字符串
- field1 不指向 blob 内任何明显 section 边界（在 uib_01 的 722 处是普通数据）

## uixmobile.dll（本轮）
- 导出 49 个：**UIXGetSchemaFactory @0x210e5**、一堆 `ThemeGet*`（accent/主题/字体缩放）、`RunApplication`、`NavigationLaunch*`、`CreateUixListFilterer`…
- 反编译 `UIXGetSchemaFactory(100210e5)`：注册 schema 工厂对象（FUN_1001b568(0x1c) 分配、FUN_100211c0 包装），**不是 markup 反序列化**
- uixrender.dll 导出 269 个全是 `SpXxx`（Splash 渲染引擎：SpBitmapLoadBuffer / SpCreateObject / SpDx11CompileEffect…）
- 结论：UIX 的反序列化路径还没找到；候选还剩
  `UIXInitializeApplication(0x10002421)` / `UIXInitializeForToolOnly(0x100a7359)` / `UIXRunApplication(0x10017541)` 里
  以及 uixn 内部与 schema 注册相关的函数

## UIXInitializeApplication 反编译（本轮）
- `10002421` 是 App 初始化：读 `FUN_10001af0()` 返回的配置结构（一堆 `piVar3[0xf/0x11/0x1a]` 字段），
  然后调 `SpSetWatchDogCallback` `SpGestureRecognizerUseResolutionIndependentValues` `SpDisableAutomation` 等
  → 全是 **Splash 渲染引擎/手势/自动化** 的初始化，不是 markup 解析
- "UIX:" 前缀的字符串全机只有 4 个：`UIX:` `UIX:Repeater` `UIX:Scroller` `UIX:Host`（都在 uixn.dll）
  → UIX markup 的类型名不叫这个

## UIB 头部定了（本轮）
按 1 字节错位读，头就是：
```
0x00 u32 magic 'UIB\x1a'
0x04 u32 version = 0x509
0x08 u8  0
0x09 u32 f1      ← 第二大块（B 块）的起始 offset
0x0d u32 f2      ← 总长度（== blob 字节数）
0x11 u32 f3      ← 0x80000000 | 资源序号 (0,1,2 ...; 空出 0x100 步长)
0x15 u8  strlen=0x1e
0x16 u8  0x80
0x17      "res://StartMenu!_DataTable.uib"  (30 字节)
```
- 验证：uib_00 f2=24696 == 文件长；uib_01 f2=851（我们按魔数切出来的 span 856 多了 5 字节填充）
- **f1 处是一个明显不同的块**：`08 00 00 1e 75 00 09 01 00 08 01 00 14 d2 02 28 …`
  （uib_01: `2e 00 00 0d 00 00 00 01 15 00 0b 00 00 2e 01 00 1a 00 00 00 01 15 00 0b 01 00 29 …`）
  → 像是 **字节码/记录流**（重复的 `01 15 00 0b xx 00` 模式），另一段（f1 之前）像属性表
- 下一步：把 f1 块当「记录流」拆：找 opcode 边界（用多个 blob 对齐），对上 uixn 的属性名表索引

## 发现内部代号：Microsoft.Iris.Markup（本轮）
uixn.dll 里有大量 **RTTI 类名**（说明是 C++ 的「Iris Markup」系统）：
`CompiledMarkupLoader`、`MarkupBinaryDataTable`、`MarkupLineNumberTable`、`MarkupConstantsPool`、`MarkupImportTables`、
`MarkupTypeSchema`、`MarkupPropertySchema`、`MarkupDataTypeSchema`、`MarkupDataQuery`、`MarkupEnumSchema`、
`MarkupEncoder`、`MarkupCompiler`、`SourceMarkupLoader`、`SymbolRecord`、`UIPropertyRecord`、`NamedContentRecord`、`TriggerRecord`…
→ 全量清单存 `uixn-iris-markup-strings.txt`

### 和 block-B 的对应（猜）
- `MarkupLineNumberTable` ←→ block-B 里那些递增数字 13, 26, 40, 53, 89, 102, 115, 128 —— **行号**（原 markup 源文件的行）
- 记录头 `2e 00 00 | 0d 00 00 00` → 「token 0x2e，行号 13」这类 (opcode, lineno) 对
- 下一步：用 RTTI 名当锚点，在 Ghidra 里找 `CompiledMarkupLoader` 的方法（vtable/字符串引用）→ 真正的 loader

## RTTI 名的引用方式（本轮）
- `CompiledMarkupLoader` / `MarkupBinaryDataTable` / `MarkupLineNumberTable` 三个串地址：
  0x101873f4 / 0x10187714 / 0x10187998 —— **没有被代码直接引用**（Ghidra getReferencesTo = 0）
- 每个串都只在数据区出现 **1 次**（反射/typeinfo 表项里）：
  - 1013de88 → 0x101873f4；同行附近有 0x1013de94=0x1013deac、0x1013de98=0x1017929c、0x1013de9c=0x10015e15(代码指针)
  - 结构形态像 `{... 0x10013c69(??) | name | flags | ... | code ptr}` 的**类型描述符表**
- 结论：要找 loader 的方法，得从这些描述符表反着走（找 vtable / 方法表指针），或者直接搜
  loader 用的**可读字符串常量**（行号表另说）。下一步：解这个描述符结构的布局（把 0x1013deac/0x1017929c 这几个指针追下去）

## block-B 记录框架：有小成（本轮）
拿 uib_01 的 block B（134 字节）跑通了一个**能精确走到结尾**的解析：
```
0x2e 记录 = 13 字节： 2e | u16 idx | u32 lineNumber | 6 字节 payload（例 01 15 00 0b 00 00）
0x29       = 1 字节   （结束/返回）
0x08 记录 = 11 字节： 08 | u16 idx | 3 字节 | 20 15 00 02 | 28
```
uib_01 的 block B 解析结果（idx / line）：
```
2e idx=0 line=13  | 2e idx=1 line=26 | 29
2e idx=0 line=40  | 2e idx=1 line=53 | 29
08 idx=2 | 08 idx=3
2e idx=0 line=89  | 2e idx=1 line=102 | 2e idx=2 line=115 | 2e idx=3 line=128 | 29
```
→ `line` 就是原 markup 的行号（MarkupLineNumberTable），`idx` 是同一父节点里的子序号。
payload `01 15 00 0b 00 00` 的 `0b 00 00` = 子节点的 idx（0/1/2/3 递推），`15 00` 可能是属性/类型号。

⚠️ 更大的 blob（uib_00/05）的 block B 起始是另一套字节（`08 00 00 1e 75 00 09 01 00 08 01 00 14 d2 02 28 …`）
→ 还有其它 opcode/变长记录，需要继续归纳（第 1 个字节像是 opcode，但 0x08 的 payload 长度不止一种）

## 大 blob 的 block B（本轮）
uib_00 block B（13494 字节）开头：
```
 0: 08 00 00 1e 75 00 09 01 00 08 01 00 14 d2 02 28
16: 08 00 00 1e 75 00 09 01 00 08 01 00 14 d2 01 28
32: 08 00 00 28 | 08 07 00 24 25 3e 00 18 2d 01 82 29
48: 08 0f 00 14 f2 02 24 20 36 00 09 2c 54 00 00 00
64: 08 0f 00 14 f2 02 14 1e 01 25 4d 01 20 15 00 0b
```
- 也是 `08 … 28` 的形态（和 uib_01 的 0x08 记录同族），但内部变长（更多「属性-值」对）
- 出现像 `d2 02` / `f2 02` / `f3 02` 这种字节，**像 7-bit 变长整数**（LEB128：`f2 02` → 370，`d2 01` → 210）
- 还有 `2e`/`29`/`24`/`20`/`09`/`14`/`1e`/`16` 等 opcode（数值不同）
→ 下一步：验证「变长整数」假设，把 0x08 记录里的 (属性号, 值) 对拆出来

## 查 opcode 名字表（本轮，没找到）
- 在 uixn 的 RTTI 名字里搜 token/opcode/record 之类：只有 `TreeNode__…UIClass` 等无关的
  → **opcode 枚举名没有以字符串形式存在**（C++ 枚举通常没有 RTTI 名）
- uib_00 block B 里 `14 d2 02` / `14 f2 02` 看着像「属性号=变长整」的形式；没能确认对应的名字表
- 有个疑点：uib 里除了 `res://…` 没有任何 ASCII → **字符串字面量不在 uib 里**，应在另一个表（block A？）

## block A 长什么样（本轮）
uib_01 的 block A（0x35..722，669 字节）开头：
```
00 00 03 00 da 00 00 00 02 01 b0 11 8f 93 db 00 00 00 02 01 d5 76 33 2b dc 00 00 00 02 01 3b d9 86 39 ...
00 00 00 00 00 01 00 00 00 00 00 ff ff ff ff ff ff ff ff 4a 4a 00 00 ...（大量 0 填充 / 0x4a4a 标记）
... 01 00 01 00 01 00 0c 00 00 00 dd 00 00 00 00 01 de 00 00 00 00 01 1a 00 00 00 02 00 00 00 dd 00 00 00 01 ...
```
- 有几段像 **哈希表**（`b0 11 8f 93 db` 这种 4-5 字节的散值）×3 后接 `00 00 00`
- 有 `ff ff ff ff` 哨兵、`4a 4a` 填充（和之前 uib_32 看到的一样）
- 后半段出现 `01 00 01 00 01 00 0c 00 00 00 dd 00 00 00 00 01 de …` 这种「(id, flag, index)」对
→ 像是「符号/字符串哈希表 + 引用表」，要配上 uixn 的符号表才能对上号（还是没定论）

## ★ 重大突破：找到 Microsoft.Iris（UIX）的源码参照（GitHub）
- 仓库 **https://github.com/ZuneDev/MicrosoftIris** —— "internal Windows UI framework backed by DirectX"（Zune 用的 Microsoft.Iris）
  含 **Microsoft.Iris.Markup 全套源码**：`CompiledMarkupLoader.cs`、`ByteCodeReader.cs`、`MarkupCompiler.cs`、
  `MarkupConstantsTable.cs`、`MarkupBinaryDataTable.cs`、`MarkupLineNumberTable`/`Data/MarkupLineNumberEntry.cs`、
  `DecodeBinaryHandler.cs`、`Interpreter.cs` …（407 个 Markup 文件）
  还有测试工程 `Tests/SimpleIrisApp/Pages/MainPage.uix`（**文本 UIX 样例**）
- 已 clone 到 `/tmp/irisrepo`（16MB），关键文件另存 `/tmp/iris/`（CompiledMarkupLoader.cs、ByteCodeReader.cs）
- 对照：Zune 版头 = `UIB_FILE_MAGIC`(u32) + 版本 u32（Zune 期望 1012），我们 WP10 的版本是 **0x509 = 1289**（后续版本，格式大体同族）

### Zune 版 `CompiledMarkupLoader` 的 TOC（正好对上我们的头）
```
u32 fileMagic;  u32 version;
u32 objectSectionStart; u32 objectSectionEnd;
u32 lineNumberTableStart; u32 lineNumberTableEnd;
ReadString()  uri  → 若为空再读 u32 binaryDataTable
```
对照我们 uib_01：objectStart=722(=f1) ✓  objectEnd=851(=f2) ✓ 第三个字段=0x80000001（带标志位，待解）
`ReadString`: u16 len，**len & 0x8000 → ASCII（长度 = len & 0x7fff 字节）**，否则 UTF-16 → 正好我们的 `1e 80` + "res://…" ✓

### 后续
照 Zune 源码补 `uix_parse.py`：Dependencies → TypeExport → MemberImport → DataMappings → ConstantsTable
→ LineNumberTable → ObjectSection（就是 block B 那堆记录）

## 读 Iris 源码得到的关键规则（本轮）
- **字符串不是内联的**：`ReadDataTableString()` = `ReadInt32()` 得到一个 index → `_binaryDataTable.GetStringByIndex(index)`。
  数据表就是 `res://StartMenu!_DataTable.uib` 那个资源（在 48 个 uib 里另有一个 = DataTable）。
  → 所以 uib 里字符串表是「共享 DataTable 的下标」，解释了为什么 blob 里没有 ASCII
- 分节顺序（Zune 4.8 版，`CompiledMarkupLoader.Depersist`）：
  1. TOC（objectStart/End, lineNumberTableStart/End, uri 或 u32 dataTableOffset）
  2. Dependencies {u16 count; [bool; string uri]}   ← uri 非空(共享 DataTable)时**整节跳过**
  3. TypeExportDeclarations {u16 count; [string name; i32 MarkupType]; u16 aliasCount; [string alias; u16 targetIndex; string targetType]}
  4. TypeImportTable（共享表时跳过）
  5. TypeExportDefinitions
  6. MemberImportTables {constructors/properties/methods/events …}
  7. DataMappingsTable / ConstantsTable / LineNumberTable
  8. ObjectSection ← block B
- `ReadString()`: u16 len；bit15=1 → ASCII，长度= len&0x7fff；否则 UTF-16 两字节/字符

## 对 WP10 的 uib_01 试对
- 0x35（uri 串之后）：`00 00 03 00 da 00 00 00 02 01 b0 11 8f 93 db 00 00 00 02 01 d5 76 33 2b …`
  按 Zune 顺序：exportCount=0，aliasCount=3 → 但 alias 那条 (int32 218, u16 258, …) 对不上
- uib_32 的 0x35 是 `01 00 fe ff 3f 00 00 00 e9 00 00 00 15 00 15 05 00 00 …`（exportCount=1 …aliasCount=21）
  → 版本 1289 与 Zune 1012 的**字段有出入**，得逐个字段试

## ★ 找到 DataTable = uib_47（本轮）
- 48 个 uib 里 **uib_47（219120 字节）的 TOC uri 字段是 NULL** → 按 Zune 源码走 `DepersistBinaryDataTable(ReadUInt32())` 分支
- 读出来：`binaryDataTableOffset = 53498 (0xd0fa)` → 该处 `int32 stringCount = 75843`，之后是 u32 偏移数组（base = off+4）
- 偏移数组第 1 项 → 位置上是 `16 80 'A' 'p' 'p' ...` → **ReadString 命中：ASCII 长度 0x16=22 → "ApplicationsListHelper"**
  接着还有 "ApplicationsListHelper_BI"、"ApplicationsListItem"…
  → **这就是 48 个 uib 共享的字符串表**（StartMenu!_DataTable.uib）✓
- 小坑：ReadString 起点比我们算的 offset 差 2~4 字节（要再对齐一下），但字符串内容已经能读出来
- 下一步：给 `uix_parse.py` 加 GetStringByIndex()，把 uib_01 / uib_32 里那些 int32 下标翻译成名字

## uix_parse.py 上线：字符串下标可以翻译了（本轮）
- 新文件 `uix_parse.py`：`DataTable`（读 uib_47）+ `ByteCode`（ReadString 等），`dt.get(index)` → 字符串
- 验证（对就是 UIX 的属性/符号名）：
  ```
  1301 -> ConvertTileSize
  1345 -> Template_Flip_FlipDuration
  1368 -> GetNonWrappedSmallContent5Text
  1    -> ApplicationsListHelper
  ```
- 顺手确认了字符串有 4 字节前缀（hash/长度之类），所以取 `offset+4` 起步才是 ReadString 的起点
- 现存偏差：WP10 的 TOC 比 Zune 多/少字段（第 3 个 u32 = 0x8000000N 带标志位），对象区读法还得再对一次
- 下一步：用 dt.get() 把 uib_32 里 0x515 / 0x541 / 0x558 … 那 21 个下标翻出来 → 应该就是 alias/类型名表

## uib_32 的 21 个名字解出来了（本轮）
按 entry = `int32 strIdx | u16 n | int32 strIdx | u8 1`（11 字节/条，从 0x43 起 21 条）：
```
ConvertTileSize, Template_Flip_FlipDuration, GetNonWrappedSmallContent5Text, GetLargeContentText,
highContrastContent, OnWaitToStartAnimating, IconCountIndicatorMove, TemplateFolderBase, gridModel,
ProviderLogoAnimationLarge, GetConflictIndicatorImage, AnimatedMaskEffect, BackgroundCrossFadeHide,
ResetOnShortNameChangeAnimation, GetPhotoGraphic36Uri, TemplatePeopleModern, ContactPhotoUri,
TemplateDefault, TemplateSearch, TemplateAgileStore, BackgroundImageUri
```
→ 一眼能认出来：**TemplateDefault / TemplateSearch / TemplateAgileStore / TemplatePeopleModern / TemplateFolderBase
就是开始屏的磁贴模板类型名**；其余是动画/属性/方法名。
→ 这段表 = 「导出类型表」(Zune 里叫 TypeExportDeclarations)，WP10 的字段顺序和 Zune 版略有出入（多了一列 n / 一个 flag 字节）
- 解析完后 p=298，文件 312 → 还剩 14 字节（后面应该是更多表/结束标记）

## uib_32 = 纯类型表文件（本轮）
- f1=308 == f2=308 → **objectSection 长度 0**，文件 312、尾部 14 字节全是 0
- 也就是 uib_32 只有「导出类型表」（21 个名字）——没有对象区；对应诸如 CellTypes.uix / Data.uix 这类「只有类型声明」的模块
- uib_01 的 0x35 之后是另一套（有 `b0 11 8f 93 db` 这种 5 字节散列值 + `00 00 00` 结尾）→ 像 import/data-mapping 表
  接着有 `ff ff ff ff` 哨兵、`4a 4a` 填充、`01 00 01 00 01 00 0c 00 00 00 dd 00 00 00 …` 的 (id,flag,index) 列表

## block-B 原来是 UIX 的「对象区字节码」= OpCode 流（本轮）
Zune Iris 源码里有 `OpCode.cs`（enum : byte，1..47）→ 和 block-B 的字节完美对上：
```
0x2e=46 DestructiveListen  0x08=8 LookupSymbol  0x29=41 JumpIfDictionaryContains
0x20=32 PushNull  0x14=20 PropertyGetStatic  0x15=21 MethodInvoke  0x1e=30 As  0x09=9 WriteSymbol
0x16=22 MethodInvokePeek  0x28=40 JumpIfTruePeek  0x24=36 ReturnValue ...
```
- 于是我们之前看到的 `2e ... 0d 00 00 00 ...` 的 u32 不是「行号」，而是 **handlerOffset**（跳到登记的处理代码的偏移）
  验证：0→13, 13→26, 27→40, 40→53, 76→89, 89→102, 102→115, 115→128 —— 正好每条 13 字节、指向“下一条”
  （Zune 版 DestructiveListen 的操作数顺序: u16 listenerIndex, u8 listenerType, u16 watchIndex,
   u32 handlerOffset, u32 refreshOffset = 14 字节；我们这是 13 字节 → WP 1289 版字段有增删）
- `0x29` 每条分隔位置出现（JumpIfDictionaryContains 41）—— 但 Zune 里该指令也带操作数，还需细看
- 下一步：照 Interpreter.cs 的各个 case 把 WP 版每条指令的操作数长度试出来（先用 13B 记录长度反推）

## 操作数布局对不上 → WP 的 OpCode 枚举和 Zune 有偏移（本轮）
把 Zune `Interpreter.cs` 每个 case 的读参数序列抽出来了：
```
ConstructObject[U16] LookupSymbol[U16] WriteSymbolPeek[U16] MethodInvoke[...]
DestructiveListen[U16,U8,U16,U32,U32] JumpIfDictionaryContains[U16,U16,U32] Jump[U32]
MethodInvoke[U16,U16?] PropertyGetStatic[U16] PropertyAssign? ...
```
- 我们 0x2e 记录的操作数字节型是 [U16][U32][U8][U16][U16]（=13 字节含 op）→
  和 Zune 的 DestructiveListen [U16,U8,U16,U32,U32] **不一致**（顺序不同、长度也少 1）
- 结论：**WP10(1289) 的 OpCode 枚举数值和 Zune(1012) 不一样**（插了新指令导致整体位移），
  不能直接按 Zune 的编号套
- 另外在 uixn.dll 里搜 opcode 名：只有类名 `DestructiveListener`，**没有指令名表**
- 下一步：要么从 uixn 反编译出 interpreter 主循环的 jump table（按 case 分支顺序读操作数），
  要么继续用「布局签名」反推——比如找一种 opcode 其签名正好是 [U16][U32][U8][U16][U16]

## 签名匹配：唯一可能还是 DestructiveListen（本轮）
- 在 Zune 的 OpCode 里找「带 U16+U32+U8 组合」的签名 → **只有 DestructiveListen**
  (`U16,U8,U16,U32,U32`)
- 我们 0x2e 记录 13 字节（op + 12）：`00 00 | 0d 00 00 00 | 01 | 15 00 | 0b 00 00`
  按 `[u16 listenerIndex][u32 ???][u8 listenerType][u16 watchIndex][u16 …][?]` 才对得上
  → 猜测 WP 版在 listenerIndex 后插了个 **u32（可能是行号 / 或 handlerOffset）**，其余字段缩成 u16
- 一行解析出来的样子（uib_01）：
  ```
  DestructiveListen(listenerIndex=0, x=13, type=1(Event), watchIndex=21, y=11)
  DestructiveListen(listenerIndex=1, x=26, ...)  ...
  ```
  其中 x 每次都 == 下一条记录的偏移（13/26/40/53/89/102/115/128）→ 更像 **handlerOffset** 而不是行号

## 按流式解码试 uib_01（本轮，半通）
Zune: MethodInvoke = op + u16 methodIndex（2 字节操作数）。
uib_01 block B 的 54 起：
```
08 02 00 | 08 00 00 | 20 15 00 02 | 28
08 03 00 | 08 01 00 | 20 15 00 02 | 28
```
- `08 02 00` / `08 00 00` 像两个 LookupSymbol(u16)（2 号、0 号）
- 后面 `20 / 15 00 / 02 / 28` 没法干净拆开：
  0x20 若按 Zune=PushNull 无操作数，则 `15 00`=MethodInvoke(0)，但剩下 `02 28` 对不上（0x02 要 u16 操作数）
- 两个 11 字节单元的差别只有 (2→3) 和 (0→1)，且 `20 15 00 02` 完全一样 → 说明这是「成对的两条记录」
  （同一条指令的两个变体，或两条并排的同类指令）
- 结论：这一步卡在「WP 的 opcode 编号未知」上；靠猜解不动了
→ 下轮该直接反编译 uixn 的 interpreter 主循环（switch 跳转表）拿 WP 的 opcode 编号

## 找到 WP 的 interpreter 主循环（本轮）
- 扫 uixn.dll 的 **tbb/tbh（表跳转）** 指令 → 76 处；按函数大小排序，最大的三个：
  `FUN_10067450` 23422 条指令、`FUN_100626fc` 9710、`FUN_100508cc` 7532
- 反编译 `FUN_10067450`（178KB 伪代码）确认它就是 interpreter：
  ```
  uVar1 = *(byte*)(uVar15 + *(int*)(param_2 + 0x10));   // 取 opcode
  *(uint*)(param_2 + 0x14) = uVar15 + 1;                 // 游标 +1
  switch (uVar1) {
    case 1: ... 读 ushort ...   // 和 Zune ConstructObject 一致
    case 2..10: ...
  }
  ```
  → `case 1` 读 ushort，**和 Zune 的 ConstructObject=1 一致**（至少低编号还是对的）
- 但反编译器只给出 case 1..10（后面的 case 被 tbh 表吞了/没展开）→ 46 号 case 看不到
- 下一步：直接读 `1006760e` 的 tbb/tbh 跳转表，把 case 值 → 目标地址复原出来，再按顺序对回 Zune 的操作数签名

## WP interpreter 的 opcode 跳转表还原（本轮）
- `FUN_10067450` 里 `tbh [pc, r2]` @0x1006760e → **表在 0x10067614，u16 偏移**，基准 PC=0x10067612，
  目标 = 0x10067612 + 2*entry
- 读出来 **≥60 条**（Zune 才 47 条）→ WP 1289 的 opcode 表更长（插了新指令）
- 前 10 条目标地址与反编译 case 1..10 对得上（case1 → tgt0=0x10067906）→ **index = opcode - 1**
- 用「前 40 条指令里 ldrh/ldrb/ldr 的出现序列」给每个 handler 打了签名（存 `/tmp/uix_handlers.log`），
  但噪声大（含无关 load），还没法直接配 Zune 的签名
- **opcode 46 (=0x2e) → index45 → 0x1006c070**（handler 一进来就 call，`CWCWC…`）
  → 说明 0x2e 的处理逻辑和我们猜的 DestructiveListen 布局不一样，还要看它调了什么
- 下一步：反编译 0x1006c070 这个 case（用「按地址切片」的办法），看它读哪些字段

## 跳转表 index ↔ case 号 还没对上（本轮）
- 校验：tbh 表 index0 的目标 0x10067906，反汇编开头是 `mov r0,r10; bl 0x10044158; ldr r3,[r7,#0x14] …`
  ≠ 反编译里 case 1 干的事（case1 是 `uVar15 = *(int*)(param_2+0x14)+2; ... *(ushort*)...`）
  → **Ghidra 反编译出来的 case 顺序/编号并不等于 tbh 表索引**（它可能重排/合并）
- 所以：表是读到了（≥60 条），但「opcode 值 → 处理代码」这层映射得另外建
  （要么只信 tbh 表并逐个 handler 读操作数、要么用 Ghidra 的 switch 结构）
- 状态：UIX 解码仍在半路；已拿到的主要是：UIB 头/TOC、DataTable 字符串表（uib_47）、
  导出类型表（uib_32 的 21 个名字）、OpCode 枚举参照（Zune）、WP 跳转表（≥60 条）
