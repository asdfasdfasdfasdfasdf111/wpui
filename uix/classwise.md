# class ↔ 代码段 配对（`uix/classwise.py` → `classwise.json`，2026-12-18 晚）

目标：`uix_tree` 的「多 class 共用一棵 `this`」问题。这里给出能站得住的配对证据。

**TL;DR**
1. **最硬的证据 = type-export-definition 记录**（本轮把形状解出来了）：
   记录**按 typeRefs 顺序**出现，记录里带 `initProperties / initLocalsInput / initContent`
   + `Initial/Final/Refresh` 三个 offset 数组 → **直接给出「这个 class 的段集合」**。
   244 个有 class 的 blob 里 **199 个扫到记录**（1183 条），其中 **85 个 blob 记录数 == class 数**
   → 可以整表配对（346/346 个 class 拿到 ≥1 段；这些 blob 3625 个段里 1551 段 = **42.8%** 被覆盖）。
2. **symbol block → class**：用模块 member 表的 owner type 投票，309 个 strict block 里 **207 个唯一命中**
   （143 个是「所有名字都是该 class 的成员」的满票）；25 歧义 / 77 无票。
3. **symbol block 的下标不是「块内 0..n-1」**：`uix_sections.scan_symbol_blocks` 的 `a == i` 判据会漏块。
   放宽后 309 → **817** 个同形块（88 个 blob 有新增）。→ op8/9/11/46 的 u16 是**该 class 的 symbol 槽位号**。
4. **段 → class 的 slot 包含法**只在「所有 class 都有 block」的 4 个 blob 里立得住
   （19 唯一 / 2 歧义 / 26 无符号）；这 4 个里 record 给的 (class, 段) 有 9/10 落在 slot 候选集 → 两路互证。
   **uib_01 完全配上了**（3 class = 3 block = 5 段，三路证据一致）。

---

## 1. type-export-definition 记录（新解）

记录形状（在 `[sectionsEnd, objectStart)` 里，**按 typeRefs 顺序**逐个出现）：

```
u16 typeDepth                       (1..8；证据：uib_10 各 class 的基类链深度对得上)
typeDepth > 1:  u16 baseTypeIndex ; u32 baseHash(?)      # 实测 depth>1 时多 6 字节
u32 initPropertiesOffset / initLocalsInputOffset / initContentOffset    (-1 = 无)
[pad 到 4 字节]
u32 n + n×u32   InitialEvaluateOffsets
u32 n + n×u32   FinalEvaluateOffsets
u32 n + n×u32   RefreshGroupOffsets
（后面还有 listenerCount / symbolRefCount / symbol 表 / 属性 / methods —— 这一轮没继续解）
```

**判据（扫描）**：深度 1..8；depth>1 时 base < TypeImports 数；3 个 offset ∈ {-1, < objectStart}；
对齐后 3 个数组 count ≤ 200 且值 < objectStart；**每个非 -1 offset 必须是段的起点**（100% 命中）；
`(a1,a2,a3)==(0,0,0)` 的退化命中（大片 0 区）跳过。

**顺序 = typeRefs 顺序**（强证据）：
- **uib_01** 3 条记录：p=92 / 261 / 429，`initProperties = 0 / 27 / 76`
  ↔ 段 0 / 1 / 4（`pc` 0 / 27 / 76）↔ 恰好是 CellSize(Width,Height) / CellLocation(X,Y) / CellRectangle(L,T,R,B) 的初始化段。
- **uib_10** 12 条记录 ↔ 12 个 class，`base` 名字全部对得上：
  StartPagePanoramaStyle→`427 PanoramaStyle`；HidingPanoramaPane→`428 PanoramaPane`；
  QuickLaunchPane / ApplicationListPane→`429 HidingPanoramaPane`；
  StartPanoBackgroundPane→`431 PanoramaBackgroundPane`；AccessiblePanoramaNavigation→149；PanoramaNavigation→147。
  （`baseHash` 一栏只有 HidingPanoramaPane 那条正好 == 它的 typeRefs hash，其余不在本文件 typeRefs 里 → 先记未知。）

**uib_10 的 12 个 class 段集合**（`-` = -1）：

