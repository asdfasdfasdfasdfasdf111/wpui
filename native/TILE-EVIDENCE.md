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
