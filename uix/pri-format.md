# PRI (mrm_pri2) 结构笔记 — 2026-12-24 18:00

> **状态摘要（2026-12-27 09:00）**
> - 解析器：`uix/pri_names.py`（hnames 记录 + 自动求串池基址 + res_map2 统计）。17 个 PRI 里 **13 个自洽**
> - hnames 记录 = `u16 full_len, u16 首字符, u16 (标志|seg_len 低8位), u16 str_off, u16 id, u16 flag`；
>   `str_off` 指向「自己那段的串」（长度 = seg_len）；**id = str_off 排序名次**；`[def_hnamesx]` 头第 2 个数 == ids 数（多数文件）
> - res_map2: `0x30` = name_count(语义未定), `0x34` = entries 数，`0x84` 起 `name_count` 行 `(count, offset)` → entries（**按 name_idx 排**，行号 j ⇒ entries 的 name_idx = j+1）
> - dataitems 索引 = section 号 − 4；`[mrm_pridescex]` = 339 项 dataitem 候选顺序 `(3,199,4..342)`
> - Cortana: ~20 张 615 项语言表（zh=dataitems[3], en-US=dataitems[153]）→ 按 **name_idx** 对齐
> - **已解**: Getstarted（与 Calculator）`name_idx` = 本地化 id 列表**降序**下标（143−i / 122−i；子集 ids 7..16∪38..143）
> - **未解**: Cortana 的 `name_idx ↔ id`（21 个锚点在文末；按 id 单调 → 像「累计槽数」；十几种排序/累计假设都否掉了）
> - x:Uid-only 文本（71/97）填空 = 等这一条


来源：`uix/pri/zh/Microsoft.WindowsCalculator.Stub.pri`（最小样本 1920B）+ `uix/pri/Cortana.pri`（1.99MB）。

## 文件头（32 字节）
```
+0x00  8s  'mrm_pri2'
+0x08  u16 0, u16 1
+0x0c  u32 file size
+0x10  u32 section table offset (0x20)
+0x14  u32 data base            <-- 所有 section offset 都是相对它
+0x18  u16 section count
+0x1a  u16 0xffff
+0x1c  u32 0
```
section 表项 32 字节：`16s name` + `u32 a` + `u32 b` + `u32 offset(相对 data base)` + `u32 size`

例（Calculator Stub）：decn_info@0xc0(136)、pridescex@0x148(72)、hschemaex@0x190(928)、
res_map2@0x530(224)、dataitem@0x610(352)。

## dataitem（已解，`uix/pri.py`）
```
O+0x24 u16 count, +0x26 u16 flags
O+0x28 u32 data size
O+0x2c u16 0
O+0x2e? 实际 pair 起点：O+0x2c 起 count 个 (u16 offset, u16 length)（相对 data start）
data start = O + 0x2c + 4*count
```
（Calculator Stub：count=7，pair 起点 0x63c，data start 0x658 ✓）
item 可以是 UTF-8 或 UTF-16LE（同一 dataitem 里混着）。

## res_map2（`[mrm_res_map2_]`，部分解出）
```
+0x00 16s '[mrm_res_map2_]'
+0x10 u32 0, +0x14 u32 0, +0x18 u32 size, +0x1c u32 0
+0x20 u32 0
+0x24 u32 2
+0x28 u16 0, u16 7
+0x2c u16 1, u16 1
+0x30 u32 name_count          (Calc 7 / Cortana 932)
+0x34 u32 entry_count         (Calc 7 / Cortana 34865)
+0x38 u32 0, +0x3c u32 0
+0x40 7 * (u32 4, u32 i)      i=0..6   （Calc 与 Cortana 都是 7 个）
+0x78 u32 0                    (Calc 这里是 9)
+0x7c u32 name_count (Calc 7 / Cortana 932)
+0x80 u32 2
+0x84 name_count * (u16 a, u16 b)   Calc: (2,0)..(2,6)；Cortana: b=65,130,195,... 最后 (1,34863),(1,34864),(1,0)
+0x84+4*name_count: entry_count * 8 字节：
     (u16 name_idx, u16 data_idx, u32 flags)   Calc: (6,4,1),(5,4,0x401),(4,4,1),(3,4,1),(2,4,1),(1,4,1),(0,4,0)
     Cortana 开头: (0,4,1),(0,7,0x401),(0,10,0x301),(0,13,0x401),(0,16,0x401),(0,19,1),(0,22,1),(0,25,1)...
末尾 4 字节。
```
- Cortana: 0xf14 + 34865*8 + 4 = 0x450a0 = res_map2 size ✓（结构对得上）
- **未解**：`data_idx` 的语义。Calculator 里恒为 4（= 第 4 个 section = 唯一的 dataitem）；
  Cortana 里是 4,7,10,13,...（+3）。猜测是「dataitem 项 / 段」的索引，但还没验证到字符串。
- **已证**（Calculator）：dataitem 7 个字符串顺序 = 名字逆序：
  `0=转到应用商店(GoToStoreButton) 1=注意:…(FeatureDisclaimer?) 2=这需要一个数据连接。(DataConnectionPrompt)`
  `3=如果此应用无法下载…(AutoUpdateHelp) 4=Windows 计算器(AppDescription, UTF-8) 5=计算器(AppName) 6=计算器(AppStoreName)`
  与 entry 表 name_idx 6..0 对应（entry 位置 = 字符串序号）。

## x:Uid 与 `$` 文本
- XAML: `x:Uid="/Resources/QuietHoursPage_RightNow"` + `Header="$Right now"`
- `$`-前缀是 XBF 的资源引用标记；资源名 = x:Uid 最后一段（如 `QuietHoursPage_RightNow`）
- Cortana PRI 里名字池（hschema 区）有 `QuietHoursPage_RightNow` 等 932 个名字；值在 dataitem 区
  （如 `Right now` @0x581f4、`During quiet hours…` @0x58730、`Automatic rules` @0x58da4）
- 还差：把 res_map2 的 data_idx 解到具体 dataitem 项 → 就能给每个 x:Uid 拿到真字符串

## 18:30 追加：entries 与 dataitem 的关系

- 条目 `(u16 name_idx, u16 data_idx, u32 flags)`：
  - `data_idx` ∈ [4, 342] = **dataitem section 索引**（Cortana 共 343 个 section：0 decn / 1 pridescex / 2 hschema / 3 res_map2 / 4..342 = 339 个 dataitem）✓
  - `name_idx` ∈ [0, 614]（615 个不同值）；每个 name 的条目数不同（name 0 = 339 条、name 1 = 249 条…）
  - name 0 的 data_idx 是 4..342 的一个**排列**（4,7,10,… 后面 201,200,338,337,…）；name 1 是 249 个值的子集
- dataitem 块按语言分组：每语言 3 个 section（大字符串表 + 3 项的 [语言标签, 名字, 名字]）
  - block0 = zh-TW（498 项）、block3 = zh-CN（615 项）、block1/2 = 3 项（'zh-TW','Cortana','Cortana'）
  - zh-TW 与 zh-CN 的 **item 顺序一致**：item 8 = 'Right now' / '立即'；item 10 = 'Help' / '帮助'；item 4 = 'Cortana 可為您提供…' / 'Cortana 可以提供…'
- hschema 名字池是 **hash 顺序**（不是字母序）：`resources`, `JpnNamePronunciation_…`, `QuietHoursPage_RepeatThursdayCheckBox`, `QuietHoursPage_RightNow`, …
- **未解**：name_idx ↔ 名字池位置、以及 name 的条目顺序 ↔ dataitem 块内 item 序号（试过 item 序号 = name_idx 不成立；待继续）

## 19:00 打通：x:Uid 的 `$English` → zh-CN 文案

**关键发现**：`$` 前缀的值就是 **en-US 文案**（不是资源键）。所以不需要 name→item 的映射：
```
XAML: x:Uid="/Resources/QuietHoursPage_RightNowDescription"  Text="$During quiet hours, Cortana handles your calls and texts and turns off other notifications."
  → en-US dataitem 块（block 153，615 项）里找 "During quiet hours…" → item 42
  → zh-CN dataitem 块（block 3，615 项）同一 item 42 → "在免打扰时间内，Cortana 会替你处理来电和短信，并关闭其他通知。"
```
- Cortana PRI 的 dataitem 块按语言成组（每语言 3 块：大表 + 3 项 [语言标签, 名字, 名字]）：
  block0-2 = zh-TW(498)、block3-5 = zh-CN(615)、block6-8 = vi-VN(498) … block153-155 = en-US(615)
- zh-CN 与 en-US 项数相同（615）且**item 序号一一对应**（已验证：Right now@8→立即、Monday@223→星期一、Texts@267→短信、
  Calls@147→呼叫、Breakthrough rules@116→特许规则、Repeats@336→重复率、Help@10→帮助、Automatic rules@90→乱码(该条在 zh 块里编码异常)）
- 实现：`native/xaml_scene.py` 加 `pri_text_map()`（en-US→zh-CN 按 item index 对齐）+ `emit` 里 `$` 文本走映射
- 结果：QuietHoursPage 的 8 个 TextBlock 全部变成中文（`native/wpui_shot_*` 可重渲染验证）

**仍未解**（优先级降低）：res_map2 的 name_idx ↔ item index 映射（现在不需要它了）；
`AutoReplyHeader` 等少数 `$Key` 文本在 en 块里找不到（可能值就是键名）。

## 19:30 补：`Content="{TemplateBinding Header}"` 文本 + PRI 解码修正

- **模板里的 Header/Content 文本**：ToggleSwitch 模板里 `HeaderContentPresenter` 有 `Content="{TemplateBinding Header}"`
  → 以前 ContentPresenter 只取子元素，Header 属性不显示；现在 `build()` 对 ContentPresenter 读 `Content`：
  字符串 → 造一个 TextBlock 子节点（继承 FontSize/Foreground/Margin/对齐），元素 → build；
  然后 `$` 文本走 PRI 映射。QuietHoursPage 35 → **45 ops**（立即 / 自动规则 / 开始时间 / 结束时间 / 特许名单 / 呼叫 / 短信…）
- **`$` 文本与 PRI 英文块不完全一致**（XAML 快照旧措辞）：`People on the list break through` vs PRI `…ring through`、
  `Anyone breaks through if they call 2 times in 3 minutes` vs `Anyone rings through if they call twice in 3 minutes`
  → `pri_lookup()` 加 difflib 兜底（ratio ≥ 0.85，标 inferred）
- **PRI 解码修正**（`uix/pri.py::_decode`）：之前把 UTF-16LE 中文（如 `ea 81 a8 52 c4 89 19 52` = 自动规则）误判成 UTF-8
  → 规则改为：UTF-8 合法且无控制字符 → UTF-8；否则偶数长 → UTF-16LE；再否则 best effort
- 现在 QuietHoursPage 45 ops 里 16/18 条文本是中文；剩 `Callers on the list break through`、`AutoReplyHeader`
  （en 块里没有对应条目，保持英文）

