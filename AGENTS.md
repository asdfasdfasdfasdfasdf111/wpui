# WPUI 项目铁律（任何 agent 进来先读这条）

**每次对话开始，第一件事：调用 `skill` 工具加载 `wpui-reverse-only`。** 本文件只是摘要，全文在
`~/.agents/skills/wpui-reverse-only/SKILL.md`。

**所有显示出来的数据必须能追到逆向来源**（UIB blob 偏移 / 树节点 / XBF / XAML / 镜像文件 / manifest / resources.pri）。
不许：拍脑袋的数字、手写映射表、近似几何、拿别的资产冒充、自造 UI 文案/图标/页面。

**UI 层不允许有自己手写的任何内容，必须与原版源码完全一致**：
- UI 定义只来自原版（XAML 反解 / UIX 树 / resources.pri / manifest / LayoutModification.xml）；
- 渲染器只是执行原版 UI 定义的运行时，不新增控件、不写死文案/颜色/尺寸/位置；
- 验收：XAML 往返（微软 `XamlBinaryWriter` 重编译回 XBF 与原 XBF 比对）；UIX 树逐节点对上 UIB 偏移。

项目性质：重构系统 —— WP 后端整套换掉（Linux 内核 + 我们自己的服务），**只还原前端 UI**；
交付物是**原生系统壳**（`native/`），**不是网页**，不兼容浏览器、不用 HTML 协议。

许可证：后端 GPL-2.0（`LICENSE-BACKEND`）；UI 层 WPUI Reference License v1.0（`LICENSE-UI`：保留署名；
不得直接复制代码/数据；允许借鉴思路）；参考项目只做思路参考，不复制代码（`NOTICE` / `THIRD-PARTY.md`）。

流程（先证据、后代码）：
1. 写证据账：`native/*-EVIDENCE.md` / `uix/README.md`，逐条 `observed / inferred / unknown`
2. 再写代码：每个硬编码值注释来源，或标 ASSUMED 并进 `native/EVIDENCE.json`
3. 跑自检：`python3 native/check_evidence.py`（已装成 `.git/hooks/pre-commit`，不过就提交不上去）
