# UIX —— WP 壳（Start / ShellChrome / Action Center）的资源格式

`Windows\System32` 里 129 个 dll 带 UIB（`UIB\x1a`）资源；主要：
- `ShellChrome.dll` (105 处 UIB)、`startmenu.dll` (48)、`uixmobile.dll` (50)、`uixn.dll`、`uixrender.dll`
- `PhoneShellUI.dll` (24)、`ShellControls.dll` (21)、`MobileUIRes.dll` (7)
- 资源位数：`*1080x1920.dll`（`PhoneShellUIRes1080x1920`、`UIXMobileAssets1080x1920`、`StartAssets1080x1920`、`ShellChromeAssets1080x1920`）

本目录是 3 个小 dll 的 PE 资源抽出来的原样 blob（PE resource 解析脚本见对话）：
- `10__CONSTANTS.UIX.bin` (OobeAssets) / `10__SPLASHSTRINGS.UIX.bin` (PhoneShellUIRes)
- `10___DATATABLE.UIB.bin`
- 其它 `MUI__1.bin` / `16__1.bin` 是顺便抽到的

格式：`UIB\x1a` 魔数 + 大端计数 + UTF-16 名表（大量 0x79 填充），**没有明文元素名** → 要解 WP8 时代 DirectUI/UIX 的二进制格式，暂时没做。
（当年 WP 的 XAML 不是这种；这套 UIX 是 shell 的旧 DirectUI 标记）