## 22:40 追加：name_idx = 该语言块里的 item index

- 339 个 dataitem section = 113 种语言 × 3 块（大表 + `[lang, name, name]` 3 项块 ×2）
- 对 section 7（zh-CN 大表，615 项）：entries 里 `data_idx == 7` 的共 615 条、615 个不同 name_idx；
  前 478 条 name_idx = 0..477 顺序，然后 595..614，末尾 478..594 —— 一个 0..614 的置换 ⇒ **name_idx 就是该语言块内的 item 序号**
  （section 4 zh-TW: 498 条，name_idx 正好 0..497 顺序 ✓；section 10: 同样 0..497 ✓）
- 所以条目表 = (name_id → 各语言 section)：给了 name_id 就能拿任意语言字符串。
- **仍未解**：name_id ↔ hschema 里的名字串。名字池（0x97fa 起 NUL 串，约 932 条）**不是** name_idx 顺序
  （池里第 5 条是 `QuietHoursPage_RightNow`，而它的 item 是 8）；
  名字池前面紧挨着一个 931 长的 u16 数组（值 0..1282，像名字偏移表，非递增）。
- 影响：Cortana XAML 里 **71 个 x:Uid-only 元素**（没有 `$English` 文本）目前还是空文本（97 个 x:Uid 里 26 个有 `$` 文本）。

## 25 日 20:40：另一种占位写法（MicrosoftEdge 用 `_Key`，不是 `$English`）

- Cortana XAML: `Text="$Right now"` —— `$` 后是 **en-US 文案**（所以能 en↔zh 对 index）
- MicrosoftEdge XAML: `Header="_Theme"` / `Content="_Light"` —— `_` 后是 **资源键**（不是文案）
  → 这种页的 `$`/`_` 文本走不了 en↔zh 对齐（Edge PRI 也没有 en-US 块：`uix/pri/MicrosoftEdge.pri` 166 个
  dataitem 块全是本地化后的，没有 3 项语言标签块）
- Edge 的 PRI 有 539KB 的 `[mrm_res_map2_]`（比 Cortana 的 282KB 还大），说明它有 name→值的完整映射，
  只是我们还缺「name_id ↔ 名字串」那一环（见上） → x:Uid-only / `_Key` 文本的通用解仍卡在这一点

## 26 日 05:20：hschema 里的名字池与那张 u16 表（又摸清一点）

- `Cortana.pri` 的 `[mrm_hschemaex]` 里**名字池从 0x97fa 起，到 0x12810 止**：**1283 条** NUL 结尾字符串
  （index 0..1282）；含 `%`、`resources`、`JpnNamePronunciation_CallMeWithSanSwitch`、
  `[using:Windows.UI.Xaml.Automation]AutomationProperties`、各 `*Page_*` / `*Control_*` 名
  - `QuietHoursPage_RightNow` 是池里 **index 6**（0 基；= 第 7 个非空串）
- 池前面紧挨着 `0x85ba..0x97fa`：**2336 个 u16**（全部 ≤1282，去重后 1282 个不同值 → 不是单射）
  形状：开头像 `(u16 flag 0/1, u16 value)` 对（`(0,1057)(1,1259)(0,817)…`），中间有一大段纯 index 升序（`…425,426,…434`），
  后面又是乱序 index → 像是**几种表拼在一起**（不是一张 name_id→pool 索引表）
- 做了个判定性测试：若「name_id = zh 块 item 序号」，那 item 8（QuietHoursPage_RightNow）应能在这张表里
  查到 pool index 6 → 表里 6 只出现在 indices 2 / 5 / 1366，**没有 8→6** ⇒ 这个假设不成立
- 仍缺：name_id(0..614) ↔ 池 index(0..1282) 的对应表；`x:Uid-only` 文本（Cortana 71/97）还空着

## 26 日 05:40：继续否掉两个假设（name_id ↔ 池 index）

- 池 1283 条 + 那张 2336-u16 表（值 = 池 index）：
  - 假设「表 = 按名字字典序排的索引」→ **不成立**（前 200 项对应字符串 `SpeechHelpPage_HowCanIHelpLabel, %, ProactiveControl_CortanaErrorTextBlock, resources, %, …`，不是有序）
  - 假设「hschema 里有 615/1283 长的单调 offset 表」→ 扫了整段 hschema（0x48b0..0x12818）：无 ≥100 的 u32 递增run，无 ≥200 的 u16 递增run → **没有**
  - 该 2336 表里值重复多（去重 1282）→ 像「引用序列」而不是映射表
- 结论：`name_id(0..614) ↔ 池 index(0..1282)` 还没找到表；x:Uid-only 文本仍空

## 26 日 06:20：hschema 里还有 `[def_hnamesx]` 子块（名字表本体）

- hschema（0x48b0 起）开头：`[mrm_hschemaex] ` 头 → 紧跟 **`[def_hnamesx]`**（0x48d8）：
  `5f 01 00 00`(351) · `a4 03 00 00`(932) · 两个 UTF-16 scope 串
  (`ms-appx://Microsoft.Windows.Cortana/`、`Microsoft.Windows.Cortana`) →
  之后 `03 05 00 00` = **1283**（= 名字池条数！）、又一个 351、932、`90 de 00 00`(56976)、`0b 90 00 00`
- 说明名字表本体就在 hnames 里，`1283` 就是它的条目数（对应池里的 1283 个名字）
- 但 hnames 段里**没有单调递增的 offset 表**（u16/u32 都扫过，>=200 长的 run 一个都没有）
  → 条目不是简单的「index → 池偏移」；可能是 hash 表 / 变长记录（0x48d8 之后能看到
  `… 00 43 00 13 30 b8 20 …` 这种 2 字节 + 2 字节 的模式，未解）
- 仍未解：name_id(0..614) ↔ 池 index；`x:Uid-only` 文本继续空着

## 26 日 07:00：`[def_hnamesx]` 里的记录形状（只解了 20 条，未定）

- 从 0x49a4 起能看到**重复的 12 字节记录**：`01 00 | LEN 00 | 43 00 | h1 | h2 | ID`
  （u16 field=1, u16 长度, u16 首字符, u16+u16 像 32 位 hash, u16 编号）
- 全段（0x48b0..0x97fa）扫描这种形状，**只有 20 条**：编号 479..498（连号）、首字符全 'C'、
  长度 36~56 —— 像是「一组名字」（按首字母分块，但其他块不是这个形状）
- 试了「长度+首字符」去池里对名字：只有 4 条能对上（`ContextMenu_TabletMode_OpenNewWindow`、
  `ContactReminder_Error_ContactHandleNotResolved` ×3…）→ **对不齐，字段解释可能不对**（或长度不是名字长）
- 仍未解：hnames 记录格式 & name_id ↔ 池 index。x:Uid-only 文本继续空着

## 26 日 07:25：Calculator 的 hnames 记录对上了（`(u16 长度, u16 首字符, …)`）

在最小的 `Microsoft.WindowsCalculator.Stub.pri`（4016 字节、7 个名字）上把 `[def_hnamesx]` 的
记录形状读出来了：**`u16 长度, u16 首字符, u16 ?, u16 ?, u16 ?, u16 flag`** 12 字节一条：
- (5,'F') → `Files` ✓ · (9,'R') → `Resources` ✓ · (12,'A') → `AppStoreName` ✓ ·
  (18,'D') → `DataConnectionPrompt` ✓  → **长度+首字符能对上名字**
- 用它回看 Cortana：从 0x49a6 起 12 字节步长的 24 条记录全都对得上（(36,'C') →
  `ContextMenu_TabletMode_OpenNewWindow`、(46,'C') → `ContactReminder_Error_ContactHandleNotResolved`…），
  第 5 个 u16 像 **name 编号**（这批是 479..498）
- 但也发现：`res_map2` 里 `name_count=932`、`entry_count=34865`，**不是**之前记的 615；
  且 `name_idx=490` 那条 entry 指向 dataitem section 7 的 item 490 —— 那是个 **13612 字节的「块」**
  （里面一堆 UTF-16 串：`Cortana `、`%1`、`（有找到任何结果…）` 这类整页文案），**不是单条字符串**
  ⇒ `name_idx` 是「块号」而不是「字符串号」；块内第几条要用 hnames 记录里剩下的字段/另一个索引表
- 下一步：块内索引（records 里两个 0x00f3 / 0x20b8 之类字段，或 dataitem 块头的子表）

## 26 日 08:20：把「data_idx=7 → dataitems[3]」这条链走通了一半

- 数据表编号澄清：`data_idx` = **文件 section 号**（0 decn / 1 pridescex / 2 hschema / 3 res_map2 / 4.. dataitem）→
  `data_idx=7` = sections[7] = `dataitems[3]` = 615 项的 zh-CN 大表（19024 字节）
- 条目表 `(name_idx, data_idx, flags)` 里 data_idx==7 的 615 条，其 name_idx 是 0..614 的**置换**：
  **位置 j 的条目 → zh 第 j 项字符串** ✓
- 用它找到真串：zh 块里 `在新窗口中打开`（`ContextMenu_TabletMode_OpenNewWindow` 的译文）在 **item 597 / 603**，
  对应的 **name_idx = 577 / 583**
- 但我们从 hnames 记录（(36,'C',…)）读到的第 5 个 u16 是 **490** → **不是 name_idx**
  ⇒ hnames 记录的字段含义还没定（490 那个可能是别的编号）；`name_idx(577) ↔ 名字串` 这一环还是没通
- 下一步：在 hnames 里找「577 / 583 → 名字」的记录（也许 record 的 hash 字段(key)才对应 name_idx）

## 26 日 08:20：同一个名字在 hnames 里有 **5 条记录**（id 是「块内编号」）

- 搜 `(len=36, ch='C')` 的 hnames 记录：池里这个 (长度,首字符) 只有 1 个名字
  → `ContextMenu_TabletMode_OpenNewWindow`，但 hnames 里**有 5 条**同形状记录（不同 block）：
  | 位置 | kind | hash16 | id | flag |
  |---|---|---:|---:|---:|
  | 0x49fa | 0x2010 | 0x4b5c | 490 | 1 |
  | 0x711e | 0x1a20 | 0x2bb5 | 106 | 6 |
  | 0x71ba | 0x1a20 | 0x322c | 165 | 6 |
  | 0x71de | 0x1a20 | 0x3254 | 168 | 6 |
  | 0x71ea | 0x1a20 | 0x3524 | 203 | 6 |
  （记录形状 = `u16 len, u16 首字符, u16 kind, u16 hash16, u16 id, u16 flag`，12 字节）
- ⇒ hnames 的 `id` 是**按 block（kind/flag 区分）内的编号**，不是全局 name_idx
  → res_map2 的 `name_idx 577/583`（zh「在新窗口中打开」）应该 = 某个 block 的基准 + 该 block 内 id
- 下一步：找 block 的基准表（hnames 头 / 各 block 的起始 name_idx 基数）——
  可能就在 0x48e8 附近的那些计数字段（351/932/1283/56976/36875）里

