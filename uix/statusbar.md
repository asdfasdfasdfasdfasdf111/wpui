# 状态栏 / 系统托盘（STATUSTRAY · SYSTEMTRAY）布局 —— 从树里推

2026-12-19。来源：`uix/trees/`（classwise 版，21:12）+ `SYSTEMUI-MAP.md` §1.4 + shellchrome 的 trees。
所有 `?static.X` / `?sym#N` / `?call.X` / `?get` 都是**未解**（树里的原样字符串），不要当数值用；
本文件只把**数值型 props**（树里真值）和节点关系写出来。

15 棵相关树：`STATUSTRAY`(4) · `STATUSTRAYITEM`(16) · `SYSTEMTRAY`(30) · `SYSTEMTRAYCOMPONENT`(1) ·
`SYSTEMTRAYOVERLAYHOST`(13) · `SYSTEMTRAYICON`(49) · `SYSTEMTRAYCLOCK`(38) · `SYSTEMTRAYCLOCKTEXT`(5) ·
`SYSTEMTRAYDYNAMIC`(12) · `SYSTEMTRAYBACKGROUND`(7) · `SYSTEMTRAYHELPER`(33) · `SYSTEMTRAYMOUSEINVOKEOVERLAY`(5) ·
`SYSTEMTRAYSLIDER`(3) · `SYSTEMTRAYSTATICRESOURCES`(103) · `CLOCK`(2)
（全部 ShellChrome，blob = `SYSTEMTRAY*` = ShellChrome uib_70..81；`STATUSTRAY*` = uib_46/47；`CLOCK` = uib_14）

---

## 1. SYSTEMTRAY（uib_72）：状态栏主干

`classGroups`（classwise）3 组：`(unassigned)` / **`SystemTray`** / `AccessibleSystemTray`。
逐节点（都是 class=SystemTray，除注明的）：

| 节点 | type | 关键 props | 作用 |
|---|---|---|---|
| n1 | `this:SYSTEMTRAY` | — | 根 |
| n2 | `this:SystemTray` | `Content=[n4]`, `Input=[n25,n26]` | class 的 this（内容+输入） |
| n4 | private_UpdateNocenterPanelMaximumHeight | **`Name="Root"`, `Alignment=[4,1]`**, Children=[n5,n6,n7] | 最外层 |
| n5 | ProgressIndicator | Name=ProgressIndicator, TrayHelper=?sym#23 | 进度圈 |
| n6 | AlphaAnimation | Name=MouseHoverOverlay, `Visible=false` | 鼠标悬停层 |
| n7 | … | **Name="SystemTrayFull"**, Layout=`VerticalFlow`, Children=[n8,n13] | 展开态 |
| n8 | … | Name="SystemTrayBody", Layout=`Dock`, Children=[n9,n12] | 收起态 |
| n9 | … | Name="SystemTrayStacks", Layout=`Dock`, **LayoutInput=`Client`**, Children=[n10,n11] | 两侧图标栈 |
| n10 | CollapseMenus | Name/AutomationId=`LeftStackIconRepeater`, **LayoutInput=`Left`**, Layout=?sym#7, ContentName=#InlineContent2.0 | 左栈 repeater |
| n11 | CollapseMenus | `RightStackIconRepeater`, **LayoutInput=`Right`**, Layout=?sym#7 | 右栈 repeater |
| n12 | … | **Name="ClockPanel"**（props 空，时钟内容另在 SYSTEMTRAYCLOCK） | 时钟槽 |
| n13 | … | Name="SystemTrayExtended", Layout=`Dock`, Children=[n14,n15] | 展开（Extended） |
| n14 | CollapseMenus | `LeftStackIconRepeaterExtended`, Layout=`Stack`, LayoutInput=`Left`, **Margins=?static.SystemTray_LeftStackIconRepeaterExtendedMargins** | |
| n15 | CollapseMenus | `RightStackIconRepeaterExtended`, LayoutInput=`Right`, Layout=?sym#8 | |
| n18 | HandlebarQuickTopEdge | **Orientation=`0`**, **Spacing=?static.SystemTray_IconRepeaterSpacing** | 图标栈上沿 |
| n19 | HandlebarQuickTopEdge | Orientation=`0`, Spacing=?static.SystemTray_IconRepeaterSpacingExtended | |
| n20 | SystemTrayDynamic | ViewProperties=?get | |
| n21/n22 | InMiniMode | Interval=1000 / 500, Enabled=false | |
| n23/n24 | ApplicationBarLargeLabelStylePressed | Priority=1 / Priority=2 + **MinimumSize=?static.SystemTray_RATMinimumSize** | |
| n25 | CommandScrollQuactionIntoView | **Name="TouchHandler", ClickType=8, HandlerStage=2** | 触摸 |
| n26 | CommandScrollQuactionIntoView | **Name="LeftClicker", ClickType=1, HandlerStage=2** | 点击 |
| n27–n30 | **SystemTrayIcon**（4 个） | Model=?sym#40, ListModel=?sym#36, FrameState=?sym#21, Index=?sym#41, TrayHelper=?sym#23, ActionCenter=?get；n29 LayoutInput=n23；**n30 Minimum/MaximumSize=?static.SystemTray_IconRightExtended*Size** | **4 个图标槽（= 4 条状态图标）** |
| n16/n17 | StackedPanel / ColorEffect | — | |

