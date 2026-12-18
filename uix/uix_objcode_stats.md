# UIB 对象区(opcode) 全量扫描 — `uix_scan_all.py`

对 `sysui/inventory.json` 里**所有有字节可读**的 blob（`savedPath` 216 + `existingPath` 48 = 264）跑 `uix_disasm.disasm(objectStart, objectEnd)`。

| | |
|---|---:|
| inventory 全部 blob | 708 |
| 可读 blob | 264 |
| 对象区反汇编成功 | **235** |
| 失败 / 没走完 | **0** |
| datatable（跳过，无对象区） | 13 |
| tag=0 类型表（objectStart==objectEnd，对象区为空） | 16 |
| 指令总数 | 220452 |
| 跳转目标 落区内 / 区外 / 落非指令起点 | 17212 / 0 / 0 |
| 起了资源名的 blob | 264 |

> 注：`disasm()` 默认 `maxn=10000`；`uixmobile/uib_17` 有 10516 条指令会被截断，脚本用 `maxn=400000`。

## 起名：PE `.rsrc` 资源数据区 offset 精确对齐

方法（不是靠名字表顺序猜）：`scan_uib.py` 给的 `inventory.json` 里每个 blob 有 **dll 内文件偏移 `offset`**；
对 dll 做 PE 资源目录解析（type `#10` → name → lang `#1033`），叶节点
`IMAGE_RESOURCE_DATA_ENTRY.OffsetToData`(RVA) 折成文件偏移后与 `offset` 做 **`==` 相等匹配** → 资源名。

| | |
|---|---:|
| 全 inventory blob 起了名 | **708 / 708** |
| 其中可读（264 个）| **264 / 264** |

* 映射是 1:1 的（无重名、无多对一）；说明 PE 资源表里的 `.uix` 项**就是**这些 UIB blob 的载体，
  inventory 里没被 dump 的 444 个 blob 也能这样起名 → `uix_blob_names.json`（708 条）。
* `inventory.json` 的 `dlls[].uixNames` 是**排过序去重**的（lower-case），顺序跟 blob 顺序无对应关系
  → 按「名字出现顺序」对不上；**按偏移对得上，所以用偏移**。
* datatable（uri=NULL、headerType=1）在资源里就叫 `_DATATABLE.UIB`（127 个全是）。
* tag=0 的「类型表」其实是普通 `.uix`（例如 `startmenu#32 = TOKENTEMPLATES.UIX`、`ShellChrome#0 = SPLASHSTRINGS.UIX`、
  `uixmobile#39 = SYSTEMASSETS.UIX`）——它们 objectStart==objectEnd，没有对象区。

### 关键块（按名字直查，可读的 264 个里）

* **开始屏** (17): `PhoneShellUI#1 BUTTONGRID.UIX`, `ShellControls#3 FLIPGRID.UIX`, `ShellControls#4 FLIPGRIDS.UIX`, `startmenu#0 APPLICATIONSPAGE.UIX`, `startmenu#5 GRIDADAPTER.UIX`, `startmenu#10 STARTPAGE.UIX`, `startmenu#21 TILETEMPLATEFOLDER.UIX`, `startmenu#37 GRID.UIX`, `startmenu#38 GRIDCELL.UIX`, `startmenu#39 GRIDDRAG.UIX`, `startmenu#40 GRIDDRAGMODEL.UIX`, `startmenu#41 GRIDDROP.UIX`, `startmenu#42 GRIDMODEL.UIX`, `startmenu#43 GRIDSCROLL.UIX` …
* **磁贴** (27): `ShellChrome#84 TILEPINNEDNOTIFICATION.UIX`, `ShellControls#5 FLIPTILE.UIX`, `ShellControls#8 PEOPLETILE.UIX`, `ShellControls#15 TILETEMPLATECONTACT.UIX`, `ShellControls#16 TILETEMPLATECYCLE.UIX`, `ShellControls#17 TILETEMPLATEGROUP.UIX`, `startmenu#14 TILETEMPLATEFLIP.UIX`, `startmenu#15 TILETEMPLATEFLIPMODERN.UIX`, `startmenu#16 TILETEMPLATEDEEPLINK.UIX`, `startmenu#17 TILETEMPLATEDEEPLINKMODERN.UIX`, `startmenu#18 TILETEMPLATECYCLEEX.UIX`, `startmenu#19 TILETEMPLATEMETROCOUNT.UIX`, `startmenu#20 TILETEMPLATEMETROCOUNTMODERN.UIX`, `startmenu#21 TILETEMPLATEFOLDER.UIX` …
* **状态栏 / 托盘** (14): `ShellChrome#46 STATUSTRAY.UIX`, `ShellChrome#47 STATUSTRAYITEM.UIX`, `ShellChrome#70 SYSTEMTRAYCOMPONENT.UIX`, `ShellChrome#71 SYSTEMTRAYOVERLAYHOST.UIX`, `ShellChrome#72 SYSTEMTRAY.UIX`, `ShellChrome#73 SYSTEMTRAYICON.UIX`, `ShellChrome#74 SYSTEMTRAYCLOCK.UIX`, `ShellChrome#75 SYSTEMTRAYCLOCKTEXT.UIX`, `ShellChrome#76 SYSTEMTRAYDYNAMIC.UIX`, `ShellChrome#77 SYSTEMTRAYBACKGROUND.UIX`, `ShellChrome#78 SYSTEMTRAYHELPER.UIX`, `ShellChrome#79 SYSTEMTRAYMOUSEINVOKEOVERLAY.UIX`, `ShellChrome#80 SYSTEMTRAYSLIDER.UIX`, `ShellChrome#81 SYSTEMTRAYSTATICRESOURCES.UIX`
* **Action Center** (8): `ShellChrome#1 ACTIONCENTERFLYOUTPANEL.UIX`, `ShellChrome#2 ACTIONCENTERHOST.UIX`, `ShellChrome#3 ACTIONCENTERSLIDEDOWNPANEL.UIX`, `ShellChrome#93 ACTIONCENTERBUTTONPANEL.UIX`, `ShellChrome#94 ACTIONCENTERBUTTONPANELITEM.UIX`, `ShellChrome#95 ACTIONCENTERHANDLEBAR.UIX`, `ShellChrome#96 ACTIONCENTERSHEEN.UIX`, `ShellChrome#97 QUICKACTIONCENTERVIEW.UIX`
* **锁屏** (12): `ShellChrome#10 BIOMETRICUNLOCKFEEDBACK.UIX`, `ShellChrome#14 CLOCK.UIX`, `ShellChrome#19 DEVICELOCK.UIX`, `ShellChrome#20 DEVICELOCKCONTENT.UIX`, `ShellChrome#21 DEVICELOCKCREDENTIALS.UIX`, `ShellChrome#22 DEVICELOCKPOLICYUI.UIX`, `ShellChrome#23 DEVICELOCKSCREEN.UIX`, `ShellChrome#24 DEVICELOCKWALLPAPER.UIX`, `ShellChrome#36 LOCKAPP.UIX`, `ShellChrome#74 SYSTEMTRAYCLOCK.UIX`, `ShellChrome#75 SYSTEMTRAYCLOCKTEXT.UIX`, `ShellChrome#87 UNLOCK.UIX`
* **电话 / 拨号** (11): `PhoneShellUI#0 ACTIVECALL.UIX`, `PhoneShellUI#3 CALLPROGRESSDIALOG.UIX`, `PhoneShellUI#10 INCOMINGCALL.UIX`, `PhoneShellUI#11 KEYPAD.UIX`, `PhoneShellUI#16 SIMSECKEYPAD.UIX`, `ShellChrome#17 CREDUIDIALOG.UIX`, `ShellChrome#25 DIALOG.UIX`, `ShellChrome#28 EMERGENCYDIALER.UIX`, `ShellChrome#32 KEYPAD.UIX`, `ShellChrome#33 KEYPADALPHANUMERIC.UIX`, `ShellChrome#51 PHONE.UIX`
* **输入法候选**: 可读集里没有名字命中

## 热 opcode（全量）

