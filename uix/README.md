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

---

## 系统 UI 全盘 UIB 盘点（sysui/，2026-12-18）

工具与产物（都在 `WPUI/uix/sysui/`）：
- `scan_uib.py` —— 扫 `/Volumes/MainOS`（`Windows/System32/*.dll` + `Windows/SystemApps/**` + `PROGRAMS/CommonFiles/**`）的 `UIB\x1a` 扫描器；
  会读 header、去伪、算 extent，生成 `inventory.json` / `INVENTORY.md`，并把「系统 UI 相关」blob dump 到 `blobs/<dllstem>/uib_NN.bin`
- `inventory.json` —— **全部 708 个 blob** 的索引（`{dll,index,offset,size,version,objectStart,objectEnd,uri,savedPath}` + kind/headerType/tag/f2/span/sha256），
  同时含 127 个 dll 的每 dll 统计、uri 分布、`.uix` 名统计
- `INVENTORY.md` —— 人读版：每 dll blob 数/字节/uri 分布（去重 uri 前 20 列表）、`blobs/` dump 集、`.uix` 名 top 30
- `blobs/` —— 12 个系统 UI dll、216 blob、2,738,974 B（startmenu 已有 `../startmenu/uib_00..47.bin`，只索引不再 dump，`inventory.json` 里给了 `existingPath`）

### 全盘数字（这次是逐字节扫描，不是猜）
- 扫描 2329 个 dll/exe、698,981,904 B；**127 个 dll 含合法 UIB**（全部在 `Windows\System32`；SystemApps / CommonFiles **0**）
- **708 个 blob = 581 "blob"（带 uri） + 127 "datatable"（uri=NULL）**；合计 `sum f2` = 5,111,330 B，extent 合计 6,484,833 B
- 每 dll 恒 1 个 datatable，且永远是该 dll 偏移序的**最后一个** blob
- ⚠️ 修正：**`uixrender.dll` 0 个 `UIB\x1a`**；`uixn.dll` 有 2 个 `UIB\x1a` 字节串但是假阳性（version 读出 0x483fe92d / 0x5549421a）→ 之前「129 个 System32 dll 有 UIB」按严格解析是 127
- 前几名：uixmobile 50 blob / ShellChrome 105 / startmenu 48 / PhoneShellUI 24 / oobeeng 35 / ShellControls 21 / FingerKB 14

### header 格式（708 个全对上）
```
+0 u32 'UIB\x1a' | +4 u32 ver=0x509 | +8 u8 headerType(0=blob,1=datatable)
+9 u32 objectStart | +13 u32 objectEnd==f2(blob 长度) | +17 u32 tag
+21 u16 uriLen(bit15=-ASCII, 0xffff=NULL) | +23 uri
```
- 普通 blob：`[offset, offset+f2)`；下一个 blob 在 `offset+align8(f2)`（差 0~7 字节零填充）。`tag = 0x80000000|id`，id 只给「编号 blob」；**tag=0 的是类型表/常量表**（startmenu uib_32 = 308B，a=b=308；ShellChrome uib_00 = 101B 同型）
- **datatable**：+9/+13/+17 三个 u32 相等，**不是长度**（startmenu uib_47：都是 129349，而实际 219120 = 到 EOF）；extent 取到下一个魔数/EOF。`inventory.json` 的 `size` 对它是 extent，原始 +13 值放 `f2`
- **uri 只有模块级**：一个 dll 里所有 blob 共用同一个 `res://<Module>!_DataTable.uib`（去重后每个 dll 只有 1 个 uri）→ uri 只能认模块，认不出模板名
- startmenu 现有 48 个 blob 与新扫描**逐字节一致**（差别只是它们按 align8 切、多了尾部 0 填充：43/48 个大小差 1~7B）

### 系统 UI dump 集（`blobs/`；关键词 shellchrome/shellcontrol/shellframe/actioncenter/statusbar/start/phoneshellui/uixmobile/lock）
uixmobile 50、ShellChrome 105、PhoneShellUI 24、ShellControls 21（+ uixmobile/PhoneShellUI 等 8 个 Assets/Res 小 dll 各 2）
= 12 dll / 216 blob / 2.74 MB。`startmenu` 已存过，不重 dump。

### `.uix` 资源名（UTF-16 名池 + ASCII 串，去重后）
- 全盘 424 个不同的 `.uix` 名；每 dll 都能看到（如 ShellChrome 144、startmenu 77、oobeeng 65、uixmobile 51、PhoneShellUI 50、ShellControls 29）
- 全局最常见：splashstrings(81 dll)、constants(59)、styles(36)、constantsrules(34)、themeengine(26)、list(23)、button(23)、label(23)、page(17)、popupcontrol(16)…
- startmenu 的「82」= ASCII 侧 `.uix` **出现次数**（82 次；去重 76 名）+ UTF-16 名池 47 个 `.UIX`（`TILETEMPLATEADAPTIVE.UIX`…）→ 去重 77
- ShellChrome 里能锚到：`actioncenterbuttonpanel.uix / actioncenterflyoutpanel.uix / actioncenterhost.uix / actioncentersheen.uix / systemtray*.uix / statustray*.uix / lockapp.uix / devicelockscreen.uix / unlock.uix / taskbar.uix / clock.uix …`（144 名，见 INVENTORY.md）
- PhoneShellUI 里：`activecall.uix / incomingcall.uix / callprogressdialog.uix / keypad.uix / phone*.uix …`
- 每个 dll 的完整名列表在 `inventory.json` 的 `dlls[].uixNames`；前 30 名在每个 dll 段里在 INVENTORY.md

### 下一步建议
1. ShellChrome（105 blob、144 名、f2 804KB）——状态栏/Action Center/锁屏都在它和它的 Assets 里，优先。
2. uixmobile（50 blob / 51 名，1.04MB f2）——UIX 控件/模板库（Button/List/DatePicker/Pivot…），是所有壳共用的模板源。
3. startmenu（已知）、PhoneShellUI（24）、ShellControls（21）。
4. 解 UIB 的字节码时，`tag`=blob 编号（0x80000000|id）可当对象区索引；`tag=0` 的类型表（startmenu uib_32）先当 schema/type table 用。
5. 没有被扫描到但可能还有的：`Windows\SystemApps\*` 没有 `.uib`（是全 UWP XBF 系），`PROGRAMS\CommonFiles` 下没有 dll/exe。

## 对象区 opcode 操作数布局表（本轮，已落盘 `opcode_layouts.json`）

### 先说结论：跳转表基址要改成 0x10067612（之前那次差 2 字节）
- `FUN_10067450` 在 `0x1006760e` 的 `tbh [pc,r2]` 是 4 字节 thumb 指令，ARM 规定表 = **PC = 指令地址+4 = 0x10067612**。
  上次用的是 0x10067614（=0x10067612+2），所以**整张表错位了一条 opcode**：
  - 正确：`opcode N → u16 表项 #(N-1) @ 0x10067612+2*(N-1) → target = 0x10067612 + 2*entry`
  - 上次那张 60 条列表 = 正确表项 #1..#60 = **opcode 2..61**（上次说的 "opcode 1 → 0x10067906"，其实是 opcode 2）
- 上界：`0x10067608 subs r2,r4,#1` / `0x1006760a cmp r2,#0x3c` / `0x1006760c bhi default`
  → r2 ∈ [0,0x3c] → **opcode 1..61，共 61 条**（上次只读了 60 条，漏了 opcode 1）。
  表占 0x10067612..0x1006768c，后面紧跟 opcode 53 的 handler（0x1006768c），正好对齐 → 61 条这一步自洽。
- 修正后与 Ghidra 反编译出来的 `case 1..61` **一一对应**（Ghidra 的 case 号 = opcode 号）。已用
  「每个 target 的汇编读序列」和「每个 case 的伪代码读序列」对过（`UixSeq.java`，见下）：
  e.g. op1 target 0x100676a0 是 `ldrd [r10,#0x14]; adds r1,r2,#2; …; ldrh r2,[r2,r3]` = case 1 的
  「u16 + TypeImports 边界检查」；op2 0x10067906 是 `mov r0,r10; bl 0x10044158`（=case 2 的 ReadUInt16 helper）。
- 因此上次 README 里 "opcode 46 (0x2e) → 0x1006c070" 也不对：0x2e=46 的真 handler 是 **0x1006c0a0**；
  0x1006c070 是 opcode 47。凡是那几段旧结论里的 opcode 号都 +1 才对得上。

### 读游标的三个 helper（本次反编译 FUN_10044158 / 100457d8 / 100442c4）
- `FUN_10044158(reader)` = **ReadUInt16 → 前进 2**（读 `reader+0x14` 游标、`reader+0x10` buffer，越界走 0x21e 错误）
- `FUN_100457d8(reader)` = **ReadByte → 前进 1**
- `FUN_100442c4(reader)` = **ReadUInt32 → 前进 4**
- `FUN_10071618(reader, v)` = **把游标设成 v**（= 跳转/SetCurrentOffset，不是读操作数）
- reader 布局确认：`+0x10` buffer、`+0x14` 游标、`+0x18` 长度（就在 param_2 上；内联读法都是
  `uVar15=*(int*)(param_2+0x14)+N; if (*(uint*)(param_2+0x18) < uVar15) error; …; *(uint*)(param_2+0x14)=uVar15`）

### 61 个 opcode 的操作数字节数（`opcode_layouts.json` 是权威版，这里是速览）
```
op  bytes  fields
1   2      u16 typeIndex                 ConstructObject
2   2      u16 typeIndex                 ConstructObjectIndirect
3   5      u16,u16,u8(paramCount)        ConstructObjectParam  (WP 加了个 u8 参数个数)
4   4      u16 typeIndex,u16 stringIndex ConstructFromString
5   2+var  u16 typeIndex + 变长 blob      ConstructFromBinary (vtable+0x90(typeSchema,reader) 自解码)
6   2      u16 typeIndex                 InitializeInstance
7   0      -                             InitializeInstanceIndirect
8   2      u16 (local_4c0 带 tag 表)
9   2      u16
10  2      u16
11  2      u16
12  2      u16 (local_4dc+0x1c 对表, 每条 8B)
13  2      u16                    "
14  2      u16                    "
15  4      u16,u16
16  2      u16
17  2      u16
18  2      u16
19  2      u16
20  2      u16
21  2      u16
22  2      u16
23  6      u16,u16,u16
24  3      u16 methodIndex(local_4dc+0x24), u8 paramCount(bit7=push)
25  3      u16,u8
26  3      u16,u8
27  3      u16,u8
28  3      u16,u8
29  2      u16 (local_4dc+0x24)
30  2      u16 typeIndex
31  4      u16 typeIndex, u16
32  3      u16 typeIndex, u8
33  2      u16 typeIndex
34  2      u16 typeIndex
35  2      u16 typeIndex
36  0      -  (压 0 到栈)
37  2      u16 (local_49c+0x10 表)
38  0      -
39  0      -
40  0      -  (goto caseD_28: pop 栈)
41  0      -  (goto caseD_29)
42  4      u32 target (条件跳)
43  4      u32 target (条件跳)
44  4      u32 target (条件跳, 栈顶 bool==0)
45  4      u32 target (条件跳, 栈顶 bool==1)
46  6      u16 idx(local_4c0), u32 target (条件跳)
47  4      u32 target (条件跳)
48  4      u32 target (无条件: 游标=target)
49  2      u16
50  9|11   u16, u8 selector, u16, u32 (+selector==3 时再 1 个 u16)
51  4      u16,u16 (FUN_100b6340(ctx,a,b))
52  11|13  u16, u8 selector, u16, u32, u32 (+selector==3 时再 1 个 u16)
53  4      u32 (读完就丢)
54  2      u16
55  2      u16 (local_4c0)
56  5      u8 kind, u32 target (条件跳)
57  4      u32 (转发 FUN_1009124)
58  0      -
59  4      u16 typeIndex, u16 idx
60  4      u16 typeIndex, u16 idx
61  5      u16 typeIndex, u16, u8 paramCount
```

### 长度确定度
- **确定（高置信）**：1..7、48、53（+ 由伪代码直接读出、且有汇编/反编译双向证据的绝大多数）
- **定长但带条件附加读**：50（+0/2）、52（+0/2） → 记成 "9|11" / "11|13"
- **不定长**：5（u16 之后是 typeSchema 自己 DecodeBinary 消费的 inline blob，长度取决于类型）
- **0 字节**：7、36、38、39、40、41、58
- 以「读序列」方式对标过全部 61 个 target（`UixSeq.java` 的输出在 `/tmp/uixwork/seq.log`），
  与 decompile case 的读序列一致（个别 case 有 ldrh/ldrb 噪声，是 handler 里对其它结构体的读，不影响游标）。

### 复现用到的脚本（都在 /tmp/uixs，新增，没改旧的）
- `UixTbl2.java`：按 0x10067612 重新 dump 表（61 条），并算 target
- `UixFirst.java`：打印每个 target 的前 6 条指令
- `UixSeq.java`：线性扫每个 target，抓 `bl 0x10044158/100457d8/100442c4`、`ldrh/ldrb/ldr [r,r]` → 读序列签名
- `UixDecomp12.java`：重新反编译 FUN_10067450（输出 /tmp/uixwork/dec12.log，与 uix_dec11.log 相同）

### 还没做 / 不确定
- `name_guess`：只有 1..7（+ 部分 36/48 之类）能对上 Zune 枚举；8..61 的 WP 编号与 Zune 已经错位
  （WP 有 61 条、Zune 47 条），表里 `name_confidence` 标了 high/medium/low，**medium/low 只是按形状/表引用猜的，别当真**。
- 语义仍要逐个看：例如 24..28 都是 (u16 methodIndex, u8 paramCount) 的 method 调用族（5 个变体）、
  12..22 是 11 个 property 族（Zune 只有 9 个）、42..48/56 是 8 个跳转族。
- op 50/52 的 selector 语义（switch 的 case 0..3 分别取 local_4dc+0x1c / +0x20 / local_4c0 / TypeImports 的表）
  还需要对照 Zune 的 JumpIfDictionaryContains / Operation 等确认。

---

## 对象区以外的表：WP10 布局（`uix_sections.py`，2026-12 补）

新文件 `/Users/apple/Downloads/Mi4-W10M-10586/WPUI/uix/uix_sections.py`：
`python3 uix_sections.py` 走完 `startmenu/uib_00..47.bin`；
`parse_uib(path)` → dict：`header / uri / sections{idTable,typeRefs[,templateTable]} / unknown[]`
（uib_47 另外有 `dataTable / dependencies / memberImports / trailerOffsetTable`）。
**对象区（objectStart..objectEnd）一行没碰。**

### 1. 头：0x08 是 u8 flags，不是错位（修正上一轮）
```
uib_01 0x00: 55 49 42 1a | 09 05 00 00 | 00 | d2 02 00 00 | 53 03 00 00 | 01 00 00 80 | 1e 80 72 65 73 …
                                           ^8   ^9 objectStart  ^d objectEnd   ^11 id      ^15 ReadString
```
- `0x08` = u8 flags：**除 uib_47 全 0**；uib_47 = `01`（DataTable 文件）。
- `0x09` objectStart、`0x0d` objectEnd（与之前一致）：uib_01 722 / 851；uib_00 `c2 2b 00 00`=11202 /
  `78 60 00 00`=24696(=文件长, 对象跑到 EOF)；uib_32 `34 01 00 00` 两次 = 308。
- `0x11` id：uib_01 `01 00 00 80`=0x80000001, uib_00 0x80000000, uib_02 0x80000002 …（0x80000000|序号）；
  uib_32 = 0；**uib_47 = 0x1f945 = 129349**。uib_47 里 a=b=c=129349 = 字符串区结束（见 §2），
  所以 flags=1 的这一变体里这三个 u32 不代表对象起止（uib_47 的“对象区”是否另有所指未定）。
- `0x15` 起就是原来的 ReadString（`1e 80` → ASCII 30 "res://StartMenu!_DataTable.uib"），之后到 0x35 结束。
- Zune 头是 4 个 u32（objectStart/End + lineNoTableStart/End）；WP10 只剩 3 个 u32 + 1 个字节，
  **没有 lineNumberTable 的 offset 字段**了（行号在对象区的记录里内联，上一轮已见 `2e idx line`）。

### 2. uib_47 共享字符串表：上一版的 `count=75843` 其实是字节数，真 count=3173
`uib_47 0x17: fa d0 00 00` → binaryDataTableOffset = 53498。那里不是 “int32 count + 数组”：
```
53498: 43 28 01 00 | 65 0c 00 00 | 98 31 00 00 | b0 31 00 00 | d3 31 00 00 …
        75843        3173          12696         12720        12735
```
- `off+0` u32 = **stringBlobSize=75843**（字符串区总字节）；`off+4` u32 = **stringCount=3173**；
- `off+8` 起 `count+1` 个 u32 相对偏移（**相对 off+8**）；`offsets[3173] = 75843 == blobSize`（校验通过）。
- 字符串 0 在 `53506+12696=66202`：`16 80 41 70 70 6c …` → 0x8016=22 ASCII `"ApplicationsListHelper"`；
  字符串 1 在 66226 (`21 80 …`) = `"ApplicationsListHelper_ByInstance"`；末条 offset 75810。
- 所以 `uix_parse.py` 的 `DataTable`：`count` 读错了（75843→应是 3173）、`base` 应是 `off+8`（现在是 off+4），
  `get(i)` 要靠 `p+4` 的模糊 delta 才蒙对。**§2 的读法是对的**（3173 条，可以全量解）。
- 表尾 129349 之后（`trailerOffsetTable`）：`2e 00 00 00`=46，随后 46 个绝对偏移
  （129537, 134005, 134021, … 181036），第 1 个偏移正好 = 129349+4+46*4=129537。未解更深。

### 3. uib_47：依赖表（83 条）+ member import 表（478 条）
`0x1b: 53 00` → u16 **83**，之后 83×u32 字符串下标（无 bool，Zune 是 bool+int32）：
`0x1d: c0 08 00 00`=2240 → `res://ShellControls!Controls.uix`；2241 `TileTemplateFlip.uix`；…
（列表里 26=`dll://StartMenu`、46=`dll://UIXMobile`；最后 82=`res://StartMenu!Main.uix`）。结束 `0x169`。
`0x169`: `00 00 00 00 00 00`（3 个 u16=0，暂记未知）→ `0x16f: de 01`=478 条记录：
- 记录变长：`u16 typeIdx`；**typeIdx==0xfffe** → 后面是 `u16 nameIdx`，否则 `u32 nameIdx`：
  - `0x171: fe ff 20 00` → (65534,'SearchBar')；`0x175: fe ff 4f 00` → (65534,'expand')；
    `0x17d: 16 00 43 04 00 00` → (22,'QuickLaunchScrollerStyle') …
  - 478 条正好走到 `0xb79`，后随 `4a 4a 4a` 补齐到 `0xb7c`。
  - 65534 与 Zune `MapIndexToDependent` 的 `UIXGlobal=65534` 同值，但这里位置是“类型下标”，语义未定；
    typeIdx 实际取值像是 import 表下标（0..477），可 478 条数据里并没有 import 表 —— 未解。
- 对照 Zune `DepersistMemberImportTables`（ctor/prop/method/event 四张表各自 count+定长记录）→ WP10 合成
  一张变长记录表；Zune 的 `ReadDataTableString()`(int32) 在这里改成了 u16/u32 两种宽度。

### 4. 普通 uib 文件：头后固定先跟两张表（47/47 全部能走通）
```
u16 n1 | n1 × u32                         ← 未解（值像 32-bit 散列/id）
u16 n2 | n2 × (u32 strIdx, u16 tag, u32 val)
```
- 例 uib_01（0x35 起）：`00 00` n1=0；`03 00` n2=3；`0x39: da 00 00 00 | 02 01 | b0 11 8f 93`
  → strIdx 218**（注意 DataTable 用 §2 的 3173 表，不要用旧 uix_parse 的偏移）** = `CellSize`, tag 0x0102,
  val 0x938f11b0；下两条 219 `CellLocation`、220 `CellRectangle`。**能翻出合法名字，含字符串表校验。**
