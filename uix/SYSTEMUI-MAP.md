# SYSTEMUI-MAP — Windows 10 Mobile 10586 系统 UI 全景图

> 生成：`uix/systemui_map.py`（只读 `sysui/inventory.json` + `uix_blob_names.json` + `trees/*.json`）。
> 「屏幕 / 界面 ↔ blob ↔ 树 ↔ 节点数」。树的节点数来自 `uix_tree.py` 的**近似对象树**（块级覆盖扫描，不是运行时真树；见 `trees/*.json` 的 `meta.note`）。

状态图例：**有树** = 有 `trees/<NAME>.json`（+ `tree_view/<NAME>.html`）；**无树** = blob 有对象区（`objectStart<objectEnd`）但还没生成树（树只铺了 startmenu / ShellChrome / uixmobile 三个 dll）；**空** = `objectStart==objectEnd`（tag=0 的常量/类型表，没有字节码 —— 其中 6 个仍生成了 1 个 `this` 节点的空树）。

| 数字 | 值 |
|---|---:|
| inventory blob 总数 | 708 |
| 其中有对象区（blob） | 523 |
| 其中「空」blob | 58 |
| 其中 datatable（`_DATATABLE.UIB`） | 127 |
| 有树的 blob | **200**（192 个有对象区 + 8 个空） |
| 有对象区但无树 | 331 |
| 树按 dll | ShellChrome 104 · startmenu 47 · uixmobile 49 |
| 树合计 | nodes 9265 · roots 5102 · classes 1350 |

---

## 1. 屏幕 / 界面 → blob → 树 → 节点数

### 1.1 开始屏 Start（startmenu.dll）

开始屏的两个页面对象。

| 名字 | dll | blob | 树 file | nodes | 状态 |
|---|---|---|---|---:|---|
| STARTPAGE | startmenu | uib_10 | [STARTPAGE.html](tree_view/STARTPAGE.html) | 104 | 有树 |
| APPLICATIONSPAGE | startmenu | uib_00 | [APPLICATIONSPAGE.html](tree_view/APPLICATIONSPAGE.html) | 146 | 有树 |

### 1.2 开始屏的骨架 — Grid / 卡片 / 数据 / 样式（startmenu.dll）

开始屏磁贴网格的那套模型/适配器/样式（都是 startmenu.dll 的 47 棵树里的）。

| 名字 | dll | blob | 树 file | nodes | 状态 |
|---|---|---|---|---:|---|
| GRID | startmenu | uib_37 | [GRID.html](tree_view/GRID.html) | 96 | 有树 |
| GRIDCELL | startmenu | uib_38 | [GRIDCELL.html](tree_view/GRIDCELL.html) | 129 | 有树 |
| GRIDDRAG | startmenu | uib_39 | [GRIDDRAG.html](tree_view/GRIDDRAG.html) | 69 | 有树 |
| GRIDDRAGMODEL | startmenu | uib_40 | [GRIDDRAGMODEL.html](tree_view/GRIDDRAGMODEL.html) | 11 | 有树 |
| GRIDDROP | startmenu | uib_41 | [GRIDDROP.html](tree_view/GRIDDROP.html) | 15 | 有树 |
| GRIDMODEL | startmenu | uib_42 | [GRIDMODEL.html](tree_view/GRIDMODEL.html) | 9 | 有树 |
| GRIDSCROLL | startmenu | uib_43 | [GRIDSCROLL.html](tree_view/GRIDSCROLL.html) | 11 | 有树 |
| GRIDADAPTER | startmenu | uib_05 | [GRIDADAPTER.html](tree_view/GRIDADAPTER.html) | 106 | 有树 |
| CELLADAPTER | startmenu | uib_36 | [CELLADAPTER.html](tree_view/CELLADAPTER.html) | 3 | 有树 |
| CELLTYPES | startmenu | uib_01 | [CELLTYPES.html](tree_view/CELLTYPES.html) | 11 | 有树 |
| FOLDERGRID | startmenu | uib_46 | [FOLDERGRID.html](tree_view/FOLDERGRID.html) | 47 | 有树 |
| FOLDERGRIDCELL | startmenu | uib_45 | [FOLDERGRIDCELL.html](tree_view/FOLDERGRIDCELL.html) | 113 | 有树 |
| FOLDERGRIDMODEL | startmenu | uib_44 | [FOLDERGRIDMODEL.html](tree_view/FOLDERGRIDMODEL.html) | 26 | 有树 |
| FLIPANDPAN | startmenu | uib_04 | [FLIPANDPAN.html](tree_view/FLIPANDPAN.html) | 92 | 有树 |
| LISTHELPERS | startmenu | uib_06 | [LISTHELPERS.html](tree_view/LISTHELPERS.html) | 21 | 有树 |
| METROICONCOUNTINDICATOR | startmenu | uib_08 | [METROICONCOUNTINDICATOR.html](tree_view/METROICONCOUNTINDICATOR.html) | 23 | 有树 |
| PERSONAHOST | startmenu | uib_11 | [PERSONAHOST.html](tree_view/PERSONAHOST.html) | 9 | 有树 |
| READERBOARDTEXT | startmenu | uib_09 | [READERBOARDTEXT.html](tree_view/READERBOARDTEXT.html) | 13 | 有树 |
| TOKENTEMPLATE | startmenu | uib_13 | [TOKENTEMPLATE.html](tree_view/TOKENTEMPLATE.html) | 1 | 有树 |
| TOKENTEMPLATES | startmenu | uib_32 | [TOKENTEMPLATES.html](tree_view/TOKENTEMPLATES.html) | 1 | 空 |
| DATA | startmenu | uib_03 | [DATA.html](tree_view/DATA.html) | 36 | 有树 |
| MAIN | startmenu | uib_07 | [MAIN.html](tree_view/MAIN.html) | 57 | 有树 |
| STYLES | startmenu | uib_12 | [STYLES.html](tree_view/STYLES.html) | 180 | 有树 |
| CONTROLS | startmenu | uib_02 | [CONTROLS.html](tree_view/CONTROLS.html) | 9 | 有树 |

### 1.3 磁贴模板 TILETEMPLATE*（startmenu 21 + ShellControls 3 + 磁贴相关 3）

开始屏的磁贴模板：startmenu 的 21 个 `TILETEMPLATE*` 都有树；`TILETEMPLATECONTACT/CYCLE/GROUP`(ShellControls) 与 `FLIPTILE`/`PEOPLETILE` 只有 blob 没树。

| 名字 | dll | blob | 树 file | nodes | 状态 |
|---|---|---|---|---:|---|
| TILETEMPLATEADAPTIVE | startmenu | uib_35 | [TILETEMPLATEADAPTIVE.html](tree_view/TILETEMPLATEADAPTIVE.html) | 24 | 有树 |
| TILETEMPLATEAGILESTORE | startmenu | uib_34 | [TILETEMPLATEAGILESTORE.html](tree_view/TILETEMPLATEAGILESTORE.html) | 12 | 有树 |
| TILETEMPLATECALENDAR | startmenu | uib_23 | [TILETEMPLATECALENDAR.html](tree_view/TILETEMPLATECALENDAR.html) | 21 | 有树 |
| TILETEMPLATECALENDARMODERN | startmenu | uib_24 | [TILETEMPLATECALENDARMODERN.html](tree_view/TILETEMPLATECALENDARMODERN.html) | 22 | 有树 |
| TILETEMPLATECONTACTEX | startmenu | uib_29 | [TILETEMPLATECONTACTEX.html](tree_view/TILETEMPLATECONTACTEX.html) | 2 | 有树 |
| TILETEMPLATECYCLEEX | startmenu | uib_18 | [TILETEMPLATECYCLEEX.html](tree_view/TILETEMPLATECYCLEEX.html) | 1 | 有树 |
| TILETEMPLATEDEEPLINK | startmenu | uib_16 | [TILETEMPLATEDEEPLINK.html](tree_view/TILETEMPLATEDEEPLINK.html) | 17 | 有树 |
| TILETEMPLATEDEEPLINKMODERN | startmenu | uib_17 | [TILETEMPLATEDEEPLINKMODERN.html](tree_view/TILETEMPLATEDEEPLINKMODERN.html) | 17 | 有树 |
| TILETEMPLATEDEFAULT | startmenu | uib_31 | [TILETEMPLATEDEFAULT.html](tree_view/TILETEMPLATEDEFAULT.html) | 9 | 有树 |
| TILETEMPLATEFLIP | startmenu | uib_14 | [TILETEMPLATEFLIP.html](tree_view/TILETEMPLATEFLIP.html) | 26 | 有树 |
| TILETEMPLATEFLIPMODERN | startmenu | uib_15 | [TILETEMPLATEFLIPMODERN.html](tree_view/TILETEMPLATEFLIPMODERN.html) | 19 | 有树 |
| TILETEMPLATEFOLDER | startmenu | uib_21 | [TILETEMPLATEFOLDER.html](tree_view/TILETEMPLATEFOLDER.html) | 18 | 有树 |
| TILETEMPLATEGAMES | startmenu | uib_22 | [TILETEMPLATEGAMES.html](tree_view/TILETEMPLATEGAMES.html) | 239 | 有树 |
| TILETEMPLATEGROUPEX | startmenu | uib_30 | [TILETEMPLATEGROUPEX.html](tree_view/TILETEMPLATEGROUPEX.html) | 3 | 有树 |
| TILETEMPLATEMETROCOUNT | startmenu | uib_19 | [TILETEMPLATEMETROCOUNT.html](tree_view/TILETEMPLATEMETROCOUNT.html) | 52 | 有树 |
| TILETEMPLATEMETROCOUNTMODERN | startmenu | uib_20 | [TILETEMPLATEMETROCOUNTMODERN.html](tree_view/TILETEMPLATEMETROCOUNTMODERN.html) | 49 | 有树 |
| TILETEMPLATEMUSICVIDEO | startmenu | uib_25 | [TILETEMPLATEMUSICVIDEO.html](tree_view/TILETEMPLATEMUSICVIDEO.html) | 161 | 有树 |
| TILETEMPLATEMUSICVIDEOMODERN | startmenu | uib_26 | [TILETEMPLATEMUSICVIDEOMODERN.html](tree_view/TILETEMPLATEMUSICVIDEOMODERN.html) | 165 | 有树 |
| TILETEMPLATEPEOPLE | startmenu | uib_27 | [TILETEMPLATEPEOPLE.html](tree_view/TILETEMPLATEPEOPLE.html) | 6 | 有树 |
| TILETEMPLATEPEOPLEMODERN | startmenu | uib_28 | [TILETEMPLATEPEOPLEMODERN.html](tree_view/TILETEMPLATEPEOPLEMODERN.html) | 16 | 有树 |
| TILETEMPLATESEARCH | startmenu | uib_33 | [TILETEMPLATESEARCH.html](tree_view/TILETEMPLATESEARCH.html) | 9 | 有树 |
| TILEPINNEDNOTIFICATION | ShellChrome | uib_84 | [TILEPINNEDNOTIFICATION.html](tree_view/TILEPINNEDNOTIFICATION.html) | 2 | 有树 |
| FLIPTILE | ShellControls | uib_05 | — | — | 无树 |
| PEOPLETILE | ShellControls | uib_08 | — | — | 无树 |
| TILETEMPLATECONTACT | ShellControls | uib_15 | — | — | 无树 |
| TILETEMPLATECYCLE | ShellControls | uib_16 | — | — | 无树 |
| TILETEMPLATEGROUP | ShellControls | uib_17 | — | — | 无树 |