| op | 次数 | 占比 | name_guess | 置信 |
|---:|---:|---:|---|---|
| 8 | 41024 | 18.61% | LookupSymbol? | medium |
| 37 | 24054 | 10.91% |  | low |
| 12 | 18408 | 8.35% | PropertyInitialize? | medium |
| 20 | 17547 | 7.96% | PropertyGetStatic? | medium |
| 41 | 12986 | 5.89% |  | low |
| 32 | 10348 | 4.69% | Operation? | low |
| 1 | 9911 | 4.50% | ConstructObject | high |
| 11 | 7935 | 3.60% | ClearSymbol? | medium |
| 22 | 7095 | 3.22% | PropertyXXX? | low |
| 16 | 7061 | 3.20% | PropertyAssign? | medium |
| 24 | 6961 | 3.16% | MethodInvoke? | medium |
| 9 | 6443 | 2.92% | WriteSymbol? | medium |
| 46 | 5642 | 2.56% | JumpIfDictionaryContains? | medium |
| 42 | 5632 | 2.56% | JumpIfNullPeek? | medium |
| 50 | 4921 | 2.23% |  | medium |
| 51 | 4921 | 2.23% |  | medium |
| 14 | 4240 | 1.92% | PropertyListAdd? | medium |
| 48 | 3384 | 1.54% | Jump | high |
| 36 | 2344 | 1.06% | PushNull? | medium |
| 40 | 2167 | 0.98% |  | low |
| 26 | 2037 | 0.92% | MethodInvokeStatic? | medium |
| 38 | 2025 | 0.92% | PushThis? | low |
| 6 | 1927 | 0.87% | InitializeInstance | high |
| 55 | 1650 | 0.75% |  | low |
| 44 | 1647 | 0.75% | JumpIfFalse? | medium |
| 52 | 991 | 0.45% |  | medium |
| 31 | 925 | 0.42% | ConvertType? | low |
| 45 | 889 | 0.40% | JumpIfTrue? | medium |
| 3 | 792 | 0.36% | ConstructObjectParam | high |
| 15 | 723 | 0.33% | PropertyDictionaryAdd? | medium |
| 30 | 664 | 0.30% |  | low |
| 49 | 623 | 0.28% |  | low |
| 59 | 614 | 0.28% |  | low |
| 39 | 491 | 0.22% |  | low |
| 23 | 286 | 0.13% | MethodInvokeStatic? | low |
| 35 | 279 | 0.13% |  | low |
| 17 | 159 | 0.07% | PropertyAssignStatic? | medium |
| 27 | 119 | 0.05% | MethodInvokePushLastParam? | medium |
| 21 | 97 | 0.04% | PropertyXXX? | low |
| 25 | 97 | 0.04% | MethodInvokePeek? | medium |
| 10 | 75 | 0.03% | WriteSymbolPeek? | medium |
| 13 | 75 | 0.03% | PropertyInitializeIndirect? | medium |
| 29 | 60 | 0.03% |  | low |
| 54 | 37 | 0.02% |  | low |
| 33 | 29 | 0.01% |  | low |
| 34 | 25 | 0.01% |  | low |
| 18 | 16 | 0.01% | PropertyGet? | medium |
| 47 | 16 | 0.01% | JumpIf? | medium |
| 2 | 15 | 0.01% | ConstructObjectIndirect | high |
| 7 | 15 | 0.01% | InitializeInstanceIndirect | high |
| 61 | 12 | 0.01% |  | medium |
| 60 | 11 | 0.01% |  | low |
| 4 | 3 | 0.00% | ConstructFromString | high |
| 43 | 2 | 0.00% | JumpIf? | medium |
| 58 | 2 | 0.00% |  | low |

家族占比：misc 25.2%, symbol 25.2%, property 25.1%, jump 7.8%, other 6.2%, construct 5.7%, method 4.6%

## 可疑模板（家族占比 Top）

### 构造族 (op1-7) 占比最高

| blob | resname | 指令 | 占比 | bytes |
|---|---|---:|---:|---:|
| startmenu.dll#1 | CELLTYPES.UIX | 35 | 0.229 | 129 |
| ShellChrome.dll#18 | DATA.UIX | 619 | 0.226 | 2420 |
| PhoneShellUI.dll#7 | DIRECTORY.UIX | 52 | 0.173 | 142 |
| ShellControls.dll#4 | FLIPGRIDS.UIX | 3101 | 0.160 | 10164 |
| ShellControls.dll#12 | STYLES.UIX | 261 | 0.149 | 963 |
| ShellChrome.dll#81 | SYSTEMTRAYSTATICRESOURCES.UIX | 746 | 0.137 | 2444 |
| ShellChrome.dll#68 | STATICRESOURCES.UIX | 413 | 0.136 | 1354 |
| ShellChrome.dll#46 | STATUSTRAY.UIX | 30 | 0.133 | 90 |
| uixmobile.dll#0 | ANIMATIONS.UIX | 5621 | 0.131 | 17113 |
| ShellChrome.dll#9 | ASSETS.UIX | 304 | 0.128 | 1057 |
| ShellControls.dll#7 | NAVIGATIONHINTOVERLAY.UIX | 117 | 0.120 | 357 |
| startmenu.dll#2 | CONTROLS.UIX | 59 | 0.119 | 189 |
| uixmobile.dll#48 | FOCUSRECT.UIX | 220 | 0.114 | 683 |
| startmenu.dll#12 | STYLES.UIX | 1720 | 0.113 | 5775 |
| uixmobile.dll#7 | COLOREDGRAPHIC.UIX | 71 | 0.113 | 222 |

### 符号族 (op8-11) 占比最高

| blob | resname | 指令 | 占比 | bytes |
|---|---|---:|---:|---:|
| ShellChrome.dll#13 | MESSAGETOASTHANDLEBARGESTUREINFO.UIX | 74 | 0.446 | 255 |
| PhoneShellUI.dll#19 | SIMSECREALMODEL.UIX | 150 | 0.440 | 497 |
| ShellControls.dll#0 | ASYNCHELPER.UIX | 346 | 0.434 | 1128 |
| uixmobile.dll#40 | THEMEENGINE.UIX | 183 | 0.393 | 510 |
| ShellControls.dll#11 | SQM.UIX | 36 | 0.389 | 102 |
| startmenu.dll#18 | TILETEMPLATECYCLEEX.UIX | 134 | 0.388 | 453 |
| startmenu.dll#6 | LISTHELPERS.UIX | 1043 | 0.379 | 3418 |
| startmenu.dll#30 | TILETEMPLATEGROUPEX.UIX | 145 | 0.372 | 487 |
| startmenu.dll#44 | FOLDERGRIDMODEL.UIX | 685 | 0.371 | 2311 |
| uixmobile.dll#7 | COLOREDGRAPHIC.UIX | 71 | 0.366 | 222 |
| startmenu.dll#29 | TILETEMPLATECONTACTEX.UIX | 74 | 0.365 | 238 |
| startmenu.dll#40 | GRIDDRAGMODEL.UIX | 272 | 0.360 | 884 |
| PhoneShellUI.dll#17 | SIMSECMODEL.UIX | 76 | 0.355 | 283 |
| ShellChrome.dll#64 | SIPHELPER.UIX | 263 | 0.350 | 975 |
| ShellControls.dll#14 | THEMESETTINGSMODEL.UIX | 63 | 0.349 | 214 |

### 属性族 (op12-22)

| blob | resname | 指令 | 占比 | bytes |
|---|---|---:|---:|---:|
| uixmobile.dll#37 | SPACER.UIX | 815 | 0.799 | 3190 |
| ShellChrome.dll#48 | ONEHANDEDMODEHINT.UIX | 41 | 0.585 | 121 |
| PhoneShellUI.dll#11 | KEYPAD.UIX | 547 | 0.464 | 1741 |
| uixmobile.dll#0 | ANIMATIONS.UIX | 5621 | 0.462 | 17113 |
| PhoneShellUI.dll#16 | SIMSECKEYPAD.UIX | 702 | 0.412 | 2205 |
| startmenu.dll#9 | READERBOARDTEXT.UIX | 125 | 0.392 | 387 |
| ShellChrome.dll#81 | SYSTEMTRAYSTATICRESOURCES.UIX | 746 | 0.391 | 2444 |
| startmenu.dll#25 | TILETEMPLATEMUSICVIDEO.UIX | 1609 | 0.382 | 5076 |
| ShellChrome.dll#93 | ACTIONCENTERBUTTONPANEL.UIX | 189 | 0.381 | 610 |
| PhoneShellUI.dll#3 | CALLPROGRESSDIALOG.UIX | 410 | 0.380 | 1384 |
| startmenu.dll#22 | TILETEMPLATEGAMES.UIX | 2262 | 0.370 | 7184 |
| ShellChrome.dll#46 | STATUSTRAY.UIX | 30 | 0.367 | 90 |
| ShellChrome.dll#86 | WINDOWSHADOWS.UIX | 409 | 0.359 | 1333 |
| startmenu.dll#26 | TILETEMPLATEMUSICVIDEOMODERN.UIX | 1774 | 0.357 | 5625 |
| ShellChrome.dll#84 | TILEPINNEDNOTIFICATION.UIX | 73 | 0.356 | 244 |

### 方法族 (op23-30)

| blob | resname | 指令 | 占比 | bytes |
|---|---|---:|---:|---:|
| startmenu.dll#34 | TILETEMPLATEAGILESTORE.UIX | 582 | 0.192 | 1823 |
| ShellChrome.dll#60 | SCREENPROXIMITY.UIX | 92 | 0.185 | 285 |
| startmenu.dll#30 | TILETEMPLATEGROUPEX.UIX | 145 | 0.172 | 487 |
| ShellControls.dll#11 | SQM.UIX | 36 | 0.167 | 102 |
| startmenu.dll#29 | TILETEMPLATECONTACTEX.UIX | 74 | 0.162 | 238 |
| uixmobile.dll#40 | THEMEENGINE.UIX | 183 | 0.158 | 510 |
| startmenu.dll#18 | TILETEMPLATECYCLEEX.UIX | 134 | 0.157 | 453 |
| PhoneShellUI.dll#7 | DIRECTORY.UIX | 52 | 0.154 | 142 |
| ShellControls.dll#19 | WALLPAPERPICKER.UIX | 103 | 0.146 | 323 |
| startmenu.dll#33 | TILETEMPLATESEARCH.UIX | 521 | 0.132 | 1838 |
| startmenu.dll#7 | MAIN.UIX | 1614 | 0.125 | 5455 |
| uixmobile.dll#23 | PAGESTACK.UIX | 142 | 0.120 | 431 |
| ShellChrome.dll#54 | POPUP.UIX | 633 | 0.118 | 2112 |
| startmenu.dll#6 | LISTHELPERS.UIX | 1043 | 0.110 | 3418 |
| ShellChrome.dll#46 | STATUSTRAY.UIX | 30 | 0.100 | 90 |