| # | class | depth | base | initProps | initLocals | initContent | finalEval |
|---|---|---|---|---|---|---|---|
| 0 | StartPagePanoramaStyle | 3 | 427 | 0 | - | - | 0 条 |
| 1 | PanoramaBackgroundModel | 1 | - | 105 | - | - | 0 |
| 2 | HidingPanoramaPane | 2 | 428 | 298 | 347 | 331 | 195,217,243 |
| 3 | GridHelper | 1 | - | 381 | - | - | 0 |
| 4 | QuickLaunchPane | 3 | 429 | - | 891 | 866 | 447,455,468,478,498,533,558,602 |
| 5 | ApplicationListPane | 3 | 429 | - | 1260 | 1229 | 927,935,948,958,1011,1019,1036,1069,1102 |
| 6 | StartPage | 1 | - | 6351 | 6613 | 6438 | 25 条 |
| 7 | DarkenEffect | 1 | - | 7174 | 7297 | - | 6926,6945,6957 |
| 8 | StartPanoBackgroundPane | 2 | 431 | - | 8900 | 8860 | 10 条 |
| 9 | BackgroundParallaxWrapper | 1 | - | - | 9083 | 9067 | 0 |
| 10 | AccessiblePanoramaNavigation | 2 | 149 | - | 9123 | - | 9090 |
| 11 | PanoramaNavigation | 2 | 147 | 9444 | 9601 | 9471 | 9127,9139,9167,9233 |

（上表「段号」就是 `classwise.json` 的 `independent segments[i].seg`，pc 见 `pc0`。）
> 语义抽查：QuickLaunchPane.initContent=866 正是 `ConstructObject #423 TileGrid` 那段；
> ApplicationListPane.initContent=1229 是 `ConstructObject #445 ApplicationsPage` 那段 —— 名字对得上。

**统计**（244 个有 typeRefs 的可读 blob）：
- 199 个 blob 扫到记录（1183 条）；85 个 blob 记录数 == class 数（**整表可配对**）；114 个只有 partial。
- 85 个整表 blob：346/346 class 至少 1 段；1551 / 3625 段（42.8%）被 record 覆盖。
- 其余段 = 方法（record 后半部的 MethodTable，未解）+ listener group + 未扫到的记录。
- 覆盖最多的：uixmobile/uib_17（55 class，305/738 段）、uixmobile/uib_22（46 / 186/421）、
  startmenu/uib_10（12 / 86/218）。

## 2. symbol block ↔ class：member-owner 投票

方法：block 的符号名字 → 模块 member 表（1317/3116/3187 条那个）的 `typeIndex`（owner）→
TypeImports 名 → 在本 blob 的 typeRefs 里投票。

| 量 | 数 |
|---|---|
| strict block（`uix_sections.scan_symbol_blocks`） | 309 |
| 唯一投出一个 class | **207**（其中 143 个 = 全部名字都命中，满票） |
| 票数并列 | 25 |
| 无票（名字不在 member 表 / owner 不在 typeRefs） | 77 |

例子：
- uib_01：3 个 block 全部满票 —— `[Width,Height]→CellSize`、`[X,Y]→CellLocation`、`[Left,Top,Right,Bottom]→CellRectangle`。
- uib_10：`@624 [BackgroundImageChanged,...] → PanoramaBackgroundModel`（7/7）、
  `@1304 [ExitRearrangeRequested,...] → GridHelper`（5/5）；`@240` 的 8 个名字（AllowWrap/BodyMargins/…）
  **不在 member 表** → 无票（它们是那个 class 自己的属性，不是 import 成员）。
- 局限：只有 startmenu / ShellChrome / uixmobile 三个模块能找到 member 表（`uix_tree._find_member_table`），
  PhoneShellUI / ShellControls 的块没有票。

## 3. 修正：symbol block 的 u16 不是「块内下标」

`uix_sections.scan_symbol_blocks` 要求每条 `(u16 a, u16 origin)` 的 `a == i`（0..n-1）。
**uib_10 @0x240 反例**：n=8，`slots = [21,10,17,13,14,12,22,23]`，origin 全 1（Properties），
flag 全 0x100，名字 = AllowWrap, BodyMargins, SolidBackgroundColor, LeftLockAlignmentOffset,
RightLockAlignmentOffset, ContentSpacing, AllowIntroAnimations, AllowInputOnOffscreenPanes。
→ 是货真价实的 symbol block，但 slot 不连续。

放宽 `a==i`（其它形状不变：`u32 n; n*(u16 slot,u16 origin); u32 6n; n*(u32 nameIdx,u16 0x100)`）
后：**309 → 817 个块，88 个 blob 有新增**。
例：uib_12 从 0 个 → 16 个（Font / BackgroundColor / IndicatorHeight / Padding …）；
uib_02 从 0 → 3 个（Graphic / BorderlessButtonStyle / BackgroundImage …）。

