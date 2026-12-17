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
