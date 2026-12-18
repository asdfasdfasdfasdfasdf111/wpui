# 开始屏网格几何（startgrid）—— 从 trees / trace / consts 里挖出来的

2026-12-18 晚。只写「能从 UIX 数据里对出来」的东西；对不上的明确标 **候选/未知**。
用到的原料：
`trees/*.json`（uix_tree）、`uix_vm.py` trace（uix_vm 全 47 个 startmenu blob，/tmp/sm_traces）、
`uix_consts.table_for_blob(...)`（常量真值）、`uix_vm.symbol_blocks(...)`（symbol 名）、
`uix_blob_names.json`（resname↔index）、`uix_typeids.py`（TileSize 等 enum host）。

---

## 1. Cell 的三个基本类型（CELLTYPES = startmenu uib_01）

`classes`（typeRefs）= **CellSize / CellLocation / CellRectangle**（3 个 class，8 个 symbol：3 block）。
trace（uib_01, 35 insns）把每个字段的语义都读出来了：

| class | prop (member#) | 类型 | 说明 |
|---|---|---|---|
| CellSize | Width #318, Height #319 | Int32 | 纯值（默认 ConstructObject Int32=0）|
| CellLocation | X #287, Y #288 | Int32 | 纯值 |
| CellRectangle | Left #282, Top #283, Right #284, Bottom #285 | Int32 | 纯值 |

**求值（uib_01 trace）**：
- `Width = Right − Left`（pc 54: LookupSymbol Right → Left → op32 MathSubtract → ReturnValue）
- `Height = Bottom − Top`（pc 65 同）
- 独立 symbol 块顺序：block0=[Width,Height] → block1=[X,Y] → block2=[Left,Top,Right,Bottom]，与 lead 之前的验证一致。

**单位是「格」，不是像素**：
- CELLADAPTER（uib_36）只造了一个 `CellRectangle`，`Left=0, Top=0, Right=1, Bottom=1`（trees/CELLADAPTER.json n2，trace 里 4 条 PropertyInitialize 的 const 是 #333=0 / #398=1）→ 默认「一个格 = (0,0)-(1,1) 的单位矩形」。
- 同类型的 CellRectangle 在 ShellChrome 里出现过 1,3,8,9,15,18,96,105 之类整数（上一轮 README）→ 整数格坐标，不是浮点比例。
- **没有在 startmenu 的 UIB 里找到「每格 = N 像素」的常数**（见 §5）。

## 2. CellSize 的取值：模板占的格跨度（不是像素）

`CellSize` 在 startmenu 里以 const 表赋值的地方：

**TILETEMPLATEFOLDER（uib_21）开头一段直接给 7 个「格跨度」symbol（trace pc 7–193，const 真值都对过）**

| symbol | Width | Height | 用到的 const |
|---|---:|---:|---|
| MediumPremierTileSize | 2 | 2 | #295=2 |
| LargePremierTileSize | 4 | 2 | #61=4, #295=2 |
| SmallGridSize | 2 | 2 | #295=2 |
| MediumGridSize | 3 | 3 | #10=3 |
| MediumGridWithTitleSize | 3 | 2 | #10=3, #295=2 |
| LargeGridSize | 6 | 3 | #309=6, #10=3 |
| LargeGridWithTitleSize | 6 | 2 | #309=6, #295=2 |

→ 命名上看：**「Premier」= 首屏顶部磁贴：Medium 2×2、Large 4×2**；
   **Grid 系列 = 文件夹/分组：Small 2×2、Medium 3×3、Large 6×3（带标题矮 1 格）**。
   （注意：Large 4×2 就是通常说的「宽磁贴」，这里没有 4×4 的 4×4 档。）

其它 CellSize 常量：
- **GRIDCELL（uib_38）**：`CellSize == CellSize(1,1)`（trace 3412–3430，const #398=1）→ 用「1×1」做小磁贴判断分支。
  `ChangeSizeMediumToSmall` 等动画名跟这个比较相邻。
- **GRIDDRAG（uib_39）**：`CellSize(4,2)`（tree n9：Width=4, Height=2）；n8 的 CellSize W/H 是 `?sym#24/#25`（未定）。
- **FOLDERGRID（uib_46）**：`FolderGridCell` 两个节点 `TileSize=1`（n46）/ `TileSize=2`（n47）；
  `FolderTileSize/FolderCellSize` 是 `?sym#0/#1`。
- **TILETEMPLATEFOLDER 里 TileSize 判断**：`Size == 1 or Size == 0` → 走 SmallGridSize 那条（trace 755–790），
  即 TileSize 0/1 是小格子；`Size == 2` 之类走更大（`LargeGridSize` / `MediumGridWithTitleSize`，见 322–381 的 symbol 读取）。

## 3. TileSize 枚举（int32）

`TileSize` 是 i32 host（uix_typeids：208 处 op32 比较，Eq:171/Neq:37），**在 UIB 字符串里没有枚举成员名**。

从 `op32 Operation type="TileSize"` 的另一侧常量（uix_consts 真值）能看到的取值：
- **0, 1, 2** —— 模板里最常用（@TokenTemplate 和 @dll://StartMenu 两套 TileSize 都只比这三档）：
  `#194/#195=0, #192/#193=1, #190/#191=2`（多份同值常量）。
- **3, 4** —— 只在 **GRIDADAPTER（uib_05）** 见到：`Size == 3 (#208)` 或 `Size == 4 (#210)` → 「大格 / 不是小格」判定（trace 384–405）。
- 别的模板（uib_13 的 `Model.Size == 2` 是 `@dll://StartMenu` 的 TileSize；uib_45/46 也是 0/1/2）。

**没有** 在 UIB 里找到 0/1/2/3/4 与 "1x1/2x2/4x2" 的名字对应表（DataTable 里只有 `small/medium/large`
三个散字符串，未在常量表里被引用）。可用的**间接对应**（就是上面 §2 的格跨度表）：
  MediumPremierTileSize 2×2、LargePremierTileSize 4×2。
→ 建议读法（**候选**）：`0=small(1×1)`, `1=medium(2×2)`, `2=large/wide(4×2)`, `3/4` 是更大的变体（4×4 / 分组等，未定）。
（GRIDCELL 里另有 `Size == CellSize(1,1)` 的 CellSize 比较，那个是格跨度、不是 TileSize，别混淆。）

## 4. 网格模型读的属性名（GRID uib_37 / GRIDCELL uib_38 / GRIDSCROLL uib_43）

**Grid（uib_37）读 GridModel/ScrollModel 上这些几何属性**（prop# = member index）：

| prop# | 名字 | 出现位置 |
|---:|---|---|
| 380 | `CellsPerRow` | GRID trace pc 8（Listen watchIndex=380）、pc 2630；GRADAPTER 90 |
| 994 | `NumberOfRows` | GRID pc 23（Listen watchIndex=994）|
| 939 | `CellPixelSize` | GRID pc 3010（.Y 相乘当 Magnitude）；GRIDADAPTER 8530/8567 |
| 940 | `CellPixelSpacing` | GRID pc 423/455/2886/4921（造 Inset 的 Margins、Y）|
| 977 | `RepeaterMargins` | GRID pc 282/2462/2735 |
| 978 | `ScrollerMinimumWidth` | GRID pc 292/2752 |
| 254 | `Size` / 46 `Height` → `ViewportSize` (sym#10) | GRID pc 302/308/2877 |
| 292 | `ExpandedGroupHeaderHeight` / 294 `ExpandedGroupFooterHeight` | GRID pc 413/445/1620/1636 |
| 297 | `ExpandedGroupCell` | GRID 2863/2933 |
| 959 | `GridModel` / 960 `ScrollModel` / 962 `CellPositionerType` | GRID 各处 |

**GRIDCELL（uib_38）**：`CellsPerRow`（prop 380，pc 2621）、`PositionsChanged`（prop#381 的监听）；
symbol 块 2 是动画常量：`DragHoldDelay`, `ClickToRearrangeDuration`, `RearrangeTileScale`,
`LargeRearrangeTileScale`, `RearrangeListScale`, `FloatingTileScaleForFolderCreation`,
`RearrangeIdleAlpha`, `DragAlpha`, `MinimumExpandDelay`, `PositionXExpandDelayMultipier`,
`PositionYExpandDelayMultipier`（GRIDCELL 的 symbolBlocks[2]，无数字，都是动画参数名）。
**GRIDSCROLL（uib_43）**：symbols `FirstFloatScrollInterval`, `RepeatPageInterval`, `FloatScrollAreaPercentage`；
常量里 `#1180 = 166.66660 (f32)`、`#1186 = 1000.0 (f32)` → 像滚动时间（ms）/百分比用，**不是几何**。

**static 风格常量（只读到名字，数值不在 UIB 里）**：
`GridFolderDividerSize` #1137、`GridFolderExpandedGroupLabelMargins` #1134、`GridFolderTopDividerMargins` #1040、
`GridFolderBottomDividerMargins` #1041、`GridGroupHeaderHeight` #295、`GridGroupFooterHeight` #296、
`GridGroupHeaderRearrangeHeight` #293、`GridRearrangeZoomInflateAmount` #984、`AppListHorizontalSpacing` #916、
`QuickLaunchGridCellSpacing` #47（GRIDCELL 1623）、`AppIconSize` #76、
`RawPixelsPerViewPixel`（DPI 缩放，处处用来乘）……
—— 这些 static 的「值」没有出现在任何 startmenu 常量/树 props 里（树里只留 `?static.XXX` 字符串）。

**GRIDMODEL（uib_42, GridModelBase/GridModel/NavigationDirection）** 的初始块（trace pc 278–441）：
- `sym#1 = 4`（const #61）← **候选**：CellsPerRow 的默认列数（4 列）；但该 blob 的 symbolBlocks=0（没名字），未证。
- `sym#7 = 0.5`（const #103）、`sym#4/#6/#11 = Boolean`、`sym#10 = CellRectangle`、`#12 = Command(Priority=2)`。
- 其余是 `ScreenMargin / TopPadding / LeftPadding / ScrollerNormalStyle / BottomPadding` 之类的 padding 判断
  （pc 122–201 等），和 `CellLocation`(X/Y) / `CellRectangle`(Left/Top/…) 的换算（pc 527–876）。
- 没看到它给 `CellPixelSize/CellPixelSpacing` 赋值 → 见 §5。

## 5. 没找到 / 未知（重要）

1. **每格的像素尺寸（CellPixelSize / CellPixelSpacing）在 UIB 里没有赋值点**：
   全部 47 个 startmenu trace 里 `CellPixelSize` 只在 uib_05/37、`CellPixelSpacing` 只在 uib_37 以
   `PropertyGet`（读）出现，没有任何 `PropertyAssign/PropertyInitialize` 给它写 value；
   `CellsPerRow`/`NumberOfRows` 也只读不写。→ 由 GridModel 的 native 侧（StartUI c++）算出来，UIX 只消费。
   所以 **像素值/列数在 UIB 里挖不到**；要么去 StartUI 的 c++（native）找，要么只能推。
2. **TileSize 枚举成员的字符串名**：DataTable/typeImports 里没有 `SmallTile=0` 之类名字
   （只有 `small/medium/large` 三个小写散串，未在常量表被引用），0..4 的语义映射只是候选。
3. **GRIDMODEL 没有 symbol 块名**（uix_sections.symbolBlocks=0）→ `sym#1` 到底是不是 CellsPerRow 未证。
4. 树是 block-sweep 近似（`trees/*.json` 的 meta.note 原话）：`this.Content` 合并了所有 class 的
   initializeContent、roots 很多；几何数值只在「恰好被赋值到一个 const 且没被 HK 剥掉」时才会出现
   （比如 §2 的格子跨度表就是靠这个拿到的）。
5. `CellSize` 也用在**非几何**场合（如作为 `GridCellPositioner` 的键、`Size == CellSize(1,1)` 的分支），
   别把 `TileSize`（enum）和 `CellSize`（格跨度 struct）混成同一个东西：**TileSize=i32 enum，CellSize={Width,Height}:Int32**。
