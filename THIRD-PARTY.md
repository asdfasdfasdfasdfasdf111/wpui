# 第三方参考（THIRD-PARTY）

本项目只把这些项目当**思路 / 格式参考**，没有复制它们的代码。
用到的是「文件格式怎么解」「工具链怎么组织」这类知识。

| 项目 | 作者 | 许可 | 用到的思路 | 是否复制代码 |
|---|---|---|---|---|
| cortana-xbf-recon | swim111 | Apache-2.0 | XBF 2.1 → XAML 的重建流程、XBF 六张表结构、往返校验思路 | 否 |
| XbfAnalyzer | misenhower | Apache-2.0 | XBF v1/v2 节点流解析的总体思路 | 否 |
| XbfDecompiler / LibXbf | TeamGnome | 见上游 | XBF v1 表结构（string/assembly/typeNS/type/property/xmlNS） | 否 |
| MicrosoftIris | ZuneDev | 见上游 | UIX（Microsoft.Iris Markup）运行时语义、Alignment 枚举 | 否 |

## 本项目自己的逆向成果

以下解析器与数据都是本项目自己从镜像里逆出来的，**不是**从上面项目复制：

- `uix/uix_parse.py`、`uix/uix_sections.py`、`uix/uix_disasm.py`、`uix/uix_vm.py` —
  UIB / DataTable / opcode 布局 / VM（对 W10M 10586 的 UIX 1289 版本）
- `uix/pri.py` — `mrm_pri2` PRI 文件解析（自写）
- `uix/appnames.json` — 从各包 `resources.pri` 的 zh-hans 字符串对齐得到的显示名
- `uix/trees/`、`uix/blobj/`、`uix/consts` 等 — 从镜像 UIB blob 反解的对象树 / 常量 / 类型表
- `native/` — SDL2 原生渲染器（UI 层）

## 许可声明

- 参考项目各自的版权与许可归其作者所有；本项目只在思路层面参考。
- 本项目的 UI 层用 WPUI Reference License v1.0（`LICENSE-UI`），后端用 GPL-2.0（`LICENSE-BACKEND`）。
