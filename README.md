# WPUI — Windows Phone (W10M 10586) UI 解包

仓库: https://github.com/asdfasdfasdfasdfasdf111/wpui

目标：重构一个**以 Linux 为内核的独立手机系统**——WP 的后端整套换掉（Linux 内核 + 我们自己的服务），
**只还原前端 UI**。UI 是原生系统壳（`native/`，SDL2），不是网页、不兼容浏览器、不用 HTML 协议；
之前那些 HTML 只是开发期预览，不是交付物。

## 许可

- **系统后端**（`linux/`、`backend/`、`scripts/`）：GPL-2.0 —— 完全开源，署名不是强制要求。见 `LICENSE-BACKEND`。
- **UI 层**（`native/`、`uix/`、逆向数据、scene、XBF/XAML 反解结果）：**WPUI Reference License v1.0** ——
  开源、可供思路参考，但 (1) 必须保留作者署名；(2) 不能直接拿走任何代码或数据，只能借鉴思路。见 `LICENSE-UI`。
- 目录 ↔ 许可对照：`LICENSES.md`；参考项目（只借鉴思路、未复制代码）：`NOTICE` / `THIRD-PARTY.md`。

## 规则（reverse-only）

界面上每个数字 / 字符串 / 颜色 / 位置都必须能追到逆向来源（UIB blob / 树节点 / 镜像文件 / manifest 字段），
不许手编、不许拍数。证据账在 `native/EVIDENCE.json`，自检 `python3 native/check_evidence.py`（已装 pre-commit）。

## 已解包（本目录）

| 来源 | 数量 | 位置 |
|---|---|---|
| `PROGRAMS\CommonFiles\xaps\` 里 8 个自带 app：Music 89、Video 69、Messaging 47、Edge 44、Outlook 28、Feedback 25、Photos 7、AAD.BrokerPlugin 2 | 311（248 个 XBF → XAML + 63 个文本 XAML） | `xaml-all/<包>/` |
| `Windows\SystemApps\` 5 个 app：Cortana 53、XboxIdentityProvider 16、ContactSupport 6、AssignedAccessLockApp 2 | 77（全 XBF → XAML） | `xaml-all/Windows/SystemApps/` |
| **合计** | **388 个 XAML 页面 / 12 个包** | `xaml-all/` |
| **OOBE 初次启动** `CloudExperienceHost.appx` | **16 个 HTML 页 + css/js（原版就是网页！）** | `oobe/CloudExperienceHost/` |
| 主题 / 字体 / 磁贴图 / 字形表 | 见 `../UI-EXTRACT/`（01_theme、02_fonts、03_tile_assets） | |
| Cortana 渲染 demo（XAML→HTML） | `../CORTANA-RENDER-DEMO/` | |

## 脚本
- `extract_ui.py` —— 遍历 `xaps` 的 appx/appxbundle（嵌套 appx），抽 `*.xbf`（→ XbfDump 转 XAML）与 `*.xaml`；写 `manifest.json`
- `build_catalog.py` —— 生成 `index.html`（按包的目录页 + OOBE 页列表）
- `render/xaml2html.py` —— 迷你 UWP-XAML → HTML 渲染器（Grid/StackPanel/Border/TextBlock/渐变/…）
- 截图：`wpui-catalog.png`

## 还没做（下一步）
1. **HTML 可引用**：把 `xaml2html` 搬到浏览器端（`<wp-page src="...xaml">` 自定义元素），或批量生成每页静态预览
2. **OOBE 跑起来**：CloudExperienceHost 的字符串走 `WinJS.Resources` / bridge，要喂字符串资源（资源在手机 resources.pri）
3. **启动页 / 开机画面**：`Windows\Boot\Resources\bootres.dll`、`OobeAssets1080x1920.dll`、各 app 的 splashscreen
4. 动画：Storyboard → Web Animations
5. 壳（Start/Action Center）这个镜像是原生 composition，没有 XBF；要单独逆向或手绘

## 浏览器端引用（本轮新加）
- `render/wpui.js` —— 浏览器版 XAML→HTML 渲染器：`WPUI.render(el, xamlText)`，
  或直接用自定义元素 `<wp-page src="xaml-all/.../Foo.xaml"></wp-page>`
- `viewer.html` —— 选页 → 渲染（下拉 388 个 XAML，`?src=` 指定页面）
- `xaml-index.json` —— 388 个 XAML 的索引（包 / 路径）
- 注意：`fetch()` 不能读 `file://`，要先起本地 http：`python3 -m http.server 8791` 然后开
  `http://127.0.0.1:8791/viewer.html`
