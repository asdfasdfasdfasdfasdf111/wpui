# WPUI — 状态总结（2026-12-25 22:00 重写）

## 2026-12-26 00:10 更新（22:00 之后的改动）

- **CONSTANTSRULES 数据表解出来了**（`uixmobile/uib_10.bin`）：`(名字, u8 标志, f64)`，分辨率 → 缩放：
  480x640=1.0 / 540x960=0.75 / 720x1280=1.5 / 768x1280=1.6 / **1080x1920=2.25** / 1440x2560=2.0
  （还有 s20/s30 后缀档）→ 已登记 `screen_scale`(observed)。`ShellControlsAssets/uib_00.bin` 是纯
  `_DataTable.uib`（35 个 `?static.TileTemplate*` 名字 @0x1ad8 + 前面的 float 池），`uib_01.bin` 只是 8 个名字的目录（无 payload）。
  `tile_label_fontsize` 仍未解。


- **开始屏入场动画换成 layer 级**：`MAIN.json` n12 `Start` → `?static.TurnstileLayerIn/Out`，
  参数取 `ReaderboardTransitionIn/Out`（绕 X 轴 −45°→0 / 0→+90°、0.35 s / 0.128 s、alpha 0↔1 @0.01 s、
  CenterPointPercent [0,0.5,0]）+ `TurnstileFeatherForwardIn` n267 `Delay 0.033` 逐片错峰；切片数 12 = LayoutModification 行数。
  实现：`layer_flip()` / `layer_flip_out()`（frame_tex 切 12 条横带、逐带 `cos(角)` 绕自身水平中线），
  点磁贴先播 0.49 s 退场再进 app 页。旧的逐磁贴 Y 轴 3D `blit_tile_rot` 已删。
- **交互窗口的显示链路修好**：整帧 1080x1920 → frame_tex → `SDL_ScaleModeLinear` → 窗口（≈528x967）；metal；
  `SDL_Delay(1)` 节流（原来 15fps → 56fps）。
- **缓动 `Interpolation=[3,150]` 还没解**：`uix/anim-runtime-re.md` 记了 uixn.dll 的 RE 进度
  （15 个 `*Interpolation` 名字、元数据记录、`Interpolation` 属性 id 0x3007f、.pdata 14236 函数边界、
  math IAT、排除过的 switch 与 vtable 候选）→ 当前渲染器仍用二次 ease-out，标 unknown。


目标：把 W10M 10586（Mi 4 镜像）的 **UI 层全部逆向出来，重建一个以 Linux 为内核的独立手机系统的原生 UI 壳**。
后端整套换掉（Linux 内核 + 我们自己的服务），只还原前端 UI。交付物是 `native/` 的**原生壳（SDL2）**，不是网页。

仓库：https://github.com/asdfasdfasdfasdfasdf111/wpui
铁律（skill `wpui-reverse-only`）：UI 层不许有自有内容；每个显示出来的数字/字符串/颜色/位置都要能追到逆向来源；
先写证据账（`*-EVIDENCE.md` / `EVIDENCE.json`）再写代码；`python3 native/check_evidence.py` 不过就提交不上去。

## ✅ 已完成

### 开始屏（native 原生壳，逆向数据驱动）
| 块 | 内容 | 在哪 |
|---|---|---|
| 磁贴位置 | `LayoutModification.xml` 20 块（6 列×12 行，Column/Row/Size）+ provxml GUID→包 | `native/scene_final.py` → `native/scene_final.json` |
| 中文名 | 各包 zh-hans `resources.pri` 对齐（`uix/pri.py`） | `uix/appnames.json` |
| 磁贴图 | **20/20**：appx `Square150x150Logo`（17）+ Cortana（SystemApps MediumTile.scale-400）+ QQ（WP8.1 XAP IconicTile）+ OneDrive（appxbundle OneDriveMedTile） | `native/tile_art.py`、`native/tile_art_missing.py`、`native/tiles/` |
| 模板锚点 | `TILETEMPLATEDEFAULT` 等树的 Alignment（ShortNameText 左下 / Badge 右下） | `native/scene_final.py tpl_anchors` |
| 入场动画 | **layer 级** `TurnstileLayerIn/Out`（MAIN n12 Start）：参数取 `ReaderboardTransitionIn/Out`（绕 X 轴 −45°→0 / 0→+90°，0.35s / 0.128s，alpha 0↔1@0.01s，CenterPointPercent [0,0.5,0]）+ n267 0.033s 逐片，12 条横切片 | `native/main.c layer_flip/layer_flip_out`、`native/scene_anim.json`、`native/wpui_anim_turnstile.gif`、`native/wpui_anim_layerout.gif` |
| 状态栏 | 时钟 = 系统时间；信号/电池（**几何仍是占位** → EVIDENCE unknown） | `native/main.c` |
| 截图 | `native/wpui_shot_zh.png`（20/20） | |

