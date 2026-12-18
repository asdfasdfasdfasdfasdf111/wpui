# WPUI 项目铁律（任何 agent 进来先读这条）

**所有显示出来的数据必须能追到逆向来源**（UIB blob 偏移 / 树节点 / 镜像文件 / manifest 字段）。
不许：拍脑袋的数字、手写映射表、近似几何、拿别的资产冒充。

流程（先证据、后代码）：
1. 写证据账：`native/*-EVIDENCE.md` / `uix/README.md`，逐条 `observed / inferred / unknown`
2. 再写代码：每个硬编码值注释来源，或标 ASSUMED 并进 `native/EVIDENCE.json`
3. 跑自检：`python3 native/check_evidence.py`（已装成 `.git/hooks/pre-commit`，不过就提交不上去）

规则全文在 skill `wpui-reverse-only`（`~/.agents/skills/wpui-reverse-only/SKILL.md`）。