- uib_00：n1=3 `00 00 c0 07 | 84 e0 8f 31 | 79 00 00 00`；n2=22 → `0x45: 00 00 00 00 02 01 a4 e2 24 a6`
  = 0 `ApplicationsListHelper`，之后 `ApplicationsListHelper_ByInstance / ApplicationsPage / …`
  （22 个类名/模板名）。tag 见过 0x0101 / 0x0102 / 0x0107（猜测是 flag 位组合，未定）。
- 全部 47 个文件 n1/n2 均无越界、strIdx<3173，可完整走完（见脚本的 sweep）。
- 之后到 objectStart 之间**仍未解**（结构零碎：大量 `ff…` (-1) 哨兵、`4a 4a` 补齐、u32/u16 混排）。
  例 uib_01 `0x57` 起 635B，头 32B：`0000000000010000000000ffffffffffffffff4a4a0000…`；
  uib_00 `0x121` 起 10913B。

### 5. uib_32：21 个模板名（= uib_47 依赖 1..21 恰好对应）
uib_32（纯类型表，objectStart=objectEnd=308）：`0x35` n1=1 → `0x37: fe ff 3f 00`(0x3ffffe)；`0x3b` n2=0；
`0x3d: e9 00 00 00`=233（`S[233]='LabelContent'`，未知含义）；`0x41: 15 00`=21 → `0x43` 起 **21 × 11 字节**：
`15 05 00 00 | 01 00 | 15 05 00 00 | 01` = (strIdx 1301, index 1, strIdx 1301, flag 1)
→ `TemplateFlip, TemplateFlipModern, … TemplateSearch, TemplateAgileStore, TemplateAdaptive, TemplateDefault`
（index 1..21 == uib_47 dependencies[1..21] 的 TileTemplate* 顺序，已逐一核对）。结束 `0x12a`，后面 10B 全 0。
（=`templateTable`；上一轮猜的 “u16 count=21 在 uri 之后” 实际是在 0x41，前面还有 n1/n2。）

### 6. 还没解 / 已解清单
- ✅ header（flags/objectStart/objectEnd/id/uri/offset）、uib_47 字符串表(3173)、依赖(83 URIs)、member imports(478)、
  普通文件 idTable(u32×n1) + typeRefs(n2 × 10B)、uib_32 模板表(21)、uib_47 尾部 46 偏移表
- ❓ idTable 的 u32 含义（像 hash，试过 crc32/fnv/djb2/murmur 对名字不对）、typeRefs 的 tag/val 含义、
  n1/n2 之后到 objectStart 之间的剩余字节、uib_47 的 478 条 typeIdx 指向谁、uib_47 129349 之后 89KB。

---

## 全量对象区反汇编 + 资源名对齐（`uix_scan_all.py`，本轮）

新文件：`uix_scan_all.py`（→ `uix_objcode_stats.md` / `uix_objcode_stats.json` / `uix_blob_names.json`）。
对 `sysui/inventory.json` 里**所有有字节可读的 blob**（`savedPath` 216 + `existingPath` 48 = 264）逐条跑
`uix_disasm.disasm(objectStart, objectEnd)`。

### 数字
| | |
|---|---:|
| 可读 blob | 264 |
| **对象区反汇编成功** | **235** |
| 失败 / 没走完 | **0** |
| datatable（headerType=1，无对象区） | 13 |
| tag=0 空对象区（objectStart==objectEnd） | 16 |
| 指令总数 | 220,452 |
| 跳转目标：落对象区内 / 区外 / 落在非指令起点 | 17,212 / 0 / 0 |

- 之前记的「46/46 startmenu + 188/189 sysui」作废：现在 235 个非空对象区**全部**精确走到 `objectEnd`。
  `uixmobile#17 (LIST.UIX)` 有 10,516 条指令，`disasm()` 默认 `maxn=10000` 会截断 —— 它是唯一一个，
  脚本用 `maxn=400000`。
- **跳转目标相对 `objectStart` 编码**（不是绝对偏移）：`abs = objectStart + u32`。
  17,212 个目标全部落在 `[objectStart, objectEnd)` 且**全在指令起始偏移上**（0 个落空）→ 线性反汇编自洽。
- **op5（变长, ConstructFromBinary）一次都没出现**（55/61 个 opcode 被用到；缺 5/19/28/53/56/57）
  → 这就是线性解码能 100% 走完 235 个 blob 的原因。
- 「16 个空对象区」= tag=0 的常量/类型表（`startmenu#32 TOKENTEMPLATES.UIX`、`ShellChrome#0 SPLASHSTRINGS.UIX`、
  `uixmobile#39 SYSTEMASSETS.UIX`、`*Assets#0 CONSTANTS.UIX` …）：`objectStart==objectEnd==size`，没有字节码。

### 热 opcode（全量 220,452 条）
| op | 次数 | 占比 | name_guess |
|---:|---:|---:|---|
| 8 | 41,024 | 18.6% | LookupSymbol? |
| 37 | 24,054 | 10.9% | **（无名，low）** |
| 12 | 18,408 | 8.3% | PropertyInitialize? |
| 20 | 17,547 | 7.9% | PropertyGetStatic? |
| 41 | 12,986 | 5.9% | （无名，low） |
| 32 | 10,348 | 4.7% | Operation? |
| 1 | 9,911 | 4.5% | ConstructObject |
| 11 | 7,935 | 3.6% | ClearSymbol? |
| 22 | 7,095 | 3.2% | PropertyXXX? |
| 16 | 7,061 | 3.2% | PropertyAssign? |

家族占比（opcode_layouts 的 name_guess 粗分）：misc 25.2% / symbol 25.2% / property 25.1% / jump 7.8% /
other 6.2% / construct 5.7% / method 4.6%。
→ **op8 和 op37 是下一步要定名的两个**（合计 29.5%）；37 到现在连语义都还没猜（`u16 index -> local_49c+0x10 表`）。

### 起名：靠 PE `.rsrc` 数据区偏移，**708/708 全中**（不是靠名字顺序）
- 做法：`inventory.json` 每个 blob 都有 dll 内文件偏移 `offset`；我们自己写了 PE 资源目录解析
  （type `#10` → name → lang `#1033`，叶节点 `IMAGE_RESOURCE_DATA_ENTRY.OffsetToData` 折文件偏移），
  与 `offset` 做 `==` 相等匹配 → 资源名。
- 结果：**264/264 可读 blob、708/708 全部 blob** 都对上（1:1，无重名无歧义）→ `uix_blob_names.json`。
- `inventory.json` 的 `dlls[].uixNames` 是**排过序去重**的字符串池（lower-case），且是**超集**：
  ShellChrome 144 个里只有 104 个是本 dll 的资源名，另外 40 个是依赖表引用的外来 `.uix`（`button.uix` / `label.uix` / …）。
  → **按名字出现顺序对不上**；按偏移对得上：PE 资源目录里 ShellChrome = 104 个 `.uix` 资源 + 1 个 `_DATATABLE.UIB`
  = 105 个 blob，一一对应（uixmobile 49+1=50、startmenu 47+1=48 同）。
- datatable 的 127 个在资源里全叫 `_DATATABLE.UIB`；`uixNames` 里那个 `_DATATABLE.UIB` 原来就是这个。
- 以前按 uri 只能认出「uixmobile.dll 的某个 blob」，现在每个 blob 都有具体 `.uix` 名：
  `uixmobile#39 = SYSTEMASSETS.UIX`(228,854 B)、`uixmobile#9 = CONSTANTS.UIX`(83,429 B)、
  `uixmobile#17 = LIST.UIX`(74KB, 10,516 条指令) 等。

### 找到的关键块（可读 264 个里，名字直查）
- **开始屏**：`startmenu#10 STARTPAGE.UIX`、`#0 APPLICATIONSPAGE.UIX`、`#37 GRID.UIX`/`#38 GRIDCELL.UIX`/
  `#39 GRIDDRAG.UIX`/`#40 GRIDDRAGMODEL.UIX`/`#41 GRIDDROP.UIX`/`#42 GRIDMODEL.UIX`/`#43 GRIDSCROLL.UIX`、
  `#5 GRIDADAPTER.UIX`、`#21 TILETEMPLATEFOLDER.UIX`、`#44 FOLDERGRID*.UIX`
- **磁贴**：27 个名字含 TILE —— `startmenu#14..31 + #33..35` 全是 `TILETEMPLATE*.UIX`（FLIP / FLIPMODERN / DEEPLINK /
  DEEPLINKMODERN / CYCLEEX / METROCOUNT / METROCOUNTMODERN / FOLDER / GAMES / CALENDAR / CALENDARMODERN /
  MUSICVIDEO / MUSICVIDEOMODERN / PEOPLE / PEOPLEMODERN / CONTACTEX / GROUPEX / DEFAULT / SEARCH /
  AGILESTORE / ADAPTIVE），`ShellControls#15..17 TILETEMPLATECONTACT/CYCLE/GROUP`、`#5 FLIPTILE`、`#8 PEOPLETILE`
- **状态栏 / 系统托盘**：`ShellChrome#46 STATUSTRAY.UIX`、`#47 STATUSTRAYITEM.UIX`、
  `#70..81 SYSTEMTRAY*`（SYSTEMTRAY / COMPONENT / OVERLAYHOST / ICON / CLOCK / CLOCKTEXT / DYNAMIC / BACKGROUND /
  HELPER / MOUSEINVOKEOVERLAY / SLIDER / STATICRESOURCES）
- **Action Center**：`ShellChrome#1/#2/#3 ACTIONCENTER{FLYOUTPANEL,HOST,SLIDEDOWNPANEL}`、`#93..96 ACTIONCENTER*`、
  `#97 QUICKACTIONCENTERVIEW.UIX`
- **锁屏**：`ShellChrome#19..24 DEVICELOCK*`、`#36 LOCKAPP.UIX`、`#87 UNLOCK.UIX`、`#10 BIOMETRICUNLOCKFEEDBACK`、
  `#14 CLOCK.UIX`
- **电话**：`PhoneShellUI#0 ACTIVECALL`、`#3 CALLPROGRESSDIALOG`、`#10 INCOMINGCALL`、`#11 KEYPAD`、`ShellChrome#51 PHONE` 等
- **大件**：`uixmobile#17 LIST.UIX`（10,516 条）、`#38 STYLES.UIX`（6,150）、`#0 ANIMATIONS.UIX`（5,621）、
  `ShellChrome#83 TASKSWITCHER.UIX`（4,815）、`#29 FRAME.UIX`（4,426）、`uixmobile#21 PANORAMA.UIX`（4,391）、
  `#22 PAGE.UIX`（4,310）、`ShellChrome#5 APPLICATIONBAR.UIX`（4,080）
- 输入法候选（CANDIDATE*）不在可读 264 里（那几个 dll 没 dump）→ 只有 `uix_blob_names.json` 里有名字。

### 可疑模板（`uix_objcode_stats.md` 里有 Top 15 全表）
- 构造族占比最高：`startmenu#1 CELLTYPES.UIX`(22.9%)、`ShellChrome#18 DATA.UIX`(22.6%)、`PhoneShellUI#7 DIRECTORY.UIX`(17.3%)、
  `ShellControls#4 FLIPGRIDS.UIX`(16.0%)、`ShellControls#12 STYLES.UIX`(14.9%)、`ShellChrome#81 SYSTEMTRAYSTATICRESOURCES.UIX`(13.7%)
- 符号族占比最高：`ShellChrome#13 MESSAGETOASTHANDLEBARGESTUREINFO.UIX`(44.6%)、`PhoneShellUI#19 SIMSECREALMODEL.UIX`(44.0%)、
  `ShellControls#0 ASYNCHELPER.UIX`(43.4%)、`uixmobile#40 THEMEENGINE.UIX`(39.3%)
- 磁贴模板的 opcode 形状（`uix_objcode_stats.md` 有全表）：24 个 `TILETEMPLATE*` 的 op8 占 10%~31%（中位 ~22%），
  再跟 op37 / op12 / op20 / op16 —— 跟普通 UI 模板同族；`FLIPTILE` 偏 op37(18%)+op12(16%)+op1(8%)。

### 还没做 / 不确定
- op37（10.9%，第 2 热）的语义没定；op8 = LookupSymbol? 也只是 medium。
- opcode 家族划分（construct/symbol/property/method/...）是照 `name_guess` 粗分的，仅供排序，不是语义结论。
- 名字对齐只到「blob ↔ .uix 名」这一层；`uixNames` 里的 `.uix` 名和 blob 里内嵌的字符串（如 startmenu uib_10 的
  Direct2D 效果名）之间的引用关系还没解。

---

## 二轮：`uix_parse.py` DataTable 修正 + uib_47 共享 import 表（2026-12 补）

### 0. `uix_parse.py` 已按上一轮口径改对（DataTable）
现在 `DataTable.__init__` 读 `u32 stringBlobSize` + `u32 stringCount`（75843 / 3173）、
`base = off + 8`、`offsets[count+1]`（相对 base，末项 == blobSize），`get(i)` 直接
`base+offsets[i]` 读 ReadString（不再靠 p+4 模糊 delta）。
验证：`python3 uix_parse.py` → count 3173，`get(0)='ApplicationsListHelper'`，`get(218)='CellSize'`，
`get(219)='CellLocation'`，`get(220)='CellRectangle'`，`get(1301)='TemplateFlip'`。

### 1. uib_47 里找到共享的 member 表（1317 条）+ 平行 id 表（1317 条）
```
0x48a8: 25 05 00 00            u32 count = 1317
0x48ac: 00 00 | 73 09 00 00     每条 6B: u16 typeIndex, u32 nameIdx   (1317 条 → 0x678a)
        00 00 | 74 09 00 00     → (0,'Shared'), (0,'Disposable'), (3,'Patterns'), (0,'Properties'),
        03 00 | 75 09 00 00       (153,'SystemColors'), (154,'XboxColor'), (17,'Source'), (17,'TintColor') …
0x0c00: 25 05 00 00            u32 count = 1317（与上表等长、typeIndex 逐条相同）
0x0c04: 00 00 00 00 | 5f 00 00 80
        00 00 00 00 | 58 00 00 80   每条 8B: u32 typeIndex, u32 id
```
- 两个 1317 表的 `typeIndex` 序列**逐条相同**（已程序校验 `typeIndexParallel=True`）；
  成员表给名字（DataTable 翻），id 表给一个 `0x80000000|n` 型的 id（或 0x10000/0x1fd 这类小值）——含义待定。
- **验证它确实是 op12/16/24 的索引表**：拿 uib_00 对象区（`uix_disasm.py` 反汇编）的
  op12 操作数（propertyIndex，0..926）去查：11→(64,'Priority')，28→(31,'Name')，29→(31,'Type')，
  121→(2,'Content')，153→(172,'Enabled')，344→(239,'ClickType')，926→(380,'Style')；
  op16 / op24 的索引落进去同样都是合法属性名（Name/Type/Keyframes/CenterPointPercent/Value/…）。
  → 可当 `imports.members[i] -> {'typeIndex', 'nameIdx', 'name'}` 用。
- 访问接口（uix_sections.py）：`si = parse_uib('startmenu/uib_47.bin')[0]['sharedImports']`；
  或 `imp = uix_sections.SharedImports(uib47_out); imp.members[i] / imp.ids[i] / imp.resolve(i)`。

### 2. uib_01 的引用索引翻出来长什么样
- op1 `ConstructObject 15 00` → typeIndex=**21**。uib_01 自己的 `typeRefs` 只有 3 条
  （CellSize/CellLocation/CellRectangle，见上一轮）→ 21 不在里面，**`TypeImports` 表还没找到**（见 §4）。
  若硬套上面 1317 成员表：members[21] = (153,'FontFaceNormal') —— 看不出是类型名，**不确定，别当结论**。
- op8/op11/op46 的 `0000/0100/0200/0300` = `local_4c0` 的 **symbol 表**下标（0..3）；
  uib_01 里正好有 4 个 symbol：块 C 头 `0x1d4: 04 00 00 00`，后面是 (0,1)(1,1)(2,1)(3,1)
  （`0x1d8: 00 00 01 00 01 00 01 00 02 00 01 00 03 00 01 00`）→ 4 条。**符号表本体还没完全对齐**。
- 上一轮的 `typeRefs`（每文件 `u16 n2 + n2×(u32 strIdx,u16 tag,u32 val)`）更像**本文件导出的类型/symbol 声明**：
  uib_00 = 22 个类名（ApplicationsListHelper…），uib_01 = 3 个（CellSize/CellLocation/CellRectangle），
  uib_32 = 0（21 个模板名在另一张表里）。uib_01 之后 3 块（0x84/0x12c/0x1d4 起）也刚好 3 个，
  头分别带 2/2/4 个 (k,1) 对 —— 和「3 个 export 各自的 definition」对得上（Zune DepersistTypeExportDefinitions）。

### 3. 还没解（下一步）
- **TypeImports 表**（op1/op2/op6/op12 的 typeIndex 空间）：uib_00 里 op1 用到 0..382，uib_01 用到 21；
  在 uib_47 0x169..0x48a8 及 0x678a..0xd0a8 里没找到明显等长表（扫过 6/8/10B、u16/u32 计数多种形状）。
  候选：0x0c00 的 id 列（0x80000xxx = 全局模块 id？）、uib_47 尾 129349 后 46 偏移块、或 per-file export 表。
- 478 条变长 member 表（0x16f..0xb79，上轮）：typeIdx 多是 65534/22/23/26… —— 与 1317 成员表不是同一套索引，待定。
- `idTable`（per-file u16 n1 + n1×u32）与 typeRefs 的 `tag`/`val` 含义。
- 各块里出现的 `0x15`=21（`15 00`）常量、`0x4a4a` 补齐、`ff…` 哨兵结构（`0x84/0x12c/0x1d4` 三块）未完全拆。

---

## 三轮：TypeImports 找到 + symbol block（local_4c0）解出（2026-12 补）

### A. `TypeImports` = uib_47 那张 478 条的变长表（0x16f..0xb79，上轮叫 memberImports）
上轮把它当“member import”是错的。它就是 Zune `DepersistTypeImportTable` 的 WP10 版：
```
u16 dependentIndex          0xfffe == MarkupSystem.UIXGlobal；否则 = 83 条依赖表的下标
name                        DataTable 索引；dependent==0xfffe 时用 u16 索引（2B），否则 u32（4B）
```
- 计数 478（`0x16f: de 01`），正好有 478 条（0..477）；上轮 1317 member 表的 `typeIndex`
  **最大值 = 477**、1317 表里 234 个 typeIndex 全 ≤477 → 两个表同一索引空间（typeIndex 就是 TypeImports 下标）。
- 名称↔依赖 URI 逐一吻合（用 dep 字段翻 83 URI 表）：
  · idx 232 → dep 60 = `res://UIXMobile!Label.uix` → `Label`
  · idx 425 → dep 77 = `res://UIXMobile!EditBox.uix` → `EditBox`
  · idx 350 → dep 48 = `res://UIXMobile!List.uix` → `List`
  · idx 173 → dep 22 = `res://StartMenu!Styles.uix` → `Styles`
  · idx 383 → dep 71 = `res://StartMenu!Controls.uix` → `BorderlessButtonStyle`
  · idx 477 → dep 82 = `res://StartMenu!Main.uix` → `CatastrophicErrorHelper`
- **op1/op2 typeIndex 分布**（uib_disasm 统计）：
  · uib_01：只有 1 个值 **21**（8 次）→ `TypeImports[21] = (UIXGlobal, 'GetBackgroundColor')`
  · uib_00：53 个值，4..382；top: 189 `downloadState`、232 `Label`、4 `ClearButton`、64 `List`、
    173 `Styles`、140 `AppListModel`、131 `MenuCommand`、350 `List`、382 `State`、425 `EditBox`
  · uib_02: 45,64,232,239,383；uib_03: 4,16,46,60,64,92,111,115；uib_05: 4..425
  （`GetBackgroundColor`/`downloadState` 看着像属性名，但它们确实在 TypeImports 表里且是 UIXGlobal——照实记）
- 接口：`parse_uib('startmenu/uib_47.bin')[0]['typeImports']` → `{'count':478,'records':[{'typeIdx'=depIdx,'nameIdx','name','wide','dependent'}]}`
  （旧 key `memberImports` 保留为 alias）。`uix_sections.py` 的摘要也会打 `[i] name <- depUri`。