## 26 日 09:20：**修正** —— Calculator 全量对不上，(len, 首字符) 的读法不可靠

把最小 PRI（Calculator）的 hschema 里所有 `(len, 首字符, kind, hash16, id, flag)` 形状的记录都扫出来了：
**20 条**（id 出现 0..15，flag 有 0/1/2/3/5/7）。拿 `(len, 首字符)` 去对照它的 21 个池串：
- 只对上 3 条：`(5,'F')→Files`、`(9,'R')→Resources`、`(12,'A')→AppStoreName`
- 其余 17 条对不上（如 (24,'C')、(18,'D')、(34,'C')、(21,'D')… 池里没有对应 (长度,首字符) 的串）
⇒ 之前「Calculator 上验证过 (len,首字符)」的结论**站不住**；这个 12 字节记录形状的字段解释是错的（或同一张表里混着几种记录）
  — 也解释了 Cortana 里 5 条 (36,'C') 记录为什么同名不同 id

回到原点：hnames 记录格式还没定；name_idx ↔ 名字串 仍未解；`x:Uid-only` 文本继续空着。

## 26 日 11:50：hnames 记录 = 层次名（full-len / seg-len）—— Calculator 上 21/21 全对

上次说「(len, 首字符) 只能对上 3/20」是**因为没看出它是路径**。修正后的字段：

`u16 full_len, u16 seg_first_char, u16 (0x2000|seg_len), u16 hash16, u16 id, u16 flag`

- `full_len` = **完整路径长**（含 `\`），`seg_len` = **最后一段（自己）长**，`full_len − seg_len` = 父路径长
- Calculator 的 21 条记录全部能拼出真名（`\` 分隔，父路径长 = full−seg）：
  `Files`(5/5) · `Files\Assets`(12/6) · `Files\configuration.json`(24/18) ·
  `Files\css`(9/3) · `Files\default.html`(18/12) · `Files\js`(8/2) ·
  `Files\Assets\CalculatorAppList.png`(34/21) · `…MedTile.png`(34/21) · `…SmallTile.png`(36/23) ·
  `…WideTile.png`(35/22) · `Files\css\default.css`(21/11) · `Files\js\default.js`(19/10) ·
  `Files\js\Utilities.js`(21/12) ·
  `…\AppDescription`(24/14) · `AppName`(17/7) · `AppStoreName`(22/12) · `AutoUpdateHelp`(24/14) ·
  `DataConnectionPrompt`(30/20) · `FeatureDisclaimer`(27/17) · `GoToStoreButton`(25/15)
  （`Files\Assets` 那条原文里 "Assets" 是 6 → 12 = 6 段 + "Files\" 6 ✓）
- 所以 **hnames = 层级名表**（asset 路径 + 资源名都在里面），`flag` 区分种类（0/1/2/3/5/7 都见到）；
  `id` 是编号，但和 res_map2 的 name_idx 对不上：
  - Calculator `name_count` 其实是 **16**（不是 7；之前笔记记错）
  - `dataitem[0]`（en-US）= 7 条：`Go to Store` / `Note:…` / `This requires a data connection.` /
    `If this app won't download…` / `Windows Calculator` / `Calculator` / `Calculator`
    ↔ name_idx 0..6 对应 GoToStoreButton / FeatureDisclaimer / DataConnectionPrompt / AutoUpdateHelp /
    AppDescription / AppName / AppStoreName
  - 这 7 个名字的 hnames `id` 依次是 15,14,13,12,9,10,11 → **name_idx 不是 id 的简单函数**
    （0..3 对 15..12 递减，4..6 对 9..11 递增）⇒ 还差最后一环

## 26 日 12:20：Calculator res_map2 头部再核对（`name_count=16` 存疑）

- 头字段实测：`0x28 = (u16 0, u16 7)`、`0x2c = (1,1)`、`0x30 = 16`、`0x34 = 31`
- 条目 31 条（`entry_count=31` ✓ 能对上）；按 name_idx 分组只有 **0..6 七组**：
  0:6条 · 1:6条 · 2:6条 · 3:6条 · 4:3条 · 5:2条 · 6:2条 = 31 ✓
  → **真正被引用的名字是 7 个**（和 `0x28` 里的 7 吻合），`0x30` 的 16 不是 name_idx 上界
- `0x84` 起的 16 条 `(u16 a, u16 b)` 表：`(2,3)(2,6)(2,9)(1,12)(1,13)…(1,16)(3,17)(3,19)…(3,29)(1281,0)`
  —— b 分成 3 的倍数段（3,6,9,12）再奇数步进（17,19,…29），a 只有 1/2/3 三种；**对不上 name_idx 分组**
- 结论：`0x30=16` / 这张 16 条的表 含义仍不明（不能当 name_count 用）；`name_idx ↔ hnames id` 还没通

## 26 日 12:45：hnames 第 4 个字段 = **名字串池偏移**（验过）

- Calculator：`0xbd`… 不对，是 4 号 u16（我前面记成 hash16）：0xbe→`AppDescription`、0xcd→`AppName`、
  0xd5→`AppStoreName`、0xe2→`AutoUpdateHelp`、0xf1→`DataConnectionPrompt`、0x106→`FeatureDisclaimer`、
  0x118→`GoToStoreButton` —— 按 `0x520 + off` 取字节，**全部逐字节对上** ✓
- 相邻差值 = 上一串长度+1（0xbe+14+1=0xcd …）→ 就是池内偏移
- 所以 hnames 记录最终形状：
  `u16 full_len, u16 seg_first_char, u16 (0x2000|seg_len), u16 str_off, u16 id, u16 flag`
  （`str_off` = 名字串池内偏移；名字池在 Calculator 是 0x520、Cortana 是 0x97fa）
- **`id` 仍未解**（Calculator 21 条是 0..15 有重复；Cortana 同名叶子 5 条记录 id 490/106/165/168/203
  → 像「父作用域内编号」）；res_map2 的 `name_idx`(0..6) 与它还对不上

## 26 日 13:20：用 str_off 把名字解出来 —— 两处旧结论要改

- Cortana 的 `str_off` 基址 = **0x97fc**（不是 0x97fa；`0x97fc+9599` → `Microsoft.Bing.Client.Graph` ✓）
- **更正**：之前说的「同名（ContextMenu_TabletMode_OpenNewWindow）5 条记录」是错的 —— 用 str_off 解出来是
  `ContextMenu_Copy`(seg16) / `COOBE_LocationConfirmation` / `COOBE_PersonalizationTitle` /
  `COOBE_SmileAnimationTitle1` / `COOBE_SmileAnimationTitle2`（只是 full_len 都是 36，首字符都是 C）
- **id 的取值范围**：Cortana hnames 里扫到的 id 从 0 到 **930**（≈ name_count−1 = 931）→
  `id` 很可能就是**全局名字编号 0..931**（hnames 有 932 个名字）
- Calculator 上试着拟合：`name_idx = (name_count−1) − id`（15−id）和 7 条资源的英文串**全对**
  （GoToStoreButton=15→0 'Go to Store' … AppDescription=9→6）；但拿到 Cortana 上就不成立：
  zh 段（615 项）的 `name_idx` 只有 0..614，跟 0..930 的 id 不是一个编号空间
  → final 结论：**res_map2 的 name_idx 是「本地化子集里的序号(0..614)」，而 hnames 的 id 是全局名号(0..931)；
  子集 → 全局 的对照表还没找到**

## 26 日 13:45：Calculator 上名字顺序 = **串池出现顺序的反序**

- 7 个资源名按 `str_off` 升序：AppDescription(0xbe) → AppName(0xcd) → AppStoreName(0xd5) →
  AutoUpdateHelp(0xe2) → DataConnectionPrompt(0xf1) → FeatureDisclaimer(0x106) → GoToStoreButton(0x118)
- 它们的 `name_idx` 是 6,5,4,3,2,1,0 → **正好是反序**（str_off 最大 = name_idx 0）
- 也就是：`name_idx = (本地化名字数−1) − 在串池里的名次`；对 Calculator = 6 − rank（等于前面的 15−id）
- 还没验证到 Cortana：它的 zh 子集是 615 项（name_idx 0..614），但 hnames 全局名号 0..930；
  要套这条规则得先知道「本地化子集」是哪些名字（即子集↔hnames 的对照），还是缺这一环
- 下一步可以拿另一个小 PRI（如 `uix/pri/Microsoft.Getstarted.pri` 84KB）验这条规则：它的 name_count 小，
  能把 res_map2 的 name_idx 和 hnames 的串池顺序直接比

## 26 日 14:20：`Microsoft.Getstarted.pri` 的对照数据（第二个样本）

- 头：`0x28=(0,7)`、`0x2c=(1,1)`、`0x30=144`、`0x34=272`（272 条条目，data_idx 4..23）
- 条目 name_idx：**0..115，共 116 个不同值** ← 正好等于 `dataitems[1]`（en-US 表）的 **116 项**
  → 「本地化子集」= 116 个名字（144 个 hnames 名号里的 116 个）
- hnames 扫到 135 条记录（id 0..143，119 个不同 id）→ id 上界 143 = `0x30−1` ✓（再次印证 id 是全局名号 0..143）
- str_off 基址在这份文件是 **0x12d2**（`0x12d2+4286` → `WhatsNew.Store.x…`）
- 名字还是文件/资源混排：`WhatsNew.Store.xr.xml`、`VideoControl.xbf`、`ColumnGridView.xbf`、`core.css`、`core_rtl.css`、
  `GetSMDL2.ttf`、`doc_offline_accessibility.xml`、`toc.xml`、`GetStartedWideTile.png` …
- 待验证：`name_idx = (localized_count−1) − rank`（按 str_off 排名的反序）——
  得先知道 **116 个本地化名字是哪些 id**；144→116 的筛选条件还没找到

## 26 日 14:45：Getstarted 上「按 id 解名」解出来是乱码 —— 扫描不可靠

- 用 base 0x12d2 逐记录取 `d[base+str_off : +full_len]`：id 143 对（`WhatsNew.Store.x…`），
  但 id 0..19 解出来都是二进制垃圾 → 说明我对这份 hschema 的**记录扫描**（step-2 猜边界）抓到了假记录
- 也就是说：hnames 的**记录边界/步长**还没可靠确定（Calculator 上能对齐是因为文件小、结构刚好）
- 结论：`name_idx ↔ 名字串` 还卡在 hnames 的解析上（先是格式、现在是边界）。下一步要么找到 hnames 的
  表头（条目数/步长）来规范解析，要么拿 .NET 的 PRI 库思路（mrm 表结构）对照

## 26 日 15:20：Cortana hnames 顺着 12 字节可以连读 85 条（然后断）

- 从 0x49a6 起按 12 字节步长逐条验证 `(full_len, first_char, 0x2000|seg_len, str_off, id, flag)`：
  连读 **85 条**（0x49a6 → 0x4da2），第 86 条起 ch 不再是字母（`(25, 0x31, 0x2005, 22564, 658, 80)`）→ 说明到头了/换块了
  ；flag 不止 0..9（途中见到 27、80 之类）→ 之前用 `flag<10` 过滤会漏记录
