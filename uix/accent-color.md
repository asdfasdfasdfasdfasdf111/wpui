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