→ **轮廓**：`Root[4,1]` → `SystemTrayFull(VerticalFlow)` → `SystemTrayBody(Dock) = SystemTrayStacks(Dock,Client){LeftStackIconRepeater(Left),RightStackIconRepeater(Right)}` + **`ClockPanel`**；
展开时多一层 `SystemTrayExtended(Dock){…Extended}`。**4 个 SystemTrayIcon 节点 = 4 个图标槽**（Lead 拍的「4 条信号」数量对得上，但
「信号/电池」的语义不在 UIB：图标是 generic `SystemTrayIcon`，数据来自 `?sym#36 ListModel / ?sym#40 Model`，名字不在模板里）。

## 2. 时钟（SYSTEMTRAYCLOCK uib_74 + SYSTEMTRAYCLOCKTEXT uib_75 + CLOCK uib_14）

`SYSTEMTRAYCLOCK`（classGroups: `SystemTrayClockOverlayHost` / `SystemTrayClock`）：
- n2 `this:SystemTrayClock`（Content n4）；n1 `this:SystemTrayClockOverlayHost`（Content n3 → ShrinkAndHoldAnimation "SystemTrayClockHost"）
- n4 **Name="Root", Layout=`HorizontalFlow`, Alignment=[3,1]**, Children=[n5]
- n5 Name="RotateRoot" → n6 **`SystemTrayClockText`**（CenterPointPercent [0.5,0.5,0.0], TrayHelper=?sym#26）
- n7 `Clock` 对象；n8 SystemTrayDynamic
- 其余 24 个是动画：ClockMoveAnimation/ClockTransportAnimation/ClockFadeIn/ClockAppear/ClockDisappear/
  ClockRainDownAnimation×4 角度 / ClockRainUpAnimation×4 角度（`DisplayAwareStyle`，Source=?static.SystemTrayClockRain*）；
  动画数值可读：ClockFadeIn Keyframe `Time 0.0→0.5→0.8`（Value 0→0→1）、ClockAppear 0→0.001(值1)、ClockDisappear 0→0.001(值0)、
  ClockTransport 0→1（Value 0→1, Interpolation [3,100.0]）。
- n33–n36：`UpdateCanBeExpandedLater` 的 Options = `["Rain","Rain90","Rain180","Rain270","Fade","None"]`（6 种时钟动画样式），
  ClockShow/HideAnimation 的 Options 以这些为 key（block-sweep，key 是错位名，但 value 节点 id 是真的）。
- n38 SystemTraySlider；n37 SizeAnimation。

`SYSTEMTRAYCLOCKTEXT`（classGroups: `SystemTrayClockText` / `AccessibleSystemTrayClockText`）：
- n1 this → n4 `Name="Text"`，**`Font=?static.ClockFont`**，`CenterPointPercent=[0.5,0.5,0.0]`，**`BoundsType=7`**
- n3 `NocenterPanel`，n5 `Clock`。
→ 时钟**没有直接的字号**（FontSize 没在这棵树里；`?static.ClockFont` 是未解符号）。
`CLOCK`（uib_14）：2 个节点（this:Clock → InMiniMode Enabled=false）——图元/迷你模式开关。