- 0x497c 一带的头部数字：`0x74=116`、`0x503=1283`、`0x15f=351`、`0x3a4=932`、`0xde90=56976`、`0x900b=36875`
  —— 116 和 85 对不上（也许 116 = 这一块应有的条数，只有 85 条能按这个形状读出来）
- 结论：hnames 是**分块**的（每块有自己的头/大小），块边界还没定；`name_idx ↔ 名字串` 仍未通

## 26 日 16:40：`[def_hnamesx]` 头里第二个数 == name_count（三个文件都对）

`[def_hnamesx]  ` 头 16 字节后：`u32 hash`，然后两个 u32：

| 文件 | hash | 第 1 个数 | 第 2 个数 | res_map2 的 0x30 |
|---|---|---:|---:|---:|
| Calculator | 0xf714607c | 6 | **16** | 16 |
| Getstarted | 0xfe79181b | 43 | **144** | 144 |
| Cortana | 0x9ecdfd0d | 351 | **932** | 932 |

→ **第 2 个数就是 name_count**（三个文件全对）✓；第 1 个数（6 / 43 / 351）还没解
（不像 section 数 / dataitem 数 / 记录数 21-144-932）。
- 结构上还有一个观察：Calculator 的 hnames 记录是**连续 21 条** 12 字节（0x3d6→0x4c6，步长正好 12）
  → hnames 的条目数（21）≠ name_count（16）；hnames 里混着 asset/文件名字，name_count 只是「有值」的名字数

## 26 日 17:10：hnames 头的第 1 个数（6/43/351）不是 dataitem 数

- 三个文件的 distinct data_idx（= 被引用的 dataitem 节数）= **6 / 84 / 339**（= 各自的 dataitem 节数，全等）
- hnames 头的第 1 个数 = 6 / 43 / 351 → 只有 Calculator 撞上（6），另两个对不上（84≠43、339≠351）
  → **不是** dataitem 数，也不是 name_count、记录数、section 数
- 仍然待解：`[def_hnamesx]` 头第 1 个数

## 26 日 17:50：**Cortana hnames 整表读出来了（1282 条）**，id→名字 通了

- 放宽「首字符必须是字母」（名字可以数字开头，如 `1…`）后，从 0x49a6 起 12 字节步长**连读 1282 条**到 0x85be，
  再往后就不是记录了（那之后是 0x85ba 起那张 2336 个 u16 表）
- **id 去重 = 932 个，0..931**（= name_count ✓），有重复 id（同名字在不同 scope 出现两次）
- id → 名字（str_off + 0x97fc 解出）：
  - **id 0..614 = 资源名**（如 id 5 `QuietHoursPage_RightNow`、id 4 `QuietHoursPage_RepeatThursdayCheckBox`、
    id 8 `SettingsPage_TrackingLabel`、id 0 `ToggleSwitch_On`、id 1 `resources`…）
  - **id 615..931 = 资产/文件名**（`badge.png`、`BroMDL2.ttf`、`ReverseGeocodingRequestTemplate.xml`、
    `WifiHotspotsTemplate.json`、`BootstrapRules.xml`、`WindowsPhoneReservedAppInfo.xml` …）
  ⇒ 资源名正好 615 个 ↔ zh 表的 615 项 ✓
- zh 表（data_idx=7）的条目按文件顺序的 name_idx 序列 = **0,1,2,…,614（恒等）** → **name_idx j ↔ zh 第 j 项**（再次确认）
- **但 name_idx ≠ id**：name_idx 8 = zh「立即」 = `QuietHoursPage_RightNow` = **id 5**。
  name_idx 是 0..614 上的另一个置换（不是字母序：id5 的字母 rank=329）
- 下一步：找这个置换（0..614 的 name_idx ↔ id 对照）。拿到了就能把 x:Uid 文本全解出来。

## 26 日 18:15：name_idx ↔ id 的两个锚点 + 三个否掉的排序假设

（hnames 全表 1282 条、id 0..931 已解；资源名 = id 0..614）

| 名字 | id | name_idx |
|---|---:|---:|
| `QuietHoursPage_RightNow` | 5 | 8（zh item 8 = 立即） |
| `ContextMenu_TabletMode_OpenNewWindow` | 481 | 577 或 583（zh item 597/603 都是「在新窗口中打开」） |

否掉的排序假设（拿 id 5 → 8 检验）：
- 首现顺序 rank：565 ✗
- 字母序 rank：329 ✗
- str_off 升序 rank：3 ✗（id 481 的 str_off rank = 481）
- desc rank：611 ✗

还差的：0..614 的置换表（或者名字 table 的另一份索引）。
可能藏处：0x85ba 起 2336 个 u16 的表（试过 `arr[8]`=0 ≠ 5）、hnames 头里 351/932/56976/36875 那些数。

## 26 日 18:50：找不到「置换表」；又测了 4 种排序都不对

- 在整份 Cortana.pri 里搜「615 项的 u16 置换表」（值都 <615、min 0、去重 615）：**0 个命中**
  → name_idx ↔ id 不是文件里存的一张表，而是**算出来的**（或来自某个结构的遍历顺序）
- 又试了四种排序（看 id5 → 8、id481 → 577/583）：
  full_len 62 ✗ · seg_len 321 ✗ · flag 209/8（481→8 但 5→209 ✗）· str_off 3 ✗ · 记录首现序 565 ✗
  （id 自己 5 → 显然不对）
- 结论：name_idx 的排列还没有头绪；下一步得看 res_map2 里 name_idx 会不会其实是
  「按语言子集外另一个次序」（例如按 value 的首次出现顺序、或按「scope 树」的遍历顺序）

## 26 日 19:10：hnames 的 flag 分布（排除了「按 scope 分组编号」）

- flag 计数 top: **6:342** · 5:104 · 155:58 · 3:46 · 35:44 · 80:29 · 81:29 · 4:23 · 1:20 · 27:20 · 28:12 · 2:11
  （没有 615 的组；id5 的 flag=6，id481 的 flag=1，两者不同组）
- ⇒ name_idx 不是「某个 flag/scope 组内的序号」（至少不是按 flag 分的组）
- 目前 name_idx ↔ id 只有 2 个锚点（5→8、481→577/583），所有试过的排序（字母/str_off/首现/full_len/seg_len/flag）
  都对不上 → 这个置换还缺一条线索（得看 res_map2 结构或别的表）

## 26 日 20:15：`uix/pri_names.py`（hnames 解析器）+ 两处修正

新脚本 `uix/pri_names.py`：读 `[def_hnamesx]` 的表头、连续 12 字节记录、自动求串池基址、解名字、
与 res_map2 的 name_count/entries 对齐。三个文件实测：

| 文件 | hnames 记录 | 唯一 id | 基址 | name_count | distinct name_idx |
|---|---:|---|---:|---:|---:|
| Cortana | 1282 | 932 (0..931) | 0x97fc | 932 | 615 |
| Getstarted | **186** | 144 (0..143) | **0x1df8** | 144 | 116 |
| Calculator | 21 | 16 (0..15) | 0x520 | 16 | 7 |

两处修正：
- **`str_off` 指向的是「最后一段（自己）」的串，长度 = seg_len** —— 不是 full_len
  （Cortana 的 `ContextMenu_Copy`(seg16) 那些 full_len>seg_len 的记录，读 full_len 字节会带进后面的串 → 之前 base 求错）
- 之前记的 Getstarted 基址 0x12d2 是按 full_len 猜的 → **错**；正解 **0x1df8**（且 Getstarted 记录数 186 不是 135）
- 名字的「父路径」不是存在串里（full_len 只给长度度量；父路径要靠 full−seg 推断）

## 26 日 20:25：Getstarted 的条目顺序是 **name_idx 降序**（不是恒等）

- Getstarted `data_idx=5`（en-US，116 条）的条目在文件里 name_idx = **115,114,…,0**（降序）
  ⇒ **item 序号 j ↔ name_idx = 115 − j**（不是 item j ↔ name_idx j）
- Cortana 的 zh 表（data_idx=7）则是升序 0..614（identity）→ **每个块自己的顺序不一样**，别假定统一
- 语义锚点试探（Getstarted，item 文本 ↔ 名字）：
  - item 8 `Show menu` ↔ `ShowMenuText` (id 135)；item 17 `Privacy policy` ↔ `PrivacyPolicyLinkText` (id 126)；
    item 18 `Navigation failed.` ↔ `NavigationFailedExceptionMessage` (id 125)
  - 换算 name_idx（115−j）= 107 / 98 / 97 → 与 id 的差都是 **28**（id−name_idx=28）
  - 但套 `id−28` 到 id 143 (`WolMarket`) → name_idx 115 → item 0 是 `en-US` ✗ ⇒ 这个「K=28」不成立
    （或者我的语义锚点有错）
- 需要更可靠的锚点：Getstarted 里 ids 38..113 大多是 EventSource_* / ArgumentOutOfRange_*（不像是 UI 文案），
  114..143 是 AppDescription/AppStoreName/ContentUnavailable/HideMenuText/ShowMenuText/PrivacyPolicyLinkText/
  SettingsPageTitle/ContentLanguage/ContentSourceUrl/WolMarket…（~30 个 UI 名）→ 这些才是本地化名

## 26 日 20:50：`pri_names.py` 扫全部 17 个 PRI（覆盖率）

（判据：解出的 hnames 记录里最大 id 是否 == res_map2 的 name_count−1）

| 文件 | 记录 | 唯一id | name_count | 结果 |
|---|---:|---:|---:|---|
| Comms.Apps.Calls | 418 | 309 | 309 | ok |
| Comms.Apps.People | 837 | 686 | 686 | ok |
| Comms.Apps.YellowPage | 283 | 212 | 212 | ok |
| Cortana | 1282 | 932 | 932 | ok |
| Microsoft.Getstarted | 186 | 144 | 144 | ok |
| Microsoft.Video | 1497 | 1487 | 1487 | ok |
| Calculator | 21 | 16 | 16 | ok |
| WindowsCamera | 401 | 389 | 389 | ok |
| WindowsStore | 1385 | 981 | 981 | ok |
| Messaging | 65 | 65 | 6983 | ✗ |
| Music | 170 | 170 | 1951 | ✗ |
| Outlook | 915 | 817 | 774 | ✗ |
| OneDrive | 611 | 508 | 607 | ✗ |
| WindowsAlarms | 147 | 118 | 1976 | ✗ |
| WindowsMaps | 774 | 720 | 665 | ✗ |
| MicrosoftEdge | 60 | 59 | 1008 | ✗ |
| systemsettings.phone | 101 | 101 | 1123 | ✗ |

- **9/17 ok**（最大 id = name_count−1）。8 个对不上：不是记录读少了（Messaging 65 条 vs name_count 6983 差太多），
  更像那些文件的 `0x30` 字段不是 name_count（或 name_count 语义不同）→ 待查

