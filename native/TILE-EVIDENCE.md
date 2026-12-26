# 磁贴 UI 的证据账（按 REA 口径：observed / inferred / unknown）

来源：`../uix/trees/TILETEMPLATEDEFAULT.json`（= `startmenu/uib_31.bin` 对象区字节码 → uix_vm/uix_tree 解出的树）

## 观察到的（observed）
| 事实 | 证据 |
|---|---|
| 模板树根：`this:TemplateDefault → Content → GroupHeader "Root"` | TILETEMPLATEDEFAULT n1/n3 |
| `HighContrastBorder`（StretchingPolicy=1） | n4 |
| `BackgroundGraphic`（Layout="Dock", HorizontalAlignment=1）→ 子：Badge、ShortNameTextPanel | n5 |
| **Badge** = `BadgeCountOrGlyph`，`Alignment=[3,3]`，`LayoutInput="Right"`，`AutomationId="NotificationIndicator"` | n6 |
| **ShortNameTextPanel** = downloadState，`Alignment=[1,3]`，`LayoutInput="Client"` → 子 `Invoke_Invoke "ShortNameText"`（BoundsType=7, Style→n9） | n7/n8 |
| Style n9 = `RecentlyAlpha`：`FontFace=?static.FontFaceNormal`，`FontSize=?static.TileTemplateTileTitleFontSize` | n9 |
| 同类模板同构：TILETEMPLATEFLIP（NotificationIndicator [3,3] / TitleTextPanel [1,3]）、TILETEMPLATEMETROCOUNT（TitleText [1,3]）、… | trees/TILETEMPLATEFLIP.json n11/n12、TILETEMPLATEMETROCOUNT.json n8 |
| 磁贴的图来自 appx 的 `Square150x150Logo`（manifest 字段） | AppxManifest.xml；`tile_art.py` 抽出 16/20 |
| 磁贴位置/大小：`LayoutModification.xml` 的 Column/Row/Size（20 块） | 镜像 ProgramData 的 StartLayout 包 |
| 磁贴跨度（格）：`TILETEMPLATEFOLDER` 的 CellSize 常量 2×2 / 3×2 / 3×3 / 4×2 / 6×2 / 6×3 | startgrid.md |
| 格坐标 1×1 = `GRIDCELL` 的 CellSize{1,1} | trees/GRIDCELL.json |

## 推断的（inferred，有依据但不是直接读到的）
- `Alignment` 数值语义：`Unspecified=0, Near=1, Center=2, Far=3, Fill=4`（Zune 4.8 `Microsoft.Iris.Layout.Alignment` 枚举；
  WP 1289 未单独验；→ [3,3]=右下、[1,3]=左下 与 WP 磁贴观感一致）
- `Square150x150Logo` 按整格铺满（150×150 资产对应 150×150 磁贴）；之前 60% 是我拍的，已改

## 未知（unknown）
- `FontSize=?static.TileTemplateTileTitleFontSize` 的数值（静态属性没解出来，VM 只给 `?static.`）
- `FontFace=?static.FontFaceNormal`
- Badge 的内容（数字/图标）来自运行时数据（tile 数据），我们只有模板
- 像素几何：CellPixelSize / CellPixelSpacing / CellsPerRow / NumberOfRows —— 由 native StartUI 赋值，UIB 里没有（startgrid.md）
- 强调色 PhoneAccentColor（不在 29 个 Phone*Color 里）

## 缺的 3 张磁贴图（2026-12-24 20:00，20/20 补齐）

`native/tile_art_missing.py`（读镜像 / xaps，非手绘）：

