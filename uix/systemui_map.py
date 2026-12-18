#!/usr/bin/env python3
"""uix/systemui_map.py — 生成 `uix/SYSTEMUI-MAP.md`（系统 UI 全景图）。

数据源（都在本目录）：
  sysui/inventory.json     708 个 UIB blob（含 objectStart/objectEnd/kind）
  uix_blob_names.json      708 个 blob 的 .uix 资源名（PE .rsrc 偏移对齐得到的）
  trees/*.json             200 个 uix-tree/1 近似对象树
  tree_view/*.html         200 个树页

输出：uix/SYSTEMUI-MAP.md
  屏幕/界面  →  blob(dll + uib_NN)  →  树页 file  →  nodes  →  状态
  + 200 棵树里 nodes 最多 / roots 最多的 15 个
  + 附录：全部 200 棵树、其它 dll 的 UI blob

用法：python3 systemui_map.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "SYSTEMUI-MAP.md")


# --------------------------------------------------------------------------- #
def load():
    inv = json.load(open(os.path.join(HERE, "sysui", "inventory.json"), "r", encoding="utf-8"))
    blobstat = {}
    for b in inv["blobs"]:
        if b["kind"] == "datatable":
            st = "datatable"
        elif b["objectStart"] == b["objectEnd"]:
            st = "empty"
        else:
            st = "blob"
        blobstat[(b["dll"], b["index"])] = st

    bn = json.load(open(os.path.join(HERE, "uix_blob_names.json"), "r", encoding="utf-8"))["blobs"]
    blobs = []          # (dll, index, resname_stem)
    for b in bn:
        rn = b.get("resname") or ""
        if not rn or rn.endswith(".UIB"):
            continue
        blobs.append((b["dll"], b["index"], rn[:-4]))

    trees = {}
    td = os.path.join(HERE, "trees")
    for fn in sorted(os.listdir(td)):
        if not fn.endswith(".json"):
            continue
        d = json.load(open(os.path.join(td, fn), "r", encoding="utf-8"))
        stem = fn[:-5]
        trees[stem] = {
            "stem": stem, "name": d.get("name"), "source": d.get("source"),
            "nodes": len(d.get("nodes") or {}), "roots": len(d.get("roots") or []),
            "classes": len(d.get("classes") or []),
            "insns": (d.get("meta") or {}).get("insns") or 0,
        }
    return blobstat, blobs, trees


def parse_src(src):
    p = (src or "").split("/")
    if p and p[0] == "startmenu":
        return "startmenu.dll", int(p[1].split("_")[1].split(".")[0])
    if len(p) >= 4 and p[0] == "sysui":
        return p[2] + ".dll", int(p[3].split("_")[1].split(".")[0])
    return "?", -1


def main():
    blobstat, blobs, trees = load()
    # blob 名查找表：stem -> [(dll, idx)]
    byname = {}
    for dll, idx, st in blobs:
        byname.setdefault(st, []).append((dll, idx))
    # (dll, idx) -> 树 stem
    tree_at = {}
    for stem, t in trees.items():
        dll, idx = parse_src(t["source"])
        tree_at[(dll, idx)] = stem

    def status_of(dll, idx, has_tree):
        st = blobstat.get((dll, idx), "?")
        if st == "empty":
            return "空"
        return "有树" if has_tree else "无树"

    def row_from_tree(stem):
        t = trees[stem]
        dll, idx = parse_src(t["source"])
        return {
            "display": stem, "dll": dll, "idx": idx, "stem": stem,
            "nodes": t["nodes"], "status": status_of(dll, idx, True),
        }

    def row_from_blob(dll, idx, stem):
        return {"display": stem, "dll": dll, "idx": idx, "stem": None,
                "nodes": None, "status": status_of(dll, idx, False)}

    def resolve(name, dll_pref=None):
        """name: 树 stem（优先）/ blob resname stem；可写成 'dll前缀:名字' 限 dll。"""
        out = []
        if dll_pref is None and ":" in name:
            dll_pref, name = name.split(":", 1)
        if dll_pref:
            dll_pref = dll_pref.lower().replace(".dll", "")
        if name in trees:
            dll, _ = parse_src(trees[name]["source"])
            if dll_pref is None or dll.lower().replace(".dll", "") == dll_pref:
                out.append(row_from_tree(name))
                return out
        for dll, idx in byname.get(name, []):
            if dll_pref is not None and dll.lower().replace(".dll", "") != dll_pref:
                continue
            st = tree_at.get((dll, idx))
            out.append(row_from_tree(st) if st else row_from_blob(dll, idx, name))
        return out

    def table(rows, first_col="名字"):
        h = ["| %s | dll | blob | 树 file | nodes | 状态 |" % first_col,
             "|---|---|---|---|---:|---|"]
        for r in rows:
            f = ("[%s.html](tree_view/%s.html)" % (r["stem"], r["stem"])) if r["stem"] else "—"
            nodes = str(r["nodes"]) if r["nodes"] is not None else "—"
            h.append("| %s | %s | uib_%02d | %s | %s | %s |" % (
                r["display"], r["dll"].replace(".dll", ""), r["idx"], f, nodes, r["status"]))
        return "\n".join(h)

    # ---------------------------------------------------------------- 统计
    tl = list(trees.values())
    top_nodes = sorted(tl, key=lambda t: (-t["nodes"], t["stem"]))[:15]
    top_roots = sorted(tl, key=lambda t: (-t["roots"], t["stem"]))[:15]
    n_tree_blob = sum(1 for t in tl if blobstat.get(parse_src(t["source"]), "?") == "blob")
    n_empty_tree = sum(1 for t in tl if blobstat.get(parse_src(t["source"]), "?") == "empty")
    n_blob_nontree = sum(1 for k, v in blobstat.items() if v == "blob") - n_tree_blob
    n_empty_all = sum(1 for v in blobstat.values() if v == "empty")
    n_dt = sum(1 for v in blobstat.values() if v == "datatable")
    dll_count = {}
    for t in tl:
        d = parse_src(t["source"])[0]
        dll_count[d] = dll_count.get(d, 0) + 1

    L = []
    A = L.append
    A("# SYSTEMUI-MAP — Windows 10 Mobile 10586 系统 UI 全景图")
    A("")
    A("> 生成：`uix/systemui_map.py`（只读 `sysui/inventory.json` + `uix_blob_names.json` + `trees/*.json`）。")
    A("> 「屏幕 / 界面 ↔ blob ↔ 树 ↔ 节点数」。树的节点数来自 `uix_tree.py` 的**近似对象树**"
      "（块级覆盖扫描，不是运行时真树；见 `trees/*.json` 的 `meta.note`）。")
    A("")
    A("状态图例：**有树** = 有 `trees/<NAME>.json`（+ `tree_view/<NAME>.html`）；"
      "**无树** = blob 有对象区（`objectStart<objectEnd`）但还没生成树（树只铺了 startmenu / ShellChrome / uixmobile 三个 dll）；"
      "**空** = `objectStart==objectEnd`（tag=0 的常量/类型表，没有字节码 —— 其中 %d 个仍生成了 1 个 `this` 节点的空树）。" % n_empty_tree)
    A("")
    A("| 数字 | 值 |")
    A("|---|---:|")
    A("| inventory blob 总数 | 708 |")
    A("| 其中有对象区（blob） | 523 |")
    A("| 其中「空」blob | %d |" % n_empty_all)
    A("| 其中 datatable（`_DATATABLE.UIB`） | %d |" % n_dt)
    A("| 有树的 blob | **%d**（%d 个有对象区 + %d 个空） |" % (len(trees), n_tree_blob, n_empty_tree))
    A("| 有对象区但无树 | %d |" % n_blob_nontree)
    A("| 树按 dll | %s |" % " · ".join("%s %d" % (k.replace(".dll", ""), v) for k, v in sorted(dll_count.items())))
    A("| 树合计 | nodes %d · roots %d · classes %d |" % (
        sum(t["nodes"] for t in tl), sum(t["roots"] for t in tl), sum(t["classes"] for t in tl)))
    A("")
    A("---")
    A("")

    USED = set()

    def section(title, desc, rows):
        A("### " + title)
        A("")
        if desc:
            A(desc)
            A("")
        A(table(rows))
        A("")
        for r in rows:
            if r["stem"]:
                USED.add(r["stem"])

    A("## 1. 屏幕 / 界面 → blob → 树 → 节点数")
    A("")

    section("1.1 开始屏 Start（startmenu.dll）",
            "开始屏的两个页面对象。",
            sum([resolve(n) for n in ["STARTPAGE", "APPLICATIONSPAGE"]], []))

    section("1.2 开始屏的骨架 — Grid / 卡片 / 数据 / 样式（startmenu.dll）",
            "开始屏磁贴网格的那套模型/适配器/样式（都是 startmenu.dll 的 47 棵树里的）。",
            sum([resolve(n) for n in [
                "GRID", "GRIDCELL", "GRIDDRAG", "GRIDDRAGMODEL", "GRIDDROP", "GRIDMODEL", "GRIDSCROLL",
                "GRIDADAPTER", "CELLADAPTER", "CELLTYPES", "FOLDERGRID", "FOLDERGRIDCELL", "FOLDERGRIDMODEL",
                "FLIPANDPAN", "LISTHELPERS", "METROICONCOUNTINDICATOR", "PERSONAHOST", "READERBOARDTEXT",
                "TOKENTEMPLATE", "TOKENTEMPLATES", "DATA", "MAIN", "STYLES", "CONTROLS"]], []))

    tile_rows = sum([resolve(n) for n in sorted(
        s for s in trees if s.startswith("TILETEMPLATE"))], [])
    tile_rows += sum([resolve(n) for n in [
        "TILEPINNEDNOTIFICATION", "FLIPTILE", "PEOPLETILE",
        "ShellControls:TILETEMPLATECONTACT", "ShellControls:TILETEMPLATECYCLE", "ShellControls:TILETEMPLATEGROUP"]], [])
    section("1.3 磁贴模板 TILETEMPLATE*（startmenu 21 + ShellControls 3 + 磁贴相关 3）",
            "开始屏的磁贴模板：startmenu 的 21 个 `TILETEMPLATE*` 都有树；"
            "`TILETEMPLATECONTACT/CYCLE/GROUP`(ShellControls) 与 `FLIPTILE`/`PEOPLETILE` 只有 blob 没树。",
            tile_rows)

    section("1.4 状态栏 / 系统托盘",
            "`STATUSTRAY*`（ShellChrome）+ `SYSTEMTRAY*`（系统托盘那套）+ `CLOCK`。",
            sum([resolve(n) for n in [
                "STATUSTRAY", "STATUSTRAYITEM", "SYSTEMTRAY", "SYSTEMTRAYBACKGROUND", "SYSTEMTRAYCLOCK",
                "SYSTEMTRAYCLOCKTEXT", "SYSTEMTRAYCOMPONENT", "SYSTEMTRAYDYNAMIC", "SYSTEMTRAYHELPER",
                "SYSTEMTRAYICON", "SYSTEMTRAYMOUSEINVOKEOVERLAY", "SYSTEMTRAYOVERLAYHOST",
                "SYSTEMTRAYSLIDER", "SYSTEMTRAYSTATICRESOURCES", "CLOCK"]], []))

    section("1.5 Action Center",
            "`ACTIONCENTER*` 面板族 + `QUICKACTION*` / `QUACTIONHANDLEBAR`。",
            sum([resolve(n) for n in [
                "ACTIONCENTERBUTTONPANEL", "ACTIONCENTERBUTTONPANELITEM", "ACTIONCENTERFLYOUTPANEL",
                "ACTIONCENTERHANDLEBAR", "ACTIONCENTERHOST", "ACTIONCENTERSHEEN", "ACTIONCENTERSLIDEDOWNPANEL",
                "QUICKACTIONCENTERVIEW", "QUICKACTIONBUTTON", "QUACTIONHANDLEBAR"]], []))

    section("1.6 锁屏 / 解锁",
            "`DEVICELOCK*` 6 个 + `LOCKAPP` / `UNLOCK` / `BIOMETRICUNLOCKFEEDBACK`。",
            sum([resolve(n) for n in [
                "DEVICELOCK", "DEVICELOCKCONTENT", "DEVICELOCKCREDENTIALS", "DEVICELOCKPOLICYUI",
                "DEVICELOCKSCREEN", "DEVICELOCKWALLPAPER", "LOCKAPP", "UNLOCK",
                "BIOMETRICUNLOCKFEEDBACK"]], []))

    section("1.7 任务切换器 / 任务栏",
            "",
            sum([resolve(n) for n in ["TASKSWITCHER", "TASKBAR"]], []))

    section("1.8 应用栏",
            "`APPLICATIONBAR*`：uixmobile 的 4 棵 + ShellChrome 的同名（`APPLICATIONBAR__ShellChrome`）"
            "+ `APPBARSIPHOST`。",
            sum([resolve(n) for n in [
                "APPLICATIONBAR", "APPLICATIONBARITEM", "APPLICATIONBARMENU",
                "APPLICATIONBAR__ShellChrome", "APPBARSIPHOST"]], []))

    section("1.9 SIP（输入面板）",
            "ShellChrome 的 `SIP` / `SIPHELPER`。",
            sum([resolve(n) for n in ["SIP", "SIPHELPER"]], []))

    kbd = sum([resolve(n) for n in ["KEYPAD", "KEYPADALPHANUMERIC",
                                    "PhoneShellUI:KEYPAD", "Phone:KEYPAD",
                                    "PhoneShellUI:SIMSECKEYPAD"]], [])
    kbd += sum([resolve("FingerKB:" + n) for n in [
        "FINGERKB", "KEYBOARDLAYOUTS", "KEYLAYOUTS", "KEYPRESSFEEDBACK", "ACCENTPICKER",
        "CARETPLACEMENT", "CARETSTICK", "DATATOMARKUP", "EMOJIPICKERVIEW", "MULTISIZE",
        "OTHERANIMATIONS", "STYLES", "VIEWMODEL"]], [])
    section("1.10 键盘 / 输入",
            "ShellChrome 的 `KEYPAD*`（有树）+ 电话的 keypad + FingerKB.dll 的 13 个键盘 blob（无树）。",
            kbd)

    A("### 1.11 Splash")
    A("")
    A("`SPLASHSTRINGS.UIX` 一共 **57** 个 blob（几乎每个 dll 一个），其中只有 ShellChrome 那个有树"
      "（`SPLASHSTRINGS`，source=`sysui/blobs/ShellChrome/uib_00.bin`，空 blob → 1 个 `this` 节点）；"
      "其余 56 个无树。另有 `RWSplashTrace.dll!RWSPLASHTRACE`（无树）。")
    A("")
    spl = sum([resolve(n) for n in ["SPLASHSTRINGS", "RWSplashTrace:RWSPLASHTRACE"]], [])
    A(table(spl))
    A("")
    for r in spl:
        if r["stem"]:
            USED.add(r["stem"])
    A("`SPLASHSTRINGS` 的分布（57 个）：见 `uix_blob_names.json` / `sysui/inventory.json`。")
    A("")

    uixm = [s for s in sorted(trees)
            if parse_src(trees[s]["source"])[0] == "uixmobile.dll" and s not in USED]
    section("1.12 常见控件（uixmobile.dll 的 %d 棵树，按 nodes 降序）" % len(uixm),
            "全站共用控件库：LIST / LABEL / PAGE / PANORAMA / BUTTON / CHECKBOX / EDITBOX …",
            [row_from_tree(s) for s in sorted(uixm, key=lambda s: (-trees[s]["nodes"], s))])

    misc = [s for s in sorted(trees)
            if parse_src(trees[s]["source"])[0] == "ShellChrome.dll" and s not in USED]
    misc_rows = [row_from_tree(s) for s in sorted(misc, key=lambda s: (-trees[s]["nodes"], s))]
    section("1.13 ShellChrome 其余界面（104 棵里除上面已列的全部 %d 棵，按 nodes 降序）" % len(misc_rows),
            "ShellChrome 里还没在上面出现的界面（附录 A 是 3 个 dll 的全量）。",
            misc_rows)

    A("## 2. 统计（200 棵树）")
    A("")
    A("### 2.1 nodes 最多的 15 个")
    A("")
    A("| # | 名字 | dll | blob | nodes | roots | classes | insns |")
    A("|---:|---|---|---|---:|---:|---:|---:|")
    for i, t in enumerate(top_nodes, 1):
        dll, idx = parse_src(t["source"])
        A("| %d | [%s](tree_view/%s.html) | %s | uib_%02d | %d | %d | %d | %d |" % (
            i, t["stem"], t["stem"], dll.replace(".dll", ""), idx, t["nodes"], t["roots"], t["classes"], t["insns"]))
    A("")
    A("### 2.2 roots 最多的 15 个")
    A("")
    A("| # | 名字 | dll | blob | roots | nodes | classes |")
    A("|---:|---|---|---|---:|---:|---:|")
    for i, t in enumerate(top_roots, 1):
        dll, idx = parse_src(t["source"])
        A("| %d | [%s](tree_view/%s.html) | %s | uib_%02d | %d | %d | %d |" % (
            i, t["stem"], t["stem"], dll.replace(".dll", ""), idx, t["roots"], t["nodes"], t["classes"]))
    A("")

    # ---------------------------------------------------------------- 附录
    A("---")
    A("")
    A("## 3. 附录")
    A("")
    A("### 3.1 附录 A — 全部 200 棵树（按 dll、nodes 降序）")
    A("")
    A("| 名字 | dll | blob | nodes | roots | classes | insns | 状态 |")
    A("|---|---|---|---:|---:|---:|---:|---|")
    for t in sorted(tl, key=lambda t: (parse_src(t["source"])[0], -t["nodes"], t["stem"])):
        dll, idx = parse_src(t["source"])
        st = status_of(dll, idx, True)
        A("| [%s](tree_view/%s.html) | %s | uib_%02d | %d | %d | %d | %d | %s |" % (
            t["stem"], t["stem"], dll.replace(".dll", ""), idx, t["nodes"], t["roots"],
            t["classes"], t["insns"], st))
    A("")

    # 其它 dll 的 UI blob（无树）
    import collections
    cnt = collections.Counter(d for d, _, _ in blobs)
    A("### 3.2 附录 B — 其它 dll 的 UI blob（无树，按 blob 数）")
    A("")
    A("树只铺了 startmenu / ShellChrome / uixmobile 三个 dll（200 个）。其余 dll 的 `.uix` blob 都只有名字，没树：")
    A("")
    A("| dll | .uix blob | 状态 | 例子 |")
    A("|---|---:|---|---|")
    for d, c in sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0])):
        if d in ("ShellChrome.dll", "uixmobile.dll", "startmenu.dll"):
            continue
        if c <= 2:
            continue
        names = sorted(st for dd, _, st in blobs if dd == d)
        sts = set(status_of(dd, i, False) for dd, i, _ in blobs if dd == d)
        A("| %s | %d | %s | %s |" % (d.replace(".dll", ""), c, "/".join(sorted(sts)),
                                     ", ".join(names[:6]) + (" …" if len(names) > 6 else "")))
    A("")
    A("（只列 `.uix` blob ≥3 的 dll；全部 127 个 dll / 581 个 `.uix` blob 见 `uix_blob_names.json`。"
      "很多 dll 只有 `SPLASHSTRINGS.UIX` + `_DATATABLE.UIB` 两个 blob。）")
    A("")
    A("### 3.3 复现")
    A("")
    A("```")
    A("python3 uix/systemui_map.py          # -> uix/SYSTEMUI-MAP.md")
    A("python3 uix/tree_view.py --all       # 200 个树页 + index.html（tree_view/）")
    A("```")
    A("")

    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", OUT, os.path.getsize(OUT), "bytes,", len(L), "lines")


if __name__ == "__main__":
    main()