- 截图：`wpui-viewer-demo.png`

## OOBE 字符串（本轮）
- OOBE 的字符串在 `CloudExperienceHost.appx` 里的 `resources.pri`（525 KB）。
- mac 上没有 makepri → 丢 GitHub Actions（windows-latest）：`cortana-xbf-recon/.github/workflows/pri-dump.yml`
  → 跑 `makepri dump /if resources.pri /of out.xml` → artifact `pri-dump` → 拿到 1 MB XML
- `parse_pri.py` 把 XML 转 JSON：`oobe/strings.zh-cn.json`（180 条）、`strings.en-us.json`（181 条）
  例：`/localaccount/title` = 「为这台电脑创建一个帐户」
- `oobe/shim/strings-zh-cn.js` + `oobe/shim/oobe-shim.js`：覆盖 `WinJS.Resources.getString`
- `oobe/demo/*.html`：在 views 的副本里注入 shim（localAccount / cortana / helloEnrollment / OEMRegistration / localNgc / roamingSettings / errorHandler）
- ⚠️ 页面其实是通过 `bridge.invoke("CloudExperienceHost.LocalAccount.localizedStrings")` 拿字符串的，
  所以光覆盖 WinJS.Resources 不够——还要 stub `CloudExperienceHost.Bridge.invoke`（下一轮）

## OOBE 跑起来了（本轮）
- `oobe/CloudExperienceHost/host.html` —— 浏览器宿主页：加载 WinJS + bridge + shim，
  然后 `WinJS.UI.Pages.render("views/localAccount.html", #root)`
- `oobe/shim/oobe-shim.js` —— stub `CloudExperienceHost.Bridge.invoke`：
  getPreferredLang→zh-CN、getReadingDirection→ltr、getContext→{platform: MOBILE, host: DEFAULT}、
  hasInternetAccess→true、LocalAccount.localizedStrings→T['localaccount']（来自 PRI）