### B. symbol 表（op8/9/10/11/46 的 `local_4c0` 下标）：每个 export 一个 symbol block
uib_01 的 unknown 区里 3 个块，**正好 = typeRefs 的 3 个导出**（0x84 / 0x12c / 0x1d4）：
```
u32 n
n × (u16 index (0..n-1) | u16 origin)          origin == 1（== Zune SymbolOrigin.Properties）
u32 byteLen (== 6*n)
n × (u32 nameIdx | u16 0x0100)                 symbol 名（DataTable ReadString）
```
- `0x84`: n=2 → `Width`, `Height`  ← CellSize（typeRefs[0]）
  `0x84: 02 00 00 00 | 00 00 01 00 01 00 01 00 | 0c 00 00 00 | dd 00 00 00 00 01 de 00 00 00 00 01`
  （0x0c=12=6*2；0xdd=221 Width、0xde=222 Height）
- `0x12c`: n=2 → `X`, `Y` ← CellLocation（223/224）
- `0x1d4`: n=4 → `Left`, `Top`, `Right`, `Bottom` ← CellRectangle（225..228）
  `0x1d4: 04 00 00 00 | 00 00 01 00 01 00 01 00 02 00 01 00 03 00 01 00 | 18 00 00 00 | e1..e4 ×6B`
  （0x18=24=6*4）
- **对象区对得上**：uib_01 disasm 里 op8 `LookupSymbol 0200`(=2 Right)→`0000`(=0 Left)→op32 `1500 02`
  然后 `0300`(3 Bottom)→`0100`(1 Top)→op32 → 正是 Right−Left / Bottom−Top 两个减法（CellRectangle 的宽高）；
  说明 op8/11/46 的 u16 下标 = 本块 symbols 的下标。符号顺序 (0..3) = (Left,Top,Right,Bottom) ✓
- `uix_sections.scan_symbol_blocks(d, lo, hi, dt)`：按签名扫描，结果在 `parse_uib(...)['symbolBlocks']`
  （`{'offset','count','symbols':[{'index','origin','nameIdx','name'}],'end'}`）。
- ⚠ 不是每个文件都恰好 n2 块：uib_00 有 22 个 typeRefs 却只扫到 5 块
  （0xe94:20 `PageModel…`、0x21f0:7 `Visible…`、0x2350:1 `AppListIconShadeOpacity`、0x26cc:2 `AccessibleName,UIPeer`、
  0x2acc:5 `RecentlyAddedSize…`）→ **块↔export 的对应规则还没定**（uib_01 是顺序对应）。
- 块后还有 length 前缀的子表没解：uib_01 0x204 `30 00 00 00`(48) → `04 00 00 00` + 4×11B
  `(nameIdx, 01, 15 00, k, 01 00)`；再 `04 00 00 00` + 4×u32 名（112,74,78,110 = Background/ClearAllButton/Border/GroupHeader）；
  `04 00`(u16) + 4×15B …。里面反复出现的 `15 00`(=21) 还不知含义（是 TypeImports[21]='GetBackgroundColor'？没想通）。

---

## 对象区 opcode → 语义映射 + 最小 VM（`uix_vm.py` / `uix_opcode_semantics.py`，2026-12-18）

新增两个文件（同目录）：
- **`uix_opcode_semantics.py`** —— 61 条 opcode 的「字段表 + 语义名 + 置信度 + 证据一句话」。
- **`uix_vm.py`** —— 栈式 VM + 轨迹 tracer：`python3 uix_vm.py startmenu/uib_01.bin`（trace）、
  `--summary`（48 个文件摘要）、`--selftest`（48/48 通过）。已接上 TypeImports / 1317 成员表 /
  每文件 symbol 块（另一 agent 这轮刚解出来的三张表）。

### 语义怎么定下来的（不是猜 opcode 编号）
上一轮卡在「Ghidra 的 case 号 ≠ tbh 索引」；这轮改用 `/tmp/uix_dec11.log` 里 `case 1..61` 的**正文**：
case 号就是 opcode 号（case 0x2e 读 u16+u32 = opcode 46 ✓）。逐 case 看三件事：
① 读几个字节、什么宽度（与 `opcode_layouts.json` 一致）；② 从栈弹几个 / 压几个（`*(iVar7+0x14)` 是
栈深，`FUN_10078f00`=pop，`FUN_10081f40`=peek，`FUN_1005f0cc`=push）；③ 调哪个 vtable 槽
（`+0x70` set/get 属性、`+0x6c` 静态 get、`+0x78` 调方法）。
再拿 Zune 的 `MarkupEncoder.cs` 发射语法做交叉验证（`EncodeStatement` / `EncodeExpression` /
`EncodeInitializeProperty` / ForEach 骨架），凡是「形状+上下文」都能对上的才算 high。

### 61 条映射（★ = 与 Zune 4.8 不同）

| op | 操作数 | 语义（WP） | 栈 | conf |
|---|---|---|---|---|
| 1 | u16 type | ConstructObject | +1 | high |
| 2 | u16 type | ConstructObjectIndirect | 0 | high |
| 3 | u16 type,u16 ctor,u8 n | ConstructObjectParam（★n 在操作数里，不是靠 schema） | 1−n | high |
| 4 | u16 type,u16 str | ConstructFromString | +1 | high |
| 5 | u16 type + var blob | ConstructFromBinary（blob 长度由 typeSchema 决定，startmenu 0 次） | +1 | high |
| 6 | u16 type | InitializeInstance | 0 | high |
| 7 | — | InitializeInstanceIndirect | −1 | high |
| 8 | u16 sym | LookupSymbol（`local_4c0[sym]` 是带 tag 的引用） | +1 | high |
| 9 | u16 sym | WriteSymbol（先 pop 再读 index） | −1 | high |
| 10 | u16 sym | WriteSymbolPeek | 0 | high |
| 11 | u16 sym | ★WriteSymbol2（也 pop + 写；走 IDictionary 分支，和 9 的 tag 不同） | −1 | med |
| 12 | u16 prop | PropertyInitialize（pop value,pop parent→set→push parent） | −1 | high |
| 13 | u16 prop | PropertyInitializeIndirect（再 pop 一个 parentType） | −2 | high |
| 14 | u16 prop | PropertyListAdd（prop 可为 0xffff=-1） | −1 | high |
| 15 | u16 prop,u16 key | PropertyDictionaryAdd | −1 | high |
| 16 | u16 prop | ★PropertyAssign：**pop parent + pop value**（Zune 只 pop parent，值留在栈上） | −2 | high |
| 17 | u16 prop | PropertyAssignStatic | 0 | med |
| 18 | u16 prop | ★PropertyGetDiscard（pop parent→get，**不 push**） | −1 | med |
| 19 | u16 prop | ★PropertyGetPeekDiscard（peek，不 push；startmenu 0 次） | 0 | low |
| 20 | u16 prop | PropertyGet（pop parent→get→push；case 0x14 巨长，带类型强转分支） | 0 | med |
| 21 | u16 prop | PropertyGetPeek（peek parent→get→push）—— ForEach 骨架里恒为 0x74=116=`Current` | +1 | high |
| 22 | u16 prop | PropertyGetStatic（parent=0） | +1 | high |
| 23 | u16 type,u16 sym,u16 | ★SymbolThing（3 字段；总在 WriteSymbol 后、JumpIfDictionaryContains 前） | 0? | low |
| 24 | u16 meth, u8 pb | MethodInvoke —— **pb: bit7=不收结果(回推最后实参)，低7位=实参个数** | −n | high |
| 25 | u16 meth, u8 pb | MethodInvokePeek（目标 peek 不弹） | 1−n | high |
| 26 | u16 meth, u8 pb | MethodInvokeStatic（parent 传 0） | 1−n | high |
| 27 | u16 meth, u8 pb | MethodInvokePushLastParam（弹 parent+实参，回推最后一个实参） | −n | high |
| 28 | u16 meth, u8 pb | MethodInvokeStaticPushLastParam | 1−n | high |
| 29 | u16 meth | ★PushMethodObject（取 method 描述对象→push） | +1 | med |
| 30 | u16 type | VerifyTypeCast（peek 检查，不动栈） | 0 | high |
| 31 | u16 to,u16 from | ConvertType | 0 | high |
| 32 | u16 opHost,u8 op | Operation（op = Zune OperationType **同编号**：1..13 二元，15 LogNot/16 Negate 单目） | 0 / −1 | high |
| 33 | u16 type | IsCheck（pop→push bool） | 0 | high |
| 34 | u16 type | As（peek；不匹配才 pop+push null） | 0 | high |
| 35 | u16 type | TypeOf（push TypeSchema） | +1 | high |
| 36 | — | PushNull | +1 | high |
| 37 | u16 const | PushConstant（**const 表还没解**，见下） | +1 | high |
| 38 | — | PushThis（push instance） | +1 | high |
| 39 | — | DiscardValue | −1 | high |
| 40 | — | ReturnValue（pop 当返回值） | −1 | high |
| 41 | — | ReturnVoid（块尾） | 0 | high |
| 42 | u32 tgt | JumpIfFalse（pop） | −1 | high |
| 43 | u32 tgt | ★JumpIfTrue（pop）—— Zune 只有 peek 版 | −1 | high |
| 44 | u32 tgt | JumpIfFalsePeek | 0 | high |
| 45 | u32 tgt | JumpIfTruePeek | 0 | high |
| 46 | u16 sym,u32 tgt | ★JumpIfDictionaryContains：**字典=栈顶 peek，key=该 symbol 的名字**（Zune 是 (prop,key,tgt) 三个字段） | 0 | high |
| 47 | u32 tgt | JumpIfNullPeek | 0 | high |
| 48 | u32 tgt | Jump | 0 | high |
| 49 | u16 count | ConstructListenerStorage（instance vtable+0x20） | 0 | med |
| 50 | u16 idx,u8 type,u16 watch,u32 handler [+u16 if type==3] | Listen（type 0/1/2 取三张不同的表，3 要再读一个 u16） | 0 | high |
| 51 | u16 a,u16 b | ★NEW：`FUN_100b6340(instance,a,b)`，总紧跟 ReturnVoid 后（902/902 次），a==b 常见 | 0 | low |
| 52 | 同 50 + u32 refresh | DestructiveListen | 0 | high |
| 53 | u32 | EnterDebugState（读完丢） | 0 | high |
| 54 | u16 | ★LineNumber（只在调试开关打开时有副作用） | 0 | med |
| 55 | u16 sym | ★SetObjectName（把 symbol 名写进栈顶对象的 +0x38） | 0 | med |
| 56 | u8 kind,u32 tgt | ★BranchOnState（FUN_100121cc(state,kind)==0 则跳） | 0 | low |
| 57 | u32 | DebugHook（FUN_100c9124） | 0 | low |
| 58 | — | VerifyBool（pop→转 bool→FUN_100c8d98，像断言） | −1 | low |
| 59 | u16 type,u16 mem | MemberLookup（pop→push） | 0 | low |
| 60 | u16 type,u16 mem | MemberOp（startmenu 0 次） | ? | low |
| 61 | u16 type,u16 sym,u8 | ★ListenerThing（7 次） | ? | low |

**一处必须记住的坑**：`16 PropertyAssign` 在 WP 弹 2 个（18/19 也是「取属性但不 push」的变体）。
按 Zune 的栈效果去模拟会把栈算歪；本表是按 **case 正文里的 pop/push 次数**校准过的。

### 已验证的硬事实（可以当回归测试）
- **跳转 target 全是「相对 objectStart 的字节偏移」**：48 个文件的 3121 个 target **全部**落在
  指令边界上（0 个越界/未对齐）。`uix_vm.py --selftest` 会顺带检。
- `op32` 的 u8 直方图 = 1..13,15,16 → 和 Zune `OperationType` 编号完全一致（14/17/18 未用）。
- 方法族 u8 的 bit7 用法：case 0x18/0x19/0x1a 里 `(bVar2 & 0x80)!=0` 时**不** push 返回值，
  低 7 位是 `FUN_100303c4(n)` 的参数个数（pop n 次）。
- `op21 = 116` 恒等于成员表 `Current`，只在 ForEach 骨架
  `MethodInvoke(0x12 GetEnumerator) → MethodInvokePeek(0x13 MoveNext) → JumpIfFalse → op21 → VerifyTypeCast → WriteSymbol` 里出现。
- **uib_01 跑出来就是 CASE 的高度/宽度计算**（本轮 tracer 输出）：
  `sym#2 Right − sym#0 Left`（op32 op=2 MathSubtract）、`sym#3 Bottom − sym#1 Top`，
  上面还有 3 段 `JumpIfDictionaryContains(sym) → ConstructObject(21 GetBackgroundColor) → WriteSymbol2` 的 guard。
- uib_36 = `ConstructObject(65 CellRectangle) → PushConstant×4 → PropertyInitialize(282..285 = Left/Top/Right/Bottom)
  → InitializeInstance(65)`（4 个常量值没解，见下）。

### 名字解析（接上了 lead 刚给的三张表）
- `type` 操作数 → `uib_47.typeImports[i]`（478 条，带 dependent uri）。
- `property`/`method` 操作数 → `uib_47.sharedImports.members[i]`（1317 条，`{'typeIndex','nameIdx','name'}`）。
- `symbol` 操作数 → 该 uib 自己的 `symbolBlocks`（块内下标 = op8/9/11/46 的 u16）。
- 一致性抽查：拿 `members[i].typeIndex` 当「属主类型」对 `PropertyInitialize` 的父对象类型（op1 的 typeIndex），
  6356 次 prop 赋值里 **65.4% 对得上**（`uix_vm` 的 `warnings` 记剩下 2197 次）。对不上的多半是
  `Name`（members 96 属主写成 type 48 `StateNames`）这种，说明 **`members[i].typeIndex` 未必是属主类型**
  （或 op1 的 type 不是对象真实类型），要么还有一层没解。
- 符号块归属：没有 export↔块的映射表，`uix_vm` 用启发式（按 ReturnValue/ReturnVoid 切 chunk，
  块的下标用满/超界就换下一块）。uib_01 的 3 块 = CellSize(Width,Height)、CellLocation(X,Y)、
  CellRectangle(Left,Top,Right,Bottom)，和 lead 验证的顺序一致。

### 还没解 / 坑
- **常量表（op37 的 u16）没解**。试过当 DataTable 下标（≈ 名字但语义不对，`PushConstant(333)` 在 uib_36 当
  数值用却是 `ScrollerCurrentScrollPosition`）和当 member 表下标（也不对）——都不像。**只能打 `const#N`**。
- `op32` 的 u16（Zune 的 opHost = TypeImports 索引）读出来的名字**对不上 Zune 的直觉**：
  LogicalNot 恒等于 4 `ClearButton`、MathNegate 恒等于 16 `EnterpriseManaged`、MathAdd 是
  `EnterpriseManaged/GetBackgroundColor/private_Click` 混着。它确实「按操作类型固定」，
  但名字不像 Boolean/Int32 这种宿主类型 → **疑似索引空间or 表内容还有一层**。
- `op11` 与 `op9` 都是「pop→写符号」，tag 不同（case 8 的 tag switch 有 1/2/3/6/10）；两套符号槽的
  具体含义（局部 / 属性 / 状态）没定。
- 18/19/23/51/56/57/58/59/60/61 只到「形状 + 位置」级别，语义仍是 low。
- **对象区的「入口偏移表」还没解**（Zune 的 TypeExport.Initialize*Offset/MethodOffset）。
  `uix_vm` 只能「从偏移 0 起按控制流覆盖式扫一遍」——栈看是对的，但**不是真的按方法逐个调用**，
  所以「哪个块是哪个 export 的哪个方法」还排不出来。

### 跑法
```
python3 uix_vm.py startmenu/uib_01.bin     # trace（含名字）
python3 uix_vm.py startmenu/uib_00.bin     # APPLICATIONSPAGE
python3 uix_vm.py --summary               # 48 个文件：构造了什么 type、赋值几个 prop
python3 uix_vm.py --selftest              # 48/48 通过
```
输出行格式：`pc  opcode名字  字段=#下标 "名字"  |sp 进入->退出`；带引号的名字是
TypeImports / members / symbolBlocks 里查到的真名；`const=#N` 没有名字（常量表未解，见上）。

---

## 四轮：入口 offset 表（没找到）、op32 的 u16 空间、members.typeIndex 复核（2026-12 补）

### A. 「export → 入口 offset」表：**没找到**（负结果 + 排除记录）
- uib_01 对象区 129B，按 `ReturnValue(40)/ReturnVoid(41)` 切出的块起点（相对 objectStart）不是 3 段而是 **5 段**：
  `0, 27, 54, 65, 76`（→ 段长 27/27/11/11/53）。uib_36 有 **28 段**：
  `0,31,32,...,42,46,50,51,55,56,60,64,68,72,74,78,84,86,94,108`（连续 31..42 = 一串小 getter）。
- 把这串数用 u32/u16 序列去 uib_01 / uib_36 的表区里找 → **0 命中**（任何 2-3 个连续值都没有）。
  把表区里所有 `u32 < objLen` 的值列出来也只命中 DataTable 名字下标 (52,44,48,50 / 112,74,78,110) 之类。
- 排除：`typeRefs[i].val`(0x938f11b0 这种) 不是 offset；`tag` 不是；`idTable` 不是；
  每 export 块里 11B/15B 记录里的 `15 00`(21) 不是（四条都同一个值）。
- 唯一存疑线索：uib_36 里有两张 **`0x08000000|v` 的 (v,index) 表**：
  `0x754: 1a 00 00 00`=26 条 → (0xffffffff, 0x80000000+i) ×25 + 尾 (0x080000ac, 0x7fffffff)；
  `0x828: 19 00 00 00`=25 条 → `(0x08000000,0),(0x0800003e,1),(0x08000040,2),…,(0x080000a8,24)`，
  v = 0,62,64,66,68,70,72,74,76,78,80,82,84,92,100,102,110,112,120,128,136,144,148,156,168。
  v 有 7 个正好是上面的块起点(64/68/72/74/78/84)，但其它（62/66/70/76/80/...）不是指令边界 → **不是入口表**；
  0x0800xxxx 这种值在 uib_01 也出现（0x295: 0x0800006c=108、0x2a4: 0x08000082=130、0x2a7: 0x08000108=264 → 又超 129），
  更像 **line/column 打包**（`v>>22` 恒为 0x20）或另一套编号，未定。
- 结论：WP10 可能不做「按入口表逐个方法跑」，而是靠**对象区顺序**（块顺序 = 方法顺序）——VM 现用的覆盖式扫描
  可能已经等价；要证实得靠 uixn 里按什么游标起跑（本轮没做）。

### B. op32 的 u16（Zune 的 opHost = TypeImports 索引）：**不是 TypeImports 空间**
把 48 文件所有 op32 的 `(host, OpKind)` 交叉表按 kind 归类（`uix_disasm` 全量 10348 次）：

| host | 次数 | kind 分布 | 像什么 |
|---|---|---|---|
| 4 | 980 | `&&`450 `!`368 `\|\|`155（+6 个 !=/==） | **Boolean** |
| 16 | 454 | `+ - * / %` + `!= < > <= >=` + neg | **整数**（Int32?） |
| 21 | 293 | `+ - * / %` + `< > == <= >=` | **数值**（Double?） |
| 55 | 132 | 只有 `==`103 `!=`29 | 字符串/枚举 |
| 62 / 45 / 52 / 283 / 54 / 50 / 103 / 17 / 183 / 115 / 373 / 113 / 87 … | 各 <100 | **只有 `==`/`!=`** | 枚举（103=`StartBackgroundMode`、283=`AppAvailabilityState` 这种确实像 enum） |

- 与 TypeImports(478) 对照：`host=4`→`ClearButton`、`16`→`EnterpriseManaged`、`21`→`GetBackgroundColor`（不可能）；
  但 `103→StartBackgroundMode`、`283→AppAvailabilityState` 这类**枚举名又是对的**。
  **同一个 u16 值域里，小值（4/16/21）撞进了内建类型的槽，说明 op32 的 u16 是另一张“内建/原语 TypeSchema”表**（uib 文件里没有名字），
  而不是 478 条 TypeImports 的下标。判据：`op35 TypeOf` 的 u16 **完美**落回 TypeImports 真类型名
  （255 `GridCellHost`, 330 `TemplateCycleEx`, 331 `TemplateGames`, …），且 op35 的值集合与 op32 值集合 **交集 0**；
  op30/31（VerifyTypeCast/ConvertType）的 u16 分布和 op32 **一模一样**（16/21/50/54/45/62…）→ 这四个 op 共用这张“内建类型表”。
