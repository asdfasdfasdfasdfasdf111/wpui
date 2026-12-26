# XAML → ops 覆盖率（2026-12-25）

`python3 native/xaml_coverage.py` → `/tmp/cov.json`。全部 388 个 `xaml-all/**/*.xaml`：

| 项 | 数 |
|---|---|
| XAML 总数 | 388 |
| 25s 内解析完 | 387 |
| 报错 | 0 |
| 超时 | 1（CallState.xaml） |
| 产出 ≥1 op 的页 | 247 |
| 产出 ≥1 条文本 op 的页 | 78 |
| ops 合计 | 2300 |
| 文本 op 合计 | 433 |

说明：这些 op 是「从原版 XAML 展开」的结果 —— Style/ControlTemplate/TemplateBinding/Grid/主题控件模板/自定义 UserControl/`$English`→中文 都走了一遍；没有 op 的页大多是纯模板/资源字典，或内容全靠 `{Binding}`（ViewModel 值不在镜像里）。

## ops 最多的 15 页

| ops | 文本 | 页 |
|---:|---:|---|
| 250 | 70 | `MicrosoftEdge/Settings.xaml` |
| 250 | 70 | `MicrosoftEdge/MobileSettings.xaml` |
| 123 | 2 | `Windows/SystemApps/Microsoft.Windows.Cortana_cw5n1h2txyewy/Views/SettingsPage.xaml` |
| 92 | 35 | `MicrosoftEdge/LargeScreenPage.xaml` |
| 69 | 20 | `Exp.Apps.Feedback/UIF/Views/ExistingIssuePage.xaml` |
| 61 | 18 | `MicrosoftEdge/DeleteHistoryPanel.xaml` |
| 46 | 12 | `Exp.Apps.Feedback/UIF/Views/NewIssuePage.xaml` |
| 45 | 18 | `Windows/SystemApps/Microsoft.Windows.Cortana_cw5n1h2txyewy/Views/QuietHoursPage.xaml` |
| 45 | 13 | `Windows/SystemApps/Microsoft.XboxIdentityProvider_cw5n1h2txyewy/Pages/MainView.xaml` |
| 40 | 26 | `Exp.Apps.Feedback/UIF/Views/StartUpPage.xaml` |
| 40 | 3 | `Exp.Apps.Feedback/UIF/Views/FilterSelectionPage.xaml` |
| 30 | 0 | `Windows/SystemApps/Microsoft.XboxIdentityProvider_cw5n1h2txyewy/Pages/IntroducingView.xaml` |
| 28 | 11 | `Windows/SystemApps/ContactSupport_cw5n1h2txyewy/Views/RemoteAssistanceTestPage.xaml` |
| 26 | 0 | `MicrosoftEdge/JournalPage.xaml` |
| 25 | 0 | `MicrosoftEdge/HubPanel.xaml` |

## 已知空白原因

- `{Binding}` 的 ViewModel 文本（不在镜像数据里）
- x:Uid-only 元素（没有 `$English` 文本）→ 需要 PRI res_map2 的 name_id ↔ 名字串（未解，见 `uix/pri-format.md`）
- 个别页超时（`SkypeApp/Themes/CallState.xaml`）：模板/样式递归面大
- `Chrome.xaml` 等纯资源字典页本就不产生 op

## 2026-12-26 10:20：VisualState 组重名统计（数据）

`collect_states()`（`native/xaml_scene.py:1136`）在 388 页里找到 119 页有 VisualStateGroup。
其中 **29 页的组名有重复**（同一页里出现两个同名组，来自模板/子控件各带的 VisualStateGroups）：
```
Microsoft.Music/PrimaryPivots.xaml   ['DownloadManagerStates','SearchPivotStates','NavigationMenuStates',
                                      'ViewportStates','HighlightStates','HighlightStates',…]
Microsoft.Music/OfflineDemoModePage.xaml  ['CommonStates','SelectionStates','ViewportStates','CommonStates','FocusStates']
Microsoft.Music/Controls/HeroCarouselControl.xaml  ['CommonStates','CommonStates','SelectionStates',…]
```
影响：`--state Group=State` 现在按名字匹配时可能命中多个组（该用哪个没定）。
（XAML 的 VisualStateGroup 是挂在各自元素上的；要区分就得记「组属于哪个 x:Name 元素」——
现在的 collect_states 没记 element 归属。）这是待做项，没改行为。

### 已改（10:40）：`collect_states` 记 owner，`--state` 支持 `Owner:Group=State`

- `collect_states()` 现在给每个组记 `owner`（VisualStateGroups 挂着的那个元素的 x:Name/Name，没有就用 tag）
- `apply_state(scene, group, state, t, owner=None)` 多一个 owner 过滤；
  CLI `--state` 从 `Group=State` 扩展为 `Owner:Group=State`（没冒号时和以前一样）
- 实测 `Microsoft.Music/PrimaryPivots.xaml`：
  `DownloadManagerStates | DownloadCountControl`、`SearchPivotStates/NavigationMenuStates/ViewportStates | MainGrid`、
  `HighlightStates ×3 | Grid`（这几个 owner 是 tag 不是名字 → **仍然重名**）
  ⇒ owner 能区分「不同名字的元素」，但同 tag 的元素还会撞；要再细分得记元素在树里的路径（待做）

### 11:10 回归：owner 改动后重跑 `xaml_coverage.py`

`parsed 387 errs 0 slow 1 of 388`；有 op 的页 **247**、有文本的页 **78**、ops 合计 **2300**、文本 **433**
—— 和改之前一字不差（`xaml_frames.py` 传的仍是 `Group=State` 形式，没受影响）。

## 27 日 03:45：VisualStateGroup 的 owner 加了「元素路径」

- `collect_states(el, out, path=())` 现在给每个 group 记 **`path`**（从根到该元素的子元素下标链，如 `1/0/3/1/0/0/0`）
- `apply_state(...)` 的 owner 参数既能匹配 `owner`（x:Name / tag），也能匹配 `path`
  → 同名 owner（同 tag 或同名）时可用 `--state '1/0/3/1/0/0/0:HighlightStates=Highlighted'`
- 例：`xaml-all/Microsoft.Music/PrimaryPivots.xaml` 的 6 个 HighlightStates 组：
  owner 全是 `Grid`，path 分别为 `1/0/3/0/0/0/0`、`1/0/3/1/0/0/0`、`1/0/3/2/0/0/0`… 现在能精确选
- 单测：合成 scene 上 `apply_state(..., owner='1/2')` 返回 1，错误 path 返回 0
- 回归：`xaml_coverage.py` → parsed 387 / errs 0 / slow 1 of 388（不变）