### 1.4 状态栏 / 系统托盘

`STATUSTRAY*`（ShellChrome）+ `SYSTEMTRAY*`（系统托盘那套）+ `CLOCK`。

| 名字 | dll | blob | 树 file | nodes | 状态 |
|---|---|---|---|---:|---|
| STATUSTRAY | ShellChrome | uib_46 | [STATUSTRAY.html](tree_view/STATUSTRAY.html) | 4 | 有树 |
| STATUSTRAYITEM | ShellChrome | uib_47 | [STATUSTRAYITEM.html](tree_view/STATUSTRAYITEM.html) | 16 | 有树 |
| SYSTEMTRAY | ShellChrome | uib_72 | [SYSTEMTRAY.html](tree_view/SYSTEMTRAY.html) | 28 | 有树 |
| SYSTEMTRAYBACKGROUND | ShellChrome | uib_77 | [SYSTEMTRAYBACKGROUND.html](tree_view/SYSTEMTRAYBACKGROUND.html) | 6 | 有树 |
| SYSTEMTRAYCLOCK | ShellChrome | uib_74 | [SYSTEMTRAYCLOCK.html](tree_view/SYSTEMTRAYCLOCK.html) | 37 | 有树 |
| SYSTEMTRAYCLOCKTEXT | ShellChrome | uib_75 | [SYSTEMTRAYCLOCKTEXT.html](tree_view/SYSTEMTRAYCLOCKTEXT.html) | 4 | 有树 |
| SYSTEMTRAYCOMPONENT | ShellChrome | uib_70 | [SYSTEMTRAYCOMPONENT.html](tree_view/SYSTEMTRAYCOMPONENT.html) | 1 | 有树 |
| SYSTEMTRAYDYNAMIC | ShellChrome | uib_76 | [SYSTEMTRAYDYNAMIC.html](tree_view/SYSTEMTRAYDYNAMIC.html) | 12 | 有树 |
| SYSTEMTRAYHELPER | ShellChrome | uib_78 | [SYSTEMTRAYHELPER.html](tree_view/SYSTEMTRAYHELPER.html) | 33 | 有树 |
| SYSTEMTRAYICON | ShellChrome | uib_73 | [SYSTEMTRAYICON.html](tree_view/SYSTEMTRAYICON.html) | 48 | 有树 |
| SYSTEMTRAYMOUSEINVOKEOVERLAY | ShellChrome | uib_79 | [SYSTEMTRAYMOUSEINVOKEOVERLAY.html](tree_view/SYSTEMTRAYMOUSEINVOKEOVERLAY.html) | 4 | 有树 |
| SYSTEMTRAYOVERLAYHOST | ShellChrome | uib_71 | [SYSTEMTRAYOVERLAYHOST.html](tree_view/SYSTEMTRAYOVERLAYHOST.html) | 13 | 有树 |
| SYSTEMTRAYSLIDER | ShellChrome | uib_80 | [SYSTEMTRAYSLIDER.html](tree_view/SYSTEMTRAYSLIDER.html) | 3 | 有树 |
| SYSTEMTRAYSTATICRESOURCES | ShellChrome | uib_81 | [SYSTEMTRAYSTATICRESOURCES.html](tree_view/SYSTEMTRAYSTATICRESOURCES.html) | 103 | 有树 |
| CLOCK | ShellChrome | uib_14 | [CLOCK.html](tree_view/CLOCK.html) | 2 | 有树 |

### 1.5 Action Center

`ACTIONCENTER*` 面板族 + `QUICKACTION*` / `QUACTIONHANDLEBAR`。

| 名字 | dll | blob | 树 file | nodes | 状态 |
|---|---|---|---|---:|---|
| ACTIONCENTERBUTTONPANEL | ShellChrome | uib_93 | [ACTIONCENTERBUTTONPANEL.html](tree_view/ACTIONCENTERBUTTONPANEL.html) | 15 | 有树 |
| ACTIONCENTERBUTTONPANELITEM | ShellChrome | uib_94 | [ACTIONCENTERBUTTONPANELITEM.html](tree_view/ACTIONCENTERBUTTONPANELITEM.html) | 12 | 有树 |
| ACTIONCENTERFLYOUTPANEL | ShellChrome | uib_01 | [ACTIONCENTERFLYOUTPANEL.html](tree_view/ACTIONCENTERFLYOUTPANEL.html) | 32 | 有树 |
| ACTIONCENTERHANDLEBAR | ShellChrome | uib_95 | [ACTIONCENTERHANDLEBAR.html](tree_view/ACTIONCENTERHANDLEBAR.html) | 3 | 有树 |
| ACTIONCENTERHOST | ShellChrome | uib_02 | [ACTIONCENTERHOST.html](tree_view/ACTIONCENTERHOST.html) | 25 | 有树 |
| ACTIONCENTERSHEEN | ShellChrome | uib_96 | [ACTIONCENTERSHEEN.html](tree_view/ACTIONCENTERSHEEN.html) | 4 | 有树 |
| ACTIONCENTERSLIDEDOWNPANEL | ShellChrome | uib_03 | [ACTIONCENTERSLIDEDOWNPANEL.html](tree_view/ACTIONCENTERSLIDEDOWNPANEL.html) | 64 | 有树 |
| QUICKACTIONCENTERVIEW | ShellChrome | uib_97 | [QUICKACTIONCENTERVIEW.html](tree_view/QUICKACTIONCENTERVIEW.html) | 20 | 有树 |
| QUICKACTIONBUTTON | ShellChrome | uib_98 | [QUICKACTIONBUTTON.html](tree_view/QUICKACTIONBUTTON.html) | 23 | 有树 |
| QUACTIONHANDLEBAR | ShellChrome | uib_57 | [QUACTIONHANDLEBAR.html](tree_view/QUACTIONHANDLEBAR.html) | 13 | 有树 |

### 1.6 锁屏 / 解锁

`DEVICELOCK*` 6 个 + `LOCKAPP` / `UNLOCK` / `BIOMETRICUNLOCKFEEDBACK`。

| 名字 | dll | blob | 树 file | nodes | 状态 |
|---|---|---|---|---:|---|
| DEVICELOCK | ShellChrome | uib_19 | [DEVICELOCK.html](tree_view/DEVICELOCK.html) | 83 | 有树 |
| DEVICELOCKCONTENT | ShellChrome | uib_20 | [DEVICELOCKCONTENT.html](tree_view/DEVICELOCKCONTENT.html) | 106 | 有树 |
| DEVICELOCKCREDENTIALS | ShellChrome | uib_21 | [DEVICELOCKCREDENTIALS.html](tree_view/DEVICELOCKCREDENTIALS.html) | 76 | 有树 |
| DEVICELOCKPOLICYUI | ShellChrome | uib_22 | [DEVICELOCKPOLICYUI.html](tree_view/DEVICELOCKPOLICYUI.html) | 87 | 有树 |
| DEVICELOCKSCREEN | ShellChrome | uib_23 | [DEVICELOCKSCREEN.html](tree_view/DEVICELOCKSCREEN.html) | 39 | 有树 |
| DEVICELOCKWALLPAPER | ShellChrome | uib_24 | [DEVICELOCKWALLPAPER.html](tree_view/DEVICELOCKWALLPAPER.html) | 26 | 有树 |
| LOCKAPP | ShellChrome | uib_36 | [LOCKAPP.html](tree_view/LOCKAPP.html) | 18 | 有树 |
| UNLOCK | ShellChrome | uib_87 | [UNLOCK.html](tree_view/UNLOCK.html) | 12 | 有树 |
| BIOMETRICUNLOCKFEEDBACK | ShellChrome | uib_10 | [BIOMETRICUNLOCKFEEDBACK.html](tree_view/BIOMETRICUNLOCKFEEDBACK.html) | 14 | 有树 |

### 1.7 任务切换器 / 任务栏

| 名字 | dll | blob | 树 file | nodes | 状态 |
|---|---|---|---|---:|---|
| TASKSWITCHER | ShellChrome | uib_83 | [TASKSWITCHER.html](tree_view/TASKSWITCHER.html) | 182 | 有树 |
| TASKBAR | ShellChrome | uib_82 | [TASKBAR.html](tree_view/TASKBAR.html) | 24 | 有树 |

### 1.8 应用栏

`APPLICATIONBAR*`：uixmobile 的 4 棵 + ShellChrome 的同名（`APPLICATIONBAR__ShellChrome`）+ `APPBARSIPHOST`。

| 名字 | dll | blob | 树 file | nodes | 状态 |
|---|---|---|---|---:|---|
| APPLICATIONBAR | uixmobile | uib_02 | [APPLICATIONBAR.html](tree_view/APPLICATIONBAR.html) | 5 | 有树 |
| APPLICATIONBARITEM | ShellChrome | uib_06 | [APPLICATIONBARITEM.html](tree_view/APPLICATIONBARITEM.html) | 95 | 有树 |
| APPLICATIONBARMENU | ShellChrome | uib_07 | [APPLICATIONBARMENU.html](tree_view/APPLICATIONBARMENU.html) | 18 | 有树 |
| APPLICATIONBAR__ShellChrome | ShellChrome | uib_05 | [APPLICATIONBAR__ShellChrome.html](tree_view/APPLICATIONBAR__ShellChrome.html) | 159 | 有树 |
| APPBARSIPHOST | ShellChrome | uib_04 | [APPBARSIPHOST.html](tree_view/APPBARSIPHOST.html) | 15 | 有树 |

### 1.9 SIP（输入面板）

ShellChrome 的 `SIP` / `SIPHELPER`。

| 名字 | dll | blob | 树 file | nodes | 状态 |
|---|---|---|---|---:|---|
| SIP | ShellChrome | uib_63 | [SIP.html](tree_view/SIP.html) | 164 | 有树 |
| SIPHELPER | ShellChrome | uib_64 | [SIPHELPER.html](tree_view/SIPHELPER.html) | 2 | 有树 |

### 1.10 键盘 / 输入

ShellChrome 的 `KEYPAD*`（有树）+ 电话的 keypad + FingerKB.dll 的 13 个键盘 blob（无树）。

