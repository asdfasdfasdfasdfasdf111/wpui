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