| tile | provxml pkg | 真实来源 | 文件 |
|---|---|---|---|
| 小娜 | `CortanaMobileApp` | `Windows/SystemApps/Microsoft.Windows.Cortana_cw5n1h2txyewy/AppxManifest.xml` 的 `Square150x150Logo="Assets\Icons\MediumTile.png"` → `Assets/Icons/MediumTile.scale-400.png` (600×600) | `native/tiles/CortanaMobileApp.png` |
| QQ | `889eb42f5eca4481ac89e91ad9827a9a` | WP8.1 XAP `889eb42f5eca4481ac89e91ad9827a9a.xap` 的 `WMAppManifest.xml` `<TemplateIconic><IconImageURI>Assets\Tiles\IconicTileMediumLarge.png` (160×202) | `native/tiles/889eb42f5eca4481ac89e91ad9827a9a.png` |
| OneDrive | `OneDriveWPB` | `Microsoft.OneDrive.appxbundle` → inner `Microsoft.OneDrive.App_17.3.2.0_ARM.appx` 的 `Square150x150Logo="Assets\Tiles\OneDriveMedTile.png"` → `Assets/Tiles/OneDriveMedTile.scale-200.png` (300×300) | `native/tiles/OneDriveWPB.png` |

- `scene_final.py` 加 `extra_sq(pkg)`：xaps/ 里没有的包，按名字 token 去 SystemApps 目录 / xaps bundle 找 `Square150x150Logo`；
  XAP 包读 `WMAppManifest.xml` 的 `IconicTile`/`IconPath`
- 现在 20/20 都有图（`scene_final.json` 的 `img`/`sq`/`img_src`）

## 2026-12-25 21:30：`TileTemplateTileTitleFontSize` 在哪（还没拿到数值）

- **observed**：这些 `?static.TileTemplate*` 常量在 UIX blob 里是「长度前缀 + 0x80 + 名字」的字符串表：
  - `uix/sysui/blobs/ShellControlsAssets1080x1920/uib_00.bin` @0x1ad8 起 35 条：
    `BadgeGlyphImageSize · BadgeGlyphImageSmallSize · BadgeGlyphLargeImageSize · TileTemplateNormalFontSize ·
     TileTemplateTileTitleFontSize · TileTemplateNormalLineSpacing · TileTemplateLargeFontSize ·
     TileTemplateLargeLineSpacing · ±Margins/Margins… · QuickLaunchGridCellSize`
    （每条 1 字节长度 + `0x80` + ASCII，如 `13 80 "BadgeGlyphImageSize"`）
  - `uix/startmenu/uib_47.bin` @0x1bedf、`uix/sysui/blobs/ShellControls/uib_20.bin` @0x7bbe 也有同名字符串表
  - `uix/blobj/TILTHELPER.UIX.json` 的 methods：`FontSize`(pc 92)、`TileTemplateTileTitleFontSize`(pc 116,135)、
    `TileTemplateNormalFontSize`(188,202)、`TileTemplateLargeFontSize`(288)、`TileTemplateLargeLineSpacing`(19,29) —— 都是取值调用
- **未解**：数值。表前面是一大块 float 常量池（从 0x1ad8 往回 400+ 个 float：9.0/18.0/23.0/11.0/0.0/-36.0…），
  但**不是**和 35 个名字 1:1 对齐（Margins 类常量应至少 4 个 float），所以还不能认一个值给 `TileTemplateTileTitleFontSize`
  → `tile_label_fontsize` 仍是 unknown（渲染器里 16/22px 的占位要留着并说明）

## 2026-12-26 01:15：`?static.TileTemplate*` 常量表所在的 blob 定性了

- `uix/sysui/blobs/ShellControlsAssets1080x1920/uib_00.bin` 的 header：`UIB\x1a`, version 0x509,
  `objectStart = objectEnd = 8259`，`uri = res://ShellControlsAssets1080x1920!_DataTable.uib` → **它是个纯 DataTable**
  （没有对象代码，只有数据），不是代码 blob
- 数据从 0x48 起，**35 个静态属性名在 0x1ad8..0x2039**（2 字节头 `len|0x8000` + 名字；
  从 `BadgeGlyphImageSize` 到 `QuickLaunchGridCellSize`，含 `TileTemplateTileTitleFontSize`）；
  名字表后面全是 0
