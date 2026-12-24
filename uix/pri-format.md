# PRI (mrm_pri2) 结构笔记 — 2026-12-24 18:00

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
