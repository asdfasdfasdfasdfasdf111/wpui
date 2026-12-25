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

---

## XAML 动画运行时（2026-12-24）

### observed
- 388 个 XAML 里 **119 个文件含 `VisualState`**（共 1192 个 `VisualState`）；
  `Storyboard` 653、`DoubleAnimation` 408、`DoubleAnimationUsingKeyFrames` 148、
  `ObjectAnimationUsingKeyFrames` 1107、`DiscreteObjectKeyFrame` 1113、`SplineDoubleKeyFrame` 252、
  `QuadraticEase` 133、`VisualTransition` 79、主题过渡（Entrance/AddDelete/Reorder/Content/FadeIn/Out/PointerDown/Up）
- `SearchBoxAnimationControl.xaml` `PageStates`：
  - `Enabled`：`SearchBoxGrid` opacity 1→0（0.2s）、`AnimationGrid` opacity 0→1（0.2s）、
    `MarqueeTextBlock` opacity 0→1（0.3s）、`MarqueeTextTransform` X、`TextRevealTransform` X
  - `Marquee` / `Reset`：同组另一套
- `SettingsPage.xaml` `CommonStates`：`PointerOver`（PointerOverBorder opacity 0→0.5 等）
- `HeroCarouselControl.xaml` `CommonStates`：`PointerOver`/`Pressed` → `Root` fill 换 ThemeResource 刷子
- `WelcomeView.xaml`：`Begin` → `WelcomeBackSplash` opacity →0；`End` → `HeresHowYouLookContainer` opacity →1

### 实现（`native/xaml_scene.py` + `native/main.c`）
- `xaml_scene.py`：
  - 每个 op 带 `name`（最近的 `x:Name` 祖先）
  - `collect_states()` 抓 `VisualStateGroup`（含 `VisualStateGroup.States` 属性元素）→ `VisualState` → `Storyboard`
  - `parse_anim()`：`DoubleAnimation`（From/To/Duration/EasingFunction）、
    `DoubleAnimationUsingKeyFrames` / `ObjectAnimationUsingKeyFrames`（KeyTime/Value/KeySpline）、`ColorAnimation`
    → `{target, prop, keys:[[t,v]], ease, easeMode}`
  - `TargetProperty` → 归一化：`opacity / dx / dy / sx / sy / w / h / color / fill / stroke / vis / margin`
  - `--state Group=State --t 秒`：`apply_state()` 求值并写回 ops（`alpha` / 位移 / 颜色 / `hidden`）
  - `_anim_color()`：动画里的 `{ThemeResource X}` 用 `uix/theme_resources.json` 解析
  - `_ease_apply()`：Quadratic/Cubic/Sine EaseIn/EaseOut/EaseInOut
- `native/main.c`：ops 支持 `alpha`（rect 混合、img `SDL_SetTextureAlphaMod`、文本 `g_alpha` 逐字形）与 `hidden`

### 实测
- `SearchBoxAnimationControl --state PageStates=Enabled`：
  t=0 → `SearchBoxGrid alpha 1.0`、`MarqueeTextBlock alpha 0.0`；
  t=0.1 → `SearchBoxGrid 0.0`、`AnimationGrid 1.0`、`MarqueeTextBlock 0.333`；
  t=0.3 → `MarqueeTextBlock 1.0`。轨道求值正确。
- `SettingsPage --state CommonStates=PointerOver`：**applied 0** —— 目标名（PointerOverBorder 等）
  在 ListViewItem 控件模板里，我们的布局引擎还没展开系统控件模板 → ops 里没有这些名字。

### unknown / 限制
- **系统控件模板没展开**：`Button`/`ListViewItem`/`ToggleSwitch`/`CheckBox`/`RadioButton`/`Slider`/`TimePicker`/
  `SplitView`/`ContentPresenter` 等的模板在 `Windows.UI.Xaml.Resources.dll` 的 221 个 XBF 里（含 generic.xaml），
  还没接进 `xaml_scene.py` → 大多数动画目标匹配不到可见 op
- 文本多为 `{Binding}`（ViewModel 值），我们还没取 → 很多页渲染出来是空文本
- `VisualTransition`（状态间过渡）、主题过渡（`EntranceThemeTransition` 等）未实现
- 初始 `VisualState` 选择（Normal）未实现：现在只能 `--state` 手动指定
- 动画 `From` 省略时按当前值处理（已做）；`SplineDoubleKeyFrame` 的 KeySpline 未用（用默认 ease）

