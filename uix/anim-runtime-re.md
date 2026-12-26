# UIX 动画运行时：uixn.dll 里的 `Interpolation` 枚举（2026-12-25 22:50）

目标：`ANIMATIONS.json` 里 `Interpolation=[3,150.0]` 的 `3` 到底是什么曲线（别再猜 ease-out）。
REA 的二进制 provider 都没装（Ghidra 未配置 / Hopper 不存在 / IDA 未配），所以走**原始 PE 解析 + capstone**
（本机有 `capstone 5.0.7`、NDK 的 `llvm-objdump`）。
样本：`/tmp/wpui-re/uixn.dll`（从 `/Volumes/MainOS/Windows/System32/` 拷出；PE32 ARMv7 Thumb，imagebase 0x10000000）。

## 已定位（observed）

- `.text` RVA 0x1000..0x135206，`.rdata` 0x136000，`.data` 0x1c7000，`.pdata` 0x1cc000（ARM unwind）
- **枚举成员名表**在 `.rdata` file 0x1840e0（VA 0x101858e0）起，顺序：
  `AnimationInterpolation, WeightedInterpolation, LinearInterpolation, LogarithmicInterpolation,
   ExponentialInterpolation, SineInterpolation, SCurveInterpolation, BezierInterpolation, CosineInterpolation,
   EaseInterpolation, CubicBezierInterpolation, EaseOutInterpolation, EaseInInterpolation,
   ElasticInterpolation, BounceInterpolation`
  （中间夹着 `BinaryOperation`/`QuaternaryOperation` 之类别的类型名）
- **每个成员名在文件里只有 1 处指针引用** → 15 条元数据记录：
  | 成员 | 记录 file offset | 记录的 +4 字段 |
  |---|---|---:|
  | AnimationInterpolation | 0x144480 | 0x133 |
  | WeightedInterpolation | 0x142ef0 | 0x360 |
  | LinearInterpolation | 0x143754 | 0x228 |
  | LogarithmicInterpolation | 0x143718 | 0x35c |
  | ExponentialInterpolation | 0x1439f4 | 0x230463 |
  | SineInterpolation | 0x143294 | 0x2504a2 |
  | SCurveInterpolation | 0x14342c | 0x5a2 |
  | BezierInterpolation | 0x144194 | 0x24049f |
  | CosineInterpolation | 0x143ed0 | 0x230457 |
  | EaseInterpolation | 0x143c4c | 0x8605a8 |
  | CubicBezierInterpolation | 0x143eb4 | 0x337 |
  | EaseOutInterpolation | 0x143cc8 | 0x23045e |
  | EaseInInterpolation | 0x143d04 | 0x23045b |
  | ElasticInterpolation | 0x143ad0 | 0x503d7 |
  | BounceInterpolation | 0x144118 | 0x347 |
  → 记录**不按名字顺序排**，`+4` 字段也不是 0..14 的小整数 ⇒ **还不能从元数据直接读枚举数值**。
- **属性名字表**（markup 名 → 属性 id）：`Interpolation` 的 id 是 **0x3007f**、`RelativeTo` = 0x300ad、`Time` = 0x300c7
  （条目在 file 0x16ff00 起：`(name_ptr, id)` 对；`Interpolation` 还有第二处指针 0x180ba4，是另一个表）

## 还没解（下一步）

1. 15 个 `*Interpolation` 的**枚举数值 ↔ 名字**：需要找到求值那一侧（多半是 .text 里
   「按枚举 switch / 函数指针表」的地方）。候选：`.rdata` 里有 66 段长度 ≥10 的函数指针数组
   （0x134e58 162 项、0x13510c 413 项、0x1471a4 3137 项…）——还没认出哪个是插值表。
2. `[3,150.0]` 的第二个数（150）是「缓动作用时长(ms)」还是「曲线参数」——同样要看求值函数。
3. 验证手段：capstone 反汇编对应函数，看公式（如 log/exp/bezier/elastic 的系数）。

在没解出之前：渲染器里的缓动函数**保持标 unknown**（现在是二次 ease-out，不是数据来的）。

## 补充（22:55）

- uixn.dll 的导入表里有 `msvcrt.dll` 的数学函数：`acos asin atan atan2 ceil cos cosh exp floor fmod log log10 pow sin sinh tan tanh`
  → IAT：log 0x10136564、log10 0x10136568、exp 0x10136554、pow 0x1013657c、sin 0x10136580、cos 0x1013654c、ceil 0x10136548、floor 0x10136558