### Linux VM demo（真的在 Linux 内核上跑）
`bash linux-vm/build_vm.sh`：Alpine aarch64 内核（`vmlinuz-virt`）+ initramfs（musl + SDL2 + freetype + libpng + zlib +
`wpui` 交叉编译成 aarch64-linux-musl）+ QEMU `virt`/cortex-a72 → 在 VM 里 `SDL_VIDEODRIVER=dummy` 渲染开始屏 →
BMP base64 走串口 → 主机解出 PNG。截图 `native/wpui_shot_linux_vm.png`（与主机渲染 sha256 相同）。
（交叉编译用 Android NDK 的 clang+ld.lld 当通用 ELF 编译器；见 `linux-vm/README.md`）

### XAML 运行时（从原版 XAML → ops → 像素）
| 块 | 内容 | 在哪 |
|---|---|---|
| XAML → ops | ResourceDictionary / Style / ControlTemplate / TemplateBinding / Grid / StackPanel / Border / TextBlock / Image / FontIcon / 主题控件模板 / 自定义 UserControl 展开 / 动画求值 | `native/xaml_scene.py` |
| 主题控件模板 | `Windows.UI.Xaml.Resources.dll` 的 221 个 XBF → 219 XAML（72 控件类型 implicit Style+Template） | `uix/xamlres/`（`index.json` 记 rva/size） |
| 系统主题 | `theme_resources.json`：700 条 Default 主题资源 + 22 Style | `uix/theme_resources.json` |
| 布局 | WPF 语义：显式 W/H、Margin、H/V Alignment、隐式 Grid 行 = `*`、Auto/Star 轨道 | `xaml_scene.py layout()/measure()` |
| 动画 | VisualState/Storyboard 解析（DoubleAnimation/KeyFrames/ObjectAnimation/ColorAnimation/QuadraticEase…）；`--state Group=State --t 秒` 求值 → alpha/位移/颜色/hidden；`main.c` 支持 alpha | `native/xaml_scene.py collect_states/apply_state`、`native/main.c` |
| 文本 | `$English` → zh-CN（Cortana PRI en-US block 153 ↔ zh-CN block 3 同 item index；difflib≥0.85 兜底）；`Content="{TemplateBinding Header}"` → TextBlock | `pri_text_map()/pri_lookup()`、`uix/pri.py` |
| 工具 | `xaml_shot.py`（XAML→PNG 一条命令）、`xaml_frames.py`（状态动画→GIF）、`xaml_coverage.py`（覆盖率） | `native/` |
| 覆盖率 | 388 页 → 387 页 25s 内解析、0 报错、1 超时（SkypeApp/Themes/CallState.xaml）；247 页出 op、78 页出文本；2300 ops / 433 文本 | `native/XAML-COVERAGE.md` |
| 实测 | QuietHoursPage 45 ops（16/18 中文，`native/wpui_shot_quiet_hours_zh.png`）、SettingsPage 123 ops、CortanaWindow 15 ops | |

### UIX 逆向（壳的 DirectUI 字节码）
- 200 棵树（`uix/trees/`）+ `blobj` 反汇编（`uix/blobj/*.UIX.json`）+ classwise/opcode 表
- 动画库：`ANIMATIONS.json` 118 条 Animations 定义；`uix/anim-types.md` 把 `Type` 枚举按 353 个节点归纳
  （1 Show/2 Hide/3 Move/4 Size/5 Move+Size/6 Scale/7 Rotate/8 Alpha/11-12 ModeChange/13-14 Added/Removed/15 Idle）
- 状态栏/操作中心/锁屏树骨架：`uix/statusbar.md`、`uix/SYSTEMUI-MAP.md`

### 许可证
后端 GPL-2.0（`LICENSE-BACKEND`）；UI 层 WPUI Reference License v1.0（`LICENSE-UI`）；
参考项目只借鉴思路（`NOTICE` / `THIRD-PARTY.md`）。

## ⬜ 没做 / 卡住（都是显式 unknown，不许拿占位当正式值）

### 渲染器里的 4 个 unknown（`native/EVIDENCE.json`）
| 键 | 现状 | 缺什么 |
|---|---|---|
| `accent_color` | 占位 `#0078D4` | PhoneAccentColor 没在 theme.json（29 个 Phone*Color）/SOFTWARE.hive 里找到（只有 KidZoneAccentColorId） |
| `grid_cell_px` | 占位 CELL 76@480 ×2.25 | 真值 CellPixelSize/CellsPerRow 由 native 赋值，UIB 里没有（`startmenu.dll`/`ShellControls.dll` 有这名字但没有字符串指针引用） |
| `tile_label_fontsize` | 占位 16/22px | 模板写 `?static.TileTemplateTileTitleFontSize`；`ShellControlsAssets1080x1920/uib_00.bin` = 纯 _DataTable（35 个名字 @0x1ad8 + 前面 694 个 float + @0x206 的 11 条索引表），`uib_01.bin` 只是 8 个名字的目录 → 值还没认出；分辨率→缩放表已解（`uixmobile/uib_10.bin`，1080x1920=2.25，EVIDENCE `screen_scale`）|
| `statusbar_layout` | 占位 24,58/28px 等 | `uix/statusbar.md`：时钟/图标布局树有，字号 `?static.ClockFont` 未解 |