### 下一步
1. 从 `Windows.UI.Xaml.Resources.dll` 的 221 个 XBF 反出 **generic.xaml 控件模板**（Button/ListViewItem/ToggleSwitch…）
   → 接进 `xaml_scene.py` 的模板展开 → 动画目标才能匹配到可见元素
2. 取 `{Binding}` 的 ViewModel 值（至少把能静态确定的值接上）
3. `VisualTransition` + 主题过渡

---

## 系统控件模板（2026-12-24 第二轮）

### observed
- `Windows.UI.Xaml.Resources.dll` 的 221 个 PE 资源 XBF → 219 个可转 XAML，落在 `uix/xamlres/`（`index.json` 记 rva/size）
- 其中 **72 个控件类型**带 implicit `Style` + `ControlTemplate`：Button、ListViewItem、GridViewItem、ToggleSwitch、
  CheckBox、RadioButton、Slider、TimePicker、DatePicker、ComboBox、TextBox、AutoSuggestBox、
  HyperlinkButton、RepeatButton、ToggleButton、AppBarButton、ContentPresenter、SplitView、ScrollViewer…
- 同一控件有 3 套变体（`Phone*` 资源 / `ThemeResource` / `StaticResource`）→ 选 **ThemeResource** 那套（Win10 主题）；
  `uix/theme_resources.json`（197.xaml 的 Default 主题）里已有 700 条 brush/double/thickness 能对上