- 名字表前面（0x1000..0x1ad8）是一大段 float（694 个）：0x1a00 之后能看到像 Margins 的 4 连组
  （`[0,23,23,0]`, `[0,18,23,0]`, `[0,23,23,-36]` …）与单值（23 / 18 / 9 / 25.875 / 27.9 / 37.8 / 16 …）
- 现有的 `uix_sections.parse_datatable()`（= uib_47.bin 那种 PushConstant 常量表的布局）**套不上**：
  它按 `u16 count + u32 offsets[count+1]` 读，读出来 offsets 越界（8270 > 8259）
  → 这是**另一种 DataTable 口味**（编译后的 markup DataTable：头部有
  `01 00 03 00 00 00 …`、字节码样数据 `0a 01 42 03 26 48 01 00 00 00 09 01 …` + u16 表）
- **所以 `TileTemplateTileTitleFontSize` 的数值仍未拿到**（EVIDENCE unknown 继续留着）。
  下一步：解这种 markup DataTable 的布局（和 uib_47 的 PushConstant 表不是一套），
  或者按 float 池的形状对齐（哪些名字是 4 float 的 Margins、哪些是 Size 的 2 float）——但必须先有「形状表」证明，不能猜。

## 2026-12-26 01:45：ShellControlsAssets 的 `uib_01.bin` = 常量规则表（Lead）

- `uib_01.bin`：flags=1（DataTable 文件），`binaryDataTableOffset = 118`，里面是一张
  **具名表目录**，8 个名字（len|0x8000 前缀）：
  `Constants` · `StartTileConstantsRules` · `TileConstants` · `ScreenResolution` ·
  `StartTileScaleFactor` · `res://UIXMobile!ConstantsRules.uix` ·
  `res://ShellControlsAssets1080x1920!Constants.uix` · `ScreenSizeConstantsRules`
- 对照 `uix/trees/CONSTANTSRULES.json` / `CONSTANTS.json`（同名 UIX 树）→ 这些就是
  `?static.<Name>` 的计算来源之一（例如 `ScreenResolution` 决定 `StartTileScaleFactor`）
- **下一步**（下轮）：解 `uib_01` 里这几张表的 entry 布局（`Constants`→字面值、`*ConstantsRules`→规则），
  看 `TileTemplateTileTitleFontSize` 是否出现在这里（若在，就能把 EVIDENCE unknown 的那个字号换成真值）
- 本轮没拿到数值，`tile_label_fontsize` 仍是 unknown 占位。

## 2026-12-26 02:15：`uib_01.bin` 的 8 个名字只是**目录**（没有数据）

- 解出来了：`uib_01` @118 起 `u32 size=0xef`, `u32 count=8`,
  然后 `u32 offsets[count+1]`（**相对 126 = 0x7e**）：0x24,0x2f,0x48,0x57,0x69,0x7f,0xa3,0xd5,0xef
- 8 条记录全是「`len|0x8000` 前缀的 ASCII 名字」，**没有 payload**；
  第 8 条之后（0x16d 到文件尾 2968）**全是 0**（2603 字节），
  header 之后到 118 也只有 91 字节的小头（`02 00 05 00 00 00 06 00 00 00 …`）
- 结论：`uib_01.bin` 只是一张**名字目录**（Constants / StartTileConstantsRules / TileConstants /
  ScreenResolution / StartTileScaleFactor / 两个 res://…Constants.uix uri / ScreenSizeConstantsRules），
  数值要靠 `ConstantsRules` 的规则在加载时算出来
- 对照：`uix/trees/CONSTANTS.json` / `CONSTANTSRULES.json` 目前是**空树**（uixmobile/uib_09、uib_10，
  `insns 0`，只有 class 名）→ **规则表还没解**
- `tile_label_fontsize` 仍 unknown。下一步：解 uixmobile/uib_09(CONSTANTS)、uib_10(CONSTANTSRULES) 的
  对象区（现在 classwise 是空的 = 之前的扫描没覆盖到）

