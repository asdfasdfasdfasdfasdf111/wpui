# WPUI 原生壳（Linux 内核手机系统用的 UI shell）

目标不是网页、也不是安卓：**Linux 内核的独立手机系统**（例如 postmarketOS 刷 Mi 4 —— 内核/驱动现成，
不用我们写驱动）。这一层就是那套系统的 **UI 壳**，数据全部来自对 10586 镜像的逆向。

## 现在有什么
- `scene_export.py` → `scene.json`：把逆向数据导出成「场景」
  - 磁贴：`../shell/LayoutModification.xml`（原始 20 块、Size/Column/Row）
  - 颜色/图：`../theme.json`（29 个 Phone*Color）、`../tiles/*.png`（原始磁贴图）
  - 网格：6 列 × 12 行（格子是**格坐标**，见 `../uix/startgrid.md`）
- `main.c`：SDL2 + libpng 的渲染器（macOS 上开发、Linux/aarch64 上直接编）
  - 读 `scene.json`，画背景 + 20 块磁贴（底色 + 真磁贴图）
  - headless 截图：`SDL_VIDEODRIVER=dummy ./wpui scene.json shot.bmp`

## 怎么跑
```
python3 scene_export.py          # -> scene.json
make wpui                        # cc main.c -o wpui $(sdl2-config --cflags --libs) -lpng
SDL_VIDEODRIVER=dummy ./wpui scene.json shot.bmp
```

## 下一步
1. 文字层：freetype（本机有 freetype / libpng）→ 磁贴标签、状态栏时钟
2. 交互：触摸 / 键盘 → 点击磁贴（打开 app 页）
3. 系统层：Wayland 后端（wlroots）当 compositor，或先做全屏 client 跑在现成 compositor 上
4. 数据层继续吃 `../uix/trees/*.json`（class 分组对象树）、`../uix/consts_resolved.md` 等

## 为什么不是安卓/不是网页
- 安卓：不是我们要的系统（用户明确：Linux 内核的独立 OS，不是安卓）
- 网页：只是前期看效果用的原型（`../uix/render/*.html`），最终要落到原生壳

## 文字层（freetype）
- `main.c` 加 freetype：`draw_text()` 用 UTF-8 逐码点 `FT_Load_Char` → ARGB surface → texture 贴到 renderer
- 字体来自镜像：`../fonts/msyh.ttc`（微软雅黑，中文标签）、`../fonts/segmdl2.ttf`（MDL2 图标）、`../fonts/segoeui.ttf`
- 现在画：磁贴左下角标签 + 顶部时钟（14:26）
- 编译：`cc -O2 main.c -o wpui -I/opt/homebrew/include -I/opt/homebrew/include/freetype2 -L/opt/homebrew/lib -lSDL2 -lpng -lz -lfreetype`
- 运行：`SDL_VIDEODRIVER=dummy ./wpui scene.json shot.bmp ../fonts/msyh.ttc ../fonts/segmdl2.ttf`

## 交互（点击磁贴 → app 页）
- `main.c` 加状态 `app_open`：`click_at(x,y)` 做磁贴命中测试 → 进 app 页；app 页点顶部 (<160px) 返回
- 事件：`SDL_MOUSEBUTTONDOWN` / `SDL_FINGERDOWN`（触摸）
- headless 也能模拟点：`./wpui scene.json out.bmp fonts/msyh.ttc fonts/segmdl2.ttf 340,200`（第 5 个参数 = 模拟点击坐标）
- 截图：`wpui_shot.png`（开始屏）、`wpui_shot_app.png`（点了"入门"磁贴后的 app 页：< 返回 + app 名 + 图标）
- app 页目前是占位（"app page (UIX tree)"）——真内容下一步接 `../uix/trees/` 里的树

## 更正：磁贴界面要按逆向数据画（scene_from_trees.py）
之前 `scene_export.py` 的磁贴是**手写的**（META 表：哪格是哪个 app / 颜色 / 图 / 标签），不是逆向来的。
现在补了一条**从逆向树算**的路径：