- 例：`014.xaml` Button：Background=`ButtonBackgroundThemeBrush`(#00FFFFFF)、Foreground=`ButtonForegroundThemeBrush`(#FFFFFFFF)、
  BorderThickness=`ButtonBorderThemeThickness`(2)、FontSize=`ControlContentThemeFontSize`(15)…
- `214.xaml` ToggleSwitch 模板里有 `OuterBorder` / `InnerBorder` / `SwitchCurtain` / `SwitchKnob` 等命名元素

### 实现（`native/xaml_scene.py`）
- `_theme_index()`：扫 `uix/xamlres/*.xaml` → 控件类型 → 文件（按 ThemeResource > StaticResource > Phone 排序）
- `theme_style_for(tag)`：取 implicit Style；`_THEME_TEMPLATE_TAGS` 白名单（只给真正的控件套模板，
  Page/UserControl/Grid/StackPanel/ScrollViewer/TextBlock/Image 不套，避免把页面根容器替换掉）
- `style_of()` 里在页面资源之后、系统样式之前接主题 Style → TemplateBinding 能解析到主题 Setter
- `ContentPresenter`：自身没内容时取 `tpl_el`（被模板化的元素）的内容
- 模板递归保护：`_tpl_stack` 防同类型模板自引用；`resolve_str` 防 TemplateBinding 递归

### 实测
- `QuietHoursPage`：9 → **35 ops**（ToggleSwitch 模板出来：OuterBorder/InnerBorder/SwitchCurtain/SwitchKnob + 文案）
- `SettingsPage`：41 → **123 ops**；`--state CommonStates=PointerOver` 从 applied 0 → **applied 2**
- `COOBEPage`：7 → 8 ops
- `CortanaWindow`：仍 **2 ops**（Chrome 的 ControlTemplate 在 `Chrome.xaml` 的 Style 里，没展开成功）

### unknown / 限制
- 模板里的 Grid 列宽/对齐/边距还没完全对（ToggleSwitch 的开关位置偏到右上、尺寸偏大）
- `CortanaWindow → local:Chrome` 的模板没展开（Chrome.xaml 是 ResourceDictionary，Style TargetType=local:Chrome）
- 模板里的 `VisualState` 动画（PointerOver/Pressed）现在能解析，但还没和 `--state` 的组名对上（SettingsPage 的
  PointerOver 是 ListViewItem 模板里的 CommonStates，同名组在不同模板里重复）
- 文本 Binding 仍未取值

---

## 自定义 UserControl 展开（2026-12-24 第三轮）

- `CortanaWindow.xaml` → `local:Chrome` 的 `Style TargetType="local:Chrome"` 模板其实**已经**展开了
  （Page → Grid → ChromeRoot → ChromeParentGrid → SplitViewControl / SticHost），之前只有 2 ops 是因为
  模板里的子控件（`GreetingsControl`、`SearchBoxControl`、`HomeburgerMenuControl`、`SpeechTextInputControl`…）
  是自定义 `UserControl`，没有展开
- 实现：`_custom_control_file(tag, ctx)` 按类型名找同目录 / `Views` / `Controls` / `UserControls` / `View`
  下的 `<Tag>.xaml`，用该文件的 root 展开（保留实例的 Width/Height/Margin/Alignment/Grid.*/Opacity）
- 实测：`CortanaWindow` 2 → **15 ops**（GreetingLine1/2、HeaderTextBlock、ContentDimmer、SearchTextBox、
  SpeechButton、STICGrid、SearchBoxGrid、AnimationGrid…）
- 渲染出来仍偏黑：文案全是 `{Binding}`（空），背景 `#FF000000`；`GreetingLine` 等文本还没值

## 仍未解决
- 文本 `{Binding}` 未取值（Cortana 页面大面积空文本）
- 模板里 Grid 列宽/对齐/边距还不准（ToggleSwitch 位置偏右上、尺寸偏大）
- 同名 `CommonStates` 组在多个模板里重复，`--state` 会命中多个
- Chrome 模板里的 `SpeechTextInputControl` 等仍是空壳（未展开或内容为空）

---

## 布局修正：显式尺寸 / Margin / 对齐（2026-12-24 17:00）

- **问题**：`layout()` 之前直接 `n.x,n.y,n.w,n.h = x,y,w,h`（父给的 slot），
  忽略节点自己的 `Width`/`Height`、`Margin` 和 `Horizontal/VerticalAlignment`；
  例：ToggleSwitch 模板里 `SwitchKnob Width=20.5` 被排成 173（=77*2.25），`OuterBorder Margin=3,4.5` 没缩进
- **改法**（WPF arrange 语义，`layout()` 顶部）：slot → 减 Margin 得 (sx,sy,sw,sh) →
  显式 Width/Height 覆盖 slot 尺寸 → 按 Horizontal/VerticalAlignment（Center/Right/Bottom）在 slot 内定位 →
  之后 `bx,by,bw,bh = n.x,n.y,n.w,n.h`，Padding/BorderThickness 照旧
- **实测**（QuietHoursPage）：
  - `SwitchKnob`：173x43 → **46x43**（20.5*2.25=46 ✓）
  - `OuterBorder`：880,0 173x43 → **886,10 160x22**（Margin 3,4.5 生效）
  - `InnerBorder`：892,16 148x11（不变 ✓）
  - 页 ops 数不变：QuietHoursPage 35、SettingsPage 123、CortanaWindow 15
- **仍未对**：ToggleSwitch 的 `SwitchKnobBounds` Grid（Height=36，只有 Auto 行）——Auto 行按内容量得 10 而不是 36，
  所以开关轨道高度偏小（WPF/UWP 的 Grid 在无 star 行、固定高时 Auto 行如何分配待确认）；
  `SwitchCurtain`（Rectangle，Width 64 无 Height）量得高 0

---

## Grid 隐式行修正（2026-12-24 17:30）

- **问题**：`measure()` / `layout()` 里 `rows = p.get('RowDefinitions') or [{'size': 'Auto'}]` —— 把「没有 RowDefinitions 的 Grid」
  当成单个 Auto 行；WPF 语义是**单个 `*` 行**（填满 Grid 的可用高度）
  - 例：ToggleSwitch 模板 `SwitchKnobBounds` Grid（`Height=36`，无 RowDefinitions）→ Auto 行按内容量得 10 → 轨道高度 10
- **改法**：默认行 `[{'size': '1*'}]`（列原本就是 `[{'size': '1*'}]`）
- **实测**（QuietHoursPage）：
  - `OuterBorder` 160x61（36*2.25=81，减 Margin 3,4.5 的 20 → 61 ✓）
  - `InnerBorder` 148x50、`SwitchCurtain` 144x38（之前高 0）、`SwitchKnob` 46x81
  - 渲染出来是正常的开关（紫色轨道 + 白色圆角滑块），位置在右上 ✓
  - 页 ops 数不变：QuietHoursPage 35、SettingsPage 123、CortanaWindow 15

---

## UIX `Animations` Type 枚举（2026-12-25，inferred）

按 `uix/trees/*.json` 里 353 个带 `Type`+`Keyframes` 的动画节点分组归纳（详见 `uix/anim-types.md`）：
1=Show/Enter、2=Hide/Exit、3=Move、4=Size、5=Move+Size、6=Scale、7=Rotate、8=Alpha、
11/12=ModeChange Show/Hide、13=Item Added、14=Item Removed、15=Idle/Loop。
（语义按名字推，官方 enum 名未在 `uixmobile.dll` 里找到 → inferred）

---

## 2026-12-25 22:40：turnstile 的 3D 翻转（把 2D 压扁换成数据里的旋转）

**observed**（`uix/trees/ANIMATIONS.json`）
- `n235 TurnstileForwardIn`：`Type=1`、`CenterPointPercent=[-0.1, 0.0, 100.0]`、`Keyframes=[n236..n239]`
- `n236`：`Time=0.0`，`Value=[0, 1, 0, -1.3962634801864624, 0]`，`Interpolation=[3, 150.0]`
  → **轴 = (0,1,0) 绕 Y 轴**，角度 -1.3962634 rad（-80°）
- `n237`：`Time=0.3`，`Value=[0, 1, 0, 0, 0]` → 0°
- `n238/n239`：`Time 0 → 0.01`，`Value 0 → 1` → 透明度 0→1，10ms
- `n267 TurnstileFeatherForwardIn`：`Delay=0.033` → 磁贴逐块错峰 33ms

**inferred**
- `CenterPointPercent[2] = 100` 当作**透视深度 = 100% 磁贴宽**（`D = it->w`）：
  `persp = D / (D + u·sinθ)`，`x = cx + u·cosθ·persp`（u = 距中轴的水平偏移）
  → 这就是为什么不只是 `scaleX=cosθ`：靠近的边会被放大、远的边缩小（透视）。
- `Interpolation=[3, 150.0]` 的 `3` 是缓动枚举。`uixn.dll` @0x1840e0..0x184248 有这组类型名：
  `AnimationInterpolation, WeightedInterpolation, LinearInterpolation, LogarithmicInterpolation,
   ExponentialInterpolation, SineInterpolation, SCurveInterpolation, BezierInterpolation,
   CosineInterpolation, EaseInterpolation, CubicBezierInterpolation, EaseOutInterpolation,
   EaseInInterpolation, ElasticInterpolation, BounceInterpolation`
  验证：**枚举 7 带 4 个参数 = Bezier**（`[7, 0.1, 0.9, 0.2, 1.0]`）→ 名字表顺序≈枚举顺序；
  于是 `3 = LogarithmicInterpolation`（inferred）。第二个数字（150/10/100/50/300）是这级缓动的作用时长（ms）。
  渲染器目前仍用二次 ease-out（数值不同、形状接近，**缓动函数记 unknown**）。

**实现**（`native/main.c blit_tile_rot`）：把预先渲染好的磁贴纹理沿竖直中轴按 θ 旋转，
用 24 条竖带（首尾相接 + SDL_RenderCopyF 浮点矩形）贴出透视后的四边形；带 1px 重叠消缝。

---

## 2026-12-25 22:50：**更正** —— 开始屏不是逐磁贴转，是整层切片翻转

用户指出：真实 Windows 的退场/入场是「从上面到下面慢慢地出来」。重新查数据：

- **observed** `uix/trees/MAIN.json` n12：`Name="Start"`（Default 页面）的
  `Animations: ["?static.TurnstileLayerIn", "?static.TurnstileLayerOut"]`
  → **开始屏用的是 Turnstile*Layer*In/Out**（layer 级），不是我之前用的 `TurnstileForwardIn`（磁贴级旋转）。
- **observed** `ANIMATIONS.json` n251 `TurnstileLayerIn` `Type=1, LayerScope=n51, Keyframes=[n252,n253]`
  （n252 Time 0 → 1.0；n253 Time 0.35 → 1.0）→ 时长 **0.35 s**；
  n254 `TurnstileLayerOut` `Type=2`，n256 Time **0.128 s**。
  （关键帧 Value 恒为 1.0，没有可用数值——所以参数要看同库的切片翻转定义）
- **observed** `ANIMATIONS.json` n273..n277 `ReaderboardTransitionIn`（同一套 slice 机制，`uixmobile.dll`
  有符号 `Slice/SliceCount/SliceHeight/TwistInTimeSingleSlice/TurnstileLayerIn`）：
  - n274 `Value=[1,0,0,-0.7853982,0]` → n275 `[1,0,0,0,0]` @0.35s ⇒ **绕 X 轴（1,0,0）−45° → 0**
  - n276/n277 `0 → 0.01 s`，`Value 0 → 1` ⇒ alpha 0→1 @10ms
  - n273 `CenterPointPercent=[0.0, 0.5, 0.0]` ⇒ 绕**条带的水平中线**转
- **inferred**
  - 切片数 = `shell/LayoutModification.xml` 的行数（Row 0..10 + 2 格高 = **12 行**）→ 12 条横切片
  - 逐片错峰 `0.033 s` 取 `n267 TurnstileFeatherForwardIn Delay`（同一个数）
  - 缓动仍是二次 ease-out（`Interpolation [3,150]` = Logarithmic，见上文）

**改法**（`native/main.c`）：`draw_start()` 恢复成「静态整帧」；动画挪到呈现阶段
`layer_flip()`：把 `frame_tex`（1080x1920 整帧）切成 12 条横带，逐带 `squash y = cos(angle)` +
"该带绕自己的水平中线"，带延迟 0.033s，alpha 0→1；`anim_t < 0.033*11+0.35 = 0.713 s` 期间走翻转，
之后整帧直出。之前的 `blit_tile_rot`（逐磁贴 Y 轴 3D 旋转 + 透视）删除。

---

## 2026-12-25 23:35：`TurnstileLayerOut`（退场）也接上了

- **observed** `ANIMATIONS.json` n254 `TurnstileLayerOut` (Type 2)、n256 `Time 0.128`；
  `ReaderboardTransitionOut` n279 `Value=[1,0,0,0,0]` → n280 `[1,0,0,1.5707964,0]`（**0 → +90°**，绕 X 轴）、
  n281..n283 alpha 1 → 0；逐片错峰沿用 n267 `Delay 0.033`（inferred）
- 行为：点磁贴时先播退场（`layer_flip_out`：12 条横带逐带 `cos(角)` 绕自身水平中线翻到 +90°、alpha→0，
  `0.033*11+0.128 = 0.49 s`），播完才切到 app 页（`leave_to` → `app_open`）。
- 验证：`WPUI_OUT=<秒>` 环境变量可直接给 headless 帧（`WPUI_OUT=0.02/0.06/0.12/0.20/0.40` 条带：从上往下逐片翻走）

---

## 2026-12-26 04:50：按压反馈 `TiltDown/TiltUp` 的原始数据（未实现）

- **observed** `ANIMATIONS.json` n631 `TiltDownAnimation` (Type 7)，关键帧 6 个（3 对）：
  `Time 0 → 0.05 → 0.051`（RelativeTo 1/1/3），最后一帧 `n637 Value=[0.0, 0.0, 25.0]`
- **observed** n638 `TiltUpAnimation` (Type 7)：`Time 0 → 0.30 → 0.5`，中间帧 `Interpolation: [3, 10.0]`，无 Value（回默认）
- `TILTHELPER.json` n3 `TurnstileFeatherMaximumDelay` 的 `Source` 指到 `?static.TiltDownAnimation`
  → 这套 tilt 就是开始屏按压/抬起时用的那对
- **unknown**：`Value=[0,0,25]` 的语义（Vector3 是 Rotation3D 的 x/y/z 角度？还是位移/缩放轴？）、
  Type 7 的 `RelativeTo` 语义（1 / 3 = 相对开头/结尾？）→ 没实现，避免拿「看着像」的角度
- 顺带：`CellPixelSize` 的实现（startgrid.md §5 说 UIB 里只有读、没写）
  只在 `ShellControls.dll` / `startmenu.dll` 里出现为字符串；`startmenu.dll`（1.75MB）
  里**没有它的指针引用**（名字是哈希/表查找）→ 像素格尺寸仍未解