| 名字 | dll | blob | 树 file | nodes | 状态 |
|---|---|---|---|---:|---|
| KEYPAD | ShellChrome | uib_32 | [KEYPAD.html](tree_view/KEYPAD.html) | 28 | 有树 |
| KEYPADALPHANUMERIC | ShellChrome | uib_33 | [KEYPADALPHANUMERIC.html](tree_view/KEYPADALPHANUMERIC.html) | 14 | 有树 |
| KEYPAD | PhoneShellUI | uib_11 | — | — | 无树 |
| KEYPAD | Phone | uib_06 | — | — | 无树 |
| SIMSECKEYPAD | PhoneShellUI | uib_16 | — | — | 无树 |
| FINGERKB | FingerKB | uib_01 | — | — | 无树 |
| KEYBOARDLAYOUTS | FingerKB | uib_02 | — | — | 无树 |
| KEYLAYOUTS | FingerKB | uib_03 | — | — | 无树 |
| KEYPRESSFEEDBACK | FingerKB | uib_05 | — | — | 无树 |
| ACCENTPICKER | FingerKB | uib_06 | — | — | 无树 |
| CARETPLACEMENT | FingerKB | uib_09 | — | — | 无树 |
| CARETSTICK | FingerKB | uib_11 | — | — | 无树 |
| DATATOMARKUP | FingerKB | uib_07 | — | — | 无树 |
| EMOJIPICKERVIEW | FingerKB | uib_08 | — | — | 无树 |
| MULTISIZE | FingerKB | uib_10 | — | — | 无树 |
| OTHERANIMATIONS | FingerKB | uib_12 | — | — | 无树 |
| STYLES | FingerKB | uib_04 | — | — | 无树 |
| VIEWMODEL | FingerKB | uib_00 | — | — | 无树 |

### 1.11 Splash

`SPLASHSTRINGS.UIX` 一共 **57** 个 blob（几乎每个 dll 一个），其中只有 ShellChrome 那个有树（`SPLASHSTRINGS`，source=`sysui/blobs/ShellChrome/uib_00.bin`，空 blob → 1 个 `this` 节点）；其余 56 个无树。另有 `RWSplashTrace.dll!RWSPLASHTRACE`（无树）。

| 名字 | dll | blob | 树 file | nodes | 状态 |
|---|---|---|---|---:|---|
| SPLASHSTRINGS | ShellChrome | uib_00 | [SPLASHSTRINGS.html](tree_view/SPLASHSTRINGS.html) | 1 | 空 |
| RWSPLASHTRACE | RWSplashTrace | uib_00 | — | — | 无树 |

`SPLASHSTRINGS` 的分布（57 个）：见 `uix_blob_names.json` / `sysui/inventory.json`。

### 1.12 常见控件（uixmobile.dll 的 48 棵树，按 nodes 降序）

全站共用控件库：LIST / LABEL / PAGE / PANORAMA / BUTTON / CHECKBOX / EDITBOX …

| 名字 | dll | blob | 树 file | nodes | 状态 |
|---|---|---|---|---:|---|
| ANIMATIONS | uixmobile | uib_00 | [ANIMATIONS.html](tree_view/ANIMATIONS.html) | 728 | 有树 |
| LIST | uixmobile | uib_17 | [LIST.html](tree_view/LIST.html) | 415 | 有树 |
| STYLES__uixmobile | uixmobile | uib_38 | [STYLES__uixmobile.html](tree_view/STYLES__uixmobile.html) | 397 | 有树 |
| PAGE | uixmobile | uib_22 | [PAGE.html](tree_view/PAGE.html) | 209 | 有树 |
| PANORAMA | uixmobile | uib_21 | [PANORAMA.html](tree_view/PANORAMA.html) | 167 | 有树 |
| EDITBOX | uixmobile | uib_12 | [EDITBOX.html](tree_view/EDITBOX.html) | 129 | 有树 |
| ZOOMER | uixmobile | uib_47 | [ZOOMER.html](tree_view/ZOOMER.html) | 115 | 有树 |
| PIVOT | uixmobile | uib_26 | [PIVOT.html](tree_view/PIVOT.html) | 100 | 有树 |
| SCROLLER | uixmobile | uib_33 | [SCROLLER.html](tree_view/SCROLLER.html) | 88 | 有树 |
| MESSAGEBOXBASE | uixmobile | uib_20 | [MESSAGEBOXBASE.html](tree_view/MESSAGEBOXBASE.html) | 67 | 有树 |
| POPUPCONTROL | uixmobile | uib_27 | [POPUPCONTROL.html](tree_view/POPUPCONTROL.html) | 63 | 有树 |
| SLIDER | uixmobile | uib_36 | [SLIDER.html](tree_view/SLIDER.html) | 57 | 有树 |
| DATEPICKER | uixmobile | uib_11 | [DATEPICKER.html](tree_view/DATEPICKER.html) | 56 | 有树 |
| LISTPICKER | uixmobile | uib_18 | [LISTPICKER.html](tree_view/LISTPICKER.html) | 54 | 有树 |
| READERBOARD | uixmobile | uib_31 | [READERBOARD.html](tree_view/READERBOARD.html) | 53 | 有树 |
| TOGGLESWITCH | uixmobile | uib_45 | [TOGGLESWITCH.html](tree_view/TOGGLESWITCH.html) | 53 | 有树 |
| SCROLLBAR | uixmobile | uib_32 | [SCROLLBAR.html](tree_view/SCROLLBAR.html) | 51 | 有树 |
| TIMEPICKER | uixmobile | uib_43 | [TIMEPICKER.html](tree_view/TIMEPICKER.html) | 49 | 有树 |
| CARDHEADER | uixmobile | uib_05 | [CARDHEADER.html](tree_view/CARDHEADER.html) | 47 | 有树 |
| WHEELSCROLLER | uixmobile | uib_46 | [WHEELSCROLLER.html](tree_view/WHEELSCROLLER.html) | 40 | 有树 |
| APPHOST | uixmobile | uib_01 | [APPHOST.html](tree_view/APPHOST.html) | 39 | 有树 |
| PROGRESSBAR | uixmobile | uib_28 | [PROGRESSBAR.html](tree_view/PROGRESSBAR.html) | 38 | 有树 |
| BUTTON | uixmobile | uib_04 | [BUTTON.html](tree_view/BUTTON.html) | 37 | 有树 |
| LINK | uixmobile | uib_16 | [LINK.html](tree_view/LINK.html) | 33 | 有树 |
| LABEL | uixmobile | uib_14 | [LABEL.html](tree_view/LABEL.html) | 32 | 有树 |
| SPACER | uixmobile | uib_37 | [SPACER.html](tree_view/SPACER.html) | 26 | 有树 |
| RATING | uixmobile | uib_30 | [RATING.html](tree_view/RATING.html) | 24 | 有树 |
| PICKERBOX | uixmobile | uib_24 | [PICKERBOX.html](tree_view/PICKERBOX.html) | 23 | 有树 |
| FOCUSRECT | uixmobile | uib_48 | [FOCUSRECT.html](tree_view/FOCUSRECT.html) | 22 | 有树 |
| AUTOSUGGEST | uixmobile | uib_03 | [AUTOSUGGEST.html](tree_view/AUTOSUGGEST.html) | 21 | 有树 |
| FRAME | uixmobile | uib_13 | [FRAME.html](tree_view/FRAME.html) | 19 | 有树 |
| PICKERBOXBASE | uixmobile | uib_25 | [PICKERBOXBASE.html](tree_view/PICKERBOXBASE.html) | 19 | 有树 |
| RADIOBUTTON | uixmobile | uib_29 | [RADIOBUTTON.html](tree_view/RADIOBUTTON.html) | 19 | 有树 |
| SEARCHBAR | uixmobile | uib_34 | [SEARCHBAR.html](tree_view/SEARCHBAR.html) | 19 | 有树 |
| CHECKBOX | uixmobile | uib_06 | [CHECKBOX.html](tree_view/CHECKBOX.html) | 17 | 有树 |
| LABELEDFIELDSLIST | uixmobile | uib_15 | [LABELEDFIELDSLIST.html](tree_view/LABELEDFIELDSLIST.html) | 14 | 有树 |
| PAGESTACK | uixmobile | uib_23 | [PAGESTACK.html](tree_view/PAGESTACK.html) | 11 | 有树 |
| TOGGLEBUTTON | uixmobile | uib_44 | [TOGGLEBUTTON.html](tree_view/TOGGLEBUTTON.html) | 11 | 有树 |
| COLOREDGRAPHIC | uixmobile | uib_07 | [COLOREDGRAPHIC.html](tree_view/COLOREDGRAPHIC.html) | 9 | 有树 |
| TILTHELPER | uixmobile | uib_42 | [TILTHELPER.html](tree_view/TILTHELPER.html) | 7 | 有树 |
| SEARCHBARUI | uixmobile | uib_35 | [SEARCHBARUI.html](tree_view/SEARCHBARUI.html) | 6 | 有树 |
| THEMEDGRAPHIC | uixmobile | uib_41 | [THEMEDGRAPHIC.html](tree_view/THEMEDGRAPHIC.html) | 6 | 有树 |
| MESSAGEBOX | uixmobile | uib_19 | [MESSAGEBOX.html](tree_view/MESSAGEBOX.html) | 4 | 有树 |
| THEMEENGINE | uixmobile | uib_40 | [THEMEENGINE.html](tree_view/THEMEENGINE.html) | 4 | 有树 |
| CONSTANTS | uixmobile | uib_09 | [CONSTANTS.html](tree_view/CONSTANTS.html) | 1 | 空 |
| CONSTANTSRULES | uixmobile | uib_10 | [CONSTANTSRULES.html](tree_view/CONSTANTSRULES.html) | 1 | 空 |
| CONTROLS__uixmobile | uixmobile | uib_08 | [CONTROLS__uixmobile.html](tree_view/CONTROLS__uixmobile.html) | 1 | 空 |
| SYSTEMASSETS | uixmobile | uib_39 | [SYSTEMASSETS.html](tree_view/SYSTEMASSETS.html) | 1 | 空 |

### 1.13 ShellChrome 其余界面（104 棵里除上面已列的全部 58 棵，按 nodes 降序）

ShellChrome 里还没在上面出现的界面（附录 A 是 3 个 dll 的全量）。