- 可用的经验映射（供 VM 换名字）：**4=bool, 16=int, 21=double/numeric**；其余都是“只支持 ==/!=”的枚举类。
- op1 ConstructObject 的 u16 多数像 TypeImports（uib_36 `0x41`=65 → `CellRectangle` ✓、uib_00 232 `Label` ✓），
  但也和 op32 值集合重叠 28 个（含 4/16/21）→ **op1 的 u16 可能也是同一个“混合空间”**，待别证。

### C. `members[i].typeIndex` 当“属主类型” 65.4%：不是错，是 **FindProperty 的目标类型**
- 看名字分布就清楚：同一个 name 有多条、属主各不相同 —— `Name` 有 8 条：
  28→`ApplicationsListGroupHeader`、37→`LocalizedControlType`、48→`Width`、96→`StateNames`、98→`ShowIndicator`、
  305→`Source`、533→`inRecentlyInstalledList`、723→`PageState`。
  这正是 Zune `PropertyImports` 的语义：`type = MapIndexToType(u16); prop = type.FindProperty(name)`（**声明/可查类型**，可走基类）；
- 属主表 top：`Styles`(98)、`StringId`(82)、`Animations`(72)、`StartPageModel`(60)、`StaticResources`(59)、`PeopleModel`(44)…
  都是“**属性从哪类查**”，不是“运行时对象是谁”。
- 所以 VM 里那 2197 条 warning 应理解为「对象类型 != FindProperty 的查找类型」的 normal case（继承/上下文/把属性挂在别的类上），
  **不要把 typeIndex 当 owner 断言**；`uix_vm` 可以只把它当候选名字来源。


---

## 五轮：常量表（op37 PushConstant 的 u16）解出 —— 在共享 DataTable 里（`uix_consts.py`，2026-12-18）

**结论：解开了。** 常量表不在 blob 里，而在每个模块的**共享 DataTable 文件**里
（startmenu = `startmenu/uib_47.bin` @ `0x8fa2`，1364 条）；布局与 Zune
`CompiledMarkupLoader.DepersistConstantsTable()` 的 **fixed-memory 分支**逐字段一致。
`uix_consts.get_constant(i)` 能给值；`uix_vm.py --trace` 的 `PushConstant` 行现在直接打真实值
（`const=#333 = 0 (i32)`）。`uix_vm.py --selftest` 仍 **48/48**，`uix_consts.py --selftest` 15/15。

### A. Zune 4.8 的格式（参照，`UIX/Microsoft/Iris/Markup/CompiledMarkupLoader.cs`）

`MarkupConstantsTable` = `object[] _runtimeList` + `MarkupConstantPersist[] _persistList`
（`Persist = {Mode, Data, Type}`）；`MarkupConstantPersistMode` 只有 **3 个**：

| 值 | 名 | 载荷 |
|---|---|---|
| 0 | Binary | `typeSchema.DecodeBinary(reader)`（字节数由类型定） |
| 1 | FromString | DataTable 字符串下标（int32）→ `typeSchema.TypeConverter(str)` |
| 2 | Canonical | DataTable 字符串下标 → `typeSchema.FindCanonicalInstance(name)` |

所以「有多少种常量」**不是**一张 tag 开关表——`u16 typeImportIndex` 指到一个 `TypeSchema`，
由它的 `DecodeBinary` 决定二进制长度。Zune 常见原语（`*Schema.DecodeBinary`）：
Boolean 1B、Byte 1B、Int32 4B、Int64 8B、Single 4B、Double 8B、String(`ReadString`)、
Color 4B ARGB u32、TimeSpan/DateTime 8B、Vector2 8B、Vector3 12B、Vector4 16B、
Size/Point 8B、Inset 16B、ItemAlignment 2B(两枚 1B enum)、Rotation(Vector3+float)…

`DepersistConstantsTable()`：
```
ushort constantCount = ReadUInt16();  if (<=0) return;
非 fixed-memory 路径:  跳过 (count+1)*4 字节偏移表, 然后逐条 DepersistConstant → 值直接进 runtimeList
fixed-memory 路径:   size = ReadUInt32(CurrentOffset + count*4);
                     ByteCodeReader over [CurrentAddress, size)  // 偏移相对 CurrentAddress
                     Get(index): CurrentOffset = index*4; off = ReadUInt32(); 再解一条
```
`DepersistConstant(reader)` = `u16 typeImportIndex; u8 mode;` + payload（同上表）。

### B. WP10 10586 的位置 + 布局（实测）

**位置：Datatable 文件尾部**（blob 的头部 `uri != NULL` 表示它用共享 DataTable；常量也在共享对象里——
这正对应 Zune 把 `MarkupConstantsTable` 挂在 `MarkupBinaryDataTable` 上）。

- 头：`u16 count` → `count>=8` 时是一张真表；随后 `(count+1) × u32 offsets`
  （**相对 offsets 数组起点**的字节偏移，`offsets[0] == 4*(count+1)` 恒成立，off[count] = 表尾）
  → 与 Zune fixed-memory 分支完全同形（那边 `Get(index)` 也是 `index*4` 取 u32 相对偏移）。
- 记录 i = `[offsets[i], offsets[i+1])`：`u16 typeIndex` | `u8 mode`(0/1/2，同 Zune 序号) | payload。
  记录总长 = `offsets[i+1]-offsets[i]` = 3 + payload；**不用猜 payload 长度，偏移表直接给**。
- `mode` 分布（startmenu）：Binary 887 / FromString 472 / Canonical 5。
- 8 张表（`uix_consts.find_constants_table` 按形状扫，`table_for_datatable/table_for_blob` 按目录找 datatable）：

| 模块 | datatable | table off | count | modes(B/F/C) | 最大 op37 下标 |
|---|---|---|---:|---|---:|
| startmenu | uib_47.bin | 0x8fa2 | 1364 | 887/472/5 | 1362 |
| ShellChrome | sysui/blobs/ShellChrome/uib_104.bin | 0x126bc | 1888 | 791/1091/6 | 1887 |
| uixmobile | uib_49.bin | 0x11408 | 1197 | 516/676/5 | 1196 |
| PhoneShellUI | uib_23.bin | 0x4f0c | 593 | 245/344/4 | 592 |
| ShellFrameRes | uib_01.bin | 0x14e | 453 | 452/1/0 | 0（只 1 次 op37）|
| ShellControls | uib_20.bin | 0x33f4 | 431 | 279/148/4 | 430 |
| PhoneShellUIRes | uib_01.bin | 0x14e | 262 | 261/1/0 | 0 |
| uixmobileres | uib_01.bin | 0x14e | 77 | 76/1/0 | 0 |

- **`count ≈ 最大 op37 下标 + 1`**：5 个有代码的模块里 4 个是恰好 `max+1`（1887/1888、1196/1197、
  592/593、430/431），startmenu 差 1（1362/1364，两条没用上）→ 表就是 op37 的那张。
- **`typeIndex` 值域 = 该模块 typeImports 的 count**：startmenu 用到的 max type=475 (<478)，
  ShellChrome 975/978、uixmobile 814/835、PhoneShellUI 284/299、ShellControls 227/233。
- 4 个 `*Res`（资源）datatable 的常量几乎全是 4B int（资源 id：`0x2713`、`0x1f40`…），
  外加 1 条 FromString `'ShellFrameRes.dll'` 之类 —— 顺手印证 mode=1 是字符串下标。

### C. `typeIndex` 不能当「类型名」用 → 改用 payload 形状 + op32 交叉验证 定 kind

跟上一节（四轮）说的一致：`op32 opHost` 的 u16 是另一张「内建类型」空间；
**常量表的 `typeIndex` 和它一模一样**（同一值域，且 LogicalNot 的 host=4 ⇔ 常量的 4 号是 1 字节 bool …）。
那张「内建类型表」的名字在 WP10 里读不出来（478 条 TypeImports 里 4=`ClearButton`、16=`EnterpriseManaged`、
21=`GetBackgroundColor`、45=`private_Click` —— 是数据字段名，不是类型名；它们和 uib 的 symbol 块名同源）。
所以 kind 由 **payload 形状**判（`uix_consts.infer_kind`，按 `typeIndex` 缓存）：