## 2026-12-26 02:30：**解出 CONSTANTSRULES 的 DataTable**（分辨率 → 缩放）

`uix/sysui/blobs/uixmobile/uib_10.bin`（979 字节，`res://UIXMobile!_DataTable.uib`）是一条条
`(名字, u8 标志, f64)` 的记录（double 前有 1 字节标志；名字是 `len|0x8000` 串）：

| 分辨率 | 值 (f64) |
|---|---:|
| 480x640 | 1.0 |
| 540x960 | 0.75 |
| 720x1280 | 1.5 |
| 768x1280 | 1.6 |
| **1080x1920** | **2.25** |
| 1440x2560 | 2.0 |
| 480x800 | 0.0（后跟 0xffff —— 未设置） |

还有 `540x960s20` / `720x1280s20` / `720x1280s30` / `1080x1920s20` / `1080x1920s30` / `1440x2560s20|s30` 这些
带后缀（s20/s30）的键，各自另带 f64（≈0.93 / 1.4…）→ 另一档缩放规则（待确认为哪条规则）。

- 这就是 `?static.ScreenResolution` / `StartTileScaleFactor` 的数据源；**1080x1920 → 2.25** 与我们渲染器里
  一直在用的 2.25 一致（之前是从「480 逻辑 × 2.25」的换算推的，现在有直接数据）
- `TileTemplateTileTitleFontSize` 不在这个表里（uib_10 无该名，uib_00 里只有名字）→ 字号仍未解

## 2026-12-26 03:15：uib_00 DataTable 里还有一张「11 条记录」的索引表（未解完）

- `0x206`：`u16 count=11`，接着 11 个 `(u32 small, u32 offset)`（`offset = 0xa8 + 0x20*i`，每次 +0x20）：
  small = 1, 24, 33, 42, 54, 64, 77, 90, 100, 111, 125（差 23,9,9,12,10,13,13,10,11,14 → 像长度/序号，未定）
- 每条 32 字节记录 = **14 个 u16 + `0x4a4a` 结尾**，u16 形如 0x8b,0x9b,0xab,…（大多 +0x10）、
  有的重复（0x16b、0x127 反复出现）→ 像「属性/字段 id 列表」，不是数值表
- 说明这个 DataTable 是「名字池（0x1ad8..0x2039）+ 索引表 + 记录表 + 一大片 float 池（0x1000..0x1ad8）」
  的组合；**float 池与 35 个 `?static.TileTemplate*` 名字的对应关系还是没定**
- 仍未拿到 `TileTemplateTileTitleFontSize` 的真值；`tile_label_fontsize` 继续 unknown

## 2026-12-26 09:40：按「形状模板」对齐 float 池 —— **失败**

- 按 35 个名字的类别猜形状（`*Margins`/`*Padding` = 4 float，`*Size` = 2，`*FontSize`/`*Spacing` = 1，
  `*MarginLeftBottom/LeftTop/RightBottom` = 2，`*MarginLeftRightBottom` = 3）→ 合计 **83 个 float**
- 假设这个 block 正好紧贴名字表（0x1ad8 往前 83×4 = 0x198c 起）→ 逐名取值：
  `TileTemplateNormalFontSize=11`、`TileTemplateTileTitleFontSize=11`、`NormalLineSpacing=27`、`LargeFontSize=27`、
  `MultiLineHeaderMargins=[27,23,27,0]`、`NotificationIndicatorFontSize=23`、`HighContrastTextPadding=[0,0,0,0]` …
  —— 数值本身还能看，但**语义不成立**（LargeFontSize 比 Normal 大 2.5 倍不合理、Margins 里 27/23 交错、
  好多 0 和 222、-36）⇒ 形状模板靠猜不成立，**没有可验证的对齐**
- 结论：`tile_label_fontsize` 仍是 unknown。不要再拿形状去硬配（除非有能验证的锚，比如某个值必须等于
  已解出来的某个量）。