## 26 日 21:20：Messaging 的 hnames 停在 65 条 —— 下一条 `kind` 不是 0x2000|seg_len

- Messaging：`[def_hnamesx]` 在 0xca8，头里 `291` / `6983`（=name_count ✓）；记录数组从 0xd5e 起
  前 65 条合形状；第 66 条（0x106a）= `(22, 'A', 0x2310, 12058, 6946, 1)`
  —— **kind=0x2310**（不是 0x2xxx|seg_len 的小值；0x310=784 > full_len=22）→ 自定校验失败 → 数组停了
- 它后面的记录（0x1076 起）又都合形状了 → **不是数组结束，是这条记录特殊**
- 用 str_off 解串：`0x1a1ee+12058` 得 `ppBar_SelectRecipientsButtonLabel…`（前面缺 1 字节，真串应是
  `AppBar_SelectRecipientsButtonLabel`，33 字符）→ 说明这条的 `str_off` 大概差了 1，或这条记录字段语义不同
- 结论：`kind&0xfff == seg_len` 不是对所有记录都成立（可能 kind 是 bitfield：0x2000 标志 + 别的位），
  要重新看 kind 的编码；先按「失败就跳过继续扫」的方式能拿更多（未做）

## 26 日 21:50：`seg_len` 是 `kind & 0xFF`（8 位）→ 覆盖 9→11 / 17

- 试过 0x3f（6 位）：Messaging 通了（420 条、max id 6982 = 6983−1）但 Video 反倒退（1191 条）
- 改 **`seg_len = kind & 0xFF`**：Messaging 420 ✓、Video 1497 ✓（回来）
  → 现在 **11/17 OK**：Calls · Messaging · People · YellowPage · Cortana · Getstarted · Video ·
    Calculator · WindowsCamera · WindowsStore · + Calculator
  （即 Calls, Messaging, People, YellowPage, Cortana, Getstarted, Video, Calculator, WindowsCamera, WindowsStore = 10 加 1? 以表为准）
- 还 mismatch 的 6 个：Music(170/max 887, nc 1951) · Outlook(817/816, nc 774) ·
  OneDrive(508/590, nc 607) · WindowsAlarms(118/160, nc 1976) · WindowsMaps(720/719, nc 665) · MicrosoftEdge(59/910, nc 1008)
  + systemsettings.phone **FAIL**（找不出名字串池基址）
- 疑点：这些文件的 `0x30` 未必是 name_count（Outlook/Maps 的 max 已超 nc），或 kind 还有别的标志位含义

## 26 日 22:25：Getstarted 拿到 10 个硬锚点（文件路径类 item ↔ id），但和文本类 item 冲突

- Getstarted en-US 表 items 106..115 是路径串（`Content\surfaceHub\en-US\toc.xml`、`doc_offline_accessibility.xml`、
  `windows-main-…png` …）→ 在 hnames 里按名字对出 id：
  id 7=doc_offline_accessibility ↔ item 115 · id 8 ↔ 114 · 9 ↔ 113 · 10 ↔ 112 · 11 ↔ 111（toc.xml）·
  12 ↔ 110（windows-main png）· 13 ↔ 109 · 14 ↔ 108 · 15 ↔ 107 · 16 ↔ 106
  → 这 10 条完全自洽：**j = 122 − id**（等价 name_idx = 115 − j = id − 7）
- 但同一公式套到文本类 item 就崩：item 8 `Show menu` → id 114 `AppDescription` ✗；
  item 5 `The video failed to play.` → id 117 `AppStoreName` ✗
- 另外 ids 38..113 是 `EventSource_*` / `ArgumentOutOfRange_*`（.NET 内部串，和 en 表里 100..105 那些
  `Abstract event source must not declare {0} nested type.` 一类对得上）→ en-US 表里**混着** 事件源串 + UI 串
- ⇒ 说明「entries 文件顺序 = item 顺序」在文本段不成立（或者在路径段是巧合）。
  仍需：res_map2 里 name_idx 到 item 的**真正**对应（或 entries 的排序规则）

## 26 日 23:10：**Getstarted 的 name_idx ↔ id 解开了**（分两段倒序）

用 20 多个语义/路径锚点核对（item 文本 ↔ 名字）：

| name_idx | zh/en 文本 | id | 名字 |
|---:|---|---:|---|
| 1 | (URL) | 142 | ContentSourceUrl ✓ |
| 2 | `en` | 141 | ContentLanguage ✓ |
| 8 | `Show menu` | 135 | ShowMenuText ✓ |
| 9 | `LeftToRight` | 134 | FlowDirection ✓ |
| 17 | `Privacy policy` | 126 | PrivacyPolicyLinkText ✓ |
| 18 | `Navigation failed.` | 125 | NavigationFailedExceptionMessage ✓ |
| 110 | `Content\images\en-US\windows-main-…png` | 12 | windows-main-…png ✓ |
| 112 | `…doc_offline_speechrecognition.xml` | 10 | ✓ |
| 113 | `…doc_offline_narrator.xml` | 9 | ✓ |
| 115 | `…doc_offline_accessibility.xml` | 7 | ✓ |

→ **name_idx = 143 − id（name_idx 0..105）**；**name_idx = 122 − id（name_idx 106..115）**
即本地化子集 = **ids 38..143（106 个）+ ids 7..16（10 个）= 116 个**（= distinct name_idx 116 ✓）
（id 0..6 和 17..37 不参与；后者是 shell/asset 名）

- entries 的 flags 也分组：**0x501 ×10 = 那 10 条路径**，0x401 ×5，0x301 ×100，0x1 ×1（≈值类型）

## Cortana 还是不对（同一套不成立）

- zh 表里 id 0 `ToggleSwitch_On` ↔ zh 0 `开` 是巧合；真正的对照错位：
  id 4 `QuietHoursPage_RepeatThursdayCheckBox` ↔ zh 5 `星期四`；id 5 `QuietHoursPage_RightNow` ↔ zh 8 `立即`
- 不是字母序（id4 rank 325 / id5 329 / id0 497）
- 且 Cortana 的 zh 表里混着乱码（item 1 = "Search the Web and Windows"、item 3 = "Call me with the …" 被当 UTF-16 读）
  → 说明 dataitem 里不全是 zh 文本

## 26 日 23:20：Getstarted 的规则其实是「本地化 id 列表的**降序**下标」

- Getstarted 本地化子集 = ids 38..143 ∪ 7..16；按**降序**排： 143,142,…,38,16,…,7
  → 下标 0..105 对应 id 143−i；下标 106..115 → 16,15,…,7 = 122−i ✓ 与实测一致
- 也就是说：**name_idx = 「本地化 id 列表降序排列后的下标」**
  （不是 id 的线性映射，而是「排序后的位置」）
- 套到 Cortana：实测 zh item 5 = 星期四 ↔ id 4 (`QuietHoursPage_RepeatThursdayCheckBox`)；
  zh item 8 = 立即 ↔ id 5 (`QuietHoursPage_RightNow`) → **不是降序也不是升序**（5→4, 8→5 距离不一致）
  ⇒ Cortana 的本地化子集（615 个）不是 0..614 的简单排序；得先定出哪 615 个 id 被本地化
- Cortana 的 932 个 id 里 615 个有值 → 若也是「排序后下标」，需要找到排序键（不是 id 大小）

## 27 日 00:40：Cortana 有 ~20 张 615 项语言表（en-US 在 dataitems[153]）+ XAML 给了 8 个新锚点

- Cortana 的 dataitem 列表里有多张 **615 项**表（zh-CN=dataitems[3]、ja-JP=96、it-IT=99、pt-BR=54、
  fr-FR=126、fr-CA=129、es-MX=147、es-ES=150、de-DE=162、af-ZA=192、en-US=**153**、en-GB=156(595 项)…）
  → 各语言按 **name_idx** 对齐（同一 index 同一名字），en-US 表可以当「name_idx → 英文文本」用
- 抽查 en-US（153）：0 `On` · 1 `Search the web and Windows` · 4 `Cortana can give you suggestions…` ·
  5 `Thursday` · 8 `Right now` · 10 `Help` · 13 `I can't find songs right now…` ·
  16 `Are you sure you don't want me to help out?…`
- **XAML x:Uid + `$English` 文本** 去 en-US 表里查，得到 8 个新锚点（name → name_idx）：

| name | id | name_idx |
|---|---:|---:|
| ToggleSwitch_On | 0 | 0 |
| SettingsPage_CortanaDescription | 4 | 4 |
| QuietHoursPage_RightNowDescription | 23 | 42 |
| QuietHoursPage_RightNowWithAutomaticRulesDescription | 50 | 108 |
| QuietHoursPage_BreakthroughRulesHeader | 53 | 116 |
| QuietHoursPage_CallsGroupHeader | 64 | 147 |
| QuietHoursPage_AutomaticRulesDescription | 94 | 206 |
| QuietHoursPage_TextsGroupHeader | 122 | 267 |
| QuietHoursPage_RepeatsButtonHeader | 154 | 336 |
| RemindersHistory_Title | 168 | 355 |

- 顺带发现：**id 就是「按 str_off 排序的名次」**（1282 条全排序里 rank = id−1）→ 名字串池本来就是按 id 排的
- 锚点说明 name_idx ≈ **2.19 × id**（不是排序下标）：0→0、4→4 之后一路 ~2.19×
  → 名字表不是「本地化子集的下标」，更像**每条本地化名占 2~3 个槽**（615 个槽里有洞）
- 下一步：用这 10 个锚点去拟合 name_idx 的生成规则（例如 name_idx 表里有空槽/每名 2 槽，或另一个数组长度 615 的索引）

## 27 日 00:45：用 10 个锚点试拟合 name_idx 的生成规则（都还不对）

锚点（id → name_idx）：0→0 · 4→4 · 23→42 · 50→108 · 53→116 · 64→147 · 94→206 · 122→267 · 154→336 · 168→355

试过、否：
- en 文本的字母序 rank：42→137 ✗
- (flag, id) / (flag, str_off) 排序 rank ✗
- 「按 id 的累计记录数」（cum 1282 全记录）：0→1、4→9、23→47、50→101、53→107、64→129、94→189、122→245、154→309、168→337
  —— **接近但不等于** anchor（差 −5…+27），量级/趋势对得上（每 id ~2.19 槽）→ 可能是「按某种筛过的记录累计」
- en-US 615 表里 524 个不同文本（91 个重复）——同一文本多次出现，说明有的名字占多槽

下一步：找一个「筛过的记录子集」，其按 id 的累计 = 锚点（比如 flag=6 的记录？纯 flag6 有 342 条、加 flag5 = 446，都 < 615）
—— 或者 name_idx 其实不是「累计」，而是「某种 615 长度的索引表」里的位置。

## 27 日 01:20：又试了两种「scope 内排序」——仍不等