- 但**没找到**对它们的直接引用：文件里没有指向这些 IAT 槽的字面量，也不符合 Thumb-2 `movw` 立即数编码；
  线性 capstone 反汇编 .text（0x400 起）只解出 607 条就断了（Thumb 里混着数据）
  → 下一步要先按 `.pdata`（RVA 0x1cc000，ARM unwind）恢复函数边界，再逐函数反汇编找 `log/exp` 的调用点，
  才能定位插值求值函数。
- 工具：`capstone 5.0.7`（python）、NDK 的 `llvm-objdump` 都在本机；样本 `/tmp/wpui-re/uix*.dll`（每次从镜像重拷）。

## 23:05：函数边界（.pdata）已能用，但还没找到插值求值函数

- `.pdata`（file 0x1c5200，14 236 条 8 字节 `{BeginAddress, UnwindData}`）→ 函数表（BeginAddress 低位 = Thumb 位）
- 扫描：对每个 ≤4KB 的函数用 capstone 逐条反汇编（`skipdata=True` 抗数据），找「switch 到 0xe 且有浮点」的函数
  → **只有 1 个候选** `0x10100730`，反汇编一看是**属性 getter 派发**（cmp r3,#0x3f/#0x79/#0x7a/#0x8e/#0x98/#0xa0/#0xc7/#0xc8/#0xe9/#0xea），
  不是插值。⇒ 插值枚举很可能不是 if/switch 链，而是**函数指针表**或虚函数（vtable）
- 已知可用的抓手：
  - `Interpolation` 属性 id = **0x3007f**（name→id 表 0x16ff00 起）
  - 15 个 `*Interpolation` 名字各有一条元数据记录（`+4` 字段：0x133 / 0x360 / 0x228 / 0x35c / 0x230463 / 0x2504a2 /
    0x5a2 / 0x24049f / 0x230457 / 0x8605a8 / 0x337 / 0x23045e / 0x23045b / 0x503d7 / 0x347）——不是 0..14
  - `.rdata` 里 66 段长度≥10 的函数指针数组（候选 vtable）
- 下一步：找引用 `0x3007f` 的代码（keyframe 解析，会调 `Interpolation` 的 setter）→ setter 存哪 → 求值处。
  或者用 `0x3007f` 反查「属性 id → 处理函数」那张表。

## 00:40：又试了两条，也不通

- **vtable 表扫描**（.rdata 里 12–20 项的指针表 → 目标函数小且成簇）：21 张里只有 3 张成簇
  （0x171960 / 0x171ce0 / 0x171ea0），逐条反汇编看都是**属性访问器 thunk vtable**
  （`ldr r1,[pc,#..] / bl 0x10078450` 取属性、`vstr s0,[r5,#0x48]` 写字段），不是插值公式
- **拿属性 id 低 16 位当索引试**（`Interpolation` id 0x3007f → 假设 idx=0x7f）：扫 Thumb `cmp rN,#0x7f`
  的编码（0x287F..0x2F7F 共 8 种 halfword）→ 13 处命中，逐处还原函数上下文：12 处是数据/别的比较
  （`ldrb r7,[r7,#0x1e]` 之类），1 处是真的 `cmp r6,#0x7f` 但上下文是 `tst.w r5,#0x1c0` 的位标志判断，无关
  ⇒ **0x3007f 应该是个 hash/id，不是 (kind<<16|index)**
- 还未试的方向：从「关键帧时间线求值」那头找（`Time` id 0x300c7 / `RelativeTo` id 0x300ad / `Value`）；
  或把 `.text` 里真正调用 math IAT 的间接调用点找出来（现在还没找到它们怎么被调用的）

## 26 日 15:40：复核 math IAT 的引用方式（仍是死路）

- 重新解析 uixn.dll 的 import 表：msvcrt.dll 57 个导入里确认
  `acos 0x10136538 asin … atan2 0x10136544 ceil 0x10136548 cos 0x1013654c cosh … exp 0x10136554
   floor 0x10136558 log 0x10136564 log10 0x10136568 pow 0x1013657c sin 0x10136580 sinh 0x10136584`
- 把**整个** uixn.dll 里这些地址的 4 字节字面量搜了一遍：**每个都是 0 次**
  → 代码不是把 IAT 槽地址当字面量来用的（也许通过重定位/运行时算，或调的是别的封装）
- 结论：按 IAT 找 `sin/cos/…` 的调用点这条路又断了；uixn.dll 的插值求值器还没定位到