| 名字 | dll | blob | 树 file | nodes | 状态 |
|---|---|---|---|---:|---|
| REMINDERS | ShellChrome | uib_58 | [REMINDERS.html](tree_view/REMINDERS.html) | 142 | 有树 |
| STEERINGWHEEL | ShellChrome | uib_66 | [STEERINGWHEEL.html](tree_view/STEERINGWHEEL.html) | 125 | 有树 |
| DATA__ShellChrome | ShellChrome | uib_18 | [DATA__ShellChrome.html](tree_view/DATA__ShellChrome.html) | 110 | 有树 |
| VOLUME | ShellChrome | uib_92 | [VOLUME.html](tree_view/VOLUME.html) | 109 | 有树 |
| DIALOG | ShellChrome | uib_25 | [DIALOG.html](tree_view/DIALOG.html) | 106 | 有树 |
| FRAME__ShellChrome | ShellChrome | uib_29 | [FRAME__ShellChrome.html](tree_view/FRAME__ShellChrome.html) | 101 | 有树 |
| STYLES__ShellChrome | ShellChrome | uib_69 | [STYLES__ShellChrome.html](tree_view/STYLES__ShellChrome.html) | 101 | 有树 |
| MENU | ShellChrome | uib_38 | [MENU.html](tree_view/MENU.html) | 63 | 有树 |
| STARTUPSHUTDOWN | ShellChrome | uib_65 | [STARTUPSHUTDOWN.html](tree_view/STARTUPSHUTDOWN.html) | 60 | 有树 |
| CONTROLS__ShellChrome | ShellChrome | uib_15 | [CONTROLS__ShellChrome.html](tree_view/CONTROLS__ShellChrome.html) | 55 | 有树 |
| STATICRESOURCES | ShellChrome | uib_68 | [STATICRESOURCES.html](tree_view/STATICRESOURCES.html) | 55 | 有树 |
| SHUTDOWN | ShellChrome | uib_62 | [SHUTDOWN.html](tree_view/SHUTDOWN.html) | 51 | 有树 |
| VIEWCAPTIONCONTROLS | ShellChrome | uib_88 | [VIEWCAPTIONCONTROLS.html](tree_view/VIEWCAPTIONCONTROLS.html) | 51 | 有树 |
| APPPICKER | ShellChrome | uib_08 | [APPPICKER.html](tree_view/APPPICKER.html) | 50 | 有树 |
| CREDUIDIALOG | ShellChrome | uib_17 | [CREDUIDIALOG.html](tree_view/CREDUIDIALOG.html) | 46 | 有树 |
| CLIPBOARD | ShellChrome | uib_16 | [CLIPBOARD.html](tree_view/CLIPBOARD.html) | 43 | 有树 |
| MESSAGETOASTINSTANCEUI | ShellChrome | uib_40 | [MESSAGETOASTINSTANCEUI.html](tree_view/MESSAGETOASTINSTANCEUI.html) | 42 | 有树 |
| BURNINPROTECTOR | ShellChrome | uib_11 | [BURNINPROTECTOR.html](tree_view/BURNINPROTECTOR.html) | 41 | 有树 |
| MESSAGETOASTS | ShellChrome | uib_41 | [MESSAGETOASTS.html](tree_view/MESSAGETOASTS.html) | 41 | 有树 |
| NAVIGATIONBARHINT | ShellChrome | uib_44 | [NAVIGATIONBARHINT.html](tree_view/NAVIGATIONBARHINT.html) | 39 | 有树 |
| ASSETS | ShellChrome | uib_09 | [ASSETS.html](tree_view/ASSETS.html) | 38 | 有树 |
| HANDLEBAR | ShellChrome | uib_99 | [HANDLEBAR.html](tree_view/HANDLEBAR.html) | 38 | 有树 |
| PICKERCONTRACT | ShellChrome | uib_52 | [PICKERCONTRACT.html](tree_view/PICKERCONTRACT.html) | 36 | 有树 |
| POPUP | ShellChrome | uib_54 | [POPUP.html](tree_view/POPUP.html) | 28 | 有树 |
| CHANGEPIN | ShellChrome | uib_12 | [CHANGEPIN.html](tree_view/CHANGEPIN.html) | 27 | 有树 |
| WINDOWSHADOWS | ShellChrome | uib_86 | [WINDOWSHADOWS.html](tree_view/WINDOWSHADOWS.html) | 26 | 有树 |
| LOADINGRESUMING | ShellChrome | uib_35 | [LOADINGRESUMING.html](tree_view/LOADINGRESUMING.html) | 25 | 有树 |
| POPUPLAYER | ShellChrome | uib_55 | [POPUPLAYER.html](tree_view/POPUPLAYER.html) | 24 | 有树 |
| DOCKINGCONTROLLER | ShellChrome | uib_27 | [DOCKINGCONTROLLER.html](tree_view/DOCKINGCONTROLLER.html) | 23 | 有树 |
| MESSAGETOASTCONTENT | ShellChrome | uib_39 | [MESSAGETOASTCONTENT.html](tree_view/MESSAGETOASTCONTENT.html) | 22 | 有树 |
| WAITCURSOR | ShellChrome | uib_85 | [WAITCURSOR.html](tree_view/WAITCURSOR.html) | 20 | 有树 |
| PROGRESSINDICATOR | ShellChrome | uib_56 | [PROGRESSINDICATOR.html](tree_view/PROGRESSINDICATOR.html) | 19 | 有树 |
| VERTICALGESTURESINK | ShellChrome | uib_100 | [VERTICALGESTURESINK.html](tree_view/VERTICALGESTURESINK.html) | 19 | 有树 |
| EMERGENCYDIALER | ShellChrome | uib_28 | [EMERGENCYDIALER.html](tree_view/EMERGENCYDIALER.html) | 14 | 有树 |
| INACTIVEDISPLAYOVERLAY | ShellChrome | uib_31 | [INACTIVEDISPLAYOVERLAY.html](tree_view/INACTIVEDISPLAYOVERLAY.html) | 14 | 有树 |
| MOUSECURSOR | ShellChrome | uib_42 | [MOUSECURSOR.html](tree_view/MOUSECURSOR.html) | 14 | 有树 |
| SCREENCAPTURE | ShellChrome | uib_59 | [SCREENCAPTURE.html](tree_view/SCREENCAPTURE.html) | 13 | 有树 |
| HIGHLIGHTBORDER | ShellChrome | uib_30 | [HIGHLIGHTBORDER.html](tree_view/HIGHLIGHTBORDER.html) | 10 | 有树 |
| MOUSEEDGEGESTURESOURCE | ShellChrome | uib_43 | [MOUSEEDGEGESTURESOURCE.html](tree_view/MOUSEEDGEGESTURESOURCE.html) | 10 | 有树 |
| OVERLAYAPP | ShellChrome | uib_49 | [OVERLAYAPP.html](tree_view/OVERLAYAPP.html) | 10 | 有树 |
| MOUSEVIEWCHROMEACTIONSGESTURESOURCE | ShellChrome | uib_90 | [MOUSEVIEWCHROMEACTIONSGESTURESOURCE.html](tree_view/MOUSEVIEWCHROMEACTIONSGESTURESOURCE.html) | 8 | 有树 |
| PICKERCONTRACTFRAME | ShellChrome | uib_53 | [PICKERCONTRACTFRAME.html](tree_view/PICKERCONTRACTFRAME.html) | 8 | 有树 |
| MESSAGETOASTHANDLEBARGESTUREINFO | ShellChrome | uib_13 | [MESSAGETOASTHANDLEBARGESTUREINFO.html](tree_view/MESSAGETOASTHANDLEBARGESTUREINFO.html) | 7 | 有树 |
| DISPLAYDIMMER | ShellChrome | uib_26 | [DISPLAYDIMMER.html](tree_view/DISPLAYDIMMER.html) | 6 | 有树 |
| OVERLAYS | ShellChrome | uib_50 | [OVERLAYS.html](tree_view/OVERLAYS.html) | 6 | 有树 |
| SHARINGPROGRESS | ShellChrome | uib_61 | [SHARINGPROGRESS.html](tree_view/SHARINGPROGRESS.html) | 6 | 有树 |
| PERSONAHOST__ShellChrome | ShellChrome | uib_101 | [PERSONAHOST__ShellChrome.html](tree_view/PERSONAHOST__ShellChrome.html) | 5 | 有树 |
| LETTERBOX | ShellChrome | uib_34 | [LETTERBOX.html](tree_view/LETTERBOX.html) | 4 | 有树 |
| MAIN__ShellChrome | ShellChrome | uib_37 | [MAIN__ShellChrome.html](tree_view/MAIN__ShellChrome.html) | 4 | 有树 |
| ONEHANDEDMODEHINT | ShellChrome | uib_48 | [ONEHANDEDMODEHINT.html](tree_view/ONEHANDEDMODEHINT.html) | 4 | 有树 |
| STEERINGWHEELSHEEN | ShellChrome | uib_67 | [STEERINGWHEELSHEEN.html](tree_view/STEERINGWHEELSHEEN.html) | 4 | 有树 |
| SYSTEMVIEWCHROMEACTIONSOVERLAY | ShellChrome | uib_91 | [SYSTEMVIEWCHROMEACTIONSOVERLAY.html](tree_view/SYSTEMVIEWCHROMEACTIONSOVERLAY.html) | 4 | 有树 |
| VIEWCHROME | ShellChrome | uib_89 | [VIEWCHROME.html](tree_view/VIEWCHROME.html) | 4 | 有树 |
| NAVIGATIONBARMOUSEINVOKEAREA | ShellChrome | uib_45 | [NAVIGATIONBARMOUSEINVOKEAREA.html](tree_view/NAVIGATIONBARMOUSEINVOKEAREA.html) | 3 | 有树 |
| PHONE | ShellChrome | uib_51 | [PHONE.html](tree_view/PHONE.html) | 3 | 有树 |
| SCREENPROXIMITY | ShellChrome | uib_60 | [SCREENPROXIMITY.html](tree_view/SCREENPROXIMITY.html) | 3 | 有树 |
| SPEECHUX | ShellChrome | uib_103 | [SPEECHUX.html](tree_view/SPEECHUX.html) | 1 | 空 |
| WRITINGPANEL | ShellChrome | uib_102 | [WRITINGPANEL.html](tree_view/WRITINGPANEL.html) | 1 | 空 |

## 2. 统计（200 棵树）

### 2.1 nodes 最多的 15 个

| # | 名字 | dll | blob | nodes | roots | classes | insns |
|---:|---|---|---|---:|---:|---:|---:|
| 1 | [ANIMATIONS](tree_view/ANIMATIONS.html) | uixmobile | uib_00 | 728 | 293 | 18 | 5621 |
| 2 | [LIST](tree_view/LIST.html) | uixmobile | uib_17 | 415 | 264 | 55 | 10516 |
| 3 | [STYLES__uixmobile](tree_view/STYLES__uixmobile.html) | uixmobile | uib_38 | 397 | 394 | 198 | 6150 |
| 4 | [TILETEMPLATEGAMES](tree_view/TILETEMPLATEGAMES.html) | startmenu | uib_22 | 239 | 30 | 4 | 2262 |
| 5 | [PAGE](tree_view/PAGE.html) | uixmobile | uib_22 | 209 | 156 | 46 | 4310 |
| 6 | [TASKSWITCHER](tree_view/TASKSWITCHER.html) | ShellChrome | uib_83 | 182 | 93 | 12 | 4815 |
| 7 | [STYLES](tree_view/STYLES.html) | startmenu | uib_12 | 180 | 92 | 19 | 1720 |
| 8 | [PANORAMA](tree_view/PANORAMA.html) | uixmobile | uib_21 | 167 | 102 | 26 | 4391 |
| 9 | [TILETEMPLATEMUSICVIDEOMODERN](tree_view/TILETEMPLATEMUSICVIDEOMODERN.html) | startmenu | uib_26 | 165 | 37 | 3 | 1774 |
| 10 | [SIP](tree_view/SIP.html) | ShellChrome | uib_63 | 164 | 63 | 5 | 4024 |
| 11 | [TILETEMPLATEMUSICVIDEO](tree_view/TILETEMPLATEMUSICVIDEO.html) | startmenu | uib_25 | 161 | 35 | 3 | 1609 |
| 12 | [APPLICATIONBAR__ShellChrome](tree_view/APPLICATIONBAR__ShellChrome.html) | ShellChrome | uib_05 | 159 | 89 | 17 | 4080 |
| 13 | [APPLICATIONSPAGE](tree_view/APPLICATIONSPAGE.html) | startmenu | uib_00 | 146 | 62 | 22 | 3777 |
| 14 | [REMINDERS](tree_view/REMINDERS.html) | ShellChrome | uib_58 | 142 | 51 | 26 | 3342 |
| 15 | [EDITBOX](tree_view/EDITBOX.html) | uixmobile | uib_12 | 129 | 101 | 8 | 3526 |

