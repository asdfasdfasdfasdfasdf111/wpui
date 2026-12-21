# 动画证据账（2026-12-22）

## observed（逆向数据里有）

- `uix/trees/ANIMATIONS.json`：动画库 118 条 `Animations` 定义（Name / Type / Keyframes）。
  - `TurnstileForwardIn` n235：`CenterPointPercent=[-0.1,0,100]`, `Type=1`,
    Keyframes n236 `{Time:0.0, Value:[0,1,0,-1.3962634,0], Interpolation:[3,150]}`,
    n237 `{Time:0.3, Value:[0,1,0,0,0]}`（角度 -1.3962634 rad → 0），
    n238 `{Time:0.0, Value:0.0}`、n239 `{Time:0.01, Value:1.0}`（透明度 0→1）
  - `TurnstileForwardOut` n229、`TurnstileBackwardIn` n246、`TurnstileBackwardOut` n240 同族
  - `TurnstileLayerIn` n251 / `TurnstileLayerOut` n254（LayerScope n51）
  - `TurnstileFeatherForwardIn` n267：`Delay: 0.032999999821186066`（逐项错峰）
  - 其余：`FadeIn` n159（0→0.35s，0→1）、`SlideUpFadeIn` n165、`FadeOut` n162 等
- `uix/trees/MAIN.json` n12：`Default "Start"` → `Animations: ["?static.TurnstileLayerIn", "?static.TurnstileLayerOut"]`
- `uix/trees/STARTPAGE.json`：n23 `TileGrid` → `?static.PageContentNavigateAway`；n99 `PressBackground` → `?static.AppListHintNavigateTo`
- `uix/trees/STYLES.json` n118 `PageContentNavigateAway`（Type 2）、n57 `AppListHintNavigateTo`（Type 1）
- XAML 侧（388 页）：`Storyboard` 653、`VisualState` 1203、`DoubleAnimation` 408、
  `DoubleAnimationUsingKeyFrames` 148、`ObjectAnimationUsingKeyFrames` 1107、
  `DiscreteObjectKeyFrame` 1113、`SplineDoubleKeyFrame` 252、`QuadraticEase` 133、
  `VisualTransition` 79、主题过渡（Entrance/AddDelete/Reorder/Content/FadeIn/Out/PointerDown/Up）

## inferred（用逆向数据推的，已标）

- **开始屏入场 = TurnstileForwardIn + TurnstileFeatherForwardIn 的 0.033s 错峰**：
  - 依据：MAIN "Start" 引用 TurnstileLayerIn/Out；ANIMATIONS 有 TurnstileForwardIn 的关键帧；
    TurnstileFeatherForwardIn 的 Delay=0.033s 是逐项错峰值。
  - **未证**：StartPage 的 tile 具体用 ForwardIn 还是 BackwardIn、错峰方向（从上到下/从左到右）
    没有直接数据 → 这里按「索引顺序、0.033s」做。
- 角度 → 水平缩放：`scaleX = cos(angle)`（2D 近似 3D turnstile 的绕 Y 轴旋转）。
- 缓动：`Interpolation: [3, 150]` → 按 ease-out 处理（未解出 type 3 的精确曲线）。

## unknown

- `?static.PageContentNavigateAway` / `?static.AppListHintNavigateTo` 的具体动画参数（Options 里的
  嵌套动画未展开）
- `Interpolation` type 1/2/3 的精确缓动曲线
- UIX 动画 `Type`（1/2/4/7/8/11/15…）的语义（需从 uixn.dll / uixmobile 的动画运行时解）
- XAML 侧 `VisualState` 的初始状态选择（Normal 等）与 `VisualTransition` 的触发
- 逐帧时间：WP 的动画帧率/时钟（UIX `TimeScale` / `TimeSourcePolicy` 字段）

## 已实现

- `native/main.c`：`draw_start()` 支持 turnstile（水平缩放 + 透明 + 逐项 0.033s 延迟），
  时间由 `WPUI_T` 环境变量给定（离线逐帧渲染）；`scene_anim.json` 带 `anim` 参数。
- 产物：`native/wpui_anim_turnstile.gif`（16 帧）、`native/wpui_anim_turnstile_strip.png`（6 关键帧）
- 未接：SDL 实时时钟循环（当前 `WPUI_T` 由外部给；交互模式还没跑时间轴）
