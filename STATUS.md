# WPUI — 状态总结

目标：把 W10M 10586（Mi 4 镜像）的 **UI 层全量解包出来，能直接用 HTML 引用**；
底座是 Linux 内核+驱动（来自安卓包），UI 主导是 WP；初次启动（OOBE）也要有。

仓库：https://github.com/asdfasdfasdfasdfasdf111/wpui
入口：`hub.html`

## ✅ 已完成

| 块 | 内容 | 在哪 |
|---|---|---|
| 388 个 XAML | 12 个包（Music 89 / Video 69 / Messaging 47 / Edge 44 / Outlook 28 / Feedback 25 / Photos 7 / Cortana 53 / XboxIdP 16 / ContactSupport 6 / AssignedAccessLockApp 2 / BrokerPlugin 2）；248 个 XBF→XAML，63 个原文本 XAML，77 个 SystemApps | `xaml-all/`（`manifest.json`）|
| HTML 引用 | 浏览器端渲染器 `render/wpui.js`：`WPUI.render(el, xaml)` / `<wp-page src>`；`viewer.html` 下拉 388 页；`xaml-index.json` | `render/` `viewer.html` |
| VisualState | `WPUI.collectStates / applyState`：Setters、ObjectAnimationUsingKeyFrames、DoubleAnimation；viewer 里有状态按钮 | `render/wpui.js` |
| OOBE | 原版 CloudExperienceHost（16 个 HTML + css/js）**在浏览器里能跑**：6/6 视图 RENDERED（localAccount/cortana/helloEnrollment/OEMRegistration/localNgc/roamingSettings） | `oobe/` `oobe-demo-*.png` |
| OOBE 字符串 | `resources.pri` →（GitHub Actions windows-latest 跑 `makepri dump`）→ 180 条 zh-CN / 181 en-US | `oobe/strings.*.json` `parse_pri.py` |
| splash | 42 张 app splash | `splash/` |
| 壳 · Start | **原装** `LayoutModification.xml`（20 磁贴，6 列×12 行）+ 17/20 真 tile logo + `theme.json` 主题色 + segmdl2 字体；深/浅两版 | `shell/start*.html` `build_start.py` |
| 壳 · 锁屏 | 原装壁纸 `lockscreen/img5.jpg`（6 张 1080×1920 都在） | `shell/lockscreen.html` |
| 壳 · 操作中心 | 手绘 mock | `shell/actioncenter.html` |
| 主题色 | 29 个 Phone*Color → `theme.json`（注意 XAML ARGB vs CSS hex） | `theme.json` |
| UIX 取样 | startmenu.dll 的 48 个 UIB blob + 模板名表（TILETEMPLATEADAPTIVE/GRIDCELL/…） | `uix/` |

## ⬜ 没做 / 卡住

1. **UIX 字节码解码**（真·原装 壳：Start 的模板、Action Center、锁屏布局）
   - UIX = 布局模板字节码 + D2D 效果图 + 常量 + 字体（`UIB\x1a` 头，`09 05 00 00` 版本）
   - 不是自描述格式（没有属性名），需要逆向 `uixn.dll`/`uixrender.dll` 的 markup reader
   - `uix/README.md` 有全部观察；`uix/startmenu/uib_00..47.bin` 是样本
2. 真·开机画面（Microsoft logo/转圈）：`bootres.dll` 没图，大概在 UEFI 分区（未挖）
3. 操作中心 / 锁屏的**结构**原件（现为手绘）
4. 消息磁贴的 logo（Messaging 包里只有 Skype 的 tile）

## 跑法

```bash
cd WPUI && python3 -m http.server 8791
# http://127.0.0.1:8791/hub.html

cd WPUI/oobe/CloudExperienceHost && python3 -m http.server 8792
# http://127.0.0.1:8792/host.html?view=cortana

# 重新生成
python3 extract_ui.py       # 解 xaps → xaml-all（需要 /Volumes/MainOS 挂着）
python3 build_catalog.py    # index.html
python3 parse_pri.py        # oobe/strings.*.json（输入是 makepri dump 的 XML）
python3 shell/build_start.py
```

## 数据来源速查

| 东西 | 镜像里位置 |
|---|---|
| app 的 XAML/XBF | `PROGRAMS/CommonFiles/xaps/*.appx|appxbundle`、`Windows/SystemApps/*` |
| OOBE | `PROGRAMS/CommonFiles/xaps/CloudExperienceHost.appx`（+ `resources.pri`）|
| Start 布局 | `ProgramData/Microsoft/Provisioning/StartLayout.ppkg`（WIM，wimlib 解）|
| 主题色 | `Windows/System32/0000_ThemeResources.xaml` |
| 锁屏壁纸 | `Windows/System32/lockscreen/1080x1920/*.jpg` |
| 字体 | `Windows/Fonts/segmdl2.ttf`、`segoeui.ttf` |
| 壳 UIX | `Windows/System32/{startmenu,ShellChrome,uixmobile,PhoneShellUI}.dll` |