- 坑（都踩平了）：
  1. host 页要有 `<html id="_htmlRoot">`（页面 JS 直接引用 `_htmlRoot`）
  2. `#root` 要 `height:100%`（否则 .control-app 高度 0 → overflow 裁掉）
  3. shim 要相对 host 可访问：复制了一份到 `CloudExperienceHost/shim/`
  4. 页面是 WinJS.UI.Pages 的“页对象”，直接打开 views/*.html 什么都不会发生，必须用 render()
- 截图：`oobe-demo-localaccount.png`（「为这台电脑创建一个帐户 / 输入密码 / 下一步(N)…」中文全出来了）
- 起服务：`cd oobe/CloudExperienceHost && python3 -m http.server 8792` → `http://127.0.0.1:8792/host.html`

## OOBE host 泛化（本轮）
- `oobe/CloudExperienceHost/host.html?view=<名字>` —— 通用宿主：
  读 `views/<name>.html` 的 `<script src>` 列表（去掉 WinJS/bridge，自己去重），依次加载，再 `WinJS.UI.Pages.render`
- 结果：**localAccount / cortana / helloEnrollment / localNgc / roamingSettings 5 个都能渲染**；
  `OEMRegistration` 还报错（未查）
- 截图：`oobe-demo-cortana.png`（了解 Cortana / 隐私说明 / 使用 Cortana / 暂不 / ring 动画图）
- OOBE 流程在 `CloudExperienceHost/data/navigation.json`（LOCALONLY / MOSETMSA / TSETADDFAMILY …）

## OEMRegistration 排查（本轮）
- 加了 mock `CloudExperienceHost.OEMRegistrationInfo.getShouldShowOEMRegisration` → false
- 仍报错：`ReferenceError: pageContainer is not defined`
- 关键：报错时 `#root` 的 innerHTML 长度 = 0 → **WinJS 还没把该页 markup 插进 DOM**（init 先跑），
  而 `OEMRegistrationPage.js` 的 init 里直接用了按 id 全局取的元素（pageContainer/flyout/flyoutIframe）
- 其它 5 个页没这个问题（它们的 init 只用了 `_htmlRoot`）
- 可能解法：render 前先把 markup 塞进 #root（或给 window 补这些 id 的引用）

## OEMRegistration 修好了（本轮）
- 解法：`WinJS.UI.Pages.render` 之前先把该 view 的 `<body>` innerHTML 预先塞进 `#root`
  （这样按 id 的全局变量 `pageContainer` / `flyout` / `flyoutIframe` 就有了）
- 结果：**6/6 OOBE 视图全部 RENDERED**（localAccount / cortana / helloEnrollment / OEMRegistration / localNgc / roamingSettings）
- 注意：OEMRegistration 在 `getShouldShowOEMRegisration` → false 时页面是空的（正常，它数据驱动）

## 发现了「壳」的线头（顺手）
- `Windows\System32\PhoneShellUI.dll / PhoneShellUIRes.dll / PhoneShellUIRes1080x1920.dll`
- `Windows\System32\OobeAssets1080x1920.dll`
- 这些里是 **UIX/UIB**（老 WP 的 DirectUI 标记）而不是 XBF：`CONSTANTS.UIX`、`_DATATABLE.UIB`、
  `res://OobeAssets1080x1920!_DataTable.uib`，还带 `480x640 / 540x960 / 1080x1920` 分辨率表
- → 壳（Start/Action Center）不是 XAML，是这套 UIX 资源；下一步要么解 UIX，要么按截图手绘

## ③ 启动页 / splash（本轮）
- 从 44 个 appx/appxbundle 里抽出 **42 张 splash**（黑底 + 图标，`splash/*.png`）
  → `splash/index.html` 是拼图页（contact sheet）
- 真·开机画面（Microsoft logo / 转圈）**不在 MainOS**：`Windows\Boot\Resources\bootres.dll` 里没有图（BMP 0 张），
  `Windows\System32\Boot\` 只有 winload.efi；估计在 UEFI 分区（uefi_embedded / FFU 的其它分区）里 —— 还没挖
- 顺手：`OobeAssets1080x1920.dll` / `PhoneShellUIRes*.dll` 里是 UIX/UIB（不是图片）

## ④ Storyboard → 浏览器（本轮）
- `render/wpui.js` 加了 VisualState 支持：
  - `WPUI.collectStates(doc)` → [{group, states}]
  - `WPUI.applyState(el, 'StateName')` → 按 XAML 里的 VisualState：
    - `VisualState.Setters`（Setter Target="Name.Prop" Value=…）
    - `ObjectAnimationUsingKeyFrames` → DiscreteObjectKeyFrame.Value 直接 set
    - `DoubleAnimation`（opacity 用 Web Animations；其它近似 set）
    - TargetProperty 归一化：Visibility→display、Opacity、Foreground→color、Background/Fill、
      Width/Height、Margin、BorderRadius、Glyph→textContent、ScaleX/ScaleY、TranslateX/Y、Alignment…
- `viewer.html` 现在会自动列出该页的 VisualState 按钮，`&state=名字` 可直接指定
- 已验证：`Microsoft.Music/PrimaryPivots.xaml` 的 `SearchPivotCollapsed` → `#SearchSuggestionControl` 变 `display:none`
- 坑：`"KeyFrame"` 是 8 个字符，`slice(-7)` 永远不匹配（改成 endsWith）

## ⑦ 开始屏幕（壳）手绘 mock（本轮）
- `tiles/` —— 从所有 appx + SystemApps 的 Assets 里抽出 **174 个 tile/logo 图标**
- `shell/start.html` —— WP10M 开始屏幕：状态栏（21:06 / LTE / 信号 / 82%）+ 4 列磁贴网格，
  电话/短信/人脉/Cortana/照片（medium）+ 相机/商店/地图/计算器/闹钟/秒表/录音机/OneNote（small），磁贴底色 #0078D4
- 截图 `shell/start.png`
- 这是「手绘」，不是 UIX 解码（UIX 二进制还没解）

## ⑦+ 壳 mock 扩充（本轮）
- `shell/lockscreen.html` —— 锁屏：21:16 大时钟 + 星期四 12月17日 + 短信通知 + 向上轻扫解锁
- `shell/actioncenter.html` —— 操作中心：6 个快捷开关（WLAN/蓝牙/飞行模式/电池节电/屏幕旋转/位置）+ 4 条通知
- `shell/index.html` —— 三块壳截图总览；`hub.html` 第⑦卡改为指向它
- 都是手绘 mock（UIX 没解）

## 原装 Start 布局（本轮，回应「原装」）
- 找到 `ProgramData/Microsoft/Provisioning/StartLayout.ppkg`（WIM，XPRESS）→ `wimlib` 解包 → `LayoutModification.xml`
  → **20 个磁贴，Column 0–4 / Row 0–10（6 列 × 12 行），尺寸 1x1×4 / 4x2×1 / 2x2×15**
  例：电话(0,0) 入门(1,0) 消息(0,1) 相机(1,1) 天气(2,0 4x2) 照片(0,2) 邮件(2,2) 日历(4,2) 商店(0,4) 设置(2,4) Edge(4,4)
  音乐(0,6) 地图(2,6) Xbox(4,6) 文件(0,8) 计算器(2,8) 闹钟(4,8) 人脉(0,10) 便签(2,10) Cortana(4,10)
- `shell/start.html` 重写：按 XML 逐条生成网格（`grid-column: col+1 / span w`），
  图标用 `Windows/Fonts/segmdl2.ttf`（Segoe MDL2 Assets）+ 主题色（#0078D7/#00838F/#107C10/#B4009E/#CA5010/#5C2D91/#C50F1F/#4A4A4A）
- 字体也拷进 `fonts/`（segmdl2.ttf、segoeui.ttf）；旧的通用网格 mock 改名 `shell/start-mock.html`

## 原装：锁屏壁纸 + 主题色（本轮）
- `Windows/System32/lockscreen/1080x1920/` 里 6 张原装锁屏图（1080×1920）：`img5..img9.jpg`、`Kidzone.jpg`
  → 拷到 `WPUI/lockscreen/`；`shell/lockscreen.html` 改用 `img5.jpg`（Windows 10 hero 图）做壁纸
- `0000_ThemeResources.xaml` 里抽出 20 个 Phone* 主题色 → `WPUI/theme.json`
  （`PhoneForegroundColor #DE000000`、`PhoneBackgroundColor #FFFFFFFF`、`PhoneChromeColor #FFDDDDDD`、`PhoneSubtleColor #66000000` …）
  → W10M 默认是**浅色主题**（白底黑字），我的壳 mock 目前是深色底，这只是「观感」不是原装值

## 浅色主题 Start（本轮）
- `shell/start-light.html`：按 `theme.json` 的 `PhoneBackgroundColor #FFFFFFFF` + `PhoneForegroundColor #DE000000` 做白底版
- 坑：XAML 的色值是 **ARGB（#AARRGGBB）**，CSS 8 位 hex 是 **RRGGBBAA** →
  `#DE000000` 直接写进 CSS 会被当成 RGBA(0xDE0000, alpha 0) **全透明**（截图里标题就没了）。
  要转成 `rgba(0,0,0,.87)`
- 截图 `shell/start-light.png`，`shell/index.html` 加了这一格

## 开始屏幕用上真 tile logo（本轮）
- `shell/build_start.py`：读 `shell/LayoutModification.xml`（原镜像里的）→ 生成 `start.html`（深色）与 `start-light.html`（浅色）
- 20 个磁贴里 **14 个换上 appx 里的真 tile logo**（Photos/Store/Maps/Alarms/Calculator/GetStarted/WindowsCamera/
  OneNote/People/Xbox Logo/Cortana StoreLogo/FileExplorer SquareTile150/HxMail/HxCalendar），剩下 6 个仍用 MDL2 字形
  （天气/Edge/音乐/消息/电话…没有对应 logo 图）
- 底色仍是主题色板（#0078D7 等），坐标/尺寸全部来自原装 XML

## tile logo 补齐（本轮）
- 又从 appx 里挖到 3 个：`MSNWeather__Weather_TileMediumSquare`（天气）、
  `MicrosoftEdge__MicrosoftEdgeSquare150x150`（Edge）、`MicrosoftMusic__Logo`（音乐）
- 现在 **17/20** 磁贴是真 logo，只剩「消息」用 MDL2 字形（Messaging 包里只有 Skype 的 tile）

## 磁贴 Demo 接真 XAML（本轮）
- `xaml-bundle.js`（4.7MB）= 388 个 XAML 文本按 app 打成一包 → file:// 也能用（不用 fetch）
- `shell/tiles-demo.html` 点磁贴 → 进 app 页：顶部「包名 + 页数」，一排 **页面 chips**（该包全部 XAML），
  中间用 `WPUI.render` 渲染选中的那页；没有页的 app 走占位
- 每 app 默认页挑了「有字/有按钮」的：Music→MediaTransportControls、Edge→Settings、
  Feedback→StartUpPage、Cortana→ReactiveCat1Control、Xbox→CreateAccountView、Outlook→findbar、Messaging→Setup、Video→TvDetailsPage
- 过渡改成「从磁贴位置放大展开」（WP turnstile 的感觉），不再是整屏往左滑