### 2.2 roots 最多的 15 个

| # | 名字 | dll | blob | roots | nodes | classes |
|---:|---|---|---|---:|---:|---:|
| 1 | [STYLES__uixmobile](tree_view/STYLES__uixmobile.html) | uixmobile | uib_38 | 394 | 397 | 198 |
| 2 | [ANIMATIONS](tree_view/ANIMATIONS.html) | uixmobile | uib_00 | 293 | 728 | 18 |
| 3 | [LIST](tree_view/LIST.html) | uixmobile | uib_17 | 264 | 415 | 55 |
| 4 | [PAGE](tree_view/PAGE.html) | uixmobile | uib_22 | 156 | 209 | 46 |
| 5 | [DATA__ShellChrome](tree_view/DATA__ShellChrome.html) | ShellChrome | uib_18 | 109 | 110 | 12 |
| 6 | [PANORAMA](tree_view/PANORAMA.html) | uixmobile | uib_21 | 102 | 167 | 26 |
| 7 | [EDITBOX](tree_view/EDITBOX.html) | uixmobile | uib_12 | 101 | 129 | 8 |
| 8 | [TASKSWITCHER](tree_view/TASKSWITCHER.html) | ShellChrome | uib_83 | 93 | 182 | 12 |
| 9 | [STYLES](tree_view/STYLES.html) | startmenu | uib_12 | 92 | 180 | 19 |
| 10 | [STYLES__ShellChrome](tree_view/STYLES__ShellChrome.html) | ShellChrome | uib_69 | 91 | 101 | 51 |
| 11 | [APPLICATIONBAR__ShellChrome](tree_view/APPLICATIONBAR__ShellChrome.html) | ShellChrome | uib_05 | 89 | 159 | 17 |
| 12 | [STEERINGWHEEL](tree_view/STEERINGWHEEL.html) | ShellChrome | uib_66 | 84 | 125 | 10 |
| 13 | [FRAME__ShellChrome](tree_view/FRAME__ShellChrome.html) | ShellChrome | uib_29 | 78 | 101 | 5 |
| 14 | [ZOOMER](tree_view/ZOOMER.html) | uixmobile | uib_47 | 78 | 115 | 11 |
| 15 | [GRIDCELL](tree_view/GRIDCELL.html) | startmenu | uib_38 | 77 | 129 | 6 |

---

## 3. 附录

### 3.1 附录 A — 全部 200 棵树（按 dll、nodes 降序）