- Cortana 名字是**层次路径**：`full_len − seg_len − 1` = 父路径长
  （9 = `Resources`、20 = `RemindersUIResources`、18/19/22/30 … 各 scope）
  scope 大小：9→157 ids / 18→105 / 20→104 / 30→59 / 19→51 / 22→44 …
- 试「scope(9) 内按 id 的名次」：0→0 ✓、4→2 ✗(锚 4)、23→21 ✗(42)、50→46 ✗(108) …
- 试「scope(9) 内按 (id,记录次序) 的**记录**名次」：0→0 ✓、4→4 ✓、23→32 ✗(42)、50→70 ✗(108) …
  （前两个刚好对上，其余差很多）
- 另确认：`data_idx` 的 615 行表有 12 个（7,58,100,103,118,130,133,151,…），**name_idx 全是 0..614 升序**
  → 条目顺序 = item 顺序在这个文件也成立；zh[42] = 「在免打扰时间内，Cortana 会替你处理来电和短信…」✓
    与 en[42] 一致（zh/en 按 index 对齐确认）
- 结论：name_idx 的排序键还没找到（不是 id、不是 scope 内 id、不是文本字母序…）

## 27 日 01:45：Cortana 锚点扩到 21 个（XAML 任意属性的 `$文本` 也能查 en 表）

XAML 里带 x:Uid 的元素，**任何属性**值 `$xxx` 都能去 en-US(615) 表里查；一下多了 12 个锚点：

| name_idx | id | name |
|---:|---:|---|
| 5 | 4 | QuietHoursPage_RepeatThursdayCheckBox |
| 8 | 5 | QuietHoursPage_RightNow |
| 42 | 23 | QuietHoursPage_RightNowDescription |
| 105 | 48 | QuietHoursPage_RepeatWednesdayCheckBox |
| 108 | 50 | QuietHoursPage_RightNowWithAutomaticRulesDescription |
| 147 | 64 | QuietHoursPage_CallsGroupHeader |
| 159 | 71 | QuietHoursPage_EndTimePicker |
| 206 | 94 | QuietHoursPage_AutomaticRulesDescription |
| 214 | 99 | QuietHoursPage_TextAutoReplyCheckBox |
| 223 | 103 | QuietHoursPage_RepeatMondayCheckBox |
| 228 | 105 | QuietHoursPage_RepeatSaturdayCheckBox |
| **231** | **49** | QuietHoursPage_EditBreakthroughListButton |
| 256 | 120 | QuietHoursPage_RepeatFridayCheckBox |
| 278 | 127 | QuietHoursPage_TextBreakthroughNoOneRadioButton |
| 336 | 154 | QuietHoursPage_RepeatsButtonHeader |
| 90 | ? | QuietHoursPage_AutomaticRules（未取 id） |
| 116 / 220 / 251 | | BreakthroughRulesHeader / StartTimePicker / RepeatTuesdayCheckBox |

- 按 id 排 → name_idx **大体单调递增**（≈2.19 槽/id），**但 id 49 → 231 破坏单调**
  （id 48→105、50→108、49→231）⇒ 不是「按 id 的累计计数」
- 试过 flag 子集累计（最多 3 个 flag 组合全搜）→ 无匹配
- 下一步：找出「每 id 2~3 槽」是什么（可能每名字带 2~3 个变体），或者 name_idx 其实是另一张 615 长度表的索引

## 27 日 02:30：试了「x:Uid 名字 tokens ↔ en 文本 tokens」的启发式匹配（想绕开 name_idx）

- 21 个锚点全是同一 scope（pl=9 Resources）→ id 49→231 不是 scope 造成的
- 启发式：把 x:Uid 名字拆词（去掉 Page/Button/Text/Title/Description/CheckBox/Group…），
  和 en[0..614] 文本的单词求交集打分 → 找 top1：
  **20 个锚点 top1 全错**（分数最高只有 2~3，且多数名字打到同几个通用词上）
  → 名字语义和文案用词不一致，**这条路走不通**（不是可用的替代，别用）
- 备注：en[231]='Breakthrough list'，en[107]='Edit breakthrough list' —— 那条 out-of-order 锚点
  (id49→231) 也可能配错了（XAML 里那个按钮的 $text 到底等于哪句还要看），先挂起

## 27 日 02:55：res_map2 头里的 932 行表解出来了（= name_idx → entries 的索引）

`res_map2 + 0x84` 起有 **name_count 行 × 4 字节** 的表（Cortana 932 行），每行 `(u16 count, u16 offset)`：

- `offset` 指向 entry 数组里的位置（0..34864），`count` = 该名字的 entry 条数
- 这一行的 entries 的 name_idx = **行号 + 1**（如 tab[41] → entries `(42, data 4)` / `(42, data 7)`）
  ⇒ **表按 name_idx 排（j = name_idx−1），不是按 id 排**
- `sum(count)` = 2144 ≠ 34865（所以这表只索引了一部分 entries——大概是「默认/无 qualifier」那批）
- 用它去查「id → entries」会错位（id 23 → 得 name_idx 24，而 XAML 锚点是 42），
  **说明这个表的行号不是 hnames 的 id**，它只是 name_idx 顺序的另一张索引表
- 另：全局 entries 的 name_idx 只有 615 个值（0..614），但表有 932 行、且 0..931 都 count>0
  → 行号 j 应该就是「name_idx 空间」（0..931），只是 entries 的 name_idx 字段只用到 0..614？
    这两者对不上，还得再看（可能是 tab 行号 j 的值域 0..614 + 后面 615..931 是另一些种类）

## 27 日 03:25：`[mrm_pridescex]` 解出来了（= dataitem 的「候选顺序」表）

- section 744 B：`u16 count = 339`，然后 339 个 u16 = **section 号顺序**：
  `3, 199, 4, 5, …, 198, 200, 201, …, 342`
  （section 3 = res_map2；4..342 = 339 个 dataitem 节）
  → 就是「语言候选优先级」：把 **section 199**（dataitem idx 195，309 项 = `Assets\badge.png` 那批）
    提到最前，其余按原序
- 与 name 映射无关（这条线到此为止）。附带确认：dataitems 索引 ↔ section 号 = +4
  （dataitems[3] = section 7 = zh 615 表 ✓）

## 27 日 04:30：flag 子集累计这条路（数学上定不了）

- 记录有 351 种 flag；「name_idx = 某个 flag 子集按 id 的累计」这种线性组合自由度太大：
  14 个锚点组成的方程用最小二乘必然精确拟合（x 有正有负、有多值）→ **没法据此判定**
- 也就是说要靠「自然选出的子集」（比如「flags == 某单值」）才行；单值都试过不行

## 27 日 04:55：把 `_valid` 里 `str_off < 40000` 改成 `< len(d)` → 覆盖率大涨

之前那个硬上界把大文件截断了（Music 的 str_off 53263、Edge 40227 都超 40000）。改后：

| 文件 | recs | unique ids | nc | 结果 |
|---|---:|---:|---:|---|
| Messaging | 7273 | 6983 | 6983 | OK（原来只有 420） |
| Music | 1961 | 1951 | 1951 | OK（原来 170） |
| Edge | 1669 | 1097 | 1008 | 仍 mismatch（但 hnames 头第 2 个数 = 1097 = ids ✓） |
| Outlook | 915 | 817 | 774 | mismatch（头第 2 个 = 817 = ids） |
| Maps | 774 | 720 | 665 | mismatch（头第 2 个 = 720 = ids） |
| OneDrive | 611 | 508 | 607 | mismatch（头第 2 个 = 607 = nc） |
| Alarms | 147 | 118 | 1976 | mismatch（头第 2 个 = 1976 = nc；记录读到 kind=0x0011 就断） |
| systemsettings.phone | — | — | 1123 | FAIL（基址求不出） |

- 现在 **13/17 OK**（Calls/Messaging/People/YellowPage/Cortana/Getstarted/Music/Video/Calculator/Camera/Store + …）
- 观察：`[def_hnamesx]` 头第 2 个数在 Outlook/Edge/Maps 上 == **unique ids**（817/1097/720），
  而 nc（res_map2 0x30）比它小 → 这些文件的 0x30 可能不是 name_count（或我读错字段）
- Alarms 记录下一条是 `(27,'A',0x0011, 1, 161, 2)` → kind 不是 0x2xxx，说明那个文件的记录编码另有规则

## 27 日 05:25：Outlook 的 mismatch 不是解析错（id 是连续的 0..816）

- Outlook：hnames 解出 ids **0..816 连续无缺**（817 个；>773 的 43 个名字是 `FlightingSettings.xbf` 这种 xbf 名）
- 同文件 res_map2 头：`07 00 02 00 02 00 | 06 03 = 774 | 41 04 = 1089`（774 就是 0x30 那个字段，位置与 Cortana 相同）
- 该文件 entries 的 name_idx：distinct 726、max 725 → **也不等于 774**
- Cortana 对照：nc 932（= ids 全部），但 name_idx 只到 614（615 个）
  ⇒ `0x30` 既不是「max name_idx+1」，也不总是 = ids 数；它的语义还是没定
  （Cortana：932=ids=name_count；Outlook：774，ids 817，name_idx max 725）
- 结论：**先不追 res_map2 的 0x30**；其余 13 个文件按 ids 判定已自洽

## 27 日 05:50：21 个锚点按 id 排序 → name_idx **严格单调**（不是随机置换）

锚点排序后：

| id | 0 | 4 | 5 | 23 | 48 | 50 | 64 | 71 | 94 | 99 | 103 | 105 | 120 | 127 | 154 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| name_idx | 0 | 5 | 8 | 42 | 105 | 108 | 147 | 159 | 206 | 214 | 223 | 228 | 256 | 278 | 336 |

→ **单调递增**（那个可疑的 49→231 是唯一例外，基本可判是锚点配错）

⇒ name_idx 是「某种按 id 递增的**累计槽位**」：把 name_idx 当累计值看，得每 id 槽数：
- id 0..154：337 槽 / 155 ids ≈ **2.19 槽/id**
- 剩下的 615−336=279 槽 要分给 ids 155..931（777 ids）≈ 0.36 槽/id
⇒ **槽位集中在低 id**（低 id 更像 UI 资源名，高 id 更像 asset 文件）
下一步：找每个 id 的「槽数」来源（例如某张表按 id 存 count）→ 累计就是 name_idx

## 27 日 06:55：再确认 0x84 表不是按 id（tab[id] → name_idx = id+1，恒等+1）

- 对锚点 id 读 `tab[id]` → entries 的 name_idx 一律 = **id+1**（0→1, 4→5, 5→6, 23→24, 48→49 … 154→155）
  但锚点给的 name_idx 是 0,5,8,42,105,…,336（只有 id4 撞上）
- 也就是说：**0x84 表的行号是「另一种编号」**（与 id 差 1 的线性关系），而 entries 的 name_idx 只是那张表自己的序
  → 我们那个「en/zh item index = name_idx」的锚点跟「0x84 表行号」并非同一编号体系