- `scene_from_trees.py` → `scene_trees.json`：调 `../uix/uix_layout.py` 的 `build_tiles_canvas(STARTPAGE树, CellSize表)`
  得到 18 个盒子（每个盒子带 `src` 源节点标注）：
  ```
  bg   StaticBackgroundGraphic (GroupHeader n87 全屏背景层)
  divider DropTargetActive/PageAnimationContext (GroupHeaderDivider n17)
  region  TileGrid · CollapseFolderRequested/InKidZone (TileGrid n23 · QuickLaunchPane)
  12 个 tile：TILETEMPLATEDEFAULT ×5 / METROCOUNT / CALENDAR / MUSICVIDEO / PEOPLE / FLIP / CONTACT / LARGE
     （尺寸来自 TILETEMPLATEFOLDER 的 CellSize 常量：2×2、4×2、6×2…）
  nav   PressBackground (downloadState n99 · PanoramaNavigation)
  dot   ● HorizontalScrollerCurrentPosition (n102)
  tag   Panorama 页 0
  ```
- 截图 `wpui_shot_trees.png`：这是「树算出来的」开始屏（还没接 app 数据，所以只有模板名）

### 还差什么才能「全是逆向的」
- 磁贴的**内容**（哪个 app 放哪格）：`LayoutModification.xml` 有 20 格 (Column/Row/Size) —— 真数据
- 磁贴的**图/色/名**：tiles/*.png 真图 + app manifest 的 DisplayName（还没接）+ 强调色（PhoneAccentColor 不在 29 个 Phone*Color 里）
- 像素几何（CellPixelSize / CellPixelSpacing / CellsPerRow）：来自 native StartUI，UIB 里没有（startgrid.md）

## scene_merged.json（真位置 + 树几何）
- `scene_merged.py`：20 个磁贴位置/大小来自 **LayoutModification.xml**（镜像里的真数据，Column/Row/Size），
  格子尺寸/间距来自 `uix_layout` 的树几何（CELL 76@480 → 171@1080），模板名按 span 取
  （1x1/2x2 → TILETEMPLATEDEFAULT，4x2 → TILETEMPLATEMUSICVIDEO，6x2 → TILETEMPLATELARGE —— 来自 TILETEMPLATEFOLDER 的 CellSize 常量）
- 截图 `wpui_shot_merged.png`：这就是「真位置 + 树几何」的开始屏（还只有模板名，没有 app 图/名）
- 数据缺口：
  - LayoutModification 里只有 **5 个 AppUserModelID**（Microsoft.CommsPhone / Getstarted / Messaging / communicationsapps Mail+Calendar），
    其余 15 个是 **PhoneLegacyTile ProductID (GUID)** → 没找到 GUID→包的映射表
  - appx manifest 里 DisplayName 都是 `ms-resource:…`（要 resources.pri 才能解析），tile 图路径有（Square150x150Logo）
  - 强调色 PhoneAccentColor 不在 29 个 Phone*Color 里

## ★ 磁贴 → app 的映射解出来了（scene_final.py）
之前 `LayoutModification.xml` 里 15 个 `PhoneLegacyTile ProductID` 是 GUID，不知道是什么 app。**在 Provisioning 的 provxml 里找到了**：
按 GUID 搜 `/Volumes/MainOS/Windows/System32/Provisioning`（+ CommonFiles/Provisioning、Migrators）的 provxml 文件，
文件名里就带包名 → 15 个里 **14 个解出**：
```
f375ef12… → Comms.Apps.YellowPage      fd68dcf4… → CortanaMobileApp
60be1fb8… → Comms.Apps.People          395589fb… → MicrosoftEdge
b45f0a5f… → 889eb42f…(xap)             7d47d89a… → Microsoft.WindowsStore
d2b6a184… → Microsoft.Music            6affe59e… → Microsoft.Video
ed27a07e… → Microsoft.WindowsMaps      ad543082… → OneDriveWPB
f0d8fefd… → Microsoft.WindowsCamera    44f7d2b4… → Microsoft.WindowsAlarms
b58171c6… → Microsoft.WindowsCalculator 2a4e62d8… → systemsettings
fca55e1b… → （未找到）
```
- 再从 appx 的 AppxManifest.xml 取 `Square150x150Logo` → 在 `tiles/` 里按 basename 匹配 → **20 块里 10 块拿到了真磁贴图**
- 截图 `wpui_shot_final.png`：20 块真位置 + 真图 + 包名标签
- 还缺：本地化 app 名（manifest 里是 `ms-resource:`，要 resources.pri）、强调色、剩余 10 块的图（有的包没 manifest / 图名对不上）

## 修「那张图是什么玩意」
上一版截图的问题（认了）：
- 标签是包名（`Microsoft.CommsPhone`…）还**互相压字**（没裁剪）
- `Microsoft.Music`/`Video` 的图匹配错成 `Microsoft.LockApp__Logo`（灰块）
- 一半磁贴没图；一块显示 `2x2`
- 全是一个蓝（强调色没找到）

已修：
1. **文字裁剪**：`draw_text_max(...maxw)` 按磁贴宽度截断；小磁贴字号 16
2. **图匹配**：`find_tile_png(pkg, basename)` 按「包名归一化前缀 + basename」匹配
3. **直接抽图**：`tile_art.py` 从 appx 里读 `Square150x150Logo`（含 `.scale-*` 变体）→ `native/tiles/<pkg>.png`（**10/20 命中**）
4. 标签改成包名最后一段（`People` / `Music` / `WindowsCamera`…）

还不对的地方（下一步）：
- 本地化 app 名（`ms-resource:` 要 resources.pri）→ 现在是英文包名段
- 剩 10 块没图（AUMID 的 5 个：CommsPhone/Messaging/windowscommunicationsapps×2/Cortana 等）
- 强调色 `PhoneAccentColor` 还没找到（现在统一 #0078D4）
- 磁贴模板结构（badge/文字层）还没按 TILETEMPLATE 树画

## 磁贴图补到 16/20（AUMID → 包 的三层解析）
`scene_final.py` 现在把 20 块磁贴的包名都解出来了，链：
1. GUID → 包：Provisioning provxml（14/15）
2. AUMID → 包：`Application Id`（`<Application Id="x27e26f40…">`，对应 Messaging）→ appid_index（18 条）
3. 还不行就**在 appx manifest 文本里搜 AUMID 前缀**（Microsoft.CommsPhone→Comms.Apps.Calls、microsoft.windowscommunicationsapps→Microsoft.Office.Outlook、Microsoft.WindowsCalculator→…Stub、systemsettings→systemsettings.phone）
4. 最后按包名前缀兜底（…Stub / …phone）
`tile_art.py` 从 appx 里取 `Square150x150Logo`（含 `.scale-*`）→ `native/tiles/<pkg>.png` → **16/20 有图**
还差 4 块：CortanaMobileApp（在 SystemApps 目录，不是 appx）、889eb42f…（xap）、2x2（GUID 没解析出来）、OneDriveWPB（OneDriveWPB↔Microsoft.OneDrive 的别名没找到）

## 磁贴里的白图标太小（已改）
- 之前 `main.c` 把磁贴图缩到 `side*6/10`（60%）→ 白图标看着很小，是我拍的，不是逆向。
- 现在按 WP 的用法：`Square150x150Logo` **整格铺满**（`if (dw > side) 缩到 side`）。
- 磁贴模板的**结构**（逆向 TILETEMPLATEDEFAULT 树）：
  ```
  this:TemplateDefault → Content → GroupHeader "Root"
      ├ HighContrastBorder (StretchingPolicy 1)
      └ BackgroundGraphic (Layout=Dock, HorizontalAlignment 1)
          ├ BadgeCountOrGlyph "Badge"  Alignment=[3,3]  LayoutInput=Right   (右下)
          └ downloadState "ShortNameTextPanel" Alignment=[1,3] LayoutInput=Client (左下)
              └ Invoke_Invoke "ShortNameText"  Style→RecentlyAlpha(FontSize=?static.TileTemplateTileTitleFontSize)
  ```
  → 模板规定：Badge 右下、ShortNameText 左下、字号取常量 `TileTemplateTileTitleFontSize`。
- **还没按模板树画**：现在只是「图铺满 + 左下文字」；badge / 字号常量 还没接。

## 铁律 + 强制（skill: wpui-reverse-only）
规则写进 skill `~/.agents/skills/wpui-reverse-only/SKILL.md`，并且**有东西管着**：
- `native/EVIDENCE.json`：每个出现在渲染器里的数字/字符串 → 登记来源（observed / inferred / unknown）
- `native/check_evidence.py`：自检脚本（禁用手搓值：60% 缩放 / 手写 META 表 / 手写色；场景项必须有来源字段）
- `native/install_hook.sh` → 装成 `.git/hooks/pre-commit`：**自检不过提交不上去**
- 已按规则**删掉** `scene_export.py` + `scene.json`（那张手写 META 的开始屏）——现在只用数据来的：
  `scene_final.py`（LayoutModification + provxml GUID 映射 + appx manifest 图 + 模板树 Alignment）
- 每个 unknown（格像素 / 字号 / 强调色 / 状态栏布局 / 写死的时钟）在 EVIDENCE.json 里显式标 unknown，交付时说明

## 动画（2026-12-22 / 2026-12-24）

### 开始屏入场 / 退场（layer 级切片翻转，UIX 数据驱动）
- 数据：`MAIN.json` n12 `Start` → `?static.TurnstileLayerIn/Out`（**layer 级**，不是逐磁贴旋转）
  + `ANIMATIONS.json` `ReaderboardTransitionIn/Out` n273..n283：绕 **X 轴** −45°→0 / 0→+90°，
  0.35s / 0.128s，alpha 0↔1 @0.01s，CenterPointPercent [0,0.5,0]；逐片错峰 n267 `Delay 0.033s`
- 实现：`main.c` `layer_flip()` / `layer_flip_out()` —— frame_tex 切 12 条横带（=LayoutModification 行数），
  逐带 `cos(角)` 绕自身水平中线翻；点磁贴先播 0.49s 退场再进 app 页
- 离线逐帧：`WPUI_T=0.30 …`（入场）、`WPUI_OUT=0.12 …`（退场）
- 产物：`native/wpui_anim_turnstile.gif|_strip.png`、`native/wpui_anim_layerout.gif|_strip.png`
  （`python3 native/anim_artifacts.py` 重新生成）；证据账 `native/ANIM-EVIDENCE.md`
- 标 unknown：`Interpolation=[3,150]` 的曲线（现在用二次 ease-out）；切片数 12 与 0.033s 逐片是 inferred

### XAML 动画运行时（解析 + 求值已实现，见 ANIM-EVIDENCE.md）
- `xaml_scene.py`：`collect_states` / `parse_anim` / `eval_track` / `apply_state`；ops 带 `name`（最近 x:Name 祖先）；
  `--state Group=State --t 秒` 把状态动画求值写回 ops（alpha / 位移 / 颜色 / hidden）
- `main.c`：ops 支持 `alpha`（rect 混合 / img `SDL_SetTextureAlphaMod` / 文本逐字形 `g_alpha`）与 `hidden`
- 覆盖：119/388 页含 `VisualState`（1192 个）、`Storyboard` 653、`DoubleAnimation` 408、`*UsingKeyFrames` 1255
- 阻塞：系统控件模板（Button/ListViewItem/ToggleSwitch…）还没展开 → 大多数动画目标匹配不到可见 op；
  文本多为 Binding（空）；VisualTransition / 主题过渡未实现；初始状态选择未实现
- 下一步：从 `Windows.UI.Xaml.Resources.dll` 的 221 个 XBF 反出 generic.xaml 控件模板

## app 页占位清理（2026-12-24）

`draw_app()` 里原来的自造占位文案（`app page (UIX tree)` / `tap < to go back` / `<`）已删除 —— 按铁律
UI 层不允许自有内容。现在 app 页只画逆向数据：app 的 zh-hans 显示名（`uix/appnames.json`）+ 该 app 的
`Square150x150Logo` 磁贴图（appx manifest）。真实页面内容（原版 XAML/UIX 树）还没接进来，所以页面其余为空。
返回操作仍是点击顶部区域（y<160）回到开始屏（无自造文字）。

## XAML 页面 -> 截图（`native/xaml_shot.py`）

```bash
python3 native/xaml_shot.py \
  xaml-all/Windows/SystemApps/Microsoft.Windows.Cortana_cw5n1h2txyewy/Views/QuietHoursPage.xaml \
  out.png [--state CommonStates=PointerOver] [--t 0.3]
```
原版 XAML → `xaml_scene.py`（Style/ControlTemplate/TemplateBinding/Grid/VisualState/`$` 文本→中文 ops）
→ `native/wpui`（SDL2 ops 渲染）→ PNG。

示例图：`native/wpui_shot_quiet_hours_zh.png`（QuietHoursPage，45 ops，18 条文本 16 条中文）

## XAML 状态动画 -> GIF（`native/xaml_frames.py`）

```bash
python3 native/xaml_frames.py <page.xaml> <Group=State> out.gif [--frames 16] [--dur 0.4]
```
按 `--state/--t` 取样 N 帧（`xaml_scene.py` 求值 VisualState 的 Storyboard 轨道）→ `native/wpui` 渲染 → GIF。
示例：`native/wpui_anim_searchbox.gif`（Cortana SearchBoxAnimationControl `PageStates=Enabled`：
SearchBoxGrid opacity 1→0 同时 AnimationGrid 0→1、MarqueeText 0→1）。
注：该页文案是 `{Binding}`，所以画面上只有搜索框 glyph 在淡出（透明动画本身生效）。

## 交互运行（前台窗口，给人玩）

```bash
./native/wpui native/scene_anim.json
```
（**不传 out.bmp** 就是交互模式：SDL 窗口 432x768 = 1080x1920 的 0.40 倍，`SDL_RenderSetLogicalSize` 保持逻辑坐标 1080x1920）

- 点磁贴 → 进 app 页（只画 app 名 + Square150x150Logo）
- 点顶部（逻辑 y<160）→ 回开始屏
- `ESC` / `q` 关窗口
- 鼠标坐标由 SDL 转成逻辑坐标（实测：屏幕 (790,210) → 逻辑 (115,200)；窗口内容原点 (744,130)，×2.5）
- 动画（turnstile）随窗口实时跑（`anim_t` = SDL_GetTicks）；`r` 键重播入场动画
- **输出链路（2026-12-25 22:30 修）**：整帧先按原尺寸 1080x1920 画进 `frame_tex`（与 headless 截图同一份像素，
  坐标/字号一格不改），再用 `SDL_ScaleModeLinear` 缩到窗口；窗口按屏幕可用高度取 9:16 最大尺寸（本机 528x967）
  → `g_s` 恒为 1。GPU renderer（metal）+ `SDL_Delay(1)` 循环节流 → 实测 56 fps
  （macOS 上 `SDL_Delay(16)` 实际睡 ~55 ms，fps 只有 15 → 动画卡顿的根因）
- `WPUI_VERBOSE=1` 会打印 renderer 名与 fps

## 退场动画（TurnstileLayerOut）测试钩子

```bash
WPUI_OUT=0.12 SDL_VIDEODRIVER=dummy ./native/wpui native/scene_anim.json out.bmp fonts/msyh.ttc fonts/segmdl2.ttf
```
`WPUI_OUT=<秒>` 让 headless 直接出 layer-out 的第 N 秒帧（交互模式里点磁贴会自动播这段 0.49s 退场再进 app 页）。

## 回归（2026-12-26 16:00）

- headless 渲 `native/scene_final.json` → 与仓库的 `native/wpui_shot_zh.png` 做像素差：
  **bbox = (41,36)-(96,58)** —— 只有状态栏时钟那块（= 渲染时的系统时间不同），其余一致
- 同轮：`xaml_coverage.py` 重跑 387 解析 / 0 错 / 247 页 / 2300 ops / 433 文本，与改动前一致（见 XAML-COVERAGE.md）

## 构建 + 冒烟复核（2026-12-27 08:00）

- 用文档里的 `cc -O2 native/main.c …` 重编 → 成功，产物与仓库里已提交的 `native/wpui` **字节一致**（git status 干净）
- headless `scene_final.json` → 1080x1920 / 20 tiles；与 `native/wpui_shot_zh.png` 像素差 bbox = (25,36)-(96,58)
  只有状态栏时钟（宽度随时分变化）
- `python3 native/check_evidence.py` 通过
