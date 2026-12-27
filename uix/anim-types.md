# UIX `Animations` 的 `Type` 枚举（2026-12-25，inferred）

来源：`uix/trees/*.json` 里所有带 `Type`+`Keyframes` 的动画节点（`Animations` 类，共 353 个），按 Type 分组后**按名字语义归纳**。

| Type | 语义（inferred） | 节点数 | 代表名字 |
|---:|---|---:|---|
| 1 | Show / Enter | 98 | AnimDuration, SlideLeftFadeIn, ApplicationsListGroupHeader, ShowAnimation, ComponentShow |
| 2 | Hide / Exit | 80 | AnimDuration, SlideRightFadeOut, HideAnimation, ApplicationMenuHide, ApplicationBarHide |
| 3 | Move | 60 | AnimDuration, LockPaneMove, ScrollMove, RawMoveAnimation, Grow |
| 4 | Size | 11 | SizeAnimation, RawSizeAnimation, ApplicationBarSize, AnimDuration, Size |
| 5 | Move+Size | 8 | MoveSizeWithMe, SipShow, SipHide, RecentlyAddedMoveSize, SlowExternalMove |
| 6 | Scale/Zoom | 9 | ProgressDeterminateAnimation, ScaleAnimation, SetViewScaleAnimation, PulseScaleAnimation, RearrangeScalePop |
| 7 | Rotate | 7 | ItemRotate, TiltDownAnimation, TiltUpAnimation, SystemTrayIconRotate, ApplicationBarItemRotate |
| 8 | Alpha | 15 | RawAlphaAnimation, ApplicationBarAlpha, RootFade, PivotHeaderAlpha, ScrollIndicatorAlpha |
| 11 | ModeChange Show | 18 | ModeChangeShow, BackgroundCrossFadeShow, ApplicationsListGroupHeader, IconChangeShow, UpdatingShow |
| 12 | ModeChange Hide | 17 | ModeChangeHide, BackgroundCrossFadeHide, ApplicationsListGroupHeader, IconChangeHide, UpdatingHide |
| 13 | Item Added | 2 | PivotHeaderAdded, SessionAdd |
| 14 | Item Removed | 1 | SessionRemove |
| 15 | Idle / Loop | 25 | ApplicationsListGroupHeader, IconIdle, ProviderIdle, NotPlayingIconIdle, NotPlayingProviderIconIdle |

依据举例：
- Type 1：`TurnstileForwardIn`/`FadeIn`/`SlideUpFadeIn`/`ComponentShow`/`ApplicationMenuShow`/`ScrollIndicatorShow` → 入场
- Type 2：`TurnstileForwardOut`/`FadeOut`/`ApplicationMenuHide`/`LockContentHide` → 出场
- Type 3：`ScrollMove`/`RawMoveAnimation`/`LockPaneMove`/`MoveUpAnimation` → 位移
- Type 4：`SizeAnimation`/`RawSizeAnimation`/`ApplicationBarSize`/`ToastSize` → 改尺寸
- Type 5：`MoveSizeWithMe`/`SipShow`/`RecentlyAddedMoveSize` → 边移边缩
- Type 6：`ScaleAnimation`/`RearrangeZoomIn`/`PulseScaleAnimation` → 缩放
- Type 7：`ItemRotate`/`TiltDownAnimation`/`ChangeSizeArrowRotate` → 旋转
- Type 8：`RawAlphaAnimation`/`PivotHeaderAlpha`/`RearrangeAlpha` → 透明度
- Type 11/12：`ModeChangeShow`/`ModeChangeHide`、`BackgroundCrossFadeShow/Hide`、`IconChangeShow/Hide` → 模式切换交叉淡入/淡出
- Type 13/14：`PivotHeaderAdded`/`SessionAdd`、`SessionRemove` → 列表项增/删
- Type 15：`IconIdle`/`ProviderIdle`/`CaretBlink`/`BackgroundVerticalParallaxIdleAnimation` → 循环待机动画（带 `Loop` 字段）

`Color`/`Rotation` 关键帧值：`Value` 是 `[x,y,z,angle,0]` 五元组（`TurnstileForwardIn` n236 `[0,1,0,-1.3962634,0]`）
= 绕 Y 轴转角（弧度）。`Interpolation: [3, 150]` 的 type 3 推测是 ease-out、第二个数是时长(ms)。

未证：枚举的**官方名字**（这个 enum 的符号名没在 `uixmobile.dll` 里找到）；以上是按节点名语义推的（inferred）。


## 27 日 17:55：`Interpolation` 在 200 棵树里的**全部取值分布**（528 个节点）

| 值 | 次数 | 猜测 |
|---|---:|---|
| (3, 150.0) | 147 | type 3 + 参数 150 |
| (1, 10.0) | 73 | |
| (2, 150.0) | 42 | |
| **(7, 0.1, 0.9, 0.2, 1.0)** | 37 | **cubic bezier 4 控制点** |
| (8, 10.0, 0.5) | 35 | type, dur, param |
| (3, 10.0) | 29 | |
| (2, 10.0) | 28 | |
| (3, 100.0) | 27 | |
| (3, 50.0) | 12 | |
| (7, 0.17, 0.17, 0.0, 1.0) | 8 | |
| (0,) | 6 | 单元素（无参） |
| (9, 10.0, 0.5) | 4 | |
| (7, …) 其它 | 数十 | 4 个 float 各不相同 |

- 结构：`[type, ...]`；type∈{0,1,2,3,7,8,9}；type 7 = 4 个浮点（像 cubic-bezier），type 8/9 = 3 元素
- 例：`PANORAMA n131 ListItemHideAnimation {Time:0, RelativeTo:1, Interpolation:[3,300.0]}`
- ⇒ 第二个数像「时长(ms)」（10/50/100/150/300）或者贝塞尔参数；语义仍 unknown

## 27 日 18:25：uixn.dll 里的 **Interpolation 类型名表**（15 个）

`uixn.dll` @0x1840e0 一带有 UIX 类型名串池，里面连续出现 15 个 `*Interpolation` 名字（按出现顺序）：

```
AnimationInterpolation, WeightedInterpolation, LinearInterpolation, LogarithmicInterpolation,
ExponentialInterpolation, SineInterpolation, SCurveInterpolation, BezierInterpolation,
CosineInterpolation, EaseInterpolation, CubicBezierInterpolation, EaseOutInterpolation,
EaseInInterpolation, ElasticInterpolation, BounceInterpolation
```

- 另外有小写串 `bezier` / `cubicbezier` / `easein` / `easeout`（在 0x17xxx 一带，像给字符串解析用的）
- 与树里 Interpolation 的 type 值集合 {0,1,2,3,7,8,9} 对得上「子集」；若按这个顺序当枚举序：
  7=BezierInterpolation（4 个 float = bezier 控制点 ✓）、9=EaseInterpolation（带 0.5 参数）、
  8=CosineInterpolation…（顺序是猜，**未验证**，别当定论）
- 下一步可验证方向：找 `EasingMode`（EaseIn/EaseOut/EaseInOut）与这 15 个值的关联表