## 3. 状态图标（SYSTEMTRAYICON uib_73）

classGroups：`SystemTrayIcon`(49) + `AccessibleSystemTrayIcon`。
- n1 this → Content n40 **Name="Root", CenterPointPercent=[0.5,0.5,0.0]**, Children=[n41,n42,n43,n44]
- n41 `Text`: **BoundsType=7, Alignment=[2,2]**
- n42 `GraphicOverlay` / n43 `Graphic` / n44 `GraphicUnderlay`（**Alpha=0.5**）：都设
  **`MinimumSize=?static.SystemTray_IconSize`, `MaximumSize=?static.SystemTray_IconSize`**（3 处 ×6，含 n40? 无）
  还有 `StretchingPolicy=2, SizingPolicy=1`, Effect=n6(ColorEffect)
- 动画：SystemTrayIconOozeDown/Up、FadeShow/FadeHide、SnapShow/SnapHide、Slither（0→0.3 s，Value 0→1，Interpolation [3,100.0]）、
  RainDown/RainUp（`?static.SystemTrayIconRainDown/Up`）；`UpdateCanBeExpandedLater` Options `["Slither","Rain","Ooze","Snap","Fade"]`；
  `InMiniMode` Interval 500。
→ 图标盒 **宽高 = `?static.SystemTray_IconSize`**（未解，不能给数值）；n40 中心点 [0.5,0.5,0]。

## 4. STATUSTRAY（uib_46）/ STATUSTRAYITEM（uib_47）—— 另一套「状态托盘」

`STATUSTRAY`（classGroups: `StatusTray`, 4 节点）：
- n1 this → Content n2：**`Padding=[4.0,0.0,4.0,0.0]`，`ChildAlignment=[2,4]`**，Children=[n3]
- n3 `CollapseMenus` ContentName=#InlineContent0.0
- n4 `StatusTrayItem`（AutomationId=?get, StatusTrayItemViewModel=?sym#1）

`STATUSTRAYITEM`（classGroups: `StatusTrayItem`(14) + `AccessibleStatusTrayItem`(2)）：
- n1 this → Content n8：**Name="Background", MinimumSize=[32.0,0.0], MaximumSize=[32.0,0.0]**（固定 32 宽！）
  children [n9 `HighContrastBorder` AlphaAnimation, n10 `Icon` **Alignment=[2,2]**]
- n14 `Clicker`：CommandScrollQuactionIntoView（**HandlerStage=6, ClickType=105**）
- 其它：RawMoveAnimation ×6（Source/TintColor）、navBarHeight。
→ 这是 **32 px 宽**的「小状态项」（`Padding [4,0,4,0]`、`ChildAlignment [2,4]`、图标 `Alignment [2,2]`），
看起来是 status-tray 小图标（非系统托盘那条主栏）——和 SYSTEMTRAY 是两套 API。

## 5. 其余（少用但列出）

| 树 | classGroups | 关键 |
|---|---|---|
| SYSTEMTRAYCOMPONENT (uib_70) | SystemTrayComponent | 1 节点空壳 |
| SYSTEMTRAYDYNAMIC (uib_76) | SystemTrayDynamic(12) | 12 节点：Handlebar×2、ApplicationBarUIAProxy×9、navBarHeight |
| SYSTEMTRAYHELPER (uib_78) | SystemTrayHelper(33) | 全是 `totalSystemTrayHeight`/`NocenterPanel`/`ApplicationBar`/`navBarHeight`/`HandlebarNormalLeftEdge` 等占位（33 个空 props） |
| SYSTEMTRAYBACKGROUND (uib_77) | SystemTrayBackgroundOverlayHost / SystemTrayBackground | n3 MainClip(Orientation=1)→n4 HorizontalClip(Orientation=0)→n5 SystemTrayHost；n7 Background Layout=Form |
| SYSTEMTRAYOVERLAYHOST (uib_71) | SystemTrayOverlayInfo(13) | BackgroundClip→HorizontalClip→SystemTrayHost；RawClipGoingAwayAnimation（0→1s）|
| SYSTEMTRAYMOUSEINVOKEOVERLAY (uib_79) | …Info / …Host(5) | `MouseEdgeGestureSource` EnableTopEdge=true, TopEdgeGestureCommand=?sym#3 |
| SYSTEMTRAYSLIDER (uib_80) | SystemTraySlider(3) | 2× SizeAnimation |
| SYSTEMTRAYSTATICRESOURCES (uib_81) | StaticResources(103) | 见下 |

