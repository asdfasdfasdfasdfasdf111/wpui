# WPUI — 许可证划分（LICENSES）

本仓库分两层授权：

| 层 | 目录 / 内容 | 许可 | 文件 |
|---|---|---|---|
| **系统后端** | `linux/`、`backend/`、`scripts/`（Linux 内核侧服务、构建、打包、部署脚本） | **GPL-2.0**（完全开源，可自由使用/修改/再分发；署名不是强制要求） | `LICENSE-BACKEND` |
| **UI 层** | `native/`、`uix/`、`tiles/`、`splash/`、`lockscreen/`、`fonts/`、`xaml-all/`、`html-apps/`、`shell/`、`oobe/`、`legacy/` 及所有逆向数据 / scene / XBF/XAML 反解结果 | **WPUI Reference License v1.0**：保留作者署名；不得直接复制任何代码或数据；允许借鉴思路 | `LICENSE-UI` |
| **参考项目** | 只参考思路、未复制代码的第三方项目 | 各自原有许可 | `NOTICE` / `THIRD-PARTY.md` |

说明：

- 目前仓库里的代码**全部是 UI 层 / 逆向数据**，还没有后端代码。将来新建 `linux/`、`backend/`、`scripts/` 下的代码按上表自动归入 GPL-2.0。
- 未在上表列出的文件，默认归 UI 层（WPUI Reference License），除非文件头另有声明。
- `LICENSE-BACKEND` 是 GNU GPL v2 的原文（来自 gnu.org）。
- 引用本项目的思路 / 格式 / 结论时，必须署名并附上仓库链接；不得直接搬运代码或数据。