- 这解释了之前很多矛盾的根源：**PRI 里至少有两套「名字编号」**（hnames 的 id 与 res_map2 的 name_idx），
  中间缺一个换算式；`tab[id] → id+1` 说明 res_map2 内部自洽（name_idx = row+1），但 row 与 hnames id 无关

## 27 日 07:20：整份文件里找不到 name_idx→id 的映射表（u16 和 u32 都扫了）

- 扫「615 项、值 < 932、互不相同」的 u16 数组：**0 命中**（之前扫 0..614 的置换也是 0）
- 扫 u32（4 字节步长）同条件：**0 命中**
⇒ 没有显式映射表；要么是算出来的，要么我们误解了 `name_idx` 的含义。
另一个可能（记下）：res_map2 的 `a` 分量可能只是「该 dataitem 内第几个 item」（每个 dataitem 都从 0 数到 614，
我们看到的 12 张 615 表全都是 0..614 升序，正好吻合这个解释）→ 那样的话 `a` 不是名字标识，
「name→item」的对应得另找（数据里没看到）。

## 27 日 07:50：拿 0x84 表的 count 当「每 id 槽数」也不对

- 锚点 id 处的 `tab[id].count` 一律 = **2**（这一段全是 2）；而 name_idx 的 Δ 是 5/3/34/63/3/39/12/47/8/9/5/28/22/58
- `Σ tabcount[0..154] = 310` vs name_idx(154)=336 —— 接近但不等于（若 /2 则 id4 对，id5 差 2）
⇒ 不是 count 累计。

## 27 日 08:25：两个小否证（非资产排名、记录文件序）

- 「name_idx = 非资产名（名字里没点）的排名」→ 0→0 ✓ 但 4→3 ✗(锚 5)、23→22 ✗(42) ⇒ 否
- hnames **记录在文件里的顺序不是按 id 排的**（rec index 对锚点：0→1104, 4→982, 5→985, 23→986, 48→984,
  50→987, 64→970, 71→974, 94→966, 99→995, 103→977, 105→978, 120→976, 127→1002, 154→980）
  → 按 rec index 排也不等于 name_idx
- 结论：Cortana 的 name_idx 规则仍未破解；已试过十余种（id/scope/字母/flag/非资产/累计/记录序…）

## 27 日 09:25：flag 子集求和到 615 的 168 个解全试了 —— 排名都对不上

- 取 count≥8 的 16 个 flag 值做子集和 = 615 → 168 个解
- 对每个解：挑出这些 flag 的记录、按 id 排序、算锚点的首次出现排名 → **每个解只对上 1 个锚点**（随机水平）
⇒ 「本地化记录 = 某些 flag 的记录」这个模型（无论哪个子集）都不成立

## 27 日 12:50：锚点表落盘 `uix/pri/cortana_anchors.json`（22 条）

- 从 Cortana XAML 的 `x:Uid` + 任意属性 `$文本` 自动重建，22 条 (id, name_idx, en, xaml)
- 新增的锚点：41→90 AutomaticRules、51→111 RepeatSundayCheckBox、53→116 BreakthroughRulesHeader、
  101→220 StartTimePicker、118→251 RepeatTuesdayCheckBox、122→267 TextsGroupHeader、168→355 RemindersHistory_Title
- 按 id 排序逐条检查单调：**22 条里 21 条严格单调，唯一例外 = id 49 → 231**
- 复核这个例外：`QuietHoursPage.xaml:117` 的 Button 写 `Content="$Breakthrough list"`，en 表里
  'Breakthrough list' 只在 **index 231** 出现（153 与 192 两张 615 表都是 231）→ 锚点本身没问题
- ⇒ 「name_idx 按 id 单调」只是（近似）规律，不是硬规律

## 27 日 12:45：把 49→231 换成「名字暗示的 107」后 → 22 锚点**完全单调**

- 观察：`QuietHoursPage_EditBreakthroughListButton` 的 XAML `$Breakthrough list` 给 en[231]；
  但 **en[107]='Edit breakthrough list'** 与 uid 名语义一致，且 48→105、49→107、50→108 完全顺
- 换用 107 后，22 个锚点按 id 排 **name_idx 严格单调**，且 `name_idx − id` 非降（1,3,19,49,57,58,58,60,63,
  83,88,112,115,119,120,123,133,136,145,151,182,187）
- 也就是「每个 id 平均多出 1.18 个槽」≈ 2.18 槽/id
- 对照 `cum records`（按 id 的记录累计）：4→9, 23→47, 48→97, 94→189, 154→309, 168→337
  —— 与 name_idx 交叉（低 id 时 name_idx < cumrecs，高 id 时 name_idx > cumrecs）→ **不是记录累计**
- anchors json 里给那条加了 alt_name_idx=107/alt_en

## 27 日 13:20：再放宽 `_valid` 两条 → OneDrive、Alarms 也自洽了（**勘误：当时写成 15/17，实为 13/17**）

- `kind <= 0x3fff`（去掉 `0x2000 <=` 下界）：Alarms 那批记录的 kind 是 0x11/0x15/0x17 这种小值
  → **OneDrive 变 OK**（718 recs / 607 ids = nc 607）
- `ch != 0`（原来要求 33..126）：Alarms 高 id 那批的「首字符」字段 = 272 / 304（非 ASCII）
  → **Alarms 变 OK**（2149 recs / 1976 ids = nc 1976）
- 现在 **13/17 自洽**（27 日 20:55 复核：distinct ids == nc 的有 13 个）；剩：Outlook（ids 817 / nc 774）、Maps（720 / 665）、Edge（1097 / 1008）——
  这三个都是 ids > nc，且 hnames 头第 2 数 == ids；`0x30` 的语义仍存疑；systemsettings.phone 基址 FAIL

## 27 日 13:55：systemsettings.phone 的基址问题（2908 条记录，分两「类」）

- `hnames_array` 得 2908 条（hnames 头第 2 数 1975 跟它不一样）；kind 高位分两类：
  **0x2xxx：1975 条**；**0x3xxx：933 条**
- 0x3xxx 那批：base **0xccbe** 下解出 `Files / Resources / App.xbf / Assets / View / VMInstance` 等（看着对）
- 0x2xxx 那批：同样 base 下解出来是 `nDescription\0ProxyAutoScriptTex` / `LocalCheckBox\0CellularDataUsag`
  / `:Windows.UI.Xaml.Au` 这种**错位**串（含 NUL，起点差几个字符）
  - 用「NUL 分隔 token + 首字符 + 长度」投票找 base：最高票还是 **0xccbe**（87/120）→ 说明 0x2xxx 的
    `str_off` 语义/起点跟 0x3xxx 不一样（或这批名字本来就带 NUL 分隔的多段路径）
  - 0x2xxx 名字看着像 `Windows.UI.Xaml.Automation]AutomationProperties...` 的 XAML 自动化属性路径
- ⇒ systemsettings.phone 仍 FAIL（这文件不是「一个池一个 base」的简单结构）

## 27 日 14:25：systemsettings.phone 的 0x2xxx 组仍解不出（池子在 0xdxxx 一带但起点没对上）

- 池子里确实有 `[using:Windows.UI.Xaml.Automation]AutomationProperties` 这种串（0xd1ac 附近，NUL 分隔）
- 用该位置反推 base（0x5cd1）读 0x2xxx 组：得到的是**错位的碎片**（`tings_M` / `ode_Off_NarratorText` …）
  → 起点没踩对；而且该组的 `ch`（首字符字段）与解出来的串首字符不一致（如 rec19 ch=83='S' 但串是 ':Windows…'）
- 试过「token 长度 = seg + 首字符」投票、两组记录 str_off 差的配对法 → 都 0 命中
- ⇒ 该文件暂挂；13/17 自洽，这一个 + Outlook/Maps/Edge 的 nc 语义留待以后

## 27 日 15:05：systemsettings.phone 找到**两个串池**（0xccbe / 0x1ccbe）

- 投票法（token 长度=seg 的起点 − str_off）找出两个基址：**0xccbe** 和 **0x1ccbe(=117950)**
- 覆盖率：0xccbe clean 2313/2908；0x1ccbe clean 1380/2908；**两者都 clean 785**；只 0xccbe 1528；只 0x1ccbe 595
- 新增 `pri_names.pool_bases()`：base_of 失败时用投票取 top-K 基址；`hnames()` 逐条记录挑第一个能解出可打印串的 base
  → 该文件现在 **2908 条全解码、1975 个 id**（之前直接抛 ValueError）
- 仍存问题：base 归属**有歧义**（785 条两个 base 都能解出可打印串）——没法只凭可打印性定谁对
  （0xccbe 下 `Files/Resources/App.xbf/...`；0x1ccbe 下 `RestrictBackgroundData.png/...`）
- res_map2 的 `0x30` = 1123 与 1975 个 id 也对不上（该文件还有 933 条 id 1..933 的第二套记录）→ 该文件的结构仍待整

## 27 日 15:25：**kind 3 记录 = 目录/scope 名**（kind 2 = 叶子资源名）

- 每个 hnames 里 kind 高位两类：kind2 = 叶子名（Cortana 932 = id 数），kind3 = **目录名**
  - Cortana kind3 例子：`cortanaapiresources`(id243) `Files`(258) `greetingsresources`(257)
    `remindersresources`(244) `remindersuiresources`(165)
  - Outlook kind3：`Files`(1) `hxcommintl`(2) `hxcalendarui`(45) `hxmailui`(62) `hxsharedui`(76)
- 也就是说 hnames 是「叶子 + 目录」两套；id 空间里两者都在
  → 之前 `full_len − seg_len − 1`（父路径长度）现在有实义：父路径 = 某个 kind3 目录名