| 名字 | dll | blob | nodes | roots | classes | insns | 状态 |
|---|---|---|---:|---:|---:|---:|---|
| [TASKSWITCHER](tree_view/TASKSWITCHER.html) | ShellChrome | uib_83 | 182 | 93 | 12 | 4815 | 有树 |
| [SIP](tree_view/SIP.html) | ShellChrome | uib_63 | 164 | 63 | 5 | 4024 | 有树 |
| [APPLICATIONBAR__ShellChrome](tree_view/APPLICATIONBAR__ShellChrome.html) | ShellChrome | uib_05 | 159 | 89 | 17 | 4080 | 有树 |
| [REMINDERS](tree_view/REMINDERS.html) | ShellChrome | uib_58 | 142 | 51 | 26 | 3342 | 有树 |
| [STEERINGWHEEL](tree_view/STEERINGWHEEL.html) | ShellChrome | uib_66 | 125 | 84 | 10 | 2962 | 有树 |
| [DATA__ShellChrome](tree_view/DATA__ShellChrome.html) | ShellChrome | uib_18 | 110 | 109 | 12 | 619 | 有树 |
| [VOLUME](tree_view/VOLUME.html) | ShellChrome | uib_92 | 109 | 42 | 15 | 2564 | 有树 |
| [DEVICELOCKCONTENT](tree_view/DEVICELOCKCONTENT.html) | ShellChrome | uib_20 | 106 | 56 | 29 | 1724 | 有树 |
| [DIALOG](tree_view/DIALOG.html) | ShellChrome | uib_25 | 106 | 57 | 20 | 2243 | 有树 |
| [SYSTEMTRAYSTATICRESOURCES](tree_view/SYSTEMTRAYSTATICRESOURCES.html) | ShellChrome | uib_81 | 103 | 29 | 1 | 746 | 有树 |
| [FRAME__ShellChrome](tree_view/FRAME__ShellChrome.html) | ShellChrome | uib_29 | 101 | 78 | 5 | 4426 | 有树 |
| [STYLES__ShellChrome](tree_view/STYLES__ShellChrome.html) | ShellChrome | uib_69 | 101 | 91 | 51 | 1345 | 有树 |
| [APPLICATIONBARITEM](tree_view/APPLICATIONBARITEM.html) | ShellChrome | uib_06 | 95 | 42 | 9 | 2137 | 有树 |
| [DEVICELOCKPOLICYUI](tree_view/DEVICELOCKPOLICYUI.html) | ShellChrome | uib_22 | 87 | 53 | 21 | 1657 | 有树 |
| [DEVICELOCK](tree_view/DEVICELOCK.html) | ShellChrome | uib_19 | 83 | 41 | 9 | 2080 | 有树 |
| [DEVICELOCKCREDENTIALS](tree_view/DEVICELOCKCREDENTIALS.html) | ShellChrome | uib_21 | 76 | 32 | 18 | 1818 | 有树 |
| [ACTIONCENTERSLIDEDOWNPANEL](tree_view/ACTIONCENTERSLIDEDOWNPANEL.html) | ShellChrome | uib_03 | 64 | 25 | 1 | 1617 | 有树 |
| [MENU](tree_view/MENU.html) | ShellChrome | uib_38 | 63 | 44 | 7 | 1857 | 有树 |
| [STARTUPSHUTDOWN](tree_view/STARTUPSHUTDOWN.html) | ShellChrome | uib_65 | 60 | 28 | 10 | 843 | 有树 |
| [CONTROLS__ShellChrome](tree_view/CONTROLS__ShellChrome.html) | ShellChrome | uib_15 | 55 | 26 | 26 | 1123 | 有树 |
| [STATICRESOURCES](tree_view/STATICRESOURCES.html) | ShellChrome | uib_68 | 55 | 22 | 5 | 413 | 有树 |
| [SHUTDOWN](tree_view/SHUTDOWN.html) | ShellChrome | uib_62 | 51 | 22 | 7 | 888 | 有树 |
| [VIEWCAPTIONCONTROLS](tree_view/VIEWCAPTIONCONTROLS.html) | ShellChrome | uib_88 | 51 | 34 | 3 | 719 | 有树 |
| [APPPICKER](tree_view/APPPICKER.html) | ShellChrome | uib_08 | 50 | 13 | 11 | 876 | 有树 |
| [SYSTEMTRAYICON](tree_view/SYSTEMTRAYICON.html) | ShellChrome | uib_73 | 48 | 21 | 2 | 1305 | 有树 |
| [CREDUIDIALOG](tree_view/CREDUIDIALOG.html) | ShellChrome | uib_17 | 46 | 15 | 11 | 1040 | 有树 |
| [CLIPBOARD](tree_view/CLIPBOARD.html) | ShellChrome | uib_16 | 43 | 14 | 4 | 557 | 有树 |
| [MESSAGETOASTINSTANCEUI](tree_view/MESSAGETOASTINSTANCEUI.html) | ShellChrome | uib_40 | 42 | 30 | 2 | 1606 | 有树 |
| [BURNINPROTECTOR](tree_view/BURNINPROTECTOR.html) | ShellChrome | uib_11 | 41 | 27 | 2 | 482 | 有树 |
| [MESSAGETOASTS](tree_view/MESSAGETOASTS.html) | ShellChrome | uib_41 | 41 | 30 | 2 | 1382 | 有树 |
| [DEVICELOCKSCREEN](tree_view/DEVICELOCKSCREEN.html) | ShellChrome | uib_23 | 39 | 9 | 13 | 838 | 有树 |
| [NAVIGATIONBARHINT](tree_view/NAVIGATIONBARHINT.html) | ShellChrome | uib_44 | 39 | 25 | 4 | 690 | 有树 |
| [ASSETS](tree_view/ASSETS.html) | ShellChrome | uib_09 | 38 | 23 | 7 | 304 | 有树 |
| [HANDLEBAR](tree_view/HANDLEBAR.html) | ShellChrome | uib_99 | 38 | 14 | 2 | 484 | 有树 |
| [SYSTEMTRAYCLOCK](tree_view/SYSTEMTRAYCLOCK.html) | ShellChrome | uib_74 | 37 | 20 | 2 | 749 | 有树 |
| [PICKERCONTRACT](tree_view/PICKERCONTRACT.html) | ShellChrome | uib_52 | 36 | 13 | 8 | 1125 | 有树 |
| [SYSTEMTRAYHELPER](tree_view/SYSTEMTRAYHELPER.html) | ShellChrome | uib_78 | 33 | 33 | 1 | 820 | 有树 |
| [ACTIONCENTERFLYOUTPANEL](tree_view/ACTIONCENTERFLYOUTPANEL.html) | ShellChrome | uib_01 | 32 | 11 | 1 | 507 | 有树 |
| [KEYPAD](tree_view/KEYPAD.html) | ShellChrome | uib_32 | 28 | 20 | 4 | 612 | 有树 |
| [POPUP](tree_view/POPUP.html) | ShellChrome | uib_54 | 28 | 25 | 6 | 633 | 有树 |
| [SYSTEMTRAY](tree_view/SYSTEMTRAY.html) | ShellChrome | uib_72 | 28 | 11 | 2 | 966 | 有树 |
| [CHANGEPIN](tree_view/CHANGEPIN.html) | ShellChrome | uib_12 | 27 | 11 | 9 | 670 | 有树 |
| [DEVICELOCKWALLPAPER](tree_view/DEVICELOCKWALLPAPER.html) | ShellChrome | uib_24 | 26 | 17 | 8 | 623 | 有树 |
| [WINDOWSHADOWS](tree_view/WINDOWSHADOWS.html) | ShellChrome | uib_86 | 26 | 10 | 11 | 409 | 有树 |
| [ACTIONCENTERHOST](tree_view/ACTIONCENTERHOST.html) | ShellChrome | uib_02 | 25 | 19 | 4 | 771 | 有树 |
| [LOADINGRESUMING](tree_view/LOADINGRESUMING.html) | ShellChrome | uib_35 | 25 | 12 | 1 | 827 | 有树 |
| [POPUPLAYER](tree_view/POPUPLAYER.html) | ShellChrome | uib_55 | 24 | 11 | 4 | 283 | 有树 |
| [TASKBAR](tree_view/TASKBAR.html) | ShellChrome | uib_82 | 24 | 15 | 3 | 416 | 有树 |
| [DOCKINGCONTROLLER](tree_view/DOCKINGCONTROLLER.html) | ShellChrome | uib_27 | 23 | 8 | 5 | 422 | 有树 |
| [QUICKACTIONBUTTON](tree_view/QUICKACTIONBUTTON.html) | ShellChrome | uib_98 | 23 | 18 | 2 | 545 | 有树 |
| [MESSAGETOASTCONTENT](tree_view/MESSAGETOASTCONTENT.html) | ShellChrome | uib_39 | 22 | 13 | 1 | 637 | 有树 |
| [QUICKACTIONCENTERVIEW](tree_view/QUICKACTIONCENTERVIEW.html) | ShellChrome | uib_97 | 20 | 14 | 2 | 385 | 有树 |
| [WAITCURSOR](tree_view/WAITCURSOR.html) | ShellChrome | uib_85 | 20 | 9 | 5 | 355 | 有树 |
| [PROGRESSINDICATOR](tree_view/PROGRESSINDICATOR.html) | ShellChrome | uib_56 | 19 | 11 | 3 | 392 | 有树 |
| [VERTICALGESTURESINK](tree_view/VERTICALGESTURESINK.html) | ShellChrome | uib_100 | 19 | 17 | 5 | 1622 | 有树 |
| [APPLICATIONBARMENU](tree_view/APPLICATIONBARMENU.html) | ShellChrome | uib_07 | 18 | 9 | 5 | 478 | 有树 |
| [LOCKAPP](tree_view/LOCKAPP.html) | ShellChrome | uib_36 | 18 | 10 | 3 | 400 | 有树 |
| [STATUSTRAYITEM](tree_view/STATUSTRAYITEM.html) | ShellChrome | uib_47 | 16 | 13 | 2 | 273 | 有树 |
| [ACTIONCENTERBUTTONPANEL](tree_view/ACTIONCENTERBUTTONPANEL.html) | ShellChrome | uib_93 | 15 | 4 | 1 | 189 | 有树 |
| [APPBARSIPHOST](tree_view/APPBARSIPHOST.html) | ShellChrome | uib_04 | 15 | 5 | 7 | 711 | 有树 |
| [BIOMETRICUNLOCKFEEDBACK](tree_view/BIOMETRICUNLOCKFEEDBACK.html) | ShellChrome | uib_10 | 14 | 7 | 3 | 303 | 有树 |
| [EMERGENCYDIALER](tree_view/EMERGENCYDIALER.html) | ShellChrome | uib_28 | 14 | 7 | 2 | 341 | 有树 |
| [INACTIVEDISPLAYOVERLAY](tree_view/INACTIVEDISPLAYOVERLAY.html) | ShellChrome | uib_31 | 14 | 5 | 3 | 367 | 有树 |
| [KEYPADALPHANUMERIC](tree_view/KEYPADALPHANUMERIC.html) | ShellChrome | uib_33 | 14 | 6 | 2 | 342 | 有树 |
| [MOUSECURSOR](tree_view/MOUSECURSOR.html) | ShellChrome | uib_42 | 14 | 8 | 2 | 214 | 有树 |
| [QUACTIONHANDLEBAR](tree_view/QUACTIONHANDLEBAR.html) | ShellChrome | uib_57 | 13 | 12 | 1 | 343 | 有树 |
| [SCREENCAPTURE](tree_view/SCREENCAPTURE.html) | ShellChrome | uib_59 | 13 | 7 | 2 | 402 | 有树 |
| [SYSTEMTRAYOVERLAYHOST](tree_view/SYSTEMTRAYOVERLAYHOST.html) | ShellChrome | uib_71 | 13 | 5 | 2 | 361 | 有树 |
| [ACTIONCENTERBUTTONPANELITEM](tree_view/ACTIONCENTERBUTTONPANELITEM.html) | ShellChrome | uib_94 | 12 | 7 | 2 | 185 | 有树 |
| [SYSTEMTRAYDYNAMIC](tree_view/SYSTEMTRAYDYNAMIC.html) | ShellChrome | uib_76 | 12 | 12 | 1 | 187 | 有树 |
| [UNLOCK](tree_view/UNLOCK.html) | ShellChrome | uib_87 | 12 | 8 | 1 | 275 | 有树 |
| [HIGHLIGHTBORDER](tree_view/HIGHLIGHTBORDER.html) | ShellChrome | uib_30 | 10 | 5 | 1 | 162 | 有树 |
| [MOUSEEDGEGESTURESOURCE](tree_view/MOUSEEDGEGESTURESOURCE.html) | ShellChrome | uib_43 | 10 | 5 | 2 | 189 | 有树 |
| [OVERLAYAPP](tree_view/OVERLAYAPP.html) | ShellChrome | uib_49 | 10 | 2 | 3 | 241 | 有树 |
| [MOUSEVIEWCHROMEACTIONSGESTURESOURCE](tree_view/MOUSEVIEWCHROMEACTIONSGESTURESOURCE.html) | ShellChrome | uib_90 | 8 | 5 | 2 | 135 | 有树 |
| [PICKERCONTRACTFRAME](tree_view/PICKERCONTRACTFRAME.html) | ShellChrome | uib_53 | 8 | 4 | 3 | 263 | 有树 |
| [MESSAGETOASTHANDLEBARGESTUREINFO](tree_view/MESSAGETOASTHANDLEBARGESTUREINFO.html) | ShellChrome | uib_13 | 7 | 7 | 2 | 74 | 有树 |
| [DISPLAYDIMMER](tree_view/DISPLAYDIMMER.html) | ShellChrome | uib_26 | 6 | 2 | 3 | 113 | 有树 |
| [OVERLAYS](tree_view/OVERLAYS.html) | ShellChrome | uib_50 | 6 | 2 | 2 | 61 | 有树 |
| [SHARINGPROGRESS](tree_view/SHARINGPROGRESS.html) | ShellChrome | uib_61 | 6 | 5 | 4 | 173 | 有树 |
| [SYSTEMTRAYBACKGROUND](tree_view/SYSTEMTRAYBACKGROUND.html) | ShellChrome | uib_77 | 6 | 2 | 2 | 228 | 有树 |
| [PERSONAHOST__ShellChrome](tree_view/PERSONAHOST__ShellChrome.html) | ShellChrome | uib_101 | 5 | 4 | 2 | 130 | 有树 |
| [ACTIONCENTERSHEEN](tree_view/ACTIONCENTERSHEEN.html) | ShellChrome | uib_96 | 4 | 2 | 2 | 108 | 有树 |
| [LETTERBOX](tree_view/LETTERBOX.html) | ShellChrome | uib_34 | 4 | 2 | 1 | 47 | 有树 |
| [MAIN__ShellChrome](tree_view/MAIN__ShellChrome.html) | ShellChrome | uib_37 | 4 | 2 | 1 | 50 | 有树 |
| [ONEHANDEDMODEHINT](tree_view/ONEHANDEDMODEHINT.html) | ShellChrome | uib_48 | 4 | 3 | 1 | 41 | 有树 |
| [STATUSTRAY](tree_view/STATUSTRAY.html) | ShellChrome | uib_46 | 4 | 2 | 1 | 30 | 有树 |
| [STEERINGWHEELSHEEN](tree_view/STEERINGWHEELSHEEN.html) | ShellChrome | uib_67 | 4 | 1 | 2 | 82 | 有树 |
| [SYSTEMTRAYCLOCKTEXT](tree_view/SYSTEMTRAYCLOCKTEXT.html) | ShellChrome | uib_75 | 4 | 3 | 2 | 153 | 有树 |
| [SYSTEMTRAYMOUSEINVOKEOVERLAY](tree_view/SYSTEMTRAYMOUSEINVOKEOVERLAY.html) | ShellChrome | uib_79 | 4 | 2 | 3 | 85 | 有树 |
| [SYSTEMVIEWCHROMEACTIONSOVERLAY](tree_view/SYSTEMVIEWCHROMEACTIONSOVERLAY.html) | ShellChrome | uib_91 | 4 | 2 | 3 | 82 | 有树 |
| [VIEWCHROME](tree_view/VIEWCHROME.html) | ShellChrome | uib_89 | 4 | 1 | 1 | 42 | 有树 |
| [ACTIONCENTERHANDLEBAR](tree_view/ACTIONCENTERHANDLEBAR.html) | ShellChrome | uib_95 | 3 | 2 | 2 | 140 | 有树 |
| [NAVIGATIONBARMOUSEINVOKEAREA](tree_view/NAVIGATIONBARMOUSEINVOKEAREA.html) | ShellChrome | uib_45 | 3 | 2 | 1 | 89 | 有树 |
| [PHONE](tree_view/PHONE.html) | ShellChrome | uib_51 | 3 | 3 | 5 | 633 | 有树 |
| [SCREENPROXIMITY](tree_view/SCREENPROXIMITY.html) | ShellChrome | uib_60 | 3 | 3 | 1 | 92 | 有树 |
| [SYSTEMTRAYSLIDER](tree_view/SYSTEMTRAYSLIDER.html) | ShellChrome | uib_80 | 3 | 3 | 1 | 125 | 有树 |
| [CLOCK](tree_view/CLOCK.html) | ShellChrome | uib_14 | 2 | 2 | 1 | 55 | 有树 |
| [SIPHELPER](tree_view/SIPHELPER.html) | ShellChrome | uib_64 | 2 | 2 | 1 | 263 | 有树 |
| [TILEPINNEDNOTIFICATION](tree_view/TILEPINNEDNOTIFICATION.html) | ShellChrome | uib_84 | 2 | 2 | 1 | 73 | 有树 |
| [SPEECHUX](tree_view/SPEECHUX.html) | ShellChrome | uib_103 | 1 | 1 | 0 | 0 | 空 |
| [SPLASHSTRINGS](tree_view/SPLASHSTRINGS.html) | ShellChrome | uib_00 | 1 | 1 | 0 | 0 | 空 |
| [SYSTEMTRAYCOMPONENT](tree_view/SYSTEMTRAYCOMPONENT.html) | ShellChrome | uib_70 | 1 | 1 | 1 | 9 | 有树 |
| [WRITINGPANEL](tree_view/WRITINGPANEL.html) | ShellChrome | uib_102 | 1 | 1 | 0 | 0 | 空 |
| [TILETEMPLATEGAMES](tree_view/TILETEMPLATEGAMES.html) | startmenu | uib_22 | 239 | 30 | 4 | 2262 | 有树 |
| [STYLES](tree_view/STYLES.html) | startmenu | uib_12 | 180 | 92 | 19 | 1720 | 有树 |
| [TILETEMPLATEMUSICVIDEOMODERN](tree_view/TILETEMPLATEMUSICVIDEOMODERN.html) | startmenu | uib_26 | 165 | 37 | 3 | 1774 | 有树 |
| [TILETEMPLATEMUSICVIDEO](tree_view/TILETEMPLATEMUSICVIDEO.html) | startmenu | uib_25 | 161 | 35 | 3 | 1609 | 有树 |
| [APPLICATIONSPAGE](tree_view/APPLICATIONSPAGE.html) | startmenu | uib_00 | 146 | 62 | 22 | 3777 | 有树 |
| [GRIDCELL](tree_view/GRIDCELL.html) | startmenu | uib_38 | 129 | 77 | 6 | 2835 | 有树 |
| [FOLDERGRIDCELL](tree_view/FOLDERGRIDCELL.html) | startmenu | uib_45 | 113 | 57 | 3 | 1967 | 有树 |
| [GRIDADAPTER](tree_view/GRIDADAPTER.html) | startmenu | uib_05 | 106 | 70 | 17 | 3967 | 有树 |
| [STARTPAGE](tree_view/STARTPAGE.html) | startmenu | uib_10 | 104 | 69 | 12 | 2779 | 有树 |
| [GRID](tree_view/GRID.html) | startmenu | uib_37 | 96 | 55 | 7 | 2221 | 有树 |
| [FLIPANDPAN](tree_view/FLIPANDPAN.html) | startmenu | uib_04 | 92 | 25 | 8 | 1862 | 有树 |
| [GRIDDRAG](tree_view/GRIDDRAG.html) | startmenu | uib_39 | 69 | 47 | 13 | 1121 | 有树 |
| [MAIN](tree_view/MAIN.html) | startmenu | uib_07 | 57 | 28 | 5 | 1614 | 有树 |
| [TILETEMPLATEMETROCOUNT](tree_view/TILETEMPLATEMETROCOUNT.html) | startmenu | uib_19 | 52 | 14 | 2 | 917 | 有树 |
| [TILETEMPLATEMETROCOUNTMODERN](tree_view/TILETEMPLATEMETROCOUNTMODERN.html) | startmenu | uib_20 | 49 | 13 | 2 | 904 | 有树 |
| [FOLDERGRID](tree_view/FOLDERGRID.html) | startmenu | uib_46 | 47 | 26 | 1 | 1267 | 有树 |
| [DATA](tree_view/DATA.html) | startmenu | uib_03 | 36 | 36 | 4 | 573 | 有树 |
| [FOLDERGRIDMODEL](tree_view/FOLDERGRIDMODEL.html) | startmenu | uib_44 | 26 | 26 | 4 | 685 | 有树 |
| [TILETEMPLATEFLIP](tree_view/TILETEMPLATEFLIP.html) | startmenu | uib_14 | 26 | 8 | 3 | 818 | 有树 |
| [TILETEMPLATEADAPTIVE](tree_view/TILETEMPLATEADAPTIVE.html) | startmenu | uib_35 | 24 | 8 | 2 | 405 | 有树 |
| [METROICONCOUNTINDICATOR](tree_view/METROICONCOUNTINDICATOR.html) | startmenu | uib_08 | 23 | 19 | 1 | 413 | 有树 |
| [TILETEMPLATECALENDARMODERN](tree_view/TILETEMPLATECALENDARMODERN.html) | startmenu | uib_24 | 22 | 9 | 1 | 718 | 有树 |
| [LISTHELPERS](tree_view/LISTHELPERS.html) | startmenu | uib_06 | 21 | 21 | 6 | 1043 | 有树 |
| [TILETEMPLATECALENDAR](tree_view/TILETEMPLATECALENDAR.html) | startmenu | uib_23 | 21 | 9 | 1 | 678 | 有树 |
| [TILETEMPLATEFLIPMODERN](tree_view/TILETEMPLATEFLIPMODERN.html) | startmenu | uib_15 | 19 | 4 | 2 | 614 | 有树 |
| [TILETEMPLATEFOLDER](tree_view/TILETEMPLATEFOLDER.html) | startmenu | uib_21 | 18 | 14 | 5 | 415 | 有树 |
| [TILETEMPLATEDEEPLINK](tree_view/TILETEMPLATEDEEPLINK.html) | startmenu | uib_16 | 17 | 4 | 1 | 471 | 有树 |
| [TILETEMPLATEDEEPLINKMODERN](tree_view/TILETEMPLATEDEEPLINKMODERN.html) | startmenu | uib_17 | 17 | 3 | 1 | 701 | 有树 |
| [TILETEMPLATEPEOPLEMODERN](tree_view/TILETEMPLATEPEOPLEMODERN.html) | startmenu | uib_28 | 16 | 5 | 2 | 696 | 有树 |
| [GRIDDROP](tree_view/GRIDDROP.html) | startmenu | uib_41 | 15 | 14 | 1 | 782 | 有树 |
| [READERBOARDTEXT](tree_view/READERBOARDTEXT.html) | startmenu | uib_09 | 13 | 7 | 2 | 125 | 有树 |
| [TILETEMPLATEAGILESTORE](tree_view/TILETEMPLATEAGILESTORE.html) | startmenu | uib_34 | 12 | 8 | 4 | 582 | 有树 |
| [CELLTYPES](tree_view/CELLTYPES.html) | startmenu | uib_01 | 11 | 11 | 3 | 35 | 有树 |
| [GRIDDRAGMODEL](tree_view/GRIDDRAGMODEL.html) | startmenu | uib_40 | 11 | 11 | 1 | 272 | 有树 |
| [GRIDSCROLL](tree_view/GRIDSCROLL.html) | startmenu | uib_43 | 11 | 5 | 3 | 220 | 有树 |
| [CONTROLS](tree_view/CONTROLS.html) | startmenu | uib_02 | 9 | 7 | 4 | 59 | 有树 |
| [GRIDMODEL](tree_view/GRIDMODEL.html) | startmenu | uib_42 | 9 | 9 | 3 | 371 | 有树 |
| [PERSONAHOST](tree_view/PERSONAHOST.html) | startmenu | uib_11 | 9 | 7 | 2 | 149 | 有树 |
| [TILETEMPLATEDEFAULT](tree_view/TILETEMPLATEDEFAULT.html) | startmenu | uib_31 | 9 | 2 | 1 | 311 | 有树 |
| [TILETEMPLATESEARCH](tree_view/TILETEMPLATESEARCH.html) | startmenu | uib_33 | 9 | 9 | 1 | 521 | 有树 |
| [TILETEMPLATEPEOPLE](tree_view/TILETEMPLATEPEOPLE.html) | startmenu | uib_27 | 6 | 2 | 1 | 573 | 有树 |
| [CELLADAPTER](tree_view/CELLADAPTER.html) | startmenu | uib_36 | 3 | 3 | 1 | 54 | 有树 |
| [TILETEMPLATEGROUPEX](tree_view/TILETEMPLATEGROUPEX.html) | startmenu | uib_30 | 3 | 3 | 1 | 145 | 有树 |
| [TILETEMPLATECONTACTEX](tree_view/TILETEMPLATECONTACTEX.html) | startmenu | uib_29 | 2 | 2 | 1 | 74 | 有树 |
| [TILETEMPLATECYCLEEX](tree_view/TILETEMPLATECYCLEEX.html) | startmenu | uib_18 | 1 | 1 | 1 | 134 | 有树 |
| [TOKENTEMPLATE](tree_view/TOKENTEMPLATE.html) | startmenu | uib_13 | 1 | 1 | 4 | 373 | 有树 |
| [TOKENTEMPLATES](tree_view/TOKENTEMPLATES.html) | startmenu | uib_32 | 1 | 1 | 0 | 0 | 空 |
| [ANIMATIONS](tree_view/ANIMATIONS.html) | uixmobile | uib_00 | 728 | 293 | 18 | 5621 | 有树 |
| [LIST](tree_view/LIST.html) | uixmobile | uib_17 | 415 | 264 | 55 | 10516 | 有树 |
| [STYLES__uixmobile](tree_view/STYLES__uixmobile.html) | uixmobile | uib_38 | 397 | 394 | 198 | 6150 | 有树 |
| [PAGE](tree_view/PAGE.html) | uixmobile | uib_22 | 209 | 156 | 46 | 4310 | 有树 |
| [PANORAMA](tree_view/PANORAMA.html) | uixmobile | uib_21 | 167 | 102 | 26 | 4391 | 有树 |
| [EDITBOX](tree_view/EDITBOX.html) | uixmobile | uib_12 | 129 | 101 | 8 | 3526 | 有树 |
| [ZOOMER](tree_view/ZOOMER.html) | uixmobile | uib_47 | 115 | 78 | 11 | 2726 | 有树 |
| [PIVOT](tree_view/PIVOT.html) | uixmobile | uib_26 | 100 | 64 | 16 | 2368 | 有树 |
| [SCROLLER](tree_view/SCROLLER.html) | uixmobile | uib_33 | 88 | 59 | 13 | 2746 | 有树 |
| [MESSAGEBOXBASE](tree_view/MESSAGEBOXBASE.html) | uixmobile | uib_20 | 67 | 34 | 12 | 1334 | 有树 |
| [POPUPCONTROL](tree_view/POPUPCONTROL.html) | uixmobile | uib_27 | 63 | 42 | 11 | 1277 | 有树 |
| [SLIDER](tree_view/SLIDER.html) | uixmobile | uib_36 | 57 | 25 | 3 | 1015 | 有树 |
| [DATEPICKER](tree_view/DATEPICKER.html) | uixmobile | uib_11 | 56 | 34 | 20 | 1524 | 有树 |
| [LISTPICKER](tree_view/LISTPICKER.html) | uixmobile | uib_18 | 54 | 40 | 9 | 1258 | 有树 |
| [READERBOARD](tree_view/READERBOARD.html) | uixmobile | uib_31 | 53 | 30 | 6 | 1199 | 有树 |
| [TOGGLESWITCH](tree_view/TOGGLESWITCH.html) | uixmobile | uib_45 | 53 | 35 | 5 | 833 | 有树 |
| [SCROLLBAR](tree_view/SCROLLBAR.html) | uixmobile | uib_32 | 51 | 31 | 6 | 985 | 有树 |
| [TIMEPICKER](tree_view/TIMEPICKER.html) | uixmobile | uib_43 | 49 | 31 | 11 | 1020 | 有树 |
| [CARDHEADER](tree_view/CARDHEADER.html) | uixmobile | uib_05 | 47 | 19 | 5 | 536 | 有树 |
| [WHEELSCROLLER](tree_view/WHEELSCROLLER.html) | uixmobile | uib_46 | 40 | 31 | 7 | 1007 | 有树 |
| [APPHOST](tree_view/APPHOST.html) | uixmobile | uib_01 | 39 | 12 | 3 | 726 | 有树 |
| [PROGRESSBAR](tree_view/PROGRESSBAR.html) | uixmobile | uib_28 | 38 | 14 | 8 | 527 | 有树 |
| [BUTTON](tree_view/BUTTON.html) | uixmobile | uib_04 | 37 | 21 | 12 | 887 | 有树 |
| [LINK](tree_view/LINK.html) | uixmobile | uib_16 | 33 | 17 | 7 | 554 | 有树 |
| [LABEL](tree_view/LABEL.html) | uixmobile | uib_14 | 32 | 17 | 10 | 997 | 有树 |
| [SPACER](tree_view/SPACER.html) | uixmobile | uib_37 | 26 | 25 | 4 | 815 | 有树 |
| [RATING](tree_view/RATING.html) | uixmobile | uib_30 | 24 | 12 | 5 | 440 | 有树 |
| [PICKERBOX](tree_view/PICKERBOX.html) | uixmobile | uib_24 | 23 | 16 | 5 | 610 | 有树 |
| [FOCUSRECT](tree_view/FOCUSRECT.html) | uixmobile | uib_48 | 22 | 8 | 4 | 220 | 有树 |
| [AUTOSUGGEST](tree_view/AUTOSUGGEST.html) | uixmobile | uib_03 | 21 | 15 | 4 | 522 | 有树 |
| [FRAME](tree_view/FRAME.html) | uixmobile | uib_13 | 19 | 11 | 4 | 472 | 有树 |
| [PICKERBOXBASE](tree_view/PICKERBOXBASE.html) | uixmobile | uib_25 | 19 | 11 | 6 | 433 | 有树 |
| [RADIOBUTTON](tree_view/RADIOBUTTON.html) | uixmobile | uib_29 | 19 | 10 | 6 | 451 | 有树 |
| [SEARCHBAR](tree_view/SEARCHBAR.html) | uixmobile | uib_34 | 19 | 19 | 3 | 318 | 有树 |
| [CHECKBOX](tree_view/CHECKBOX.html) | uixmobile | uib_06 | 17 | 9 | 4 | 361 | 有树 |
| [LABELEDFIELDSLIST](tree_view/LABELEDFIELDSLIST.html) | uixmobile | uib_15 | 14 | 9 | 3 | 143 | 有树 |
| [PAGESTACK](tree_view/PAGESTACK.html) | uixmobile | uib_23 | 11 | 9 | 3 | 142 | 有树 |
| [TOGGLEBUTTON](tree_view/TOGGLEBUTTON.html) | uixmobile | uib_44 | 11 | 8 | 2 | 235 | 有树 |
| [COLOREDGRAPHIC](tree_view/COLOREDGRAPHIC.html) | uixmobile | uib_07 | 9 | 3 | 1 | 71 | 有树 |
| [TILTHELPER](tree_view/TILTHELPER.html) | uixmobile | uib_42 | 7 | 7 | 1 | 151 | 有树 |
| [SEARCHBARUI](tree_view/SEARCHBARUI.html) | uixmobile | uib_35 | 6 | 3 | 1 | 327 | 有树 |
| [THEMEDGRAPHIC](tree_view/THEMEDGRAPHIC.html) | uixmobile | uib_41 | 6 | 1 | 1 | 76 | 有树 |
| [APPLICATIONBAR](tree_view/APPLICATIONBAR.html) | uixmobile | uib_02 | 5 | 5 | 1 | 13 | 有树 |
| [MESSAGEBOX](tree_view/MESSAGEBOX.html) | uixmobile | uib_19 | 4 | 2 | 5 | 388 | 有树 |
| [THEMEENGINE](tree_view/THEMEENGINE.html) | uixmobile | uib_40 | 4 | 4 | 1 | 183 | 有树 |
| [CONSTANTS](tree_view/CONSTANTS.html) | uixmobile | uib_09 | 1 | 1 | 1 | 0 | 空 |
| [CONSTANTSRULES](tree_view/CONSTANTSRULES.html) | uixmobile | uib_10 | 1 | 1 | 2 | 0 | 空 |
| [CONTROLS__uixmobile](tree_view/CONTROLS__uixmobile.html) | uixmobile | uib_08 | 1 | 1 | 0 | 0 | 空 |
| [SYSTEMASSETS](tree_view/SYSTEMASSETS.html) | uixmobile | uib_39 | 1 | 1 | 1 | 0 | 空 |