**SYSTEMTRAYSTATICRESOURCES 里唯一的**数值**文字**：n2/n3/n4 三个 FontStyle 节点
`FontSize=9.75` / `7.5` / `9.0`（FontName=?static.FontFaceNormal）—— 字型（类名因 block-sweep 乱码，按 props 认；
它们应是 3 个 TextStyle：9.75 / 7.5 / 9.0 pt）。其余全是动画（Rain/SlideIn/SlideOut/BatteryMove/SystemTrayIconMove…）。
**没有**时钟字号的直接数（Clock 文本用 `?static.ClockFont`）。

## 6. 能读到的数值（observed）汇总

| 值 | 位置（树节点） |
|---|---|
| `Alignment=[4,1]` | SYSTEMTRAY n4 (Root) |
| `Alignment=[3,1]` | SYSTEMTRAYCLOCK n4 (Root) |
| `Alignment=[2,2]` | SYSTEMTRAYICON n41 (Text)、STATUSTRAYITEM n10 (Icon) |
| `ChildAlignment=[2,4]` | STATUSTRAY n2 |
| `Padding=[4.0,0.0,4.0,0.0]` | STATUSTRAY n2 |
| `MinimumSize=MaximumSize=[32.0,0.0]` | STATUSTRAYITEM n8 (Background) |
| `CenterPointPercent=[0.5,0.5,0.0]` | SYSTEMTRAYCLOCK n6、SYSTEMTRAYCLOCKTEXT n4、SYSTEMTRAYICON n40 |
| `Alpha=0.5` | SYSTEMTRAYICON n44 (GraphicUnderlay) |
| `BoundsType=7` | SYSTEMTRAYCLOCKTEXT n4、SYSTEMTRAYICON n41 |
| `FontSize=9.75 / 7.5 / 9.0` | SYSTEMTRAYSTATICRESOURCES n2/n3/n4 |
| `Orientation=0` (×2) | SYSTEMTRAY n18/n19 (HandlebarQuickTopEdge) |
| Layout 字符串 | `Dock` (n8,n9,n13)、`VerticalFlow` (n7)、`HorizontalFlow` (SYSTEMTRAYCLOCK n4)、`Stack` (n14)、`Form` (BACKGROUND n7) |
| LayoutInput | `Client` (n9)、`Left` (n10,n14)、`Right` (n11,n15) |
| ClickType | 8/1 (n25/n26)、105 (STATUSTRAYITEM n14) |

## 7. 未解 / unknown（不能编）

- 所有 `?static.*`：**`SystemTray_IconSize`（图标盒，6 处）**、`SystemTray_IconRepeaterSpacing` /
  `…SpacingExtended`、`SystemTray_LeftStackIconRepeaterExtendedMargins`、`SystemTray_RATMinimumSize`、
  `SystemTray_IconRightExtendedMinimumSize/MaximumSize`、**`ClockFont`**、`FontFaceNormal`、`ThresholdBorderAccentUri`。
- `?sym#N`：Model/ListModel/FrameState/Index/TrayHelper/ViewProperties 等（VM 没解 symbol 块）。
- **绝对像素坐标 / 字号 24,58/28px 这类在 UIB 里没有**：树只给 Layout/Alignment/Padding/CenterPointPercent，
  绝对位置是 native 布局计算的。Lead 拍的「时钟 24,58 / 28px、电池 W-90,40,44,22」**在这 15 棵里找不到对应数**
  → 仍算 unknown，但布局骨架（ClockPanel/SystemTrayStacks 左右栈/4 个 SystemTrayIcon）能对上。
- 「4 条信号 / 电池」的具体图标语义：`SystemTrayIcon` 是通用模板，无 per-icon 名字（Model=?sym#40/ListModel=?sym#36）。
- clock 的 `ClockFont` 未解 → 字号未知（同文件的 9.75/7.5/9.0 只能算候选，不能直接认给时钟）。