含义：op8/9/11/46 的 u16 是**该 class 的 symbol 槽位号**（块是该 class 的稀疏 symbol 引用表），
不是数组下标。覆盖仍然很不够：全部 235 个 blob 里用到的 6931 个 slot，strict 块只覆盖 1150、
放宽后 1568 → 大量 class 的 symbol 表还没被扫到（槽位空间最大到 81，如 uib_10）。

## 4. 段 → class（slot 包含法；只在 complete blob 可信）

「段用的 slot 集合 ⊆ 某 class 的 block slot 集合」→ 候选 class。
**前提是「该 blob 所有 class 都有 block」**（否则候选集会漏 class —— 见下）。
满足的只有 4 个 blob：`startmenu/uib_01.bin`、`startmenu/uib_36.bin`、
`ShellChrome/uib_14.bin`（Clock）、`ShellChrome/uib_84.bin`（TilePinnedNotification）。

- 4 个 blob 的段：19 唯一 / 2 歧义 / 26 无 symbol 操作数。
- 跨证据：这 4 个里 record 给出的 (class, 段) 落在 slot 候选集里的 = **9/10**。
- ShellChrome/uib_14：1 class（Clock），block `@184 [0..3]→DateTime,Enabled,Shell,UpdateTime`，
  6 段全归 Clock（slot 法唯一）。
- ShellChrome/uib_84（TilePinnedNotification，5 slot）：8 段全归它。

**uib_01 完整配对（三路证据合一）**：

| class | block（offset / slots / names） | 段（seg, pc0..pc1） | 证据 |
|---|---|---|---|
| CellSize | @132 / [0,1] / Width,Height | seg0 (0..26) | record initProps=0；段里 `JumpIfDictionaryContains`+`WriteSymbol2` sym 0/1 |
| CellLocation | @300 / [0,1] / X,Y | seg1 (27..53) | record initProps=27 |
| CellRectangle | @468 / [0..3] / Left,Top,Right,Bottom | seg2 (54..64)、seg3 (65..75)、seg4 (76..128) | record initProps=76(=seg4)；seg2/3 的 slot 集合 {0,2}/{1,3} 只能落 CellRectangle（= Right−Left / Bottom−Top） |

⚠ seg0/seg1 的 slot 都是 {0,1}：slot 法给候选 [0,1,2]（3 个 block 都含 0,1）→ 有歧义，靠 **record 顺序** 定。

**反例（为什么 slot 法不能外推）**：uib_10 的 QuickLaunchPane 的 record 段里 866 的 slot 集合 = {2}，
slot 法候选只有 [1,3]（只有 PanoramaBackgroundModel / GridHelper 有 block）→ 冲突。
原因是 QuickLaunchPane 的 block 没扫到，候选集不完备。**所以「207 个 block 投出 class」≠「段都能分」**：
non-complete blob 的 slot 候选只能当「不会是这个 class」的否定证据，不能当肯定。

## 5. 还缺 / 下一步

1. **记录扫描只到 199/244（完整 85）**：剩下 45 个 blob 没记录 / 114 个 partial。
   下一步应做「顺序解码」：解完 record 后半段（listenerCount / symbolRefCount / symbol 表 /
   totalProps / properties / methods），按记录长度推进，而不是按位置形状扫描。
2. **record 后半段 = 剩下的 57% 段**（方法偏移 MethodSchema.Offset、listener 组）→ 解完能 100% 覆盖。
3. **记录↔class 的绑定靠「顺序 == typeRefs 顺序」**（uib_10 的 base 名、uib_01 的 offset 都对上）。
   可再加一条独立校验：`baseHash`（depth>1 多出的 u32）若真是 base 的类型 hash。
4. symbol 块 ↔ class 的 member 投票：PhoneShellUI / ShellControls 缺 member 表（`_find_member_table` 失败）。
5. slot 空间还大（6931 个用到、只 1568 覆盖）→ 需要找齐各 class 的 symbol 引用表。

## 6. 复现

```
python3 uix/classwise.py        # 写 classwise.json（244 blob），打印摘要
```
`classwise.json` 每个 blob：
`classes[]`（name/hash）、`blocks[]`（off/n/slots/names/vote/class_name/exact）、
`segments[]`（seg/pc0/pc1/n/slots/cands/class_）、`class_segments`（slot 法）、
`export_records[]`（p/depth/base/initProps/initLocals/initContent/arrays/offs/class）、
`class_segments_record`、`cross_check`。