| payload | kind | 例（startmenu） |
|---|---|---|
| 1B | `bool`（值只在 {0,1}）/ `u8` | type 4：True/False；type 116：0/1/3 |
| 2B | `u8x2` | type 193 (ItemAlignment 双枚举: (1,1),(1,3),(2,2)…) |
| 4B | `f32` / `color`(ARGB) / `i32` | 16→f32；7→color(#33000000…)；21→i32(0/1/2/100/50000/-1) |
| 8B | `f64` / `f32x2` / `i32x2` / `i64` | 15/23/70/197→f32x2；ShellChrome 357→f64(0.45,100.0) |
| 12B | `f32x3` / `u32+f32x2` / `i32x3` | 32→f32x3；238→(u32,f32,f32)（`0xc04` + 1.0/0.0…） |
| 16B | `f32x4` / `i32x4` | 22→f32x4；PhoneShellUI 26→(2,2,2,2)；ShellControls 185→(10,10,10,10) |
| 17B | `f32x4+u8` | type 169（4×f32 + 1 字节） |
| 20B | `u32+f32x4` | —（变长 type 的 4 浮点那档） |
| 变长（同 code 多长度） | `var` = `u32 + k×f32`，k=(len-4)/4 | 161（22 条, k=0/1/2/4）、ShellChrome 155、uixmobile 522、PhoneShellUI 100、ShellControls 131 |

`color` 的判据：`u==0 或 u>=0x01000000`（小整数不会落进来）；每模块恰好一个 color code。
**op32 交叉验证（全对上）**：LogicalAnd/Or/Not 的 host 恒是「1 字节 bool 那个 code」；
MathAdd/Subtract/Multiply/Divide 的 host 是 f32/i32/str/f32x4 的 code；
Relational* 的 host 是 i32/f32/str/bool/color 的 code —— 5 个模块、上万条 op32 全对上，
说明「payload 形状 -> kind」这套判法方向正确（也顺带证明常量的 typeIndex 与 op32 的 host 同一张表）。

### D. 验证

- **uib_36（CellRectangle）**：`PushConstant 333/398` → `0` / `1`（i32）；57/62 → `True`/`False`（bool）。
  4 条 `PropertyInitialize` 得 **Left=0, Top=0, Right=1, Bottom=1**（`CellRectangle`，type 65）——
  即网格里的单位矩形（uib_01 里 CellRectangle 的符号表也是 Left/Top/Right/Bottom）。
  ⚠ 不是 0/0/100/100；同模块 ShellChrome 的 CellRectangle 用的是 1,3,8,9,15,18,96,105 这类整数 →
  CellRectangle 是**整数格坐标**（不是百分比）。
- **uib_00（APPLICATIONSPAGE）**：152 个 distinct 常量（363 次 op37）解出 1.0/2.0/0.5/0.4/16/1.5、
  `#33000000`(color)、(0,1)/(1,1)/(0,0,0,1)(f32x2/f32x4)、100/50000/-1(i32)、
  `'Root'`、`'VerticalFlow'`、`'SearchBarUI'`、`'SearchBar'`、`'List'`、`'ApplicationList'`、
  `'PageState'`、`'RecentlyInstalledHeader'`、`'ClearAllButton'`、`'Dock'`、`'Anchor'`、
  `'glyphs://Segoe MDL2 Assets,12px!E70D'`、`'{0}{1}{2}'`、`'||'`、`' '`、`''` …
  全是**控件/符号名**（跟 symbol 块、控件树名字对得上），不是本地化文本。
- ⚠ 「Applications 标题」**不是**常量：`DataTable #26 = 'Applications'` 不在任何常量里
  （全 startmenu 常量池里带 'Applications' 的 FromString 只有 #1292 `'ApplicationsPage'`，
  被 uib_10 用；uib_00 没用）。标题应是运行时资源/符号名，不是 constant。
- 全量：8 张表 6265 条常量 **0 条解码错误**；5 个有代码模块的 op37 下标全部 < count（已进 selftest）。

### E. 工具 / 跑法

新文件 **`uix_consts.py`**：
```
uix_consts.get_constant(333)                  # 默认 startmenu -> 0
t = uix_consts.table_for_blob('startmenu/uib_00.bin')   # 按目录找同模块 datatable 的表
t.count; t.raw(i) -> (typeIndex, mode, payload); t.kind(i); t.get(i); t.describe(i)
t.kind_of_type(16) -> 'f32'
python3 uix_consts.py startmenu/uib_47.bin 333 398 57   # 打印指定下标
python3 uix_consts.py startmenu/uib_47.bin              # 摘要（modes/kinds/前 10 条）
python3 uix_consts.py --selftest                        # 15/15
```
`uix_vm.py` 的改动（最小侵入、try/except 兜住，别人改也不会崩）：
- `VM.__init__(..., consts=None)` + `VM.cval(i)`；`fmt` 里 `const=#N` 后接 ` = <值> (<kind>)`。
- `load()` 里 `import uix_consts; consts = uix_consts.table_for_blob(path)`（失败 -> None）。
- 复核：`python3 uix_vm.py --selftest` → **48 ok, 0 fail**；`--summary` 照旧。

### F. 还没定 / 坑
- **typeIndex 的名字**（= op32 的「内建类型表」）：读不出真实类型名（4 号在 TypeImports 里叫 `ClearButton`）。
  kind 是**形状启发式**（`f32` vs `i32`、`f64` vs `f32x2`、`color` vs `i32` 都靠「像不像 float / 像不像 ARGB /
  全小整数」），不是从 WP loader 反编译确认的；有 op32 的旁证但没直接证据。
- `var`（161 等）里的 **u32 字段**语义没定（值 1/2/3/7/8；7 带 4 个 f32、1/2/3 带 1 个、8 带 2 个）。
- `u32+f32x2`（238）和 `f32x4+u8`（169）的字段语义没定（像某个 data type 的 DecodeBinary）。
- uixn 字符串里有 `ConstantsFlavor` / `ConstantsValueSet` / `ValidateConstantsTable_FlavoredValue`，
  WP 编译器侧还有「flavor / 值集」概念；这 8 张表里**没看到** flavor 字段（表内无）。
- 非 startmenu 模块没逐条 trace（只做了 count vs max op37、kind 分布、op32 host 对账）。

---

## 对象图（控件树）：`uix_tree.py` → `trees/<name>.json`（2026-12-18 晚）

新增 `uix_tree.py`（+ 4 个输出 `trees/STARTPAGE.json` / `APPLICATIONSPAGE.json` /
`GRIDCELL.json` / `TILETEMPLATEDEFAULT.json`）。它在 `uix_vm.py` 的 tracer 上换了值模型，
把对象区**真跑**一遍并导出对象图：

```
python3 uix_tree.py --core          # 4 个核心 blob
python3 uix_tree.py startmenu/uib_31.bin
```

输出：`{"schema":"uix-tree/1","name":..,"roots":[..],"classes":[...],"nodes":{...},"meta":{...}}`，
每个 node = `{"type": "<TypeImports 名>", "typeIndex": N, "props": {属性名: 值|"n3"|[...]}}`。

### 这次换掉/新增的语义（相对 uix_vm 的 tracer）
- `PushConstant` → `uix_consts` 的**真值**（i32/f32/bool/str/Color…）。
- `PropertyGet` / `PropertyGetPeek` → 从对象身上**真取**已存属性（以前只给 `unk`）。
- `Operation` → 数值/布尔**真算**（`Right−Left`、`Bottom−Top`、`a<b` 等，未知操作数才降级 `?`）。
- `PropertyListAdd` / `PropertyDictionaryAdd` → 真的 append/塞字典（Children/Animations/…）。
- `PropertyInitialize`/`PropertyAssign` → 按 case 0x0c / 0x10 的 pop 次数（**16 弹 2 个**）落属性。
- `PushThis` → `this` 节点（= 该 blob 的 class 实例）。
- **每个「脚本段」的栈底 = this**（Zune `Interpreter.Run` 一进来就 `stack.Push(instance)`）——
  这条没写就要错过 `PropertyInitialize(Content)` 的 parent（当时栈上只有 value）。
- 执行顺序：把对象区按 **ReturnValue/ReturnVoid 切段**、以「段首」为种子做块级 DFS
  （条件未知的分支两边都排），比原来「按 pc 扫」更贴控制流且不会从半截指令起跑。

### 结果（4 个核心 blob）
| blob | insns | nodes | roots | this.Content 个数 | 最大的子树 |
|---|---|---|---|---|---|
| STARTPAGE | 2779 | 93 | 58 | 7 | 7 |
| APPLICATIONSPAGE | 3777 | 145 | 61 | 8 | 55 |
| GRIDCELL | 2835 | 128 | 76 | 2 | 13 |
| TILETEMPLATEDEFAULT | 311 | 9 | 2 | 1 | 7 |
- TILETEMPLATEDEFAULT 最干净（一个 class）：
  `this → [Content] → GroupHeader("Root") → {HighContrastBorder, BackgroundGraphic → {Badge(BadgeCountOrGlyph), …}}`，
  还能看到 `Name=`、`Layout="Dock"`、`Alignment=[3,3]`、`Style→RecentlyAlpha` 这种真属性值。
- APPLICATIONSPAGE 的主子树 55 个节点：
  `this.Content → downloadState("RecentlyInstalledListHelper") → {SearchBarUI("ListHelperAdapter"), List("ListHelper"), …}`，
  下面还有 `List("UninstallMessageBox") / ChevronButton("JumpListHelper") / GroupHeader("FilterListHelper")` 等。
  → **能看出控件树**（容器 / Children / Name / Style / 模型对象 / Animation keyframe 都在）。
- 一个 blob 通常有多个 class（`classes` 字段 = `uix_sections` 的 typeRefs）：
  STARTPAGE 12 个、APPLICATIONSPAGE 22 个、GRIDCELL 6 个、TILETEMPLATEDEFAULT 1 个。
  所以 `this.Content` 是 **list**（每个 class 的 initializeContent 各写一次）——
  现在的 `this` 是**所有 class 共用的**（没有 class 边界表）。

### 仍然缺的（所以叫「近似树」）
1. **class 边界 / export 入口偏移表**没解：一个 blob 里 N 个 class 的代码是首尾相接的，
   现在所有段共用同一个 `this`（`this.Content` 攒成 list）。所以**多个 class 的内容会混**，
   没法说「这块是 StartPage 的、那块是 GridCell 的」。
2. **symbol（class 级局部变量）没有挂回 class**：很多对象是通过 `WriteSymbol` 存在符号表里的
   （`PageState`、`GridHelper`、`UIPeer`…），只被别的对象引用/被其它段引用 → 它们成了 roots
   （STARTPAGE 58 / APPLICATIONSPAGE 61 个 root 里大部分是这种「locals」）。
3. **静态属性 / 方法返回值 / IsCheck / As 仍是 `?`**（没类型系统）；所以 `Style=?static.ThresholdBody`、
   `Content=?call.Width` 这种只能留 `?`。
4. **TypeImports 的 UIXGlobal 行名字可疑**：`downloadState` / `moving` / `GetTitle` / `Enabled` /
   `GetBackgroundColor` / `Invoke_Invoke` / `RecentlyAlpha`… 看着像**成员名**而不是 type 名
   （res:// 来源的 `Label`/`ClearButton`/`List`/`Grid` 都对）。-> type 名一半可信，
   形状/属性/Children 是对的。
5. 分支条件多为 `?`（常量算得出的才有值），所以「哪些分支会真跑」还是**近似**；
   目前唯一确定的策略：`JumpIfFalse` 等取 fall-through，未知分支两边都排进 DFS。

---

## 对象树可视化网页 `tree_view.py`（2026-12-18；`--all` 全量版）

`python3 tree_view.py --all` → `tree_view/<NAME>.html` + `tree_view/index.html`。
把 `trees/*.json`（uix-tree/1）变成**单文件 standalone HTML**：数据内联、无 fetch、无外部资源，
`file://` 双击就能开。**全量已生成：200 个树页 + index = 201 个文件 / 4,804,347 B（≈4.80 MB）。**

| | |
|---|---:|
| 树页 | 200（ShellChrome.dll 104 · startmenu.dll 47 · uixmobile.dll 49） |
| index.html | 43,323 B（可搜索 / 可排序 / 按 dll 或节点数桶归组） |
| 全部文件 | 201 个 / 4.80 MB（`tree_view/`） |
| 节点总数 | 9,026（= 各树 nodes 之和） |
| 单页大小 | 15,535 B（`SPEECHUX`）… 141,559 B（`ANIMATIONS`，727 节点）；`STYLES__uixmobile` 96,581、`LIST` 82,169、`TILETEMPLATEGAMES` 50,133 |
| 每节点 pc | 200/200 页 `hasPc=true`（uix_tree 重跑拿到的构造 pc） |

**index.html（全量导航）**
- **搜索**：名字 / 文件名 / dll / source（例：搜 `startpage` → 1 / 200 个树 · 93 节点）
- **排序**：下拉 name / nodes / roots / classes / insns / steps / dll + 升序/降序按钮；**表头也可点**排序（再点反向）
- **归组**：`按 dll 归组`（3 组，组头带「N 个 · X 节点」）/ `按节点数桶归组`
  （0 · 1-9 · 10-49 · 50-99 · 100-249 · 250-499 · 500+）/ `不分组`
- 顶部实时计数 `N / 200 个树 · X 个节点（当前筛选）`
- 重名树（`CONTROLS` 等 9 个）→ 链接名带后缀 `CONTROLS__uixmobile`，`name` 列仍写 CONTROLS，`dll` 列区分

页面结构：
- **顶栏**：name · nodes · roots · classes · source · meta(insns/steps/warnCount) · blob(dll#idx)，
  外加一条黄条说明「**这是逆向来的对象树（近似）**」（块扫描 / 分支 UNK / 无类型系统 / 多 class 共用 `this`）。
- **左**：可折叠树（节点显示 `nX` + type + 子节点数；`▸` 展开）。工具条：搜索框 + 展开/折叠/只展开 roots。
- **搜索**：按 type / **属性名** / 属性值 / 节点 id 过滤；显示「N 个匹配（匹配 + 它们的祖先）」，
  命中的节点自动展开，命中列表可点。
- **右**：节点详情 —— `type`、typeIndex、**构造 pc**、props 表（名=值，≥110 字符截断、title 有全文）、
  Children 表（每条 = `prop → 子节点`，可点）、**被引用**（谁在哪个 prop 里指它）、路径面包屑；
  以及「这个 type 在 bytecode 里被构造的 pc 列表」。
- 「子节点」= props 里**值恰好是节点 id** 的项（`Children` / `Content` / `Source` / `Keyframes` / `Model` … 都算，
  与 props 顺序一致）；能区分 root（`rootInfo.subtree` 也在数据里）与「非 root 可达」的孤儿。
- 这是 **DAG 不是树**：有节点被多个父节点引用（STARTPAGE 4 个、GRIDCELL 1 个）。
  第二次出现只画一行占位 `↗ nX (重复引用，已见上方)`（回环标 `↺ (cycle)`），不重复展开；完整引用面看右栏「被引用」。

两处**额外增强**（`tree_view.py` 里，都是 try/except 可降级的）：
1. **每节点 pc** —— 重跑 `uix_tree.build_tree(source)`（同源同种子，只有 `doc['nodes']` 与
   `trees/*.json` 完全一致才用），`tvm.nodes[i-1].pc` → 节点 `n{i}` 的**构造 pc**（相对 objectStart）。
   四个树都拿到了（`hasPc=true`）。实测 STARTPAGE n12(TileGrid) pc=866。
2. **type→pc**（`typePc`）—— 从 `blobj/*.json` 按 `relpath == source` 找同源 blob，取 `constructs` 的
   `(pc, name)` 聚合：STARTPAGE 38 个 type、APPLICATIONSPAGE 47、GRIDCELL 31、TILETEMPLATEDEFAULT 6
   有「在 bytecode 哪几个 pc 被构造过」。blobj 摘要（insns/steps/counts）也带进页面。

其它：
- `python3 tree_view.py` 默认只出 4 个核心树（`CORE`）；`--all` = trees/ 全部；`python3 tree_view.py trees/X.json`
  只生成一个（单文件模式不写 index）；`--no-pc` / `--no-blobj` 跳过两项增强。
- 校验：headless Chrome `--dump-dom` 四个页面都渲染成功（无 JS 错）；搜索 `tilegrid` → STARTPAGE
  命中 1 个、树里剩 2 行（命中 n12 + 祖先 n1）；搜索 `children`（属性名）→ 命中 5/17/4/3。
  全展开 STARTPAGE 93 个节点 + 4 条重复引用占位 = 97 行；GRIDCELL 128+1；APPLICATIONSPAGE 145 + 孤儿组；
  TILETEMPLATEDEFAULT 9/9。
- 没有引入任何 JS 库；CSS/JS/DATA 全部内联在 HTML 里（约 14KB 模板 + 树 JSON）。

---

## 对象树铺开 + class 入口偏移表的线索（2026-12-18 晚 2）

### B. `uix_tree.py --batch` → `trees/` 113 个 blob（结构铺满）
- **startmenu 47**、**ShellChrome 19**（ACTIONCENTER* / DEVICELOCK* / STATUSTRAY* / LOCKAPP / STARTPAGE 相关）、
  **uixmobile 47**，一共 113 个 `trees/<NAME>.json`，0 失败。
- **按模块取表**（以前只认 startmenu）：
  - `uix_sections.parse_datatable_file` 对**别的模块的 datatable 也能解 typeImports**
    （ShellChrome 978 条 / uixmobile 835 / ShellControls 233 / PhoneShellUI 299）。
  - **member 表地址每个模块不一样**（startmenu 在 0x48A8， ShellChrome 在 39400， uixmobile 在 37284）→
    `uix_tree._find_member_table()` 扫描：`u32 count` + count×`(u16 typeIdx,u32 nameIdx)`，
    要求所有 typeIdx < ntypes 且 **max(typeIdx)==ntypes-1**，取第一个命中。
    命中后 `members[i].name` / `typeIndex` 就是该模块自己的（ShellChrome 3116 条 / uixmobile 3187 条）。
  - symbol 块：`parse_uib(path, datatable=模块dt)`；
  - 常量：`uix_consts.table_for_blob(path)`（自动找同目录 datatable）。
  - `classes`（typeRefs）现在也按模块 dt 解 → BUTTON 12 个 class：TiltBase/…/ButtonBase/…；CHECKBOX 4 个；
    STARTPAGE 12 个。
- 撞名（跨 dll 同名）沿用约定：`trees/<NAME>__<dllstem>.json`（例：STYLES__uixmobile.json、
  CONTROLS__uixmobile.json、FRAME__uixmobile.json）。

### A. class 边界 / 入口偏移表：找到「记录」形状了（还没有批量解析）
在 pre-object 区（sectionsEnd..objectStart）里追到了 Zune `PersistTypeExportDefinitions` 的那种记录：

```
... <4B 类型哈希 = typeRefs[i].val> ...  ff ff ff ff | u32 A | u32 B | 4a 对齐 | 00 00 00 00 | u32 n | n×u32
```
- **B = initializeContent 段的起点**（验证过）：
  - uib_31: `(-1, 1032, 854)` → 854 正是 `ConstructObject #51 GroupHeader "Root"` 那段（trace 里 854 起）。
  - uib_10: `(1613)` 的 866 = `ConstructObject #423 TileGrid` 段；`(1985)` 的 1229 = `ConstructObject #445 ApplicationsPage` 段。
  - 记录前面的 4B 哈希 == `typeRefs[i].val`：uib_31 的 `0x1eca3c79`=TemplateDefault；
    uib_10 那两条都是 `0xe5044747` = **HidingPanoramaPane**（所以能用哈希把记录对回 class 名）。
- **A** = 另一个 init 段（疑似 initializeLocalsInput）；`-1` = 该 class 的 initializeProperties 没有。
- 记录后面跟着 `4a` 对齐 + `u32 0` + `u32 n` + **n 个 block 起点**（uib_31 n=7：262,268,278,311,346,450,474；
  uib_10 记录 1613 n=8）→ 对应 Zune 的 InitialEvaluateOffsets / FinalEvaluateOffsets / RefreshGroupOffsets。
- uib_31 另有 `u32 11` + 11 个偏移（524..731，正是 `NEW51→LookupSymbol→Listen→ReturnVoid` 的 listener 段）。
- **卡在哪**：uib_10 12 个 class 里只扫到 2 条带 `-1` 的记录（数组噪声太大，`u32,u32,u32` 全是
  block 起点时会狂命中）。需要「记录头」判据（Zune 是 `u16 TypeDepth` [+ `u16 base`] 打头，
  但 WP 这几条记录前的字节还没对上）才能 12 条全解出来 → 解出来后 `trees/` 就能按 class 分组、
  不用 `this` 共用了。

---

## 系统界面对象树：ShellChrome 补全到 104/104（uix_tree，2026-12-18 晚 3）

- 用 `uix_tree.build_tree(relpath, NAME)`（按模块取表的新版）给 **ShellChrome 补了 87 个 blob 的树**
  （之前 batch 有 17 个），`trees/` 现在 **200 个 json**：
  **startmenu 47 + uixmobile 49 + ShellChrome 104**（三个模块的非 datatable blob 全覆盖），
  共 **9026 个节点**（startmenu 2192 / uixmobile 3230 / ShellChrome 3604）；`warnCount` 全 0。
- lead 点的优先级（节点数/根数）：
  - ShellChrome：`ACTIONCENTERFLYOUTPANEL` uib_01 32/11、`ACTIONCENTERHOST` uib_02 25/19、
    `STATUSTRAY` uib_46 4/2、`STATUSTRAYITEM` uib_47 15/12、`SYSTEMTRAY` uib_72 28/11、
    `SYSTEMTRAYCOMPONENT` uib_70 1/1、`SYSTEMTRAYOVERLAYHOST` uib_71 13/5、`SYSTEMTRAYICON` uib_73 48/21、
    `SYSTEMTRAYCLOCK` uib_74 37/20、`DEVICELOCK` uib_19 83/41、`LOCKAPP` uib_36 15/7、`UNLOCK` uib_87 12/8、
    `TASKSWITCHER` uib_83 182/93、`SIP` uib_63 164/63、`QUICKACTIONCENTERVIEW` uib_97 20/14
  - uixmobile：`LIST` uib_17 362/211、`LABEL` uib_14 32/17、`PAGE` uib_22 165/112、`PANORAMA` uib_21 166/101
    （这四个在 batch 那轮已有，没重写）。
- ⚠️ 对名字：lead 说的「STATUSTRAY (uib_72)」里 uib_72 实际是 **`SYSTEMTRAY.UIX`**；`STATUSTRAY.UIX` 是
  **uib_46**（4 节点，很小）。两个都出了树，别混。
- 撞名（cross-dll）按既有约定写成 `trees/<NAME>__ShellChrome.json`：
  APPLICATIONBAR、CONTROLS、DATA、FRAME、MAIN、PERSONAHOST、STYLES（这 7 个 `trees/<NAME>.json` 是别的 dll 的）。
- 漏/局限（每棵树 `meta.note` 里还是原话）：block-sweep 近似（入口偏移表仍未解）、
  `this.Content` 把各 class 的 initializeContent 合成一个 list、roots 很多
  （TASKSWITCHER 93 roots / SIP 63 / PAGE 112 / LIST 211 …）→ 多段没连起来；
  看结构可以，不能当精确控件树。大块：ANIMATIONS 727 节点、STYLES__uixmobile 396、LIST 362、
  TASKSWITCHER 182、STYLES(startmenu) 180、PANORAMA 166、SIP 164。

---

## 五轮：class 边界 / export 入口偏移表 —— 死磕后的新线索（2026-12 补）

### 0. 从写侧（Zune）看到的两个硬事实
- `MarkupEncoder.EncodeClass`（UIX/Microsoft/Iris/Markup/MarkupEncoder.cs:52-105）：**每个 class 连续写**
  `actions → listener refresh → methods → InitializeProperties(ReturnVoid) → InitializeContent(ReturnVoid) → InitializeLocalsInput…(ReturnVoid)`，
  接着下一个 class。→ 一个 class 的代码块就是「一段连续以 ReturnVoid 收尾」的 run，**顺序 = exportTable 顺序**。
- `MarkupTypeSchema.EncodeScriptOffsetAsId(off) => off | _typeDepth << 27`（MarkupTypeSchema.cs:377）；
  `_typeDepth` = 叠层深度（根类 1，派生 = base.depth+1，行 111/116）。
  这把「脚本 id」标到两处：`MethodExport.SetCodeOffset(...)`（MarkupEncoder.cs:746）、
  `ListenerEncodeMode.ScriptId/RefreshId`。

### 1. 于是去 WP10 文件里找 `off | depth<<27`：**有！**（量很大）
- 把 `v>>27∈[1,15] && v&0x7ffffff < objLen` 的 u32 全扫一遍：
  · uib_00: 130 个（0x310..0x3cb 为主），**用 `ff ff ff ff`(=-1) 分隔成 7 组**（组长 1,17,2,9,8,1,2）；
    `0x310: 46 03 00 08 | ff ff ff ff | 94 02 00 08 | 92 04 00 08 | …`（= 838 | (1<<27)）
  · uib_36: 两组大表（0x43a..0x580 与 0x82c..0x8f0），各 ~25–26 条，值 0..168
  · uib_01: 6 个，全在 block C 尾巴：`0x295: 6c 00 00 08`(108)、`0x298: 08 00 00 08`(8)、
    `0x2a4: 82 00 00 08`(130)、`0x2b4`、`0x2bc`（重复）。
- **`-1` 分组的组数 ≠ class 数**（uib_00: 44 组 vs 22 class；uib_01: 3 vs 3；uib_36: 36 vs 1）
  → 这些更像「evaluate/listener refresh 的 offset 数组」，不是 class 表。

### 2. 但它们**不是**「对象区字节偏移」
- uib_00 的 130 个 v，落在 uix_disasm 指令边界上的只有 **43/130 ≈ 28%**（= 随机命中率）；
  · `v±1..±4` 都试：无系统偏差（34/47/27/30/43/38/32/41/44）；
  · 全局平移 s=0..600 扫：最好 49/130（s=46）→ 不是同一坐标系；
  · uib_01 的 108 / 130 也都不在边界上（边界是 …,102,109,112,115,122,125,128；108=109-1，130=len+1）。
- 结论：`v` 可能是「编译器中间缓冲区里的 offset / script id」，或 WP 的深度位另有所指；
  **这条还不能当 class 边界用**。

### 3. 其它还试过、都不成立的（负结果，别再重复）
- uib_01 的 chunk 起点 `[0,27,54,65,76]`（按 ReturnVoid/ReturnValue 切；真实有 **5 段**不是 3）与 `129`：
  在 uib_01 里以 `u16/u32` 原始、`×2/×4`、`+1`、补数（129-v）、绝对地址（+722）、
  `0x80000000|v`、`0x08000000|v`、`depth<<27|v`（同 depth）做序列搜索 → **0 命中**（连两个连续值的 pair 都没有）。
- uib_36 的 28 段同理。
- `typeRefs[i]` 的 `u16 tag`（uib_01 三条都 0x0102）与 `u32 val`（0x938f11b0 …）都不像 offset（val≈hash）。
- 「typeDepth」也没有：若把 tag 当 typeDepth = 258 不合 Zune（u16 但 ≤ 少量层数）。

### 4. 顺带发现的 per-export 块内部（uib_01 block C，0x1d4..0x2d2）
```
0x1d4  04 00 00 00            n=4
0x1d8  4×(u16 idx, u16 origin=1)      (0,1)(1,1)(2,1)(3,1)
0x1e8  18 00 00 00 (=24=6*4)  + 4×6B (u32 nameIdx, u16 0x0100) → Left,Top,Right,Bottom
0x204  30 00 00 00 (=48)      ┐ 0x208: 04 00 00 00 (=4) + 4×11B
0x238  04 00 00 00 + 4×u32    │   11B = name,01,15 00,k,01 00 ; k=0..3
0x24c  04 00 (u16) + 4×15B    │   15B = 11B + 一个 u32 0（插在 01 后）
0x28e  02 00 ... : 2×15B     ← 名字是 dd/de = **Width / Height**（block A 的符号！）
       + 0x0800006c / 0x08000082（= 上面那些 script id）
0x2b0  02 00 00 00 + 2×(id, 0x7fffffff)  → 像 [start, INT_MAX] 的区间表
```
- 即：block C 的尾巴引用了 **Width/Height**（block A 的符号名），并且每条带一个 `0x080000xx` 的 script id
  （108、130）→ 很像「**计算属性/求值器**：Width↔108、Height↔130」；而 uib_01 里算 Width 的正是 c2(54..64)、
  Height 是 c3(65..75) → **这两个 id 不对应它们的 pc**（见 §2）。
- 注意 `15 00`(=21) 在 11B/15B 记录里反复出现，和 op32 host 一样，属「内建类型索引空间」（见四轮 §B）。

### 5. 下一步建议
- 去看 uixn 里读 export definition 的那个读函数（对应 Zune DepersistTypeExportDefinitions），
  确认 WP 是否把 init*Offset 换成了 depth-tagged id；若确实是它，就能用 `v>>27` 当 class 深度、
  用 `v&0x7ffffff` 当「某种 offset」。
- 现成的 class 边界只能靠**符号块 + chunk 顺序**的启发式（uix_vm 现行）：
  uib_01 判为 c0→blockA(Width/Height), c1→blockB(X/Y), c2..c4→blockC(Left/Top/Right/Bottom)，
  与 typeRefs 顺序一致；Block C 尾巴出现 Width/Height 说明「跨 block 引用」仍可能，别当强断言。

## 对象树 → 嵌套盒子网页：`uix_render.py` → `render/<NAME>.html`（2026-12-18 晚）

`uix_render.py` 读 `trees/*.json`（uix-tree/1），出**单文件 standalone HTML**
（数据内联在 `<script type="application/json">`，无 fetch / 无 CDN，file:// 双击可看），
黑底 WP 风格（#000 / 白字 / 方角），把对象树画成**嵌套盒子**：

```
python3 uix_render.py            # 核心 4 棵：TILETEMPLATEDEFAULT → STARTPAGE → APPLICATIONSPAGE → GRIDCELL
python3 uix_render.py --all      # trees/ 里全部（现在 200+ 棵）
python3 uix_render.py trees/X.json
```

产物 `uix/render/`：`TILETEMPLATEDEFAULT.html` / `STARTPAGE.html` / `APPLICATIONSPAGE.html` /
`GRIDCELL.html` + `index.html`（导航表）。默认只出 4 棵，别的树用 `--all`（同名文件会撞名 →
回落用文件名 stem：`CONTROLS__uixmobile`）。

### 怎么画的
- **节点 = 盒子**：左边 3px **类型色条**（规则表在 `TYPE_RULES`：Grid/Tile 蓝、Cell 青、List 天蓝、
  GroupHeader 紫、Label/Text 绿、Image/Graphic/Badge 黄、Button/Invoke/Click 橙、Style/Anim 洋红、
  State/Model/Helper 灰蓝、`this:` 白；没命中的按名字 hash 落一个色）。头部 = 类型名 + `Name`
  （引号）+ `#typeIndex` + 子节点数 + 节点 id。
- **子盒**：凡是「值是节点 id 数组」的属性（`Children` / `Content` / `Keyframes` / `Source` / `Input`）
  都变成子盒，缩进 + 父色竖导轨（`.kids{border-left:2px …}`），非 `Children` 的边标 `CONTENT ↓` 这种 via 标签。
- **单值引用**（`Style → n9`、`Layout → n6`、`Margins → n17`…）画成蓝 chip，点它跳转 + 闪一下。
  如果那个对象**只**被引用、不在 roots 里，就把它挂到引用者下面（`STYLE ⇒` 虚线框）——
  TILETEMPLATEDEFAULT 的 `Invoke_Invoke "ShortNameText"` → `Style ⇒ RecentlyAlpha n9`
  就这么出来的（`analyze()` 的 attached：roots+child 闭包之外，再按「文档序里第一个引用者」补挂）。
- **属性 chip**：标量属性全部列出，`KEY_PROPS`（Width/Height/Layout/LayoutInput/Alignment/Margins/
  Padding/MinimumSize/MaximumSize/Style/Orientation/Visible/AutomationId/Source/Value/Type/FontSize/
  FontFace/Time/Interpolation/Key）排前面；`?…` 开头的值（`?static.FontFaceNormal`、`?sym#3`）灰斜体 =
  未知。>8 个属性收成「＋N 属性」，点开。
- **交互**：点头部折叠（▾/▸）；工具栏「展开全部 / 折叠全部 / 折叠到 2 层」；搜索框过滤
  （type / 属性名=值 / 节点 id，命中链路上祖先自动展开并标 `.anc`）；图例（类型→颜色×计数，
  >12 个类型收成「＋N 类型」）；`#expand` 打开即全展开。
- 共享/成环的节点：第一次出现正常画，之后再出现画成 `↗ GroupHeader n5（同上，点击跳转）`；
  回边画成 `↻ 引用回自身 nX`（APPLICATIONSPAGE 的 n101 是 `MaximumSize → n101` 自引用、
  不在 roots 也不被引用 → 落到末尾的 unattached 段）。

### 看到的（4 棵）
- **TILETEMPLATEDEFAULT**（9 节点 / 2 roots）：`this: TILETEMPLATEDEFAULT` →`Content`→
  `GroupHeader "Root"` →{`HighContrastBorder`(StretchingPolicy=1), `BackgroundGraphic`(Layout=Dock,
  HorizontalAlignment=1)→{`BadgeCountOrGlyph "Badge"`(Alignment=[3,3], LayoutInput=Right,
  AutomationId=NotificationIndicator), `downloadState "ShortNameTextPanel"`(Alignment=[1,3],
  LayoutInput=Client)→ `Invoke_Invoke "ShortNameText"`(BoundsType=7, Style→n9)→
  `RecentlyAlpha`(FontFace/FontSize)}}；另一个 root `moving`(#54) 是裸对象。
- **STARTPAGE**（93/58）：`this: STARTPAGE` Content 下挂 `GroupHeaderDivider` / `TileGrid`
  ("CollapseFolderRequested/InKidZone") / `ApplicationsPage`("AccessibleName") / `downloadState`→
  `PanoramaNavigation` / `GroupHeader "StaticBackgroundGraphic"`(Alignment=[1,1], Margins=[0,0,0,-9999])
  …；越往下节点越像「属性对象」（`ScrollerPadding`、`ScrollBarVisibility`、`Styles`）。
- **APPLICATIONSPAGE**（145/61，+1 unattached）：主子树 `downloadState "RecentlyInstalledListHelper"`
  →{`SearchBarUI "ListHelperAdapter"`, `List "ListHelper"`(Style/AutomationId=ApplicationList …)}；
  下面 `ApplicationOrderRefreshPending "ListHelperAdapter"`→`downloadState "Index"` / `List "UninstallMessageBox"`
  →{`ChevronButton "JumpListHelper"`, `GroupHeader "FilterListHelper"`}。
- **GRIDCELL**（128/76）：主子树 13 个 —— `ApplicationOrderRefreshPending "ExpandedGroup"` →
  `downloadState "Root"` → …；另 76 个 root 大多是 `GetTitle` / `Enabled` / `ClearButton` / `CellRectangle`
  这类「纯数据小对象」（`GroupHeaderDivider`、`HighContrastBorder`…）。
- 这几个树里 `Layout` / `Margins` / `LayoutInput` / `Style` 的值经常是**指向另一个节点**（`Layout → n6`
  的 Graphic、`LayoutInput → n51`），点 chip 能看到那些对象本身（Graphic/Orientation、LayoutInput…）。

### 还缺 / 注意
1. 树本身仍是**近似树**（`uix_tree.py` 的 block-sweep；class 边界未解）→ 一个 blob 里多 class 的
   `this.Content` 攒成一个 list（STARTPAGE 7 项、APPLICATIONSPAGE 8 项、GRIDCELL 2 项），
   所以「一根树」其实是「这个 blob 所有 class 的 initializeContent 平铺」，不是单一页面实例。
2. 「子节点」的判定是**纯形状**（属性值是节点 id 数组就算边）；`Source`/`Keyframes` 这种动画引用
   也被当成边了，读图时留意 via 标签。
3. 类型名一半可疑（`downloadState` / `Invoke_Invoke` / `RecentlyAlpha` 像成员名），颜色规则只能按
   名字子串来——只是**给个视觉分组**，不代表真类型族。
4. 值里 `?…`（`?sym#3` `?static.X` `?get`）全是 VM 没解出来的，页面按未知灰斜体显示；没有 source 位置、
   没有 pc 信息（要 pc 看 `tree_view.py` 那套：它带每节点 pc + blobj constructs）。
5. 还没有把 `uix_consts` 的真常量 / 静态属性求值补进来（`FontSize=?static.TileTemplateTileTitleFontSize`
   本可以查表变成 20 之类），也没有把动画 Keyframes 画成时间轴。

## opcode 语义复核（本轮：把 SEM 里 low/medium 的证据补齐）

依据：/tmp/uix_dec11.log 的 case 1..61 正文（= opcode 1..61），配合把被调用的 helper 反编译出来：

| helper | 意思 |
|---|---|
| `FUN_10078f00(stack)` | **pop**（读栈顶、`*(iVar7+0x14)-1`） |
| `FUN_10081f40(stack)` | **peek**（只读栈顶 `*(iVar7+0x14)*4+0x1c`，不改 count） |
| `FUN_1005f0cc(stack, v)` | **push** |
| `FUN_10071618(reader, v)` | **设游标 = v**（跳转；不是读操作数） |
| `FUN_10077304(obj, ifaceId)` | QueryInterface（沿 `obj+4` 的接口链找） |
| `FUN_10071590(reader, idx)` | 懒加载**字符串表**第 idx 条（游标挪走再读） |
| `FUN_100121cc(tbl, kind)` | 状态位掩码测试（`(*p & mask)!=0`），返回 0/1 |
| `FUN_100c9124(arrObj, idx)` | `*(byte*)(arr+idx) = 1`（打点/标志） |
| `FUN_100c8d98(...)` | 报错（0x24d/0x24e 消息） |
| `FUN_100169d0(inst, name)` | `SpAutomationFireEvent(inst, name)` |
| `FUN_10080608(inst, typeSchema)` | 造 `{type, instance}` 的**方法对象** |
| `FUN_10080554(loadResult, symref)` / `FUN_100805c4(type, sym, 0, u8)` / `FUN_1007d340(...)` | 解析符号引用 / 沿基类链找成员 / memo 进符号表 |
| `FUN_100905ec(obj, member, v)` | 成员写（内含 `FUN_10078054`） |
| `FUN_10078108(obj, member)` | 按成员描述取/解析值 |

### 1) property 家族（12..22）不是两套，是「parent 来源 × value 来源」的正交展开
关键：**vtable +0x6c = GetValue(type, member, parent)，+0x70 = SetValue(type, member, &parentRef, value)**。
- +0x70 的证据：12/16/17 调它时参数是 `&parentRef, value` 且 **12 调完把 parent push 回去**（= Zune PropertyInitialize 的
  `SetValue(ref parentObj, propertyValue); stack.Push(parentObj)`）；且 +0x70 的 devirt 内联路径里有一句
  `FUN_10076b20(local_4e4 + 0xd, value)` = 往 parent 对象里**存字段** → 必是 set。
- +0x6c 的证据：20/21/22 调完**把返回值 push**（`FUN_1005f0cc`），就是 Zune 的 propertySchema.GetValue(parentObj)。

| op | parent | value | 栈 | 名字（更新后） |
|---|---|---|---|---|
| 12 | pop | pop | pop,pop → set → push parent | PropertyInitialize |
| 13 | pop(+parentType) | pop | pop×3 → set | PropertyInitializeIndirect |
| 14 | peek | pop | pop → list add | PropertyListAdd |
| 15 | peek | pop | (prop,key) dict add | PropertyDictionaryAdd |
| 16 | **pop** | **pop** | pop,pop → set，**不 push** | PropertyAssign |
| 17 | pop | **peek** | pop → set | PropertyAssignPeekValue（= Zune PropertyAssign 形状） |
| 18 | **null（盒初值 0）** | pop | pop → set | PropertyAssignStatic |
| 19 | null | peek | 无 pop | PropertyAssignStaticPeek（全库 0 次） |
| 20 | pop | — | pop → get → push | PropertyGet |
| 21 | peek | — | peek → get → push | PropertyGetPeek |
| 22 | **null（传 0）** | — | get → push | PropertyGetStatic |

→ 之前 18/19 叫 `PropertyGetDiscard/PropertyGetPeekDiscard` 是**错的**（看 +0x70 是 set 才判得清）：
18 = pop 一个值、parent 为空 → 就是「静态属性赋值」。19 同理 peek 版。
op22（原 `PropertyXXX?`）不是 21 的重复：22 是 parent=0 的静态 get（+0x6c 的第三参直接传 0），21 是 peek 版，20 是 pop 版。

### 2) 其余 low/med 的复核
- **23 PushSymbolStorage**（case 0x17，3 个 u16：TypeImports 类型 / local_4c0 符号引用 / 字符串表下标）：取 TypeImports[type]
  和 symref → per-type iface+0x14(instance,symref) 拿对象；按名字（FUN_1001fca0）取值、FUN_1006f8fc 做类型校验、
  FUN_10077f24 写回。**push 1**。trace 里恒定紧接同一个 sym 的 `JumpIfDictionaryContains` → 该对象=「按符号名的字典/存储」（lazy 缓存骨架）。
- **29 PushMethodObject**：u16 = local_4dc+0x24 方法对表下标 → `FUN_10080608` 造 `{type,instance}` 方法对象 → push（trace 后面紧接
  `PropertyInitialize prop="ExpressionDelegate"` → 像 delegate 值）。
- **30 VerifyTypeCast / 31 ConvertType / 33 IsCheck / 34 As / 35 TypeOf**：已逐条对上（30 peek 不动栈；33 pop→push bool；
  34 peek、失败 pop+push 0；35 push TypeImports[i]）→ conf 全 high。
- **49 ConstructListenerStorage**：u16 count → per-type iface（PTR_PTR_1019fab8[typeId]）+0x20(instance,count)（Zune 44 同形）→ high。
- **51 ListenerGroup**（原 NEW51）：(u16 a, u16 b) → `FUN_100b6340` 的 iface+0x24(instance,a,b)。**trace 实测 a..b 正好等于后面那组
  Listen/DestructiveListen 的 listenerIndex 范围（a=首、b=尾），组尾那条必是 Listen** → 51 的条数 == 50 的条数 (4921)。
- **54 FireAutomationEvent**（原 LineNumber，改）：u16 = **字符串表下标**（FUN_10071590），开关 DAT_101cbb48 开了才
  `SpAutomationFireEvent(instance,name)` → 不是行号。
- **55 SetObjectName**：u16 = local_4c0 符号引用 → peek 栈顶对象 → 要求 iface &DAT_10145e50 → `*(short*)(obj+0x38)=(short)值`。
- **56 JumpIfStateOff**：`FUN_100121cc(state, kind)==0` → 设游标 = u32 target（state = local_488 vtable+0x58 取的标志表）。
- **57 MarkDebugFlag**：u32 → FUN_100c9124(arr, idx) 把 `*(byte*)(arr+idx)=1`。
- **58 ThrowError**（原 VerifyBool）：pop 出字符串 → 转字符串接口 → FUN_100c8d98 报错；trace 前面是 `PushConstant`
  的一条失败文案 → 是【消息 + Throw/Assert】，不是布尔校验。
- **59 MemberGet / 60 MemberSet**：都是 (u16 type, u16 member)。59: 成员取（pop 对象 → push 值）；60: pop 值 + peek 对象 → FUN_100905ec 写入。
- **61 SymbolMemberLookup**：(u16 类型, u16 符号引用, u8)；FUN_10080554 解析符号对象 → push；FUN_100805c4 沿基类链找成员；
  FUN_1007d340 把结果 memo 进符号表（conf 仍 low，只有形状）。

### 3) 改了什么文件
- `uix_opcode_semantics.py`：只改 SEM 里上述条目的 name/conf/ev 字符串（条目数仍 61，未删任何其它内容）；
  另 import 验证 + `uix_vm.py` 跑通（`startmenu/uib_05.bin` 正常）。
- `opcode_layouts.json`：同步 name_guess/name_confidence，并**只补**一个 `evidence` 字段（= SEM 的 ev）。


---

## 六轮：「内建类型槽」解出来了 —— TypeImports 里 dep==0xFFFE 的第二字段是 **UIXGlobal type id**（`uix_typeids.py`，2026-12-18）

**结论：** `TypeImports` 表里那 150 条 `dependentIndex == 0xFFFE`（Zune `MapIndexToDependent(65534)` = `MarkupSystem.UIXGlobal`）
的记录是 4 字节 `u16 0xFFFE | u16 X`，**X 不是 DataTable 字符串下标**，而是一个**跨模块固定的 UIXGlobal type id**；
名字就是 uixn.dll 里那串 4246 字符、按字母序的 type 名池（`uix_typeids.NAMES[id]`，**322 条**）。
之前读成 `ClearButton`/`EnterpriseManaged`/`GetBackgroundColor` 只是「X 当 DataTable 下标」的巧合（DataTable 有 3173 条，任何下标都有串）。
op32 的 `opHost`、op30/31/33/34 的 type、op37 常量表的 `typeIndex` 全是**同一张 TypeImports**，
所以现在都能叫出真名（4=Boolean、16=Single、21=Int32、45=String、7=Color、161=Interpolation、204=DockLayoutInput …）。

### A. 铁证：同一个语义在所有模块里 X 完全一致（DataTable 串完全不同）

| 语义 | startmenu | ShellChrome | uixmobile | PhoneShellUI | 旧读法（DataTable 串，各模块不同） |
|---|---:|---:|---:|---:|---|
| Boolean | 17 | 17 | 17 | 17 | ClearButton / NocenterPanel / customTwistOutTime / Graphic |
| Single (f32) | 199 | 199 | 199 | 199 | EnterpriseManaged / ApplicationBar / StaggerDelayTotal / Enabled |
| Int32 | 122 | 122 | 122 | 122 | GetBackgroundColor / SiblingPanel / AppToAppBackwardInInverseAlpha / unlockButton |
| String | 209 | 209 | 209 | 209 | private_Click / ApplicationBarSmallLabelStyle / … |
| Color | 37 | 37 | 37 | 37 | Styles / … |

（17/199/122/209/37 这 5 个「是哪种」来自 `uix_consts` 的 payload 形状 + op32 对账：
 LogicalAnd/Or/Not 的 host 恒 = 那个 1 字节 bool；MathNegate 恒 = 那个 4 字节 float；…）
`uix_typeids.name(17)='Boolean'`, `37='Color'`, `122='Int32'`, `199='Single'`, `209='String'` —— **5/5 命中**。

再抽一批**常量的 payload 形状**和名字对照（全对，都是 UIXGlobal id）：

| id | 名字 | 常量 payload | 名字 | 常量 payload |
|---:|---|---|---:|---|---|
| 200 | Size | f32x2 (2 浮点) | 121 | Inset | f32x4 (4 浮点=左/上/右/下) |
| 233 | Vector2 | f32x2 | 234 | Vector3 | f32x3 |
| 172 | Rectangle | f32x4 (x,y,w,h) | 160 | Point | f32x2 |
| 131 | ItemAlignment | 2 字节（两枚 1B enum） | 177 | Rotation | f32x4+u8 |
| 127 | Interpolation | 变长（u32 + k×f32，见 D） | 62 | DockLayoutInput | 5 个 canonical（Left/Top/Right/Bottom/Client） |
| 37 | Color | 4B ARGB | 17 | Boolean | 1B |

（204=typeIndex 62 → DockLayoutInput：`uib_00` 里 const#1099 'Left' 被赋给 `LayoutInput` 属性，和语义完全对上；
 161=typeIndex 127 → Interpolation：const#81 赋给 `State.Interpolation`，值 (7, 0.1,0.9,0.2,1.0) 就是 cubic-bezier。）
`UIXGlobal` 条目数：startmenu 150、ShellChrome 168、uixmobile 181、PhoneShellUI 96、ShellControls 99（3 个 *Res 各 7）。
所有 8 个 datatable 的 TypeImports 都解析出来了（478 / 978 / 835 / 299 / 233 / 9 / 9 / 9），**0 条 unresolved**。

### B. 名字池（`uix_typeids.NAMES`，322 条）是怎么来的

`uixn-iris-markup-strings.txt` 第 3 行 = uixn.dll 里一段**连续 4246 字符、按字母序、无分隔符**的类型名池
（`AccessiblePeerAccessiblePeerStateAggregateIndex…`）。`NAMES[id]` 就是第 id 个切出来的名字：
- 用 Zune UIX 4.8 源码里的标识符 + 少量 WP 专有名（`AccessiblePeer*`, `UIUIPeerPlaceholder`, `InterpolateElement` …）
  当词典，做 **「切出来的名字必须字母序非递减」的 DP** 切分 → 320 段 + 2 处补切（`Constants|ScalingMode`, `ZoomPolicy|None`）= 322。
- 锚点 5 个全中（上表），另外几十个 id 的「名字↔payload 形状」对得上（见 A）。
- 观察到的 id 最大 = 320（PhoneShellUI）→ 322 条刚好装得下。
- ⚠ 这是**启发式重建**（词典不全靠手补 4 处：`WindowOneParamDelegate|SimpleDelegate|AccessibleControlType` 那段
  不严格有序、`UI|UIPeerPlaceholder` 是两份独立名字）。id 尾部（>~300）的名字比头部可靠性低。

### C. op32 判别表（host × opKind，跨 5 个模块 10348 条；全表在 `uix_typeid_hosts.json`）

`python3 uix_typeids.py --hosts` 生成（host 名 = `uix_consts.type_name()`）。227 个 host 名，按 op 集可分 3 类：

| 语义类 | 判据 | host 名 | 条数 |
|---|---|---|---:|
| 逻辑 | `LogicalAnd/Or/Not` | **Boolean** | 4104 |
| 数值（Math*） | 有 `MathAdd/…/MathNegate` | **Single** 2113、**Int32** 1411、**String** 250(只 MathAdd=拼接)、**Inset** 48、**Double** 32、**Vector2** 4、**Point** 3 | 3861 |
| 只做 `RelationalEquals/NotEquals` | 无 Math、无 Logical | 219 个：`TileSize` 208、`ActionCenterState` 191、`Orientation` 186、`Object` 116、`Image` 79、`List` 78、`ReminderEventType` 59、`LabelStyle` 55、`Type` 51、`PageState` 44、… | 2383 |

Top 行（name / kind=常量表 payload 形状 / 次数 / ops）：

| host | kind | n | ops |
|---|---|---:|---|
| Boolean | bool | 4104 | LogicalAnd:1647, LogicalNot:1527, LogicalOr:889, Eq:15, Neq:26 |
| Single | f32 | 2113 | MathDivide:450, MathSubtract:416, MathAdd:384, MathMultiply:339, MathNegate:126, MathModulus:4, 比较 6 种 394 |
| Int32 | i32 | 1411 | RelationalEquals:352, MathAdd:226, RelationalGreaterThan:194, MathSubtract:168, RelationalLessThan:125, … |
| String | str | 250 | MathAdd:93(拼接), RelationalEquals:83, RelationalNotEquals:74 |
| TileSize | i32 | 208 | Eq:171, Neq:37 |
| ActionCenterState | i32 | 191 | Eq:157, Neq:34 |
| Orientation | i32 | 186 | Eq:183, Neq:3 |
| Object | - | 116 | Neq:74, Eq:42 |
| Image | str | 79 | Neq:52, Eq:27 |
| List | - | 78 | Neq:56, Eq:22 |
| Inset | f32x4 | 48 | MathAdd:17, MathSubtract:16, MathNegate:13 |
| Double | f64 | 32 | MathMultiply:13, MathDivide:12, … |
| Color | color | 23 | Eq:16, Neq:7 |
| Vector2 | f32x2 | 4 | MathMultiply:3, MathSubtract:1 |
| Point | - | 3 | MathNegate:2, Neq:1 |
| … | | | （227 行见 json） |

`kind=None` = 该 typeIndex 没在常量表里出现（只有 op32 用到）→ 形状未知。
**顺带**：`op35 TypeOf` 的 type 集和 op32 的**交集仍是 0**（上一轮结论照样成立）：op35 只用依赖里导出的真类型
（ApplicationListItem…），op1/op6 两边都用（op1 有过 Boolean/Int32/Panel…）。

### D. 变长常量 code（startmenu 161 = **Interpolation**）：字段解出来了

`161` 的 payload = `u32 kind | k × f32`（k = (len-4)/4，k∈{0,1,2,4}）。5 个模块的 var code **全都是 id 127 = Interpolation**
（startmenu 161、ShellChrome 155、uixmobile 522、PhoneShellUI 100、ShellControls 131）。
Zune 4.8 `Microsoft.Iris.Animations.Interpolation` 的字段恰好对上（`InterpolationType` + `Weight` + `BezierHandle1/2` + `EasePercent`）：

| kind | 个数 | 含义（按 Zune Interpolation） |
|---:|---:|---|
| 0 | 0 f32 | Linear |
| 1 | 1 f32 | SCurve（+Weight?） |
| 2 | 1 f32 | Exp |
| 3 | 1 f32 | Log |
| 7 | 4 f32 | **CubicBezier**：x1,y1,x2,y2（如 (0.1,0.9,0.2,1.0)、(0.33,0,0.67,1.0)） |
| 8 | 2 f32 | EaseIn：Weight + EasePercent（(10.0,0.5)、(10.0,0.25)） |
| 9 | 2 f32 | EaseOut：同 8 |

- 判据：`uib_00` 里 const#81 = (7, 0.1,0.9,0.2,1.0) → `PropertyInitialize prop=#33 "Interpolation"`（在 `State` 对象上，
  keyframe 列表），同一常量 4 次；const#74 = (8,10.0,0.5) 等等。
- **WP 的 `InterpolationType` 比 Zune 多了 `CubicBezier`**：Zune 的枚举是
  `Linear0,SCurve1,Exp2,Log3,Sine4,Cosine5,Bezier6,EaseIn7,EaseOut8`；WP 观测到 7=4 浮点(CubicBezier)、8/9=2 浮点(EaseIn/EaseOut)
  → WP 版应是 `… Bezier6, CubicBezier7, EaseIn8, EaseOut9`（4=Sine/5=Cosine/6=Bezier 在本 5 模块没出现）。
- EasePercent 默认 0.5（Zune `_easePercent = 0.5f`）→ 观测里 (10.0, 0.5) 的第二个值正是 0.5 ✓。

### E. 改动/新文件

- **`uix_typeids.py`（新）**：`NAMES`(322) + `name(i)` / `index_of()` / `ANCHORS` /
  `host_operation_table()`（op32 判别表）/ `--selftest`（14/14）/ `--hosts [--json out]`.
- **`uix_consts.py`**：加 `parse_type_imports(data, dt)` + `ConstantsTable.type_imports()/type_name(ty)/
  type_dep(ty)/type_uixglobal_id(ty)`；`describe()` 现在打 `[i32; type#21 'Int32' mode=Binary paylen=4]`。
  `--selftest` 33/33（新加 18 条 type_name 断言）。
- **`uix_vm.py`**：`load_imports()` 里把 478 条 typeImports 的 name 换成 `uix_consts` 解析的（0xFFFE 走 NAMES）→
  trace 里 `type=#4 "Boolean"`、`type=#21 "Int32"`、`type=#189 "Panel"`、`type=#232 "Label"`。
  `--selftest` 仍 48/48。
- **`uix_typeid_hosts.json`（新）**：227 个 host 的 name/kind/count/ops/modules。

### F. 还没定
- `NAMES` 是**启发式切分**（词典 + 字母序 DP + 4 处手改）；头部 5 锚点和几十个形状吻合，但尾部（>~300）没逐个证。
  另外「名字池是不是还包含别的表（例如枚举成员名）」也说不清 —— 尾部 `None` 这种名就有这个味道。
- `dep==0xFFFE` 记录里的 id 与 x 是 0..321 的稠密 id，**有没有单独一张按 id 排的 TypeSchema 数组**（C 数组在 uixn 里）
  没找到；目前只有「名字池」这个间接证据。
- UI 类型里 `kind=None` 的 host（Object/List/LabelStyle/…）只能确认「只做 ==/!=」；它们的 `.kind` 要从别的用例补。
- op35 为什么完全不用 0xFFFE 项、op1 却用（Boolean/Int32/Panel…），没解释。
- 变长 code 的 `kind 4/5/6`（Sine/Cosine/Bezier?）在本 5 模块的常量里没出现、没验。

## ★ export 记录的 offset 是相对 objectStart（2026-12-18 晚 6，lead 直接查证）

之前几轮一直拿**绝对文件偏移**去比对，所以「段首偏移序列 0 命中」。实际是**相对 objectStart**（和跳转 target 一样）：

- uib_31: 记录里 A=1032、B=854（绝对文件偏移），加 objectStart=906 → 1760 / 1938 —— **都是指令边界**；
  同记录后面的 7 个值 262,268,278,311,346,450,474 加 906 → 1168,1174,1184,1217,1252,1356,1380，**7/7 全是指令边界**。
- 用「B ∈ 指令边界(相对)」这个判据重扫：
  - uib_31: 1 条（唯一 class，✓）
  - uib_10: 5 条（1613/1985/5360/13241/14111，class 数 12 → 还缺 7）
  - uib_00: 10 条（968/2228/3145/3240/4509/5380/9003/9240/9620/10136，class 数 22 → 还缺 12）
  - uib_36 / uib_01: 0 条（需放宽）
- 记录形态（uib_31 @88）：
  `ff ff ff ff | A=1032 | B=854 | 0 | 7 | 7×u32(相对偏移)`；uib_10 @1613 在 B 之后有 `4a 4a 4a` 填充再 `0 | 8 | 8×u32`。
- **A 也落在指令边界**（uib_31 的 1032 ✓）→ A/B 就是两个 init 段（initializeLocalsInput / initializeContent）。
- 下一步：把「记录头」补齐（A/B 之前那几字节，可能 u16 typeDepth + u16 baseTypeIndex），
  以及把 B 后面那个 `u32 0` 与 `u32 n` 当作两个 array 的 count 继续往下解（uib_31 的后续字段还未知）。

---

## class ↔ 代码段 配对（`classwise.py` / `classwise.json` / `classwise.md`，2026-12-18 晚 7）

针对「多 class 共用一棵 this」：给三种可核对的配对证据，最硬的是 type-export 记录。
细节表见 `classwise.md`，逐 blob 数据见 `classwise.json`（244 blob）。

### A. type-export 记录：**按 typeRefs 顺序**，直接给 class → 段集合
配合上面「offset 相对 objectStart」：记录头（补齐了 lead 上一条里缺的 `typeDepth`）是
```
u16 typeDepth;  depth>1: u16 baseTypeIndex + u32 baseHash(?)
u32 initPropertiesOffset / initLocalsInputOffset / initContentOffset
pad 到 4B; 3× (u32 n + n×u32)  = InitialEval / FinalEval / RefreshGroup offsets
```
- **判据**：任一非 -1 offset ∈ 段起点（`uix_vm.chunk_of` 的段首 pc，相对 objectStart）→ 100% 命中；
  `(a1,a2,a3)==(0,0,0)` 的退化命中丢掉；depth 1..8；depth>1 时 base<TypeImports 数。
- **顺序 = typeRefs 顺序**：uib_01 3 条（p=92/261/429）→ `initProperties=0/27/76` 正好是段 0/1/4
  （CellSize/CellLocation/CellRectangle）；uib_10 12 条 ↔ 12 个 class，base 名字全对
  （StartPagePanoramaStyle→427 PanoramaStyle、HidingPanoramaPane→428 PanoramaPane、
  QuickLaunchPane/ApplicationListPane→429 HidingPanoramaPane、StartPanoBackgroundPane→431 PanoramaBackgroundPane…）。
- 产出：**199/244 blob 扫到记录（1183 条）；85 blob 记录数==class 数 → 整表配对**
  （346/346 class 有 ≥1 段；这些 blob 3625 段里 **1551 段 = 42.8%** 被记录覆盖；剩下的=方法/listener 段，记录后半没解）。
- uib_10 例：QuickLaunchPane initContent=866（`ConstructObject #423 TileGrid` 段）✓、
  ApplicationListPane initContent=1229（`#445 ApplicationsPage` 段）✓、StartPage finalEval 25 条。

### B. symbol block → class：member 表 owner 投票（207/309）
block 名字 → 模块 member 表 owner type → TypeImports 名 → 在 blob 的 typeRefs 里投票：
207 个 strict block 唯一命中（143 个满票）、25 歧义、77 无票（名字不在 member 表）。
uib_01：三个 block 满票 = CellSize/CellLocation/CellRectangle；
uib_10：`@624→PanoramaBackgroundModel(7/7)`、`@1304→GridHelper(5/5)`；`@240` 的名字不在 member 表→无票。
局限：只有 startmenu/ShellChrome/uixmobile 能取到 member 表（PhoneShellUI/ShellControls 无票）。

### C. 修正：symbol block 的 u16 是**槽位号**，不是块内 0..n-1
`uix_sections.scan_symbol_blocks` 的 `a==i` 会漏块：uib_10 @0x240 n=8，slots=[21,10,17,13,14,12,22,23]
（origin 全 1、flag 0x100，名字 AllowWrap/BodyMargins/…）。放宽后 **309 → 817 个块（88 blob 有新块）**
（uib_12 0→16、uib_02 0→3）。→ op8/9/11/46 的 u16 = 该 class 的 symbol 槽位。
覆盖仍不足：用到的 6931 个 slot 只覆盖 1568（strict 1150）→ 多数 class 的 symbol 表没扫到。

### D. 段 → class（slot 包含）只在「所有 class 都有 block」的 4 个 blob 可信
4 个：startmenu/uib_01、startmenu/uib_36（1 class 校验）、ShellChrome/uib_14（Clock）、ShellChrome/uib_84。
19 唯一 / 2 歧义 / 26 无符号；这 4 个里 record 的 (class,段) 落进 slot 候选 9/10。
**uib_01 完整配对**：CellSize=seg0（record 0）、CellLocation=seg1（27）、CellRectangle=seg2/3/4（record 76=seg4；
2/3 的 slot 集 {0,2}/{1,3} 唯一落 CellRectangle）。seg0/seg1 的 slot 都是 {0,1} → 靠 record 顺序定。
⚠ non-complete blob 不能外推（uib_10 QuickLaunchPane 的 866 slot={2}，slot 候选只有 [1,3]→冲突，因为它的 block 没扫到）。

### E. 还缺
记录扫描只 199/244（完整 85）→ 需要「顺序解码」（解完 listenerCount/symbolRefCount/symbol 表/
properties/methods 后按记录长度推进）；记录后半段=剩余 57% 段；PhoneShellUI/ShellControls 的 member 表；
记录↔class 目前靠顺序（再加 baseHash 独立校验更好）。
复现：`python3 classwise.py`。

## class 边界第三角度（2026-12-18 晚 5）：type-export record 序 ↔ class 序、initContent → ConstructObject、symbol 槽归零

产物：`class_bounds_check.json`（85 个 record-full blob、346 个 class 的逐条证据）。
把 classwise.json 的 `export_records`（`initContent` offset）与 `blobj` 的 constructs、`classwise` 的 segments 交叉验：

1. **record 顺序 == typeRefs(class) 顺序**（85 个 blob 的 `len(export_records)==len(classes)`）。
   例 startmenu/uib_10.bin（12 record / 12 class）：
   `HidingPanoramaPane→initContent 331→GroupHeaderDivider`、`QuickLaunchPane→866→TileGrid`、
   `ApplicationListPane→1229→ApplicationsPage`、`StartPanoBackgroundPane→8860→GroupHeader`
   —— 类名和构造出来的内容根对得上号，说明 record 数组就是按 class 下标排的。
2. **initContent 就是「一条 ConstructObject」**：346 class 里 initContent≠-1 的 143 个，
   **140/143（98%）的 offset 正好落在一条 ConstructObject 的 pc 上**（另 3 个不是）。
   构造类型全是具体类型（TileGrid / ApplicationsPage / GroupHeader / GroupHeaderDivider / Label /
   AccessibleApplicationItem / ApplicationsListHelper / SingleClicker …）→ 印证 lead 的观察。
   注意 **构造类型名 != class 名**（140 里 0 个相等）→ class 只能按 record 序对齐，不能按名字对。
   另有 203/346 的 initContent = -1（Styles/Effect/Model 这类没有 content 的 class，正常）。
3. **symbol 槽从 0 重新编号（和 symbol block 划分对齐）**：把每个 class 的 record 段并起来看 slot 集合，
   **323/346 含 slot 0，253/346 正好是 0..k 连续**（268 连续、只有 2 个 class 完全没 slot）。
   首段（pc 最小那段）min(slot)==0 的 210/331 → 每个 class 的 symbol 块 = 一张自己的 0..n-1 表。
   注意：之前 classwise 的「段级」cross_check 只有 39/1052 对得上，是段级噪声（段被 slot 法散着分给了很多 class），
   **class 级的 union 才是干净的判据**。
4. **uix_tree roots 这条是负结果**：195 个 blob 共 5076 个 root，其中 715 个 root 的 type（或 name）命中 class 名
   （82/195 有命中）；但命中的 class 下标在 root 序列里不保序（只有 51/82 单调）→ roots 大多是未引用碎片，
   只能拿来认「这个 blob 里出现了哪些 class 名」，定不了 class 边界。

结论：class 边界用 `export_records[i]`（== class i）的 initContent/initProps/initLocals 最直接；
`initContent` 处那条 ConstructObject 的类型 = 该 class 的 content 根（不是类名）；每 class 的 symbol 槽从 0 起。

## ★「相对 objectStart」口径回灌：depth-tagged script id 仍**不是** offset（uix-sections, 2026-12-18 夜）

按 lead 的结论（export 记录里是**相对 objectStart** 的偏移）把手上所有 offset 类字段重测了一遍：

- **先复验 lead 的口径（成立）**：
  · uib_10 的 `0x660` 那张普通 u32 数组：`0 | 8 | 447,455,468,478,498,533,558,602` → 8/8 全是指令边界（相对）✓；
  · uib_31 `0x58`: `ff ff ff ff | A=1032 | B=854 | 0 | 7 | 262,268,278,311,346,450,474` → A/B 与 7 个值相对全部落在边界 ✓
  · 判据自检：uib_00 的 277 个跳转 target 在**相对**边界集上 277/277 命中（绝对集只 18）→ 边界集无误。
- **depth-tagged (`v = off | depth<<27`) 重测：不成立**
  · 等价性：`v ∈ 相对边界` ⇔ `v+objectStart ∈ 绝对边界`（同一条件，逐值验证 True）→ 我四轮报的 43/130 本来就是「相对」口径，不是没加 objectStart。
  · 全 48 文件（uib_47 除外）：depth-tagged 值落在**相对**边界 = **42.5%**（3068 值中 1304），baseline（边界占 object 的比例）≈30% → 只有很弱的富集；
    按 depth 拆：d1 33%（≈baseline）、d2 48%、d5 65%、d6 73%、d8 72%（小样本）；**没有任何连续 run 是 100% 命中**。
  · 也试过用 lead 找到的 class 起点做基址（uib_10 的 1613/1985/5360…）：命中率没有提升（50/32/24…）。
  · 结论：`off|depth<<27` 的 off **不是** 对象区字节偏移（两种口径都不行）→ 别拿它当入口。
- **顺带纠一个我自己的坑**：四轮那个「uib_00 130 个 depth-tagged 值、-1 分 7 组」是**按 1 字节步长**扫出来的（含错位读，虚高）。
  按 4 字节对齐重扫，uib_00 是 align0:116 / align1:48 / align2:23 / align3:25（各 alignment 都是大杂烩，混着 0 值和别的表），
  所以「组数=class 数」从一开始就不成立。
- **op50 的 handler 形参**（uib_00 131 个）同样是 `off|depth<<27`（depth 1:51 / 2:30 / 3:38 / 4:12）→ off 落边界只有 23/131（≈随机），
  平移过 0..2000 也找不到基址（最好 34/131）→ 同一结论。
- 下一步：走 op51 `(a,b)` 的 listenerIndex 区间 → 找 listener 记录表里那些 script id 的存储形态，
  确认 WP 是否把「脚本地址」换成了另一种索引（比如 listener/script 表下标）。


---

## 七轮：type-id 尾部核查（>300）+ op35 不用 0xFFFE 的含义 + ShellChrome 常量表对账（2026-12-18 补）

配套数据：`uix_typeid_tail.json`（300..321 逐条 evidence/verdict）。

### A. `uix_typeids.NAMES` 里 id>=300 的逐条核查（5 模块常量表 + op32 host + Zune 枚举比对）

用到的 14 个（其余 8 个 5 模块里没出现过 → 只有名字池、没旁证：303 SharedSizePolicy、304 ShortcutHandlerCommand、
306 SnapshotPolicy、311 SurfaceType、312 SystemSoundEvent、317 UnderlinePattern、319 WindowState、321 None）：

| id | 名字 | n | 观测值 | 判据 | 结论 |
|---:|---|---:|---|---|---|
| 300 | RelativeEdge | 1 | {1} | Zune `enum RelativeEdge {Near=0, Far=1}` ⊂ ✓ | 可信 |
| 301 | RepeatPolicy | 2 | {0,3} | Zune `{Never0,WhenTooBig1,WhenTooSmall2,Always3}` ⊂ ✓ | 可信 |
| 302 | SetForegroundWindowMode | 2 | {0,2} | 无同名 Zune 枚举，只有 i32 枚举形状 | 弱 |
| 305 | SizingPolicy | 5 | {1,3} | Zune `{SizeToContent0,SizeToChildren1,SizeToConstraint2}`（3 超出→WP 多一项）；**property 名直中 'SizingPolicy' ×13** | 可信 |
| 307 | StackPriority | 2 | {1,2} | Zune `{Low0,Medium1,High2}` ✓ | 可信 |
| 308 | StretchingPolicy | 15 | {0,1,2,3} | Zune `{None0,Fill1,Uniform2,UniformToFill3}` **全一致**；**property 名直中 ×23** | 很强 |
| 309 | StripAlignment | 9 | {0,1,2} | Zune `{Near0,Center1,Far2}` ✓ | 可信 |
| 310 | SubmitPolicy | 0(1) | — | 只在 uixmobile 被 op1 `ConstructObject` 1 次，无常量 | 弱 |
| 313 | TextBounds | 7 | {0,4,5,7} | Zune 位标志 `{Full0,AlignToAscender1,AlignToBaseline2,TrimLeftSideBearing4,Tight7}` ⊂ ✓（5=4\|1） | 可信 |
| 314 | TextFlowDirection | 4 | {0,1} | 无 Zune 同名枚举；**property 名直中 'TextFlowDirection' ×4** | 中 |
| 315 | TimeSourcePolicy | 2 | {1} | 无 Zune 同名枚举；**property 名直中 'TimeSourcePolicy' ×3** | 中 |
| 316 | TransformAttribute | 10 | {0,1,3,4,6} | Zune `{Index0,Width1,Height2,X3,Y4}`（6 超出→WP 扩展） | 可信(有扩展) |
| 318 | WindowInteractionState | 6 | {0,1,3} | 无同名 Zune 枚举 | 弱 |
| 320 | ZoomPolicy | 1 | {1} | 无同名 Zune 枚举 | 弱 |

小结：**8 个可信/很强**（300,301,305,307,308,309,313,316），**2 个中**（314,315，property 名直中），
**4 个弱**（302,310,318,320，只有 enum 形状+名字），**8 个无证据**（未用到）。`321 None` 这个名字本身可疑（不像类型名）。
注意「同名 Zune 枚举」的取值集合多数**完全一致**（StretchingPolicy 0..3、StripAlignment 0..2、StackPriority、RepeatPolicy、
TextBounds、RelativeEdge），个别 WP 比 Zune 多值（SizingPolicy 多了 3、TransformAttribute 多了 6）→ WP 的枚举有扩展，
**不是名字/编号错**。

### B. 「op35 (TypeOf) 完全不用 0xFFFE」的含义

- **op35 的 u16 仍然是 TypeImports 下标**（不是另一张表）：解析出 195 个不同名字
  （GroupContainer 14、ListHeaderOrFooter 9、ZoomerContent 8、ListGroupHeader 7、MessageBoxCustomContent 6、
   PivotPane 4、GridCellHost 3、ScrollablePage 3 …），全是 `res://…uix` / `dll://` 里导出的具名类型。
- **dep 分类（279 次，5 模块）**：`res://` 268、`dll://` 11、**UIXGlobal 0**。
- **上下文**：op35 之后紧跟 `PropertyInitialize`（prop 名 `ItemType`/`GroupHeaderType`/`HeaderType`/`FooterType`/`Type`/
  `ContentType`/`BackgroundType`…）、`Operation`（拿 TypeSchema 做比较）、`MethodInvoke(Static)`（把 Type 当实参传）。
  即 **op35 = 把某个「具名类型」的 TypeSchema 对象压栈**，用来给「类型值属性」赋值或比较。
- 这类值**只会是 markup（res://）或 dll 类型**（`ItemType="ApplicationListItem"` 这种），
  **不会**是 UIXGlobal 的 Boolean/Int32/Single/String 这种内建原语（没人写 `ItemType="Int32"`）→ 所以永远看不到 0xFFFE。
  **不是另一张表、也没有漏解。**
- 顺带修正上一轮的口径：上一轮「op35 ∩ op32 值集 = 0」是**同模块按 code** 算的；按**名字**算 227 个 op32 host 名
  和 195 个 op35 类型名**只交 3 个**（EditFieldModel、PersonaHost、StaticTextFieldModel）——两者本来就是两套用途。

### C. ShellChrome 常量表 × name 池对账（找新 id）

- ShellChrome（`uib_104.bin`, 1888 条常量 / 137 个 type code）：`dep==0xFFFE` 的 **65 个 id（5..318）全部解析出名字，
  0 个越界、0 个 unnamed**（没有 id ≥ 322 的；id<17 的只出现一个 5）。
- **18 个 id 是 startmenu 常量表里没出现过的（新命名）**：

| id | 名字 | kind | 观测值 | 旁证 |
|---:|---|---|---|---|
| 63 | Double | f64 | 0.45, 0.0, 100.0 | 8B double ✓（名字坐实） |
| 123 | Int64 | (8B int) | (-1,-1)= -1, (0,0)=0 | 形状器判 i32x2，名字纠正为 i64 ✓ |
| 108 | Font | u32+f32x2 | (5947, 19.5, 0.0), (5947, 22.5, 0.0) | 像 (字体id, 字号, ?) |
| 282 | HostStatus | f32(0.0) | 0.0 | 单值 0 → 形状器歧义判 f32；名字说应是 enum |
| 249 | AccessiblePatterns | i32 | 1 | 枚举 |
| 252 | AccessibleVisibility | i32 | 1, 0 | 枚举 |
| 254 | AlphaOperation | i32 | 4, 1 | Zune `AlphaOperation` 枚举 ✓ |
| 258 | ClickCount | i32 | 0, 1 | Zune `{Single0,Double1}` ✓ |
| 259 | ClickType | i32 | 1 | Zune `LeftMouse=1` ✓ |
| 263 | ContentPositioningPolicy | i32 | 1 | Zune `{RespectPaddingAndLocking0,ShowMaximalContent1}` ✓ |
| 269 | DragHandlerOrientation | i32 | 2 | 枚举 |
| 274 | EdgeGestureEdges | i32 | 1,0,2 | 枚举 |
| 278 | FocusChangeReason | i32 | 6 | Zune `Key = Tab|Directional = 0x6` ✓✓ |
| 279 | FontStyles | i32 | 4 | Zune `{None0,Bold1,Italic2,Underline4}` ✓ |
| 286 | InputScope | i32 | 64,66,65,31,5 | 枚举 |
| 302 | SetForegroundWindowMode | i32 | 2, 0 | 同 A |
| 307 | StackPriority | i32 | 1, 2 | 同 A |
| 318 | WindowInteractionState | i32 | 0, 1 | 同 A |

- 另一个**跨模块但 startmenu 常量表里也有的** id 5 = **AnchorEdge**（37 条，形状 `u32+f32+f32`）——Zune 的
  `AnchorEdge` 正是 `new AnchorEdge(id, 0.0f)` 这种 (int, float) 结构，而且这些常量被赋给
  `AnchorLayoutInput.Left/Bottom/Right`（prop 名命中 Left×23、Bottom×22、Right×22）→ 名字成立；
  这也说明「id 5 不是枚举而是 struct」，形状器给 `u32+f32x2` 是对的。
- 覆盖统计：5 模块常量表里共 79 个 distinct UIXGlobal id；各模块 TypeImports 里共 215 个（322 里剩 107 个没用到）；
  最大 id 320 < 322 → **没有发现需要再扩 name 池的 id**。
- 归纳：**名字池方向是对的**（新命中的 18 个里 9 个能拿 Zune 枚举值集直接对上）；`kind` 形状器在「全 0 / 单值 0」
  这种退化 payload 上会歧义（282 HostStatus 判 f32、123 Int64 判 i32x2）→ **名字反过来能修 kind**。

---

## class 边界落地：trees 按 class 重切（2026-12-18 晚 3）

**用的表**：`uix/classwise.json`（agent-1）的 `blobs[<relpath>].export_records[]`
（`{class, initProps, initLocals, initContent, initialEval[], finalEval[], refresh[]}`，
偏移**相对 objectStart**，和 jump target 同一坐标）。里面 class 的锚点在 pc 上是**按
typeRefs 顺序连续**的 → 取「每个 class 的最小锚点」当 class 边界，pc 落点就判出 class。

`uix_tree.py` 的改动：
- `class_starts(path)`：单 class blob → `[(0, name)]`；多 class 且有带 class 名的
  export_records → `[(min_anchor, name), …]`（升序）；**没 class 名的 record（uib_00 那种）不猜**
  （试过用 classwise 的 segment 投票补，uib_00 会全投给 AppListModel → 全是错的，已撤）。
- `TreeVM`：每个 class 一个 **`this`**（以前 12 个 class 共用 1 个，`this.Content` 只能攒成 list）；
  `Node.cls` 记所属 class；块首按 `class_of(pc)` 设 `cur_class`。
- 输出：`nodes[*].class`、顶层 `classGroups: {Class: {nodes, roots, this, content}}`、
  `classwise: true/false`；`meta.note` 写明来源。

**结果（我这批 113 棵里 53 棵有 class 分组，26 棵多 class）**：
- `STARTPAGE` 12 组（=typeRefs 12 个 ✓）：`StartPage` 38 个节点（content→Panorama 那棵树）、
  `StartPanoBackgroundPane` 17、`DarkenEffect` 15、`PanoramaNavigation` 10、
  `GridHelper` 6、`PanoramaBackgroundModel` 5、`QuickLaunchPane` 4、`ApplicationListPane` 3、
  `HidingPanoramaPane` 2、`BackgroundParallaxWrapper` 2、`StartPagePanoramaStyle` 1、
  `AccessiblePanoramaNavigation` 1。
- `TILETEMPLATEDEFAULT` 1 组：`TemplateDefault`（9 个节点，content→n3）✓。
- 其它大块：`LIST` 55 class→54 组、`PAGE` 46→45、`DEVICELOCKPOLICYUI` 21→21、
  `PIVOT` 16→16、`TIMEPICKER` 11→11、`CHECKBOX` 4→4、`PICKERBOX` 5→5。
- 4 棵有 `(unassigned)` 组（锚点没盖到的段：LOCKAPP / PERSONAHOST / SLIDER + 1）。
- **还没 class 分组的 47 棵**（本批 113 − 53）：`APPLICATIONSPAGE`（22 class 但 9 条 record 的
  `class` 字段是 null）、`GRIDCELL` 等 —— record 在但没对上 class 名，仍走「共用 this」、
  `classGroups: null, classwise: false`。等 classwise 把 record→class 配全（或 record 扫描放宽）再跑一遍
  同一条命令即可：`python3 uix_tree.py --batch`。

---

## 开始屏网格几何（`startgrid.md`，2026-12-18 晚 4）

- 新文件 **`uix/startgrid.md`**（只读推导，没改别的）。
- CELLTYPES(uib_01)：CellSize{Width,Height}、CellLocation{X,Y}、CellRectangle{Left,Top,Right,Bottom} 皆 **Int32 格坐标**；
  `Width=Right−Left`、`Height=Bottom−Top`（uib_01 trace）；CELLADAPTER(uib_36) 默认 CellRectangle=(0,0,1,1) 单位格。
  单位是**格不是像素**。
- **格跨度表（TILETEMPLATEFOLDER uib_21 的 symbol 赋值，const 真值对过）**：
  MediumPremierTileSize 2×2、LargePremierTileSize 4×2、SmallGridSize 2×2、MediumGridSize 3×3、
  MediumGridWithTitleSize 3×2、LargeGridSize 6×3、LargeGridWithTitleSize 6×2。
  GRIDCELL 里 `CellSize==CellSize(1,1)`；GRIDDRAG 里 CellSize(4,2)。
- **TileSize 是 i32 enum**（无成员名）：op32 比较里出现取值 **0/1/2**（各模板）+ **3/4**（只有 GRIDADAPTER）；
  名字映射查不到（DataTable 只有散串 small/medium/large）→ 表里标了候选。
- 网格模型读的几何属性（prop#）：`CellsPerRow`#380、`NumberOfRows`#994、`CellPixelSize`#939、`CellPixelSpacing`#940、
  `RepeaterMargins`#977、`ScrollerMinimumWidth`#978、`ExpandedGroupHeaderHeight`#292、`ExpandedGroupFooterHeight`#294、`ExpandedGroupCell`#297 …
- **关键未知**：`CellPixelSize/CellPixelSpacing/CellsPerRow/NumberOfRows` 在 47 个 startmenu trace 里**只有读、没有任何赋值**
  → 像素尺寸与列数来自 native（StartUI）侧，UIB 里挖不到；GRIDMODEL(uib_42) 没有 symbol 块名（sym#1=4 只是候选列数）。

---

## 「系统 UI 全景图」`SYSTEMUI-MAP.md`（`systemui_map.py`，2026-12-18 21:10）

`python3 systemui_map.py` → **`uix/SYSTEMUI-MAP.md`**（55,380 B，397 行）。
只读 `sysui/inventory.json` + `uix_blob_names.json` + `trees/*.json`，不改别的。**是 trees/ 21:09 那一版（classwise 版）的 snapshot**：
nodes 合计 9,239 / roots 5,076 / classes 1,350（200 棵树）。

内容：
- **§0 总览**：708 blob = 523 有对象区 + 58 空 + 127 datatable；**有树 200（192 有对象区 + 8 空）**，有对象区但无树 331；
  树按 dll：ShellChrome 104 · startmenu 47 · uixmobile 49。
- **§1 屏幕 / 界面 → blob → 树 → 节点数**（每行 `名字 | dll | blob(uib_NN) | 树 file(link tree_view/) | nodes | 状态`），共 13 张表 222 行：
  1.1 开始屏（STARTPAGE 104 / APPLICATIONSPAGE 145）· 1.2 开始屏骨架 Grid/卡片/数据/样式（24 行）·
  1.3 **磁贴模板 TILETEMPLATE***（21 startmenu 有树 + TILEPINNEDNOTIFICATION + ShellControls 3 个无树 + FLIPTILE/PEOPLETILE 无树，27 行）·
  1.4 **状态栏/系统托盘**（STATUSTRAY* + SYSTEMTRAY* ×12 + CLOCK，15 行）· 1.5 **Action Center**（ACTIONCENTER* ×7 + QUICKACTION* ×3，10 行）·
  1.6 **锁屏**（DEVICELOCK* ×6 + LOCKAPP/UNLOCK/BIOMETRICUNLOCKFEEDBACK，9 行）· 1.7 任务切换器/任务栏（TASKSWITCHER 182 / TASKBAR 24）·
  1.8 **应用栏**（APPLICATIONBAR* ×4 + APPBARSIPHOST）· 1.9 **SIP**（SIP 164 / SIPHELPER）· 1.10 **键盘/输入**（KEYPAD* 有树 + Phone/PhoneShellUI keypad + FingerKB 13 个，18 行）·
  1.11 **Splash**（SPLASHSTRINGS 57 个里只有 ShellChrome 那个有树（空 blob，1 node）；RWSPLASHTRACE）·
  1.12 常见控件（uixmobile 48 棵，按 nodes 降序）· 1.13 ShellChrome 其余 58 棵。
- **§2 统计**：200 棵树里 **nodes 最多 15**（ANIMATIONS 727 · LIST 415 · STYLES__uixmobile 396 · TILETEMPLATEGAMES 238 · PAGE 209 · TASKSWITCHER 182 …）
  和 **roots 最多 15**（STYLES__uixmobile 393 · ANIMATIONS 292 · LIST 264 · PAGE 156 · DATA__ShellChrome 109 …）。
- **§3 附录**：A 全部 200 棵树（名字/树页链接 | dll | blob | nodes | roots | classes | insns | 状态）；
  B 其它 dll 的 `.uix` blob（≥3 个的 33 个 dll：oobeeng 34 · PhoneShellUI 23 · ShellControls 20 · CommsAppsShared 16 …，全带例子）；
  C 复现命令。

状态图例：**有树**（有 trees/<NAME>.json + tree_view/<NAME>.html）· **无树**（blob 有对象区但无树）·
**空**（objectStart==objectEnd 的常量/类型表；其中 8 个仍有 1 个 `this` 节点的空树）。

⚠ 同一次还重跑了 `python3 tree_view.py --all`（trees/ 21:09 换了 classwise 版，旧 tree_view 是 20:20 的）：
200 页 + index 都重生成了；其中 20 页的「每节点 pc」暂时为空（那 20 个 trees json 的 nodes 数目跟现在
`uix_tree.build_tree()` 重跑的对不上 = 那几棵树是旧版，等 `uix_tree.py --batch` 再刷）；其余 180 页 pc 有。
顺带把 `tree_view.node_pcs` 的比较放宽成「只比 type/typeIndex/props，`this:` 节点名归一」以适配新版 uix_tree
（新版节点多了 `class` 键、`this:` 改叫 class 名）。

---

## 状态栏 / 系统托盘布局（`statusbar.md`，2026-12-19）

- 新文件 **`uix/statusbar.md`**（只读 15 棵 ShellChrome 状态栏树 + SYSTEMUI-MAP §1.4）。
- **SYSTEMTRAY(uib_72)** classGroups = `(unassigned)/SystemTray/AccessibleSystemTray`：
  Root（Alignment [4,1]）→ SystemTrayFull(VerticalFlow) → SystemTrayBody(Dock) = `SystemTrayStacks`
  {`LeftStackIconRepeater`(Left) · `RightStackIconRepeater`(Right)} + **`ClockPanel`** + `SystemTrayExtended`(Dock)；
  **4 个 `SystemTrayIcon` 节点 (n27–n30) = 4 个图标槽**；输入 n25 TouchHandler(ClickType 8)/n26 LeftClicker(1)。
- **时钟**：SYSTEMTRAYCLOCK (Root HorizontalFlow Alignment [3,1] → RotateRoot → `SystemTrayClockText`) +
  SYSTEMTRAYCLOCKTEXT（`Text` 节点 Font=`?static.ClockFont`、BoundsType 7、CenterPointPercent [.5,.5,0]）+ CLOCK(2 节点)。
- **图标盒**：SYSTEMTRAYICON Root CenterPointPercent [.5,.5,0]；Graphic/Overlay/Underlay 的
  Min/MaxSize = `?static.SystemTray_IconSize`；Text Alignment [2,2]、BoundsType 7。
- **STATUSTRAY** = 另一套：Padding [4,0,4,0]、ChildAlignment [2,4]；STATUSTRAYITEM Background
  **Min/MaxSize=[32,0]**、Icon Alignment [2,2]、ClickType 105 → 32px 宽小状态项。
- **能读到的数**：Alignment [4,1]/[3,1]/[2,2]、Padding [4,0,4,0]、32×0、CenterPointPercent、
  Alpha 0.5、BoundsType 7、FontSize 9.75/7.5/9.0（SYSTEMTRAYSTATICRESOURCES n2–n4）。
- **unknown**：`SystemTray_IconSize / _IconRepeaterSpacing / …LeftStack…Margins / RATMinimumSize /
  IconRightExtendedMinMaxSize / ClockFont / FontFaceNormal` 全是 `?static.*`；**绝对坐标和 24,58/28px 在 UIB 里没有**
  （树只给布局/对齐），「4 条信号、电池 W-90,40,44,22」仍算 lead 拍的 —— 骨架（4 个 SystemTrayIcon + ClockPanel + 左右栈）对得上。

---

## 本地化显示名（zh-CN resources.pri）2026-12-19

问题：`native/scene_final.json` 的 tile label 一直是包名段（Calls/Messaging/Outlook…），
因为 appx manifest 的 `DisplayName="ms-resource:AppListName"` 等要 resources.pri 才能解。

做法（全逆向，不手写翻译）：
- `uix/pri.py`：`mrm_pri2` 文件格式的最小解析器（头 + 32 字节 section 表 + `[mrm_dataitem]`
  段：u16 count、count 个 (u16 off, u16 len) 对、数据区；字符串 UTF-8 / UTF-16LE 混用；
  Music/Video 的 item 是 (u32 off, u32 len) 指针）。实测于 Calculator/Calls/Music/Settings。
- 抽取：`uix/pri/` = 16 个 appx 的基础 PRI；`uix/pri/zh/` = 各 appxbundle 里
  `*_language-zh-hans.appx` 的 resources.pri；`uix/pri/Cortana.pri` = SystemApps Cortana。
- 对齐：base PRI 与 zh-hans PRI 的 dataitem 块按「块内字符串数相同」配对，块内按索引一一对应
  （同一张字符串表只换语言）。中文名 = base 里 app 名（Phone/Messaging/People/Camera/Alarms/
  Maps/Store/Get Started/Calculator…）所在索引的 zh 字符串。
- 结果：`uix/appnames.json`（每个包：zh/en/key/src）。
  例：Calls Phone@80→电话；Messaging@510→消息；People@25→人脉；Alarms@1871→闹钟；
  Camera@235→相机；Maps@480→地图；Store@378→应用商店；Get Started@15→入门；Calculator@5→计算器。
- 特例（非对齐，按各自证据）：
  - YellowPage：PRI 内 `114 查号`（+ `114 查号是一款黄页应用`）
  - Cortana：Cortana.pri 0x5cf44 独立字符串 `小娜`
  - Outlook mail/calendar：zh PRI block0 idx2/3 `邮件`、idx6/7 `日历`（manifest 的
    `AppManifest_MailMobile_DisplayName` / `AppManifest_CalendarMobile_DisplayName`）
  - QQ（889eb42f…xap）：WMAppManifest `<App Title="QQ" ProductID="{b45f0a5f-…}">`
  - 照片（2x2 的 `{FCA55E1B-…}`）：provxml `mpap_Microsoft.Windows.Photos_003.provxml`；
    zh PRI `照片`；同时修了 scene_final.py 的 GUID 搜索大小写问题
  - OneDrive：zh PRI 独立 `OneDrive`；Music `音乐` / Video `视频` 独立字符串
  - Settings：zh PRI 含 `设置`（XBF 资源包，未对齐到具体 key）→ 标 derived
- `native/scene_final.py` 现在从 `uix/appnames.json` 取 label（Outlook 按 AUMID 分 mail/calendar）；
  重新生成后 tile art 17/20（Cortana / QQ / OneDrive 无图）。
- 自检：`python3 native/check_evidence.py` 通过。
