# 强调色 PhoneAccentColor 在哪（2026-12-26 03:45 查）

结论：**镜像里没有直接的颜色值**，只有引用和「存哪」的名字。所以 `accent_color` 仍 unknown（现在用占位 #0078D4）。

- `Windows/System32/0000_ThemeResources.xaml`、`0000_70_/0000_71_/0100_*/0100_71_` 这 6 个 ThemeResources
  里出现 `PhoneAccentColor` —— **只是 `{ThemeResource PhoneAccentColor}` 引用**，没有字面值
  （`theme.json` 的 29 个 Phone*Color 也是这个文件抽的，里面不含 Accent）
- `Windows/System32/ShellControls.dll` 的字符串（@0x1200 起）里有 shell 设置存储的键名：
  `ShellServices` / `ThemesList` / `CurrentTheme` / **`CurrentAccent`** / **`AccentColorItemList`** /
  `RefershThemesAndAccents` / `ApplyTheme` / `ThemeProvid…`
  → 强调色是**运行时存在 shell 设置存储里的**（用户选的当前 accent + 可选列表），不是镜像常量
- `wpx.dll` @0xf4a68 有 `DefaultAccentColor` —— 但它旁边是 `<Setting Path="/Phone/…"/>` 的**设置项清单**
  （文本 XML），不是颜色值
- 两个注册表 hive（`config/SOFTWARE` 18MB、`config/SYSTEM`）里搜 `Accent`：只有 `AccentCharFactor`、
  `AccentTable`、`HaveAccentTableScore`、`AccentCharPenalty`（手写/键盘相关），**没有 AccentColor**
- 下一步（若还要找）：`ShellControls.dll` 里 `AccentColorItemList` 是怎么填的（可能硬编码色表在 dll 的
  资源/数据区），或者在镜像里找 shell 设置存储文件（用户级 hive 没在镜像里）。

## 27 日 10:25：又找了两处（还是没找到）

- `ShellControls.dll`（237568 B，已拷 /tmp/wpui-re/）里搜 WP 经典 accent 常量
  （#FFA4C400 lime / #FF60A917 / #FF008A00 / #FF1BA1E2 / #FF0050EF / #FF6A00FF / #FFAA00FF / #FFF472D0 /
   #FFD80073 / #FFE51400 / #FFFA6800 / #FFE3C800 / #FF825A2C / #FF6D6D6D … 的 LE 形式）：0 命中
  （唯一 hit 0xf8b7 是别的表里凑巧的 0x008A0000，不是色表）
- 整个 `Windows/` 目录 grep 这些 hex 的文本形式（1BA1E2 等 8 个）：**0 命中**
⇒ 维持原结论：accent 是运行时用户选的（`CurrentAccent`/`AccentColorItemList` 存在 shell 设置里），
   **镜像里没有字面色** → `accent_color` 仍 unknown

- 补充（10:50）：`grep SystemAccentColor` 在 `Windows/System32` 全目录 **无命中**；
  `0000_ThemeResources.xaml` 里 Accent 只有 6 处 `{StaticResource PhoneAccentColor}` 引用（PhoneAccentBrush 等），
  没有字面值。`Windows.UI.ApplicationTheme.dll` 没查（下一轮可看它是不是 accent 调色板的宿主）。

## 27 日 11:40：SOFTWARE hive 里找到了 accent 的**索引**（不是颜色）

- 新写了 `uix/regdump.py`（最小 REGF 读取器；cell 偏移相对 0x1000，root = 0x20 + 0x1000）
- `--find CurrentAccent` → `CurrentAccent` type=4(REG_DWORD) = **0xFFFFFFFF**（未设/无效）
- `--find DefaultAccent` → `DefaultAccent` = **5**（索引，不是颜色）
- 同一 hive 里还有这些名字（只是字符串，还没取到值）：
  `AccentDisplayNames` / `Assets`… `KidZoneAccentColorId` / `KidsCorner/DefaultThemeAccentColor` /
  `Theme/CustomAccentColor1..4{DisplayName,LightThemeColor,DarkThemeColor}` / `Theme/DefaultAccentColor`
- 结论不变：这些是**索引/名字**，没有 RGB 字面量 → accent 仍 unknown；下一步看 `AccentDisplayNames`/`Accents`
  是否是「索引 → 颜色」表（可能还是索引到某张表）

## 27 日 11:50：`Theme/...AccentColor...` 是**设置路径 key 名**，不是值；DEFAULT hive 也没有

- `Theme/CustomAccentColor1DisplayName` 等在 SOFTWARE hive 里是 **nk（key 名）**：
  该 key 下子键是 `AllowedAccess` / `Source` / `SourcePath`（典型的设置路径注册）
  ⇒ 它们是「设置项路径」，不是颜色值；`--find` 按值名找不到正是因为它们是 key 名
- `config/DEFAULT`（默认用户 hive，57KB）里搜 CurrentAccent / DefaultAccent / AccentColor：**0 命中**
- 总结：镜像里 accent 只有 (a) `{StaticResource PhoneAccentColor}` 引用 (b) 设置存储的键名/索引
  （CurrentAccent=0xffffffff、DefaultAccent=5）→ **没有 RGB 字面量** → accent_color 仍 unknown（占位 #0078D4 保留在 EVIDENCE unknown）