### 跳转族 (42-48,56)

| blob | resname | 指令 | 占比 | bytes |
|---|---|---:|---:|---:|
| PhoneShellUI.dll#17 | SIMSECMODEL.UIX | 76 | 0.250 | 283 |
| ShellChrome.dll#18 | DATA.UIX | 619 | 0.250 | 2420 |
| startmenu.dll#1 | CELLTYPES.UIX | 35 | 0.229 | 129 |
| ShellControls.dll#12 | STYLES.UIX | 261 | 0.215 | 963 |
| ShellChrome.dll#13 | MESSAGETOASTHANDLEBARGESTUREINFO.UIX | 74 | 0.176 | 255 |
| uixmobile.dll#38 | STYLES.UIX | 6150 | 0.169 | 21419 |
| startmenu.dll#13 | TOKENTEMPLATE.UIX | 373 | 0.158 | 1275 |
| startmenu.dll#40 | GRIDDRAGMODEL.UIX | 272 | 0.154 | 884 |
| ShellChrome.dll#80 | SYSTEMTRAYSLIDER.UIX | 125 | 0.144 | 419 |
| startmenu.dll#6 | LISTHELPERS.UIX | 1043 | 0.144 | 3418 |
| ShellChrome.dll#9 | ASSETS.UIX | 304 | 0.138 | 1057 |
| ShellChrome.dll#51 | PHONE.UIX | 633 | 0.130 | 2311 |
| ShellChrome.dll#96 | ACTIONCENTERSHEEN.UIX | 108 | 0.130 | 378 |
| uixmobile.dll#34 | SEARCHBAR.UIX | 318 | 0.129 | 1079 |
| ShellChrome.dll#54 | POPUP.UIX | 633 | 0.128 | 2112 |

### 磁贴类模板（名字含 TILE）的 opcode 形状

| blob | resname | objBytes | nInstr | top 6 op |
|---|---|---:|---:|---|
| ShellChrome#84 | TILEPINNEDNOTIFICATION.UIX | 244 | 73 | 8×15, 20×13, 37×10, 16×9, 41×8, 12×3 |
| ShellControls#5 | FLIPTILE.UIX | 3883 | 1205 | 37×219, 12×197, 8×163, 1×92, 14×71, 32×52 |
| ShellControls#8 | PEOPLETILE.UIX | 7615 | 2146 | 8×531, 20×198, 32×192, 37×156, 41×105, 42×98 |
| ShellControls#15 | TILETEMPLATECONTACT.UIX | 4516 | 1326 | 8×213, 37×180, 12×133, 20×120, 1×72, 41×71 |
| ShellControls#16 | TILETEMPLATECYCLE.UIX | 3763 | 1133 | 8×246, 37×129, 12×83, 32×72, 20×69, 41×58 |
| ShellControls#17 | TILETEMPLATEGROUP.UIX | 689 | 236 | 8×63, 41×30, 16×17, 37×17, 11×16, 20×14 |
| startmenu#14 | TILETEMPLATEFLIP.UIX | 2724 | 818 | 8×183, 37×77, 41×53, 12×49, 20×43, 24×41 |
| startmenu#15 | TILETEMPLATEFLIPMODERN.UIX | 1957 | 614 | 8×153, 37×68, 16×39, 24×36, 12×35, 20×35 |
| startmenu#16 | TILETEMPLATEDEEPLINK.UIX | 1575 | 471 | 8×107, 37×47, 16×33, 12×32, 20×28, 22×25 |
| startmenu#17 | TILETEMPLATEDEEPLINKMODERN.UIX | 2336 | 701 | 8×176, 37×72, 20×51, 16×50, 24×37, 32×33 |
| startmenu#18 | TILETEMPLATECYCLEEX.UIX | 453 | 134 | 8×37, 37×16, 9×15, 24×15, 20×8, 41×8 |
| startmenu#19 | TILETEMPLATEMETROCOUNT.UIX | 2980 | 917 | 37×169, 8×163, 12×133, 1×49, 20×49, 24×44 |
| startmenu#20 | TILETEMPLATEMETROCOUNTMODERN.UIX | 2959 | 904 | 8×170, 37×151, 12×126, 20×53, 1×46, 16×39 |
| startmenu#21 | TILETEMPLATEFOLDER.UIX | 1348 | 415 | 8×103, 37×43, 9×26, 41×23, 24×21, 1×20 |
| startmenu#22 | TILETEMPLATEGAMES.UIX | 7184 | 2262 | 37×519, 12×487, 8×255, 1×237, 14×191, 16×69 |
| startmenu#23 | TILETEMPLATECALENDAR.UIX | 2177 | 678 | 8×158, 37×87, 12×64, 16×55, 22×38, 20×36 |
| startmenu#24 | TILETEMPLATECALENDARMODERN.UIX | 2328 | 718 | 8×169, 37×93, 12×64, 16×58, 20×44, 22×33 |
| startmenu#25 | TILETEMPLATEMUSICVIDEO.UIX | 5076 | 1609 | 37×390, 12×388, 8×160, 1×158, 14×121, 41×44 |
| startmenu#26 | TILETEMPLATEMUSICVIDEOMODERN.UIX | 5625 | 1774 | 37×405, 12×393, 8×203, 1×162, 14×122, 41×52 |
| startmenu#27 | TILETEMPLATEPEOPLE.UIX | 1792 | 573 | 8×173, 37×62, 16×55, 20×55, 24×43, 40×39 |
| startmenu#28 | TILETEMPLATEPEOPLEMODERN.UIX | 2094 | 696 | 8×215, 37×77, 16×62, 20×60, 24×60, 40×53 |
| startmenu#29 | TILETEMPLATECONTACTEX.UIX | 238 | 74 | 8×16, 37×16, 9×9, 24×9, 41×6, 12×3 |
| startmenu#30 | TILETEMPLATEGROUPEX.UIX | 487 | 145 | 8×34, 37×29, 24×21, 9×19, 41×7, 26×4 |
| startmenu#31 | TILETEMPLATEDEFAULT.UIX | 1048 | 311 | 8×66, 37×35, 41×24, 12×21, 20×19, 24×14 |
| startmenu#33 | TILETEMPLATESEARCH.UIX | 1838 | 521 | 8×121, 32×79, 37×68, 24×50, 44×26, 41×20 |
| startmenu#34 | TILETEMPLATEAGILESTORE.UIX | 1823 | 582 | 8×150, 37×111, 24×94, 40×37, 12×20, 32×20 |
| startmenu#35 | TILETEMPLATEADAPTIVE.UIX | 1345 | 405 | 8×77, 37×50, 12×42, 41×32, 20×24, 1×21 |

### 每 dll 汇总

| dll | 成功 blob | 指令 | objBytes | 热 op |
|---|---:|---:|---:|---|
| ShellChrome.dll | 101 | 80714 | 277994 | 8, 37, 20, 12, 41, 32 |
| uixmobile.dll | 45 | 64404 | 219522 | 8, 37, 20, 12, 41, 1 |
| startmenu.dll | 46 | 45606 | 152548 | 8, 37, 12, 20, 32, 41 |
| PhoneShellUI.dll | 22 | 14876 | 50468 | 8, 12, 37, 20, 41, 22 |
| ShellControls.dll | 18 | 14783 | 49687 | 8, 37, 12, 1, 20, 32 |
| PhoneShellUIRes.dll | 1 | 23 | 65 | 8, 24, 40, 41, 3, 11 |
| ShellFrameRes.dll | 1 | 23 | 65 | 8, 24, 40, 41, 3, 11 |
| uixmobileres.dll | 1 | 23 | 65 | 8, 24, 40, 41, 3, 11 |

## 逐 blob