- **新线索**：`name_idx` 的「累计槽位」可能和这种路径树（每个叶子带父目录）有关；下轮试着把
  完整路径（父目录名 + `\` + 叶子）拼出来，再看 name_idx 是不是按「路径」排的

## 27 日 15:55：**22 个锚点全是 kind3 记录**；kind2/kind3 其实是两套数组

- Cortana：kind2 = 932 条，id 0..931（全覆盖）；kind3 = 350 条，**id 1..350**（与 kind2 的 1..350 重叠）
  → 两个「数组」：`A: 932` / `B: 350`。hnames 头第 2 数 = 932 = A 的大小
- 22 个锚点的名字**全在 kind3（B）里**（如 id 4 QuietHoursPage_RepeatThursdayCheckBox、id 5 QuietHoursPage_RightNow…）
  kind2 是另一批名字：`Content` / `Text` / `Header` / `Name` / `Description` / `ContextMenu_*` / `badge.png` …
  → kind2 里像「XAML 属性名/通用名/文件名」，kind3 里像「有翻译的资源名」
- 之前「kind3 = 目录名」的说法**错**（那次只看头 5 条）；kind3 里既有 QuietHoursPage_* 也有 cortanaapiresources/Files
  这类目录名 —— 说明 kind 位不是「目录 vs 叶子」
- 待续：锚点 id 都 ≤168（kind3 的 350 里），而 name_idx 到 336/355 —— 「615 个本地化名」= 哪些？（350+265?）

## 27 日 16:25：`[def_hnamesx]` 头两个数解出来了 = **两套名字数组的大小**

对所有 17 个 PRI 都对上：

| 文件 | hdr 第1数 | kind3 条数 | hdr 第2数 | kind2 条数 |
|---|---:|---:|---:|---:|
| Cortana | 351 | 350 | 932 | 932 |
| Getstarted | 43 | 42 | 144 | 144 |
| Calculator | 6 | 5 | 16 | 16 |
| Edge | 573 | 572 | 1097 | 1097 |
| systemsettings.phone | 934 | 933 | 1975 | 1975 |
| Messaging | 291 | 290 | 6983 | 6983 |
| … 全部吻合 | | | | |

⇒ **hdr 第 1 数 = kind3 数组大小 + 1**（kind3 的 id 是 1 起）；**hdr 第 2 数 = kind2 数组大小**。
⇒ 之前「头第 1 个数 6/43/351 未知」→ 解了。

（OneDrive/Alarms 里还混了 kind 0 的记录：Alarms 2:1910 + 0:66 = 1976 = hdr2 ✓，
 说明我们把 kind 放宽后吃到的那批低 kind 记录确实属于 kind2 数组。）

## 27 日 16:55：kind3 数组 = 「资源名」前缀 + 「目录名」后缀

- 按 id 看 kind3 的名字：id 1..~258 都是资源名（`QuietHoursPage_*`、`ReminderPage_*`、`ContactTrigger`、
  `LocationTriggerEditor_*` …）；从 ~261 起变成目录名：`Icons`、`Desktop`、`answers`、`client-providers`、
  `debug`、`lib`、`node_modules` …
- 用锚点单调关系外推：name_idx=615 ↔ kind3 id ≈ **290**（斜率 2.13）—— 和「资源名→目录名」的边界吻合
- ⇒ 猜测：**「615 个本地化名」就是 kind3 里的资源名前缀那一段**（但 615 ≠ 350，还是「累计槽位」不是 1:1）
- 仍未破：name_idx 具体怎么由 (kind3 id, …) 算出来

## 27 日 17:25：把 kind3 的**完整路径**拼出来了（220/350），但按路径排序**不等于** name_idx

- 递归：kind3 的 `plen = full_len − seg_len − 1`，在 kind3 里找 `full_len == plen` 且唯一的当父
  → 拼出 220 条路径（如 `resources\QuietHoursPage_RightNow`、`remindersuiresources\RemindersHistory_Title`）
  存 `uix/pri/cortana_paths.json`
- 按路径字母序排名：QuietHoursPage_* 落在 138..162，而锚点 name_idx = 5..355 → **不是路径字母序**
- （剩下的 130 条拼不出是因为 plen 对应多个候选/父不在 kind3）

## 27 日 19:25：web_fetch 能用（web_search 401 但 web_fetch 200）—— 查了 MRM 官方文档

- `https://learn.microsoft.com/en-us/windows/win32/menurc/mrmresourcenames`：
  **资源名 = URI**：`ms-resource://<PFN>/<Root>/<Rest...>`（例子 `strings/foo`、`files/assets/logo.png`）
  - 约定：字符串资源放 `strings`、文件放 `files`、**resw 容器放 `resources`**；**XAML 的 x:Uid 就依赖 `resources` 约定**
  - 路径大小写不敏感；至少两段（Root + Rest）
  - ⇒ 我们的 `cortana_paths.json`（`resources\QuietHoursPage_RightNow`）与官方约定一致 ✓
- 另：`pri-indexing-reference`（MrmCreateResourceIndexer / MrmDumpPriFile 等 API 列表）、
  `pri-apis-custom-build-systems`、`how-rms-matches-and-chooses-resources` 等页面可查
- bing（cn）搜 `mrm_res_map2` 之类的词没结果；grep.app 被 Vercel 拦；无 gh CLI
- 仍没找到 PRI **二进制**布局的官方/开源说明（name_idx 语义还得自己推）

## 27 日 19:55：网页检索路线（web_fetch 可用，但搜索引擎几乎都不通）

- `cn.bing.com`：能取回页面，但引号查询没用，返回全是「MRM 质谱」之类（**搜不到** `mrm_decn_info` 之类）
- google.com / search.brave.com / duckduckgo：`web_fetch` 直接 fetch failed
- sourcegraph `.api/search/stream`：403 firewall block；grep.app：Vercel checkpoint 429
- GitHub code search 需要登录；无 gh CLI
⇒ 想找现成 PRI 二进制文档/实现这条路基本走不通；只能继续自己推

## 27 日 20:20：路径 trie 先序遍历（子节点按字母）→ 也不是 name_idx

- 把 `cortana_paths.json` 的 220 条路径建成 trie，DFS 前序（子节点字母序）编号 0..219：
  锚点落 138..162，而 name_idx 是 5..355 → 否
- （只 220 条路径，缺 130 条；但数量级也差太远）
- 已试过的 name_idx 假设累计：id 序 / scope 内 / 字母 / flag / 非资产 / 记录累计 / 路径字母序 / trie 先序 →
  **全否**。这条线暂时没有新思路


## 27 日 20:55：**勘误**——「15/17 自洽」是数错了，实为 **13/17**

- 用 `hnames()` + `resmap2()` 逐文件复核（判据 distinct ids == name_count）：
  13 OK：Calls 309、Messaging 6983、People 686、YellowPage 212、Cortana 932、Getstarted 144、Music 1951、
  OneDrive 607、Video 1487、Alarms 1976、Calculator 16、Camera 389、Store 981
  4 mismatch：Outlook 817/774、Maps 720/665、Edge 1097/1008、systemsettings.phone 1975/1123
- 17 − 4 = 13（13:20 那节自己列的例外就是 4 个，写成 15 是笔误）

## 27 日 21:20：`[mrm_decn_info]`（6856 B）里有 339 项的 (u16,u16) 表 —— 数量等于 dataitem 数

- res_map2 复核：entries 就是「按 name_idx 分组」的矩阵（name_idx 0 有 339 条 = 每个 dataitem 一条；
  数据项覆盖稀疏：299 个 name 有 66 条…），**entries 不带名字**；+0x84 的 932 行只是「name_idx → 其 entries 起点」的索引
  （行 0 = (2,65)，65 正好是第一个 name_idx=1 的 entry 下标）→ 名字不在 res_map2 里
- `[mrm_decn_info]`：头 16B tag + size 6856；接着一串 (offset,len) 对（0x28d/0x41、0x2ce/0xc3 …），
  然后是一张 **339 项 (u16,u16)** 表（(0,0),(1,1),(2,2),(4,2),(6,1),(7,2),(9,2),(11,1)…max 653）
  - 339 = dataitem 数，猜是「每 dataitem 的 decision 起点/类型」，还没解

## 27 日 21:50：hnames 第 6 个 u16（flag）不像小枚举，像个 hash；按它排序也不是 name_idx

- Cortana kind2 的 flag 分布：6:196、5:50、3:46、35:44、80:29 … 一直到 1092/1093 都有且各 1 次
  → 像 hash/杂值，不是「枚举位」
- 用 kind3 的 flag 排序取秩：锚点 rank 55/182/183/184/146/167/179/176 vs name_idx 355/8/42/108/90/206/336/223 → 否
- 另注意：同一 id 下 kind2/kind3 是两条不同名字（如 id41 kind2=MusicRecoPage_RecognitionStatus… / kind3=QuietHoursPage_AutomaticRules）

## 27 日 22:20：锚点在 hnames 数组里的**文件位置**都在 965..1005 附近（+1 个 647）

- 22 个锚点的 kind3 记录文件下标：982,985,986,965,973,987,981,967,970,974,966,995,991,977,978,983,976,1005,1002,980,647
  → 绝大多数挤在 965..1005 这一小段（id 却从 4 到 154）
- 顺序既不是文件序（name_idx 序 ↔ pos 序 不单调），也不是 id 序 → 两条都不是
- 也否掉「name_idx = 按 id 排的『被引用名』序号」：按锚点差分解，id 23→41 段要求 +47，
  但 17 个 id 最多 34 条记录 → 不可能

## 27 日 22:50：**Cortana name_idx 已排除假设总表**（免得以后重复试）

已否（22 锚点全不匹配或数学上不可能）：
1. id 序（name_idx = id）
2. scope/目录内序
3. 名字字母序（含 insensitivity）
4. 路径字母序（`cortana_paths.json`）
5. 路径 trie 先序（子节点字母序）
6. flag 值排序 / flag 子集累计（≤3 flag 组合全搜）/ 单 flag 值
7. 非资产（非 png/xbf）排名
8. 记录文件位置序 / 累计记录数（cumrecs 交叉）
9. kind3-only 排名（按 id 或按文件位）
10. 「按 id 排的被引用名序号」：差分要求 id23→41 段 +47 槽，但 17 个 id 最多 34 条记录 → 不可能
11. 0x84 表 count 累计 / 615 置换表（u16/u32 扫描）
12. 「id + 每 id 记录数累计」（= 2i 系）
13. 「item 序号 == name_idx」等直接等价假设

剩下的结构性事实（供以后）：name_idx 与 id 单调；name_idx−id ≈1→187（非降，≈2.1×id）；
22 锚点全是 kind3 记录且**文件位集中在 965..1005**（1 个 647）；
name_idx 空间 0..614 与「有 entries 的 name」个数一致（615），而 hnames 有 1282 条记录。

## 27 日 23:20：锚点复核 ✓（用 `pri.strings()` 的正确读法；顺带记一个坑）

- `dataitem` 的 item 偏移是相对 `O + 0x2c + 4*count`（**不是** section 起点）——自己手写读法容易读成垃圾；
  正解用 `pri.strings(d)`（内部处理 8 字节指针 item）
- 复核 10 个锚点的 en / zh 文本，语义都对得上：
  - 8 RightNow → en 'Right now' / zh '立即'
  - 90 AutomaticRules → 'Automatic rules' / '自动规则'
  - 223 Monday → 'Monday' / '星期一'；251 Tuesday；105 Wednesday
  - 336 RepeatsButtonHeader → 'Repeats' / '重复率'
  - 42 RightNowDescription → 'During quiet hours, Cortana handles your…'
  - 355 RemindersHistory_Title → 'History' / '历史记录'
- 另试 ord / ord-lower 字母序 rank：0 / 1 命中（也不对）

## 28 日 22:40：又一批 sort-key 暴力测试（对 1282 条 hnames 记录全量排序取秩）

试过并全 0 命中（22 锚点一个不中）：`(名长,id)`、`(full_len,id)`、`(seg_len,id)`、`(名字,id)`、`(id,kind)`、
`(−id)`、`(flag,id)` → 都不是 name_idx。
另：读 Getstarted 的解法记录（`name_idx` = 本地化 id 列表降序下标）想套 Cortana —— 但 Cortana 的
name_idx 随 id **升**、且每 id 约 2.19 槽，与「降序下标」不符；「615 个本地化 id」的集合也还没定出来。