### 3.2 附录 B — 其它 dll 的 UI blob（无树，按 blob 数）

树只铺了 startmenu / ShellChrome / uixmobile 三个 dll（200 个）。其余 dll 的 `.uix` blob 都只有名字，没树：

| dll | .uix blob | 状态 | 例子 |
|---|---:|---|---|
| oobeeng | 34 | 无树/空 | ANTITHEFT, ANTITHEFTERROR, APN, BMR, BMRSETUPSTART, CDMAACTIVATION … |
| PhoneShellUI | 23 | 无树/空 | ACTIVECALL, BUTTONGRID, BUTTONSTRIP, CALLPROGRESSDIALOG, CONTROLS, CPROG … |
| ShellControls | 20 | 无树/空 | ASYNCHELPER, BADGE, CONTROLS, FLIPGRID, FLIPGRIDS, FLIPTILE … |
| CommsAppsShared | 16 | 无树 | COMMON, CONTACTDATAHELPER, LINESWITCHER, MEETINGRESPONSE, PHONECONTROLS, PHONECONTROLS_CONTENT … |
| Phone | 16 | 无树 | CONTROLS, DIALER, DIALERMODEL, DIALERPAGE, DIRECTORY, FRAME … |
| ChxCandidateWindow | 13 | 无树 | CANDIDATEITEM, CANDIDATELIST, CANDIDATEROW, CANDIDATEWINDOW, CLOUDCANDIDATEITEM, CLOUDCANDIDATELIST … |
| FingerKB | 13 | 无树 | ACCENTPICKER, CARETPLACEMENT, CARETSTICK, DATATOMARKUP, EMOJIPICKERVIEW, FINGERKB … |
| MeUxCommon | 13 | 无树/空 | ACCOUNTSETUP, ACCOUNTSETUPMODEL, ACCOUNTSETUPWELCOME, COMMON, ERRORFIXITOBJECT, ERRORMESSAGE … |
| NocenterCm | 13 | 无树/空 | DISMISSER, DISMISSSTATE, DRAGHANDLERINFO, NOCENTERPANEL, NOCENTERSTYLES, NOTIFICATIONAUXAREA … |
| Quaction | 13 | 无树/空 | QUACTIONBUDDYBUTTON, QUACTIONEDITBOX, QUACTIONGLOBALS, QUACTIONIMAGE, QUACTIONPANEL, QUACTIONPANELCONTENT … |
| CandidateWindow | 9 | 无树 | CANDIDATELIST, CANDIDATEMODEL, CANDIDATESTYLE, CANDIDATEWINDOW, CANDIDATEWINDOWHOST, DICTATIONBUTTON … |
| ProximitySharingModel | 9 | 无树 | BACKGROUNDPROGRESS, BLUETOOTHDEVICEPICKER, DIRECTORY, EXPLICITSENDUI, FRAME, SESSIONLIST … |
| SpWebBrowserControlUX | 9 | 无树/空 | AUTHENTICATIONDIALOG, AUTOFILLDIALOG, COMMON, CREDENTIALCONSENTDIALOG, FULLSCREENUSERCONSENTDIALOG, GEOLOCATIONUSERCONSENTDIALOG … |
| AuthHostUI | 8 | 无树 | AUTHHOSTCHROMEHEADERCONTROL, AUTHHOSTDATETIMEPAGE, AUTHHOSTMAINFRAME, AUTHHOSTMAINPAGE, AUTHHOSTMSAGWPCPAGE, AUTHHOSTMSAVALUEPAGE … |
| FloatingCandidateWindow | 7 | 无树 | CANDIDATELIST, CANDIDATESTYLE, CANDIDATEWINDOW, CANDIDATEWINDOWHELPER, GRIDVIEW, HORIZONTALVIEW … |
| Sounds | 7 | 无树/空 | DATATYPE, DIRECTORY, FRAME, SAVERINGTONE, SETTINGS, SOUNDPICKER … |
| DateTimeCPLdll | 6 | 无树 | DATATYPE, DIRECTORY, FRAME, MAIN, STYLES, TIMEZONE |
| JpnCandidateWindow | 6 | 无树 | CANDIDATELIST, CANDIDATESTYLE, CANDIDATEWINDOW, CANDIDATEWINDOWHELPER, EXPANDEDVIEW, SMALLVIEW |
| MobileUIRes | 6 | 无树 | APPLAYER, APPLICATIONFRAME, MAIN, SYSTEMROOT, VIEWCONTAINER, VIEWSETCONTAINER |
| MediaControls | 5 | 无树/空 | ANIMATIONS, BUTTON, MEDIACONTROLS, MEDIACONTROLSMODEL, STYLES |
| ShSpeechUX | 5 | 无树 | CONTROLS, DICTATION, ERROR, SPEECHUX, STYLES |
| CertificatePicker | 4 | 无树 | CERTIFICATEPICKER, CERTIFICATEPICKERDETAILSPAGE, CERTIFICATEPICKERDIRECTORY, CERTIFICATEPICKERSTRINGLOC |
| GamesShared | 4 | 无树/空 | COMMON, MODELS, SPOTLIGHTITEM, XBOXNOWPLAYINGPANEL |
| InnerCircleUx | 4 | 无树 | INNERCIRCLECONTROL, INNERCIRCLEERRORPAGE, INNERCIRCLEMAINPAGE, MAIN |
| SpeechCPL.exe | 4 | 无树 | DATATYPE, DIRECTORY, FRAME, MAIN |
| SuggestionsBar | 4 | 无树 | STYLES, SUGGESTIONITEMS, SUGGESTIONSBAR, SUGGESTIONSCANDIDATEMODEL |
| UIXAvatar | 4 | 无树/空 | CONTROLS, KEYFRAMES, MODELS, SURFACEHOST |
| AppResolverUiDll | 3 | 无树 | APPLIST, DIRECTORY, FRAME |
| EnterpriseInstallDll | 3 | 无树 | DIRECTORY, ENTERPRISEINSTALLMARKUP, FRAME |
| FlowerPicker | 3 | 无树 | FLOWERPICKERUI, INPUTASSISTANT, STYLES |

（只列 `.uix` blob ≥3 的 dll；全部 127 个 dll / 581 个 `.uix` blob 见 `uix_blob_names.json`。很多 dll 只有 `SPLASHSTRINGS.UIX` + `_DATATABLE.UIB` 两个 blob。）

### 3.3 复现

```
python3 uix/systemui_map.py          # -> uix/SYSTEMUI-MAP.md
python3 uix/tree_view.py --all       # 200 个树页 + index.html（tree_view/）
```