| dll | idx | resname | status | objBytes | nInstr | top op | jumps in/out/int |
|---|---:|---|---|---:|---:|---|---|
| PhoneShellUI.dll | 0 | ACTIVECALL.UIX | ok | 5696 | 1688 | 8×368, 20×189, 41×137, 37×129 | 66/0/0 |
| PhoneShellUI.dll | 1 | BUTTONGRID.UIX | ok | 4579 | 1308 | 8×269, 12×169, 41×157, 20×110 | 19/0/0 |
| PhoneShellUI.dll | 2 | BUTTONSTRIP.UIX | ok | 1568 | 437 | 8×76, 12×60, 41×55, 20×33 | 8/0/0 |
| PhoneShellUI.dll | 3 | CALLPROGRESSDIALOG.UIX | ok | 1384 | 410 | 8×62, 12×53, 22×42, 20×38 | 18/0/0 |
| PhoneShellUI.dll | 4 | CONTROLS.UIX | ok | 6923 | 2038 | 8×425, 20×202, 37×188, 41×168 | 167/0/0 |
| PhoneShellUI.dll | 5 | CPROG.UIX | ok | 2119 | 612 | 8×106, 37×75, 12×68, 20×60 | 31/0/0 |
| PhoneShellUI.dll | 6 | CPROGDEVICE.UIX | ok | 247 | 75 | 8×14, 41×12, 37×6, 11×5 | 4/0/0 |
| PhoneShellUI.dll | 7 | DIRECTORY.UIX | ok | 142 | 52 | 24×8, 37×8, 38×8, 1×5 | 1/0/0 |
| PhoneShellUI.dll | 8 | EXPANDED.UIX | ok | 1498 | 428 | 8×81, 37×41, 20×34, 41×34 | 39/0/0 |
| PhoneShellUI.dll | 9 | FRAME.UIX | ok | 14 | 4 | 1×1, 11×1, 41×1, 46×1 | 1/0/0 |
| PhoneShellUI.dll | 10 | INCOMINGCALL.UIX | ok | 7053 | 2102 | 8×406, 12×210, 37×201, 20×176 | 80/0/0 |
| PhoneShellUI.dll | 11 | KEYPAD.UIX | ok | 1741 | 547 | 12×140, 22×67, 8×63, 37×48 | 8/0/0 |
| PhoneShellUI.dll | 12 | MASKEDAREA.UIX | ok | 194 | 59 | 41×9, 8×7, 37×7, 12×5 | 5/0/0 |
| PhoneShellUI.dll | 13 | MINIMIZED.UIX | ok | 2184 | 664 | 12×96, 37×91, 8×83, 41×49 | 28/0/0 |
| PhoneShellUI.dll | 14 | STYLES.UIX | ok | 9777 | 2835 | 37×460, 12×364, 22×309, 11×236 | 351/0/0 |
| PhoneShellUI.dll | 15 | SIMSECERRORPAGES.UIX | ok | 299 | 92 | 8×23, 12×10, 16×7, 41×7 | 1/0/0 |
| PhoneShellUI.dll | 16 | SIMSECKEYPAD.UIX | ok | 2205 | 702 | 12×149, 8×107, 37×82, 22×49 | 16/0/0 |
| PhoneShellUI.dll | 17 | SIMSECMODEL.UIX | ok | 283 | 76 | 37×19, 11×14, 46×14, 8×7 | 19/0/0 |
| PhoneShellUI.dll | 18 | SIMSECPAGETEMPLATE.UIX | ok | 539 | 165 | 8×27, 12×26, 37×23, 41×13 | 11/0/0 |
| PhoneShellUI.dll | 19 | SIMSECREALMODEL.UIX | ok | 497 | 150 | 8×40, 41×27, 9×20, 50×11 | 0/0/0 |
| PhoneShellUI.dll | 20 | SIMSECDEVICE.UIX | ok | 117 | 36 | 8×5, 37×4, 41×4, 1×3 | 2/0/0 |
| PhoneShellUI.dll | 21 | SIMSECURITY.UIX | ok | 1409 | 396 | 8×94, 41×42, 20×41, 37×41 | 20/0/0 |
| PhoneShellUI.dll | 22 | TYPES.UIX | skip-empty-object | 0 | 0 | - | 0/0/0 |
| PhoneShellUI.dll | 23 | _DATATABLE.UIB | skip-datatable | 0 | 0 | - | 0/0/0 |
| PhoneShellUIRes.dll | 0 | SPLASHSTRINGS.UIX | ok | 65 | 23 | 8×9, 24×5, 40×4, 41×2 | 0/0/0 |
| PhoneShellUIRes.dll | 1 | _DATATABLE.UIB | skip-datatable | 0 | 0 | - | 0/0/0 |
| PhoneShellUIRes1080x1920.dll | 0 | CONSTANTS.UIX | skip-empty-object | 0 | 0 | - | 0/0/0 |
| PhoneShellUIRes1080x1920.dll | 1 | _DATATABLE.UIB | skip-datatable | 0 | 0 | - | 0/0/0 |
| ShellChrome.dll | 0 | SPLASHSTRINGS.UIX | skip-empty-object | 0 | 0 | - | 0/0/0 |
| ShellChrome.dll | 1 | ACTIONCENTERFLYOUTPANEL.UIX | ok | 1651 | 507 | 8×105, 37×84, 12×61, 20×29 | 18/0/0 |
| ShellChrome.dll | 2 | ACTIONCENTERHOST.UIX | ok | 2686 | 771 | 8×149, 37×97, 20×84, 32×58 | 57/0/0 |
| ShellChrome.dll | 3 | ACTIONCENTERSLIDEDOWNPANEL.UIX | ok | 5295 | 1617 | 8×365, 37×250, 12×153, 32×143 | 120/0/0 |
| ShellChrome.dll | 4 | APPBARSIPHOST.UIX | ok | 2469 | 711 | 8×147, 41×65, 37×61, 20×55 | 69/0/0 |
| ShellChrome.dll | 5 | APPLICATIONBAR.UIX | ok | 14212 | 4080 | 8×825, 37×440, 20×380, 12×273 | 371/0/0 |
| ShellChrome.dll | 6 | APPLICATIONBARITEM.UIX | ok | 7370 | 2137 | 8×408, 37×229, 12×178, 20×176 | 182/0/0 |
| ShellChrome.dll | 7 | APPLICATIONBARMENU.UIX | ok | 1703 | 478 | 8×101, 20×55, 41×50, 37×38 | 33/0/0 |
| ShellChrome.dll | 8 | APPPICKER.UIX | ok | 2836 | 876 | 8×150, 37×109, 12×107, 20×60 | 37/0/0 |
| ShellChrome.dll | 9 | ASSETS.UIX | ok | 1057 | 304 | 12×57, 37×55, 11×40, 46×40 | 42/0/0 |
| ShellChrome.dll | 10 | BIOMETRICUNLOCKFEEDBACK.UIX | ok | 1015 | 303 | 8×54, 37×41, 12×36, 41×28 | 15/0/0 |
| ShellChrome.dll | 11 | BURNINPROTECTOR.UIX | ok | 1565 | 482 | 8×92, 37×88, 12×63, 1×40 | 28/0/0 |
| ShellChrome.dll | 12 | CHANGEPIN.UIX | ok | 2332 | 670 | 8×128, 41×64, 12×53, 20×51 | 53/0/0 |
| ShellChrome.dll | 13 | MESSAGETOASTHANDLEBARGESTUREINFO.UIX | ok | 255 | 74 | 8×15, 9×10, 11×8, 37×8 | 13/0/0 |
| ShellChrome.dll | 14 | CLOCK.UIX | ok | 197 | 55 | 8×10, 41×7, 37×5, 11×4 | 5/0/0 |
| ShellChrome.dll | 15 | CONTROLS.UIX | ok | 3916 | 1123 | 8×169, 37×114, 41×96, 20×82 | 111/0/0 |
| ShellChrome.dll | 16 | CLIPBOARD.UIX | ok | 1852 | 557 | 37×119, 12×108, 8×59, 1×39 | 24/0/0 |
| ShellChrome.dll | 17 | CREDUIDIALOG.UIX | ok | 3488 | 1040 | 8×206, 12×115, 20×96, 41×92 | 57/0/0 |
| ShellChrome.dll | 18 | DATA.UIX | ok | 2420 | 619 | 11×153, 46×152, 1×109, 37×48 | 155/0/0 |
| ShellChrome.dll | 19 | DEVICELOCK.UIX | ok | 7605 | 2080 | 8×409, 20×224, 41×181, 37×179 | 154/0/0 |
| ShellChrome.dll | 20 | DEVICELOCKCONTENT.UIX | ok | 5831 | 1724 | 8×224, 12×178, 37×174, 41×141 | 134/0/0 |
| ShellChrome.dll | 21 | DEVICELOCKCREDENTIALS.UIX | ok | 6438 | 1818 | 8×340, 20×185, 37×162, 41×145 | 127/0/0 |
| ShellChrome.dll | 22 | DEVICELOCKPOLICYUI.UIX | ok | 5739 | 1657 | 8×325, 20×169, 41×164, 12×129 | 67/0/0 |
| ShellChrome.dll | 23 | DEVICELOCKSCREEN.UIX | ok | 3006 | 838 | 8×149, 20×84, 37×83, 41×82 | 56/0/0 |
| ShellChrome.dll | 24 | DEVICELOCKWALLPAPER.UIX | ok | 2178 | 623 | 8×124, 41×69, 37×46, 20×42 | 61/0/0 |
| ShellChrome.dll | 25 | DIALOG.UIX | ok | 7520 | 2243 | 8×401, 20×276, 12×203, 37×170 | 169/0/0 |
| ShellChrome.dll | 26 | DISPLAYDIMMER.UIX | ok | 379 | 113 | 8×19, 37×18, 12×13, 20×10 | 8/0/0 |
| ShellChrome.dll | 27 | DOCKINGCONTROLLER.UIX | ok | 1443 | 422 | 8×58, 37×55, 12×52, 41×42 | 22/0/0 |
| ShellChrome.dll | 28 | EMERGENCYDIALER.UIX | ok | 1210 | 341 | 8×66, 20×65, 41×28, 37×25 | 10/0/0 |
| ShellChrome.dll | 29 | FRAME.UIX | ok | 15820 | 4426 | 8×1090, 20×524, 37×317, 12×292 | 313/0/0 |
| ShellChrome.dll | 30 | HIGHLIGHTBORDER.UIX | ok | 535 | 162 | 8×39, 20×22, 37×16, 12×11 | 5/0/0 |
| ShellChrome.dll | 31 | INACTIVEDISPLAYOVERLAY.UIX | ok | 1262 | 367 | 8×68, 20×42, 37×34, 12×30 | 24/0/0 |
| ShellChrome.dll | 32 | KEYPAD.UIX | ok | 2138 | 612 | 8×116, 41×73, 37×50, 24×33 | 51/0/0 |
| ShellChrome.dll | 33 | KEYPADALPHANUMERIC.UIX | ok | 1136 | 342 | 8×64, 41×34, 12×30, 20×28 | 19/0/0 |
| ShellChrome.dll | 34 | LETTERBOX.UIX | ok | 154 | 47 | 8×8, 12×7, 37×7, 41×4 | 1/0/0 |
| ShellChrome.dll | 35 | LOADINGRESUMING.UIX | ok | 2770 | 827 | 8×179, 37×84, 20×82, 32×53 | 68/0/0 |
| ShellChrome.dll | 36 | LOCKAPP.UIX | ok | 1350 | 400 | 8×88, 37×53, 20×49, 41×31 | 23/0/0 |
| ShellChrome.dll | 37 | MAIN.UIX | ok | 159 | 50 | 8×11, 41×8, 12×4, 1×3 | 4/0/0 |
| ShellChrome.dll | 38 | MENU.UIX | ok | 6284 | 1857 | 8×416, 20×228, 37×169, 32×158 | 142/0/0 |
| ShellChrome.dll | 39 | MESSAGETOASTCONTENT.UIX | ok | 2253 | 637 | 8×132, 20×53, 37×47, 41×44 | 46/0/0 |
| ShellChrome.dll | 40 | MESSAGETOASTINSTANCEUI.UIX | ok | 5565 | 1606 | 8×348, 37×162, 20×145, 41×113 | 133/0/0 |
| ShellChrome.dll | 41 | MESSAGETOASTS.UIX | ok | 4806 | 1382 | 8×299, 37×119, 20×117, 32×109 | 111/0/0 |
| ShellChrome.dll | 42 | MOUSECURSOR.UIX | ok | 728 | 214 | 8×51, 20×33, 37×18, 32×17 | 9/0/0 |
| ShellChrome.dll | 43 | MOUSEEDGEGESTURESOURCE.UIX | ok | 640 | 189 | 8×33, 12×25, 37×23, 41×21 | 15/0/0 |
| ShellChrome.dll | 44 | NAVIGATIONBARHINT.UIX | ok | 2293 | 690 | 8×108, 37×105, 12×78, 9×49 | 45/0/0 |
| ShellChrome.dll | 45 | NAVIGATIONBARMOUSEINVOKEAREA.UIX | ok | 317 | 89 | 8×19, 20×9, 41×9, 32×8 | 5/0/0 |
| ShellChrome.dll | 46 | STATUSTRAY.UIX | ok | 90 | 30 | 12×7, 1×3, 8×3, 20×3 | 1/0/0 |
| ShellChrome.dll | 47 | STATUSTRAYITEM.UIX | ok | 1013 | 273 | 8×49, 41×36, 37×20, 50×19 | 20/0/0 |
| ShellChrome.dll | 48 | ONEHANDEDMODEHINT.UIX | ok | 121 | 41 | 12×11, 22×7, 37×6, 20×5 | 0/0/0 |
| ShellChrome.dll | 49 | OVERLAYAPP.UIX | ok | 852 | 241 | 8×43, 37×31, 20×23, 12×19 | 20/0/0 |
| ShellChrome.dll | 50 | OVERLAYS.UIX | ok | 186 | 61 | 8×11, 41×8, 12×7, 1×5 | 3/0/0 |
| ShellChrome.dll | 51 | PHONE.UIX | ok | 2311 | 633 | 8×132, 41×68, 20×47, 32×44 | 82/0/0 |
| ShellChrome.dll | 52 | PICKERCONTRACT.UIX | ok | 3748 | 1125 | 8×243, 37×122, 20×100, 12×77 | 73/0/0 |
| ShellChrome.dll | 53 | PICKERCONTRACTFRAME.UIX | ok | 971 | 263 | 8×48, 20×42, 37×28, 41×18 | 18/0/0 |
| ShellChrome.dll | 54 | POPUP.UIX | ok | 2112 | 633 | 8×141, 24×50, 37×39, 20×38 | 81/0/0 |
| ShellChrome.dll | 55 | POPUPLAYER.UIX | ok | 895 | 283 | 8×52, 37×28, 12×27, 41×24 | 13/0/0 |
| ShellChrome.dll | 56 | PROGRESSINDICATOR.UIX | ok | 1421 | 392 | 8×72, 41×41, 20×34, 37×30 | 30/0/0 |
| ShellChrome.dll | 57 | QUACTIONHANDLEBAR.UIX | ok | 1185 | 343 | 8×71, 37×41, 41×28, 11×24 | 29/0/0 |
| ShellChrome.dll | 58 | REMINDERS.UIX | ok | 11502 | 3342 | 8×538, 37×372, 20×337, 12×286 | 276/0/0 |
| ShellChrome.dll | 59 | SCREENCAPTURE.UIX | ok | 1376 | 402 | 8×72, 20×48, 37×46, 41×35 | 23/0/0 |
| ShellChrome.dll | 60 | SCREENPROXIMITY.UIX | ok | 285 | 92 | 8×18, 24×16, 41×12, 38×6 | 6/0/0 |
| ShellChrome.dll | 61 | SHARINGPROGRESS.UIX | ok | 589 | 173 | 8×28, 41×24, 20×17, 37×13 | 15/0/0 |
| ShellChrome.dll | 62 | SHUTDOWN.UIX | ok | 3049 | 888 | 8×130, 37×115, 12×107, 41×53 | 58/0/0 |
| ShellChrome.dll | 63 | SIP.UIX | ok | 13724 | 4024 | 8×808, 37×545, 20×464, 12×346 | 292/0/0 |
| ShellChrome.dll | 64 | SIPHELPER.UIX | ok | 975 | 263 | 8×67, 20×28, 32×27, 9×21 | 31/0/0 |
| ShellChrome.dll | 65 | STARTUPSHUTDOWN.UIX | ok | 2773 | 843 | 37×140, 12×122, 8×105, 1×59 | 48/0/0 |
| ShellChrome.dll | 66 | STEERINGWHEEL.UIX | ok | 10173 | 2962 | 8×684, 20×351, 37×295, 12×195 | 209/0/0 |
| ShellChrome.dll | 67 | STEERINGWHEELSHEEN.UIX | ok | 258 | 82 | 37×17, 8×12, 12×8, 41×8 | 8/0/0 |
| ShellChrome.dll | 68 | STATICRESOURCES.UIX | ok | 1354 | 413 | 37×107, 12×95, 1×51, 14×28 | 33/0/0 |
| ShellChrome.dll | 69 | STYLES.UIX | ok | 4440 | 1345 | 37×152, 9×148, 11×136, 8×122 | 167/0/0 |
| ShellChrome.dll | 70 | SYSTEMTRAYCOMPONENT.UIX | ok | 33 | 9 | 8×2, 11×2, 20×2, 46×2 | 2/0/0 |
| ShellChrome.dll | 71 | SYSTEMTRAYOVERLAYHOST.UIX | ok | 1265 | 361 | 8×76, 20×62, 37×38, 12×26 | 22/0/0 |
| ShellChrome.dll | 72 | SYSTEMTRAY.UIX | ok | 3274 | 966 | 8×228, 12×104, 20×100, 37×79 | 53/0/0 |
| ShellChrome.dll | 73 | SYSTEMTRAYICON.UIX | ok | 4668 | 1305 | 8×250, 37×159, 20×117, 12×106 | 125/0/0 |
| ShellChrome.dll | 74 | SYSTEMTRAYCLOCK.UIX | ok | 2518 | 749 | 8×160, 37×101, 12×77, 20×55 | 51/0/0 |
| ShellChrome.dll | 75 | SYSTEMTRAYCLOCKTEXT.UIX | ok | 597 | 153 | 8×30, 41×21, 20×12, 50×11 | 10/0/0 |
| ShellChrome.dll | 76 | SYSTEMTRAYDYNAMIC.UIX | ok | 686 | 187 | 8×31, 37×31, 20×25, 32×23 | 22/0/0 |
| ShellChrome.dll | 77 | SYSTEMTRAYBACKGROUND.UIX | ok | 784 | 228 | 8×51, 20×34, 41×24, 37×16 | 10/0/0 |
| ShellChrome.dll | 78 | SYSTEMTRAYHELPER.UIX | ok | 3115 | 820 | 8×174, 20×96, 41×68, 9×65 | 102/0/0 |
| ShellChrome.dll | 79 | SYSTEMTRAYMOUSEINVOKEOVERLAY.UIX | ok | 299 | 85 | 8×14, 20×11, 41×11, 12×9 | 2/0/0 |
| ShellChrome.dll | 80 | SYSTEMTRAYSLIDER.UIX | ok | 419 | 125 | 8×28, 37×14, 41×12, 24×9 | 18/0/0 |
| ShellChrome.dll | 81 | SYSTEMTRAYSTATICRESOURCES.UIX | ok | 2444 | 746 | 37×212, 12×210, 1×88, 14×64 | 35/0/0 |
| ShellChrome.dll | 82 | TASKBAR.UIX | ok | 1452 | 416 | 8×76, 20×39, 37×36, 41×34 | 30/0/0 |
| ShellChrome.dll | 83 | TASKSWITCHER.UIX | ok | 16231 | 4815 | 8×967, 37×609, 32×438, 20×437 | 347/0/0 |
| ShellChrome.dll | 84 | TILEPINNEDNOTIFICATION.UIX | ok | 244 | 73 | 8×15, 20×13, 37×10, 16×9 | 0/0/0 |
| ShellChrome.dll | 85 | WAITCURSOR.UIX | ok | 1218 | 355 | 8×51, 37×42, 12×39, 20×30 | 24/0/0 |
| ShellChrome.dll | 86 | WINDOWSHADOWS.UIX | ok | 1333 | 409 | 8×63, 12×61, 37×52, 22×38 | 32/0/0 |
| ShellChrome.dll | 87 | UNLOCK.UIX | ok | 947 | 275 | 8×54, 37×31, 41×26, 32×18 | 35/0/0 |
| ShellChrome.dll | 88 | VIEWCAPTIONCONTROLS.UIX | ok | 2428 | 719 | 8×137, 37×81, 12×62, 41×56 | 40/0/0 |
| ShellChrome.dll | 89 | VIEWCHROME.UIX | ok | 129 | 42 | 37×9, 8×8, 12×6, 1×3 | 2/0/0 |
| ShellChrome.dll | 90 | MOUSEVIEWCHROMEACTIONSGESTURESOURCE.UIX | ok | 460 | 135 | 8×25, 41×18, 12×13, 37×13 | 9/0/0 |
| ShellChrome.dll | 91 | SYSTEMVIEWCHROMEACTIONSOVERLAY.UIX | ok | 296 | 82 | 8×14, 20×10, 41×10, 12×8 | 3/0/0 |
| ShellChrome.dll | 92 | VOLUME.UIX | ok | 8820 | 2564 | 8×461, 37×322, 12×232, 20×160 | 234/0/0 |
| ShellChrome.dll | 93 | ACTIONCENTERBUTTONPANEL.UIX | ok | 610 | 189 | 12×36, 37×32, 8×27, 1×13 | 6/0/0 |
| ShellChrome.dll | 94 | ACTIONCENTERBUTTONPANELITEM.UIX | ok | 662 | 185 | 8×31, 37×21, 16×16, 41×16 | 16/0/0 |
| ShellChrome.dll | 95 | ACTIONCENTERHANDLEBAR.UIX | ok | 504 | 140 | 8×21, 37×19, 20×15, 41×11 | 14/0/0 |
| ShellChrome.dll | 96 | ACTIONCENTERSHEEN.UIX | ok | 378 | 108 | 8×19, 37×17, 41×11, 24×6 | 14/0/0 |
| ShellChrome.dll | 97 | QUICKACTIONCENTERVIEW.UIX | ok | 1381 | 385 | 8×72, 12×35, 37×35, 20×28 | 18/0/0 |
| ShellChrome.dll | 98 | QUICKACTIONBUTTON.UIX | ok | 1859 | 545 | 8×104, 41×43, 20×39, 12×38 | 56/0/0 |
| ShellChrome.dll | 99 | HANDLEBAR.UIX | ok | 1554 | 484 | 8×82, 37×82, 12×77, 1×37 | 31/0/0 |
| ShellChrome.dll | 100 | VERTICALGESTURESINK.UIX | ok | 5692 | 1622 | 8×334, 37×229, 32×160, 20×147 | 202/0/0 |
| ShellChrome.dll | 101 | PERSONAHOST.UIX | ok | 413 | 130 | 8×29, 32×15, 41×15, 36×9 | 10/0/0 |
| ShellChrome.dll | 102 | WRITINGPANEL.UIX | skip-empty-object | 0 | 0 | - | 0/0/0 |
| ShellChrome.dll | 103 | SPEECHUX.UIX | skip-empty-object | 0 | 0 | - | 0/0/0 |
| ShellChrome.dll | 104 | _DATATABLE.UIB | skip-datatable | 0 | 0 | - | 0/0/0 |
| ShellChromeAssets1080x1920.dll | 0 | CONSTANTS.UIX | skip-empty-object | 0 | 0 | - | 0/0/0 |
| ShellChromeAssets1080x1920.dll | 1 | _DATATABLE.UIB | skip-datatable | 0 | 0 | - | 0/0/0 |
| ShellControls.dll | 0 | ASYNCHELPER.UIX | ok | 1128 | 346 | 8×100, 9×38, 37×36, 32×27 | 33/0/0 |
| ShellControls.dll | 1 | BADGE.UIX | ok | 3594 | 1058 | 8×176, 37×176, 9×82, 12×79 | 123/0/0 |
| ShellControls.dll | 2 | CONTROLS.UIX | skip-empty-object | 0 | 0 | - | 0/0/0 |
| ShellControls.dll | 3 | FLIPGRID.UIX | ok | 6765 | 1969 | 8×377, 37×218, 12×126, 32×126 | 203/0/0 |
| ShellControls.dll | 4 | FLIPGRIDS.UIX | ok | 10164 | 3101 | 37×643, 12×563, 14×309, 1×294 | 181/0/0 |
| ShellControls.dll | 5 | FLIPTILE.UIX | ok | 3883 | 1205 | 37×219, 12×197, 8×163, 1×92 | 72/0/0 |
| ShellControls.dll | 6 | MULTILINETEXT.UIX | ok | 1364 | 403 | 8×79, 12×52, 32×42, 37×33 | 30/0/0 |
| ShellControls.dll | 7 | NAVIGATIONHINTOVERLAY.UIX | ok | 357 | 117 | 37×29, 12×27, 1×11, 8×9 | 3/0/0 |
| ShellControls.dll | 8 | PEOPLETILE.UIX | ok | 7615 | 2146 | 8×531, 20×198, 32×192, 37×156 | 220/0/0 |
| ShellControls.dll | 9 | SETTINGSDATA.UIX | skip-empty-object | 0 | 0 | - | 0/0/0 |
| ShellControls.dll | 10 | SPLASHSTRINGS.UIX | ok | 65 | 23 | 8×9, 24×5, 40×4, 41×2 | 0/0/0 |
| ShellControls.dll | 11 | SQM.UIX | ok | 102 | 36 | 8×11, 24×6, 41×6, 38×3 | 2/0/0 |
| ShellControls.dll | 12 | STYLES.UIX | ok | 963 | 261 | 11×46, 46×46, 1×32, 22×32 | 56/0/0 |
| ShellControls.dll | 13 | THEMESETTINGS.UIX | ok | 1741 | 541 | 8×95, 12×83, 37×62, 20×42 | 22/0/0 |
| ShellControls.dll | 14 | THEMESETTINGSMODEL.UIX | ok | 214 | 63 | 8×13, 41×13, 1×5, 11×5 | 4/0/0 |
| ShellControls.dll | 15 | TILETEMPLATECONTACT.UIX | ok | 4516 | 1326 | 8×213, 37×180, 12×133, 20×120 | 90/0/0 |
| ShellControls.dll | 16 | TILETEMPLATECYCLE.UIX | ok | 3763 | 1133 | 8×246, 37×129, 12×83, 32×72 | 98/0/0 |
| ShellControls.dll | 17 | TILETEMPLATEGROUP.UIX | ok | 689 | 236 | 8×63, 41×30, 16×17, 37×17 | 14/0/0 |
| ShellControls.dll | 18 | TOKENTEMPLATE.UIX | ok | 2441 | 716 | 8×125, 37×80, 41×58, 11×43 | 78/0/0 |
| ShellControls.dll | 19 | WALLPAPERPICKER.UIX | ok | 323 | 103 | 8×24, 37×15, 20×11, 32×10 | 5/0/0 |
| ShellControls.dll | 20 | _DATATABLE.UIB | skip-datatable | 0 | 0 | - | 0/0/0 |
| ShellControlsAssets1080x1920.dll | 0 | CONSTANTS.UIX | skip-empty-object | 0 | 0 | - | 0/0/0 |
| ShellControlsAssets1080x1920.dll | 1 | _DATATABLE.UIB | skip-datatable | 0 | 0 | - | 0/0/0 |
| ShellFrameRes.dll | 0 | SPLASHSTRINGS.UIX | ok | 65 | 23 | 8×9, 24×5, 40×4, 41×2 | 0/0/0 |
| ShellFrameRes.dll | 1 | _DATATABLE.UIB | skip-datatable | 0 | 0 | - | 0/0/0 |
| StartAssets1080x1920.dll | 0 | CONSTANTS.UIX | skip-empty-object | 0 | 0 | - | 0/0/0 |
| StartAssets1080x1920.dll | 1 | _DATATABLE.UIB | skip-datatable | 0 | 0 | - | 0/0/0 |
| UIXMobileAssets1080x1920.dll | 0 | CONSTANTS.UIX | skip-empty-object | 0 | 0 | - | 0/0/0 |
| UIXMobileAssets1080x1920.dll | 1 | _DATATABLE.UIB | skip-datatable | 0 | 0 | - | 0/0/0 |
| startmenu.dll | 0 | APPLICATIONSPAGE.UIX | ok | 13494 | 3777 | 8×709, 37×363, 20×361, 41×282 | 277/0/0 |
| startmenu.dll | 1 | CELLTYPES.UIX | ok | 129 | 35 | 1×8, 11×8, 46×8, 8×4 | 8/0/0 |
| startmenu.dll | 2 | CONTROLS.UIX | ok | 189 | 59 | 41×9, 11×7, 46×7, 37×6 | 7/0/0 |
| startmenu.dll | 3 | DATA.UIX | ok | 1915 | 573 | 8×108, 37×53, 11×43, 41×37 | 72/0/0 |
| startmenu.dll | 4 | FLIPANDPAN.UIX | ok | 6337 | 1862 | 8×343, 37×230, 12×185, 20×127 | 133/0/0 |
| startmenu.dll | 5 | GRIDADAPTER.UIX | ok | 13715 | 3967 | 8×869, 20×311, 32×282, 37×282 | 325/0/0 |
| startmenu.dll | 6 | LISTHELPERS.UIX | ok | 3418 | 1043 | 8×298, 32×92, 24×83, 9×74 | 150/0/0 |
| startmenu.dll | 7 | MAIN.UIX | ok | 5455 | 1614 | 8×344, 41×159, 37×128, 24×113 | 82/0/0 |
| startmenu.dll | 8 | METROICONCOUNTINDICATOR.UIX | ok | 1426 | 413 | 8×87, 37×57, 20×29, 41×26 | 33/0/0 |
| startmenu.dll | 9 | READERBOARDTEXT.UIX | ok | 387 | 125 | 12×24, 8×16, 37×12, 1×11 | 2/0/0 |
| startmenu.dll | 10 | STARTPAGE.UIX | ok | 9617 | 2779 | 8×614, 20×256, 37×196, 32×193 | 250/0/0 |
| startmenu.dll | 11 | PERSONAHOST.UIX | ok | 474 | 149 | 8×27, 41×20, 24×13, 32×13 | 14/0/0 |
| startmenu.dll | 12 | STYLES.UIX | ok | 5775 | 1720 | 12×336, 37×334, 1×174, 11×137 | 164/0/0 |
| startmenu.dll | 13 | TOKENTEMPLATE.UIX | ok | 1275 | 373 | 8×73, 37×42, 32×34, 42×28 | 59/0/0 |
| startmenu.dll | 14 | TILETEMPLATEFLIP.UIX | ok | 2724 | 818 | 8×183, 37×77, 41×53, 12×49 | 56/0/0 |
| startmenu.dll | 15 | TILETEMPLATEFLIPMODERN.UIX | ok | 1957 | 614 | 8×153, 37×68, 16×39, 24×36 | 33/0/0 |
| startmenu.dll | 16 | TILETEMPLATEDEEPLINK.UIX | ok | 1575 | 471 | 8×107, 37×47, 16×33, 12×32 | 32/0/0 |
| startmenu.dll | 17 | TILETEMPLATEDEEPLINKMODERN.UIX | ok | 2336 | 701 | 8×176, 37×72, 20×51, 16×50 | 49/0/0 |
| startmenu.dll | 18 | TILETEMPLATECYCLEEX.UIX | ok | 453 | 134 | 8×37, 37×16, 9×15, 24×15 | 9/0/0 |
| startmenu.dll | 19 | TILETEMPLATEMETROCOUNT.UIX | ok | 2980 | 917 | 37×169, 8×163, 12×133, 1×49 | 37/0/0 |
| startmenu.dll | 20 | TILETEMPLATEMETROCOUNTMODERN.UIX | ok | 2959 | 904 | 8×170, 37×151, 12×126, 20×53 | 35/0/0 |
| startmenu.dll | 21 | TILETEMPLATEFOLDER.UIX | ok | 1348 | 415 | 8×103, 37×43, 9×26, 41×23 | 30/0/0 |
| startmenu.dll | 22 | TILETEMPLATEGAMES.UIX | ok | 7184 | 2262 | 37×519, 12×487, 8×255, 1×237 | 89/0/0 |
| startmenu.dll | 23 | TILETEMPLATECALENDAR.UIX | ok | 2177 | 678 | 8×158, 37×87, 12×64, 16×55 | 27/0/0 |
| startmenu.dll | 24 | TILETEMPLATECALENDARMODERN.UIX | ok | 2328 | 718 | 8×169, 37×93, 12×64, 16×58 | 34/0/0 |
| startmenu.dll | 25 | TILETEMPLATEMUSICVIDEO.UIX | ok | 5076 | 1609 | 37×390, 12×388, 8×160, 1×158 | 51/0/0 |
| startmenu.dll | 26 | TILETEMPLATEMUSICVIDEOMODERN.UIX | ok | 5625 | 1774 | 37×405, 12×393, 8×203, 1×162 | 62/0/0 |
| startmenu.dll | 27 | TILETEMPLATEPEOPLE.UIX | ok | 1792 | 573 | 8×173, 37×62, 16×55, 20×55 | 22/0/0 |
| startmenu.dll | 28 | TILETEMPLATEPEOPLEMODERN.UIX | ok | 2094 | 696 | 8×215, 37×77, 16×62, 20×60 | 13/0/0 |
| startmenu.dll | 29 | TILETEMPLATECONTACTEX.UIX | ok | 238 | 74 | 8×16, 37×16, 9×9, 24×9 | 0/0/0 |
| startmenu.dll | 30 | TILETEMPLATEGROUPEX.UIX | ok | 487 | 145 | 8×34, 37×29, 24×21, 9×19 | 8/0/0 |
| startmenu.dll | 31 | TILETEMPLATEDEFAULT.UIX | ok | 1048 | 311 | 8×66, 37×35, 41×24, 12×21 | 20/0/0 |
| startmenu.dll | 32 | TOKENTEMPLATES.UIX | skip-empty-object | 0 | 0 | - | 0/0/0 |
| startmenu.dll | 33 | TILETEMPLATESEARCH.UIX | ok | 1838 | 521 | 8×121, 32×79, 37×68, 24×50 | 55/0/0 |
| startmenu.dll | 34 | TILETEMPLATEAGILESTORE.UIX | ok | 1823 | 582 | 8×150, 37×111, 24×94, 40×37 | 12/0/0 |
| startmenu.dll | 35 | TILETEMPLATEADAPTIVE.UIX | ok | 1345 | 405 | 8×77, 37×50, 12×42, 41×32 | 16/0/0 |
| startmenu.dll | 36 | CELLADAPTER.UIX | ok | 108 | 54 | 41×15, 37×12, 40×12, 12×4 | 1/0/0 |
| startmenu.dll | 37 | GRID.UIX | ok | 7514 | 2221 | 8×499, 20×299, 37×206, 12×162 | 124/0/0 |
| startmenu.dll | 38 | GRIDCELL.UIX | ok | 9459 | 2835 | 8×625, 37×366, 12×265, 20×228 | 185/0/0 |
| startmenu.dll | 39 | GRIDDRAG.UIX | ok | 3802 | 1121 | 8×193, 12×133, 37×101, 20×84 | 85/0/0 |
| startmenu.dll | 40 | GRIDDRAGMODEL.UIX | ok | 884 | 272 | 8×57, 36×27, 32×25, 9×21 | 42/0/0 |
| startmenu.dll | 41 | GRIDDROP.UIX | ok | 2686 | 782 | 8×214, 20×117, 32×98, 24×56 | 56/0/0 |
| startmenu.dll | 42 | GRIDMODEL.UIX | ok | 1265 | 371 | 8×89, 32×54, 20×30, 37×23 | 41/0/0 |
| startmenu.dll | 43 | GRIDSCROLL.UIX | ok | 737 | 220 | 8×36, 37×33, 12×22, 32×16 | 20/0/0 |
| startmenu.dll | 44 | FOLDERGRIDMODEL.UIX | ok | 2311 | 685 | 8×173, 32×95, 20×80, 9×54 | 77/0/0 |
| startmenu.dll | 45 | FOLDERGRIDCELL.UIX | ok | 6581 | 1967 | 8×364, 37×289, 12×228, 20×211 | 124/0/0 |
| startmenu.dll | 46 | FOLDERGRID.UIX | ok | 4208 | 1267 | 8×276, 37×146, 12×122, 20×115 | 100/0/0 |
| startmenu.dll | 47 | _DATATABLE.UIB | skip-datatable | 0 | 0 | - | 0/0/0 |
| uixmobile.dll | 0 | ANIMATIONS.UIX | ok | 17113 | 5621 | 12×1724, 37×1522, 1×720, 14×423 | 64/0/0 |
| uixmobile.dll | 1 | APPHOST.UIX | ok | 2582 | 726 | 20×113, 8×109, 37×86, 12×80 | 33/0/0 |
| uixmobile.dll | 2 | APPLICATIONBAR.UIX | ok | 53 | 13 | 1×4, 11×4, 46×4, 41×1 | 4/0/0 |
| uixmobile.dll | 3 | AUTOSUGGEST.UIX | ok | 1839 | 522 | 8×85, 20×67, 41×41, 37×34 | 53/0/0 |
| uixmobile.dll | 4 | BUTTON.UIX | ok | 3005 | 887 | 8×202, 41×95, 16×62, 20×57 | 88/0/0 |
| uixmobile.dll | 5 | CARDHEADER.UIX | ok | 1681 | 536 | 8×95, 12×65, 37×58, 41×45 | 28/0/0 |
| uixmobile.dll | 6 | CHECKBOX.UIX | ok | 1216 | 361 | 8×88, 20×33, 41×30, 12×28 | 38/0/0 |
| uixmobile.dll | 7 | COLOREDGRAPHIC.UIX | ok | 222 | 71 | 8×20, 12×8, 41×8, 1×7 | 6/0/0 |
| uixmobile.dll | 8 | CONTROLS.UIX | skip-empty-object | 0 | 0 | - | 0/0/0 |
| uixmobile.dll | 9 | CONSTANTS.UIX | skip-empty-object | 0 | 0 | - | 0/0/0 |
| uixmobile.dll | 10 | CONSTANTSRULES.UIX | skip-empty-object | 0 | 0 | - | 0/0/0 |
| uixmobile.dll | 11 | DATEPICKER.UIX | ok | 5079 | 1524 | 8×336, 41×133, 37×120, 20×109 | 103/0/0 |
| uixmobile.dll | 12 | EDITBOX.UIX | ok | 12113 | 3526 | 8×867, 20×363, 41×246, 37×213 | 280/0/0 |
| uixmobile.dll | 13 | FRAME.UIX | ok | 1623 | 472 | 8×90, 41×59, 20×45, 37×27 | 25/0/0 |
| uixmobile.dll | 14 | LABEL.UIX | ok | 3437 | 997 | 8×216, 32×142, 41×75, 22×63 | 114/0/0 |
| uixmobile.dll | 15 | LABELEDFIELDSLIST.UIX | ok | 455 | 143 | 8×27, 12×18, 41×15, 37×12 | 5/0/0 |
| uixmobile.dll | 16 | LINK.UIX | ok | 1916 | 554 | 8×95, 20×65, 41×44, 37×33 | 32/0/0 |
| uixmobile.dll | 17 | LIST.UIX | ok | 36156 | 10516 | 8×2347, 20×1038, 37×739, 41×642 | 1097/0/0 |
| uixmobile.dll | 18 | LISTPICKER.UIX | ok | 4518 | 1258 | 8×260, 41×116, 20×82, 37×82 | 125/0/0 |
| uixmobile.dll | 19 | MESSAGEBOX.UIX | ok | 1368 | 388 | 8×72, 20×43, 37×40, 32×37 | 38/0/0 |
| uixmobile.dll | 20 | MESSAGEBOXBASE.UIX | ok | 4497 | 1334 | 8×243, 37×133, 20×107, 12×94 | 130/0/0 |
| uixmobile.dll | 21 | PANORAMA.UIX | ok | 15276 | 4391 | 8×922, 37×426, 20×363, 12×263 | 384/0/0 |
| uixmobile.dll | 22 | PAGE.UIX | ok | 15029 | 4310 | 8×878, 41×382, 20×367, 37×333 | 416/0/0 |
| uixmobile.dll | 23 | PAGESTACK.UIX | ok | 431 | 142 | 8×36, 24×11, 37×10, 41×9 | 10/0/0 |
| uixmobile.dll | 24 | PICKERBOX.UIX | ok | 2078 | 610 | 8×140, 20×83, 12×56, 41×45 | 56/0/0 |
| uixmobile.dll | 25 | PICKERBOXBASE.UIX | ok | 1543 | 433 | 8×81, 41×42, 20×32, 37×32 | 52/0/0 |
| uixmobile.dll | 26 | PIVOT.UIX | ok | 8290 | 2368 | 8×493, 20×201, 37×196, 41×172 | 207/0/0 |
| uixmobile.dll | 27 | POPUPCONTROL.UIX | ok | 4469 | 1277 | 8×258, 37×122, 20×105, 41×84 | 124/0/0 |
| uixmobile.dll | 28 | PROGRESSBAR.UIX | ok | 1809 | 527 | 8×93, 12×72, 37×69, 41×41 | 32/0/0 |
| uixmobile.dll | 29 | RADIOBUTTON.UIX | ok | 1651 | 451 | 8×88, 41×48, 20×42, 12×32 | 29/0/0 |
| uixmobile.dll | 30 | RATING.UIX | ok | 1474 | 440 | 8×91, 37×42, 41×42, 12×34 | 27/0/0 |
| uixmobile.dll | 31 | READERBOARD.UIX | ok | 3980 | 1199 | 8×311, 20×160, 37×93, 32×82 | 126/0/0 |
| uixmobile.dll | 32 | SCROLLBAR.UIX | ok | 3275 | 985 | 8×215, 37×132, 12×97, 20×73 | 51/0/0 |
| uixmobile.dll | 33 | SCROLLER.UIX | ok | 9302 | 2746 | 8×624, 37×256, 41×205, 32×186 | 241/0/0 |
| uixmobile.dll | 34 | SEARCHBAR.UIX | ok | 1079 | 318 | 8×67, 41×27, 11×26, 46×23 | 41/0/0 |
| uixmobile.dll | 35 | SEARCHBARUI.UIX | ok | 1252 | 327 | 8×74, 20×42, 41×36, 37×21 | 14/0/0 |
| uixmobile.dll | 36 | SLIDER.UIX | ok | 3368 | 1015 | 8×212, 37×121, 12×77, 20×77 | 52/0/0 |
| uixmobile.dll | 37 | SPACER.UIX | ok | 3190 | 815 | 15×332, 22×309, 8×41, 1×27 | 26/0/0 |
| uixmobile.dll | 38 | STYLES.UIX | ok | 21419 | 6150 | 22×1196, 11×918, 46×917, 20×506 | 1037/0/0 |
| uixmobile.dll | 39 | SYSTEMASSETS.UIX | skip-empty-object | 0 | 0 | - | 0/0/0 |
| uixmobile.dll | 40 | THEMEENGINE.UIX | ok | 510 | 183 | 8×68, 24×29, 40×27, 37×15 | 3/0/0 |
| uixmobile.dll | 41 | THEMEDGRAPHIC.UIX | ok | 246 | 76 | 8×19, 41×9, 11×6, 12×6 | 9/0/0 |
| uixmobile.dll | 42 | TILTHELPER.UIX | ok | 512 | 151 | 8×38, 37×22, 32×16, 24×9 | 15/0/0 |
| uixmobile.dll | 43 | TIMEPICKER.UIX | ok | 3357 | 1020 | 8×224, 20×97, 41×83, 37×82 | 60/0/0 |
| uixmobile.dll | 44 | TOGGLEBUTTON.UIX | ok | 840 | 235 | 8×55, 41×22, 37×18, 16×15 | 28/0/0 |
| uixmobile.dll | 45 | TOGGLESWITCH.UIX | ok | 2775 | 833 | 8×172, 12×97, 37×74, 41×60 | 56/0/0 |
| uixmobile.dll | 46 | WHEELSCROLLER.UIX | ok | 3734 | 1007 | 8×200, 20×139, 37×85, 41×68 | 102/0/0 |
| uixmobile.dll | 47 | ZOOMER.UIX | ok | 9077 | 2726 | 8×644, 37×309, 20×245, 12×147 | 163/0/0 |
| uixmobile.dll | 48 | FOCUSRECT.UIX | ok | 683 | 220 | 12×49, 37×38, 8×27, 1×20 | 15/0/0 |
| uixmobile.dll | 49 | _DATATABLE.UIB | skip-datatable | 0 | 0 | - | 0/0/0 |
| uixmobileres.dll | 0 | SPLASHSTRINGS.UIX | ok | 65 | 23 | 8×9, 24×5, 40×4, 41×2 | 0/0/0 |
| uixmobileres.dll | 1 | _DATATABLE.UIB | skip-datatable | 0 | 0 | - | 0/0/0 |