（`clock_text` 已解：改成系统时间。）

### XAML 侧
1. **x:Uid-only 文本**（Cortana XAML 97 个 x:Uid 里 71 个没有 `$` 文本）→ 空。卡在 PRI 的 name_idx ↔ 名字串：
   - 已证：`data_idx` = section 号（7 → `dataitems[3]`，615 项 zh 大表）；条目在文件里的顺序 ↔ dataitem 的 item 顺序
     （Getstarted 用 20+ 个语义/路径锚点验证过：item 8 `Show menu` ↔ name_idx 8 等）
   - 已证：hnames 记录 = `u16 full_len, u16 首字符, u16 (标志 | seg_len 低 8 位), u16 str_off, u16 id, u16 flag`；
     `id` = str_off 排序名次（名字串池按 id 排）；`str_off` 指向「自己那一段」的串（长度 = seg_len）；
     `uix/pri_names.py` 解析，17 个 PRI 里 **13 个自洽**（Outlook/OneDrive/Maps/Edge/Alarms 仍对不上 + systemsettings.phone 基址求不出）
   - **已解（Getstarted / Calculator）**：`name_idx` = 「本地化 id 列表**降序**排列的下标」
     （Getstarted：0..105 → id 143−i；106..115 → 122−i；本地化子集 = ids 7..16 ∪ 38..143）
   - **Cortana**：21 个锚点（XAML x:Uid + 任意属性 `$文本` 查 en-US 615 表）：`0→0 · 4→5 · 5→8 · 23→42 · 48→105 ·
     50→108 · 64→147 · 71→159 · 94→206 · 99→214 · 103→223 · 105→228 · 120→256 · 127→278 · 154→336`
     → 按 id 排 **name_idx 单调递增** ⇒ 像「按 id 的累计槽位」（≤154 平均 2.19 槽/id，之后 0.36 槽/id）
     ，但具体槽数来源还没找到 → `uix/pri-format.md`
2. **`{Binding}`**：ViewModel 值不在镜像里 → 只能空（不造值）
3. 模板布局细节：`Rectangle`/`Image` 无显式高度时 measure 0；同名 `CommonStates` 组重复；
   `VisualTransition`/主题过渡（EntranceThemeTransition）未实现；初始 VisualState 选择未实现
4. MicrosoftEdge 的文本是 `Text="_Theme"` 这类**键名**（不是 `$English` 文案）→ 走不了 en↔zh 对齐
5. 小娜 53 XBF 的 XBF→XAML 往返验证（要 Windows 的 XamlBinaryWriter；cortana-xbf-recon 现状 31/53 出 XBF、尺寸不同）

### UIX 侧
6. UIX 动画 `Interpolation`（[3,150] 之类）的精确曲线 / 单位未证；`?static.*` 常量多数未解
7. 开始屏按压缩放（TiltDown/TiltUp）、页面转场（PageContentNavigateAway→STYLES 里的嵌套动画）未接
8. 操作中心 / 锁屏 / OOBE 尚未接到原生壳（OOBE 原版是网页 → `oobe/`）
9. 性能：个别页解析慢（模板/样式递归面大）

## 跑法

```bash
# 原生壳（macOS 上构建）
cc -O2 native/main.c -o native/wpui -I/opt/homebrew/include -I/opt/homebrew/include/freetype2 \
   -L/opt/homebrew/lib -lSDL2 -lpng -lz -lfreetype
./native/wpui native/scene_final.json out.bmp fonts/msyh.ttc fonts/segmdl2.ttf
# 逐帧（动画）
WPUI_T=0.30 SDL_VIDEODRIVER=dummy ./native/wpui native/scene_anim.json out.bmp fonts/msyh.ttc fonts/segmdl2.ttf

# Linux VM demo
bash linux-vm/build_vm.sh            # -> /tmp/wpui-vm/vm_out.png

# XAML 页面 → PNG / GIF
python3 native/xaml_shot.py xaml-all/.../QuietHoursPage.xaml out.png
python3 native/xaml_frames.py xaml-all/.../SearchBoxAnimationControl.xaml PageStates=Enabled out.gif
python3 native/xaml_coverage.py      # -> /tmp/cov.json

# 自检
python3 native/check_evidence.py
```

镜像：`hdiutil attach -readonly -nobrowse artifacts/mi4_w10m_disk.img` → `/Volumes/MainOS`
（空闲后可能被弹出，要重新挂）。
