#!/usr/bin/env python3
"""uix_layout.py —— 把 trees/*.json 里的布局属性「按数据算」成 2D 预览（layout_*.html）。

不是再画一遍对象树：这次按 Width/Height/MinimumSize/MaximumSize/Margins/Padding/
Alignment/Layout/CellSize 这些**布局属性**把盒子摆到 480×800 的画布上，尽量接近
「WP 开始屏」（磁贴方块网格 + 应用列表）的样子。

数据从哪来（每个盒子 hover 都能看到）：
  * data    —— 树里某节点某属性的原值（node / type / prop / raw 全列出来）
  * derived —— 由数据算出来的（比如 cell = (480 − 2·2 − 5·4)/6 = 76）
  * assumed —— 我们的假设（画布 480×800、tile 间隙 4px、没尺寸的盒子给个 20px …）

用法：
  python3 uix_layout.py                # → render/layout_startpage.html
                                       #   render/layout_gridcell.html
                                       #   render/layout_tiletemplate.html
  python3 uix_layout.py --out render
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TREES = os.path.join(HERE, "trees")
OUTDIR = os.path.join(HERE, "render")

# ---- 画布（假设） ----------------------------------------------------------- #
W, H = 480, 800
MARGIN = 2
GAP = 4
CELL = (W - 2 * MARGIN - 5 * GAP) / 6.0          # 6 列 → 76.0 px
GRID_TOP = 40


# --------------------------------------------------------------------------- #
# 树的小工具
# --------------------------------------------------------------------------- #
class Tree:
    def __init__(self, name):
        self.name = name
        with open(os.path.join(TREES, name + ".json"), "r", encoding="utf-8") as f:
            self.doc = json.load(f)
        self.nodes = self.doc.get("nodes") or {}

    def find(self, typ=None, name=None):
        out = []
        for nid, n in self.nodes.items():
            if typ is not None and n.get("type") != typ:
                continue
            if name is not None and (n.get("props") or {}).get("Name") != name:
                continue
            out.append(nid)
        return out

    def one(self, typ=None, name=None):
        r = self.find(typ=typ, name=name)
        if not r:
            raise KeyError("%s: 找不到 type=%r name=%r" % (self.name, typ, name))
        return r[0]

    def props(self, nid):
        return self.nodes.get(nid, {}).get("props") or {}

    def src(self, nid, props=None):
        """某节点的一组属性 → 来源条目。"""
        n = self.nodes.get(nid)
        if not n:
            return []
        p = n.get("props") or {}
        keys = props if props is not None else list(p.keys())
        out = []
        for k in keys:
            if k not in p:
                continue
            out.append({"n": nid, "t": n.get("type"), "p": k,
                        "raw": json.dumps(p[k], ensure_ascii=False), "how": "data"})
        return out


def D(note):
    return {"how": "derived", "note": note}


def A(note):
    return {"how": "assumed", "note": note}


def box(x, y, w, h, label, sub="", src=None, cls="", tip=""):
    return {"x": round(x, 1), "y": round(y, 1), "w": round(w, 1), "h": round(h, 1),
            "label": label, "sub": sub, "cls": cls, "src": src or [], "tip": tip}


def nums(v):
    """[a,b] / [a,b,c,d] → list of float，不是数值就 None。"""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return [float(v)]
    if isinstance(v, list) and v and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v):
        return [float(x) for x in v]
    return None


# --------------------------------------------------------------------------- #
# 开始屏（磁贴页 + 应用列表页）
# --------------------------------------------------------------------------- #
TILE_SAMPLE = [
    # col,row,w,h, template
    (0, 0, 2, 2, "TILETEMPLATEDEFAULT"),
    (2, 0, 2, 2, "TILETEMPLATEMETROCOUNT"),
    (4, 0, 2, 2, "TILETEMPLATECALENDAR"),
    (0, 2, 4, 2, "TILETEMPLATEMUSICVIDEO"),
    (4, 2, 2, 2, "TILETEMPLATEPEOPLE"),
    (0, 4, 2, 2, "TILETEMPLATEFLIP"),
    (2, 4, 2, 2, "TILETEMPLATECONTACT"),
    (4, 4, 1, 1, "TILETEMPLATEDEFAULT"),
    (5, 4, 1, 1, "TILETEMPLATEDEFAULT"),
    (4, 5, 1, 1, "TILETEMPLATEDEFAULT"),
    (5, 5, 1, 1, "TILETEMPLATEDEFAULT"),
    (0, 6, 6, 2, "TILETEMPLATELARGE"),
]
TILE_COLORS = ["#0078d4", "#00b7c3", "#00cc6a", "#ffb900", "#e74856",
               "#8e8cd8", "#ff8c00", "#5ac8fa", "#b69cff", "#35d0c0",
               "#7be07b", "#c586c0"]


def cell_size_table():
    """TILETEMPLATEFOLDER 的 CellSize 节点 → {(w,h): (name, nid)}"""
    t = Tree("TILETEMPLATEFOLDER")
    out = {}
    for nid, n in t.nodes.items():
        if n.get("type") != "CellSize":
            continue
        p = n.get("props") or {}
        if isinstance(p.get("Width"), (int, float)) and isinstance(p.get("Height"), (int, float)):
            out[(int(p["Width"]), int(p["Height"]))] = ("TILETEMPLATEFOLDER", nid, t)
    g = Tree("GRIDCELL")
    for nid, n in g.nodes.items():
        if n.get("type") == "CellSize":
            p = n.get("props") or {}
            if isinstance(p.get("Width"), (int, float)) and isinstance(p.get("Height"), (int, float)):
                out.setdefault((int(p["Width"]), int(p["Height"])), ("GRIDCELL", nid, g))
    return out


def build_tiles_canvas(T, csizes):
    boxes = []
    nodes = T.nodes

    # --- 全屏背景（StartPanoBackgroundPane → StaticBackgroundGraphic） -------
    n_bg = T.one(typ="GroupHeader", name="StaticBackgroundGraphic")
    p = T.props(n_bg)
    boxes.append(box(0, 0, W, H, "StaticBackgroundGraphic", "GroupHeader · " + n_bg + " · 全屏背景层",
                     T.src(n_bg) + [D("Alignment[1,1] → 左上锚；Margins[3]=-9999 → 底边延伸到屏外（全屏）")],
                     cls="bg"))

    # --- 顶部 GroupHeaderDivider（HidingPanoramaPane） ----------------------
    n_div = T.one(typ="GroupHeaderDivider", name="DropTargetActive/PageAnimationContext")
    boxes.append(box(0, 0, W, 24, "DropTargetActive/PageAnimationContext",
                     "GroupHeaderDivider · " + n_div,
                     T.src(n_div) + [A("高 24px（树里没有尺寸）")], cls="divider"))

    # --- TileGrid 区域（QuickLaunchPane） -----------------------------------
    n_grid = T.one(typ="TileGrid")
    boxes.append(box(MARGIN, GRID_TOP, W - 2 * MARGIN, 8 * (CELL + GAP) - GAP,
                     "TileGrid  ·  CollapseFolderRequested/InKidZone",
                     "TileGrid · " + n_grid + " · QuickLaunchPane",
                     T.src(n_grid) + [D("6 列 × CELL(76) + 5×GAP(4) + 2×MARGIN(2) = 480"),
                                      D("CELL = (480 − 2·2 − 5·4)/6 = 76 px"),
                                      A("行高 = CELL + GAP = 80；示例 8 行")],
                     cls="region"))

    # --- 磁贴样例 ------------------------------------------------------------
    for i, (c, r, wc, hc, tmpl) in enumerate(TILE_SAMPLE):
        x = MARGIN + c * (CELL + GAP)
        y = GRID_TOP + r * (CELL + GAP)
        w = wc * CELL + (wc - 1) * GAP
        h = hc * CELL + (hc - 1) * GAP
        cs = csizes.get((wc, hc))
        src = []
        if cs:
            tname, nid, ttree = cs
            src = ttree.src(nid) + [D("%s CellSize {Width:%d, Height:%d} → 占 %d×%d 格" % (tname, wc, hc, wc, hc))]
        src.append(D("x = 2 + col·(76+4)，y = 40 + row·(76+4)；w = %d·76 + %d·4" % (wc, wc - 1)))
        src.append(A("磁贴实例本身是数据绑定生成的，树上没有 → 模板名/示例位置都是示意"))
        boxes.append(box(x, y, w, h,
                         (tmpl or "Tile"), "%d×%d 格 · %d×%d px" % (wc, hc, round(w), round(h)),
                         src, cls="tile c%d" % (i % len(TILE_COLORS)),
                         tip=("CellSize 来自 " + (cs[2].name + " " + cs[1] if cs else "无"))))

    # --- 底部 PanoramaNavigation：PressBackground 44px + 当前页点 16×16 -----
    n_nav = T.one(typ="downloadState", name="PressBackground")
    pn = T.props(n_nav)
    hh = nums(pn.get("MaximumSize"))
    navh = hh[1] if hh and len(hh) == 2 else 44
    boxes.append(box(0, H - navh, W, navh, "PressBackground",
                     "downloadState · " + n_nav + " · PanoramaNavigation",
                     T.src(n_nav, ["MaximumSize", "MinimumSize"]) + [D("h = MaximumSize[1] = %g" % navh)],
                     cls="nav"))

    n_dot = T.one(typ="ColoredGraphic")
    nd = T.props(n_dot)
    sz = nums(nd.get("MaximumSize")) or [16.0, 16.0]
    boxes.append(box(W - sz[0] - 10, H - navh + (navh - sz[1]) / 2, sz[0], sz[1],
                     "●", "HorizontalScrollerCurrentPosition · " + n_dot,
                     T.src(n_dot) + [D("w,h = MaximumSize = [%g,%g]" % (sz[0], sz[1]))],
                     cls="dot"))

    # --- 当前页的 panorama 页脚说明 -----------------------------------------
    boxes.append(box(250, H - navh + 12, 200, 20, "Panorama 页 0（磁贴）", "Panorama · " + T.one(typ="Panorama"),
                     T.src(T.one(typ="Panorama"), ["Name", "PanelNavigation"]) + [A("文字仅为标注")], cls="tag"))

    return {"title": "开始屏 · 磁贴页（Panorama page 0）",
            "sub": "STARTPAGE 的 QuickLaunchPane(TileGrid) + StartPanoBackgroundPane + PanoramaNavigation",
            "w": W, "h": H, "boxes": boxes}


def build_apps_canvas(T):
    """应用列表页（ApplicationListPane → ApplicationsPage）"""
    boxes = []
    # search bar
    n_sb = T.one(typ="SearchBarUI")
    boxes.append(box(0, 8, W, 40, "SearchBarUI  " + (T.props(n_sb).get("Name") or ""),
                     "SearchBarUI · " + n_sb + " · ApplicationListPane",
                     T.src(n_sb) + [A("高 40px（树里没有尺寸）")], cls="search"))

    # "Index" 分组头：44px
    n_idx = T.one(typ="downloadState", name="Index")
    pi = T.props(n_idx)
    h44 = nums(pi.get("MaximumSize"))
    hh = h44[1] if h44 and len(h44) == 2 else 44.0
    boxes.append(box(0, 52, W, hh, "Index", "downloadState · " + n_idx,
                     T.src(n_idx, ["MinimumSize", "MaximumSize", "Margins", "Layout"]) +
                     [D("h = MaximumSize[1] = %g ; Margins[3] = %g" % (hh, (nums(pi.get("Margins")) or [0, 0, 0, 0])[3]))],
                     cls="header"))

    # 分组头里的 Label + ClearButton
    n_lbl = T.one(typ="Label", name="FocusedItem")
    boxes.append(box(150, 52, 190, hh, "FocusedItem", "Label · " + n_lbl + " · 对齐 [2,2]",
                     T.src(n_lbl, ["Alignment", "LayoutInput", "AutomationId"]) + [A("按 Alignment[2,2] 摆中间")],
                     cls="text"))
    n_clr = T.one(typ="ClearButton", name="FocusedItemAppListType")
    boxes.append(box(W - 52, 52, 48, hh, "清除", "ClearButton · " + n_clr,
                     T.src(n_clr, ["LayoutInput", "AutomationId"]) + [A("w=48 假定，LayoutInput=Right 贴右")], cls="btn"))

    # 列表行（44px/行，来自 n41 / n64 / n125 / n116 的 Min/Max）
    n_row44 = [i for i in T.find(typ="downloadState") if nums(T.props(i).get("MaximumSize")) == [0.0, 44.0]]
    row_src = []
    for i in n_row44[:2]:
        row_src += T.src(i, ["MinimumSize", "MaximumSize"])
    y = 52 + hh + 8
    for k in range(4):
        boxes.append(box(0, y, W, 44, "app row %d" % (k + 1), "List · 行高 44px",
                         row_src + [D("h = MaximumSize[1] = 44（n22 / n41 / n64 / n125 都是 [0,44]）"),
                                    A("行的名字/图标是数据绑定 → 示例占位")],
                         cls="row"))
        y += 44 + 2

    # 1px 分组分隔线：GroupHeader FilterListHelper Min/Max [0,1]
    n_sep = T.one(typ="GroupHeader", name="FilterListHelper")
    boxes.append(box(0, y + 6, W, 1, "", "GroupHeader FilterListHelper · " + n_sep + " → Min/Max [0,1]",
                     T.src(n_sep, ["Alignment", "MinimumSize", "MaximumSize"]) +
                     [D("h = MaximumSize[1] = 1 px（数据里唯一的分隔线尺寸）")], cls="line"))
    y += 16

    # 字母分组头（Label AlphabeticGroupHeaders / GroupHeaderDivider Home）
    n_gh = T.one(typ="Label", name="AlphabeticGroupHeaders")
    boxes.append(box(0, y, W, 30, "AlphabeticGroupHeaders", "Label · " + n_gh + " · AutomationId=TitleLabel",
                     T.src(n_gh, ["AutomationId", "Style"]) + [A("高 30px 假定")], cls="grouplbl"))
    y += 34

    # 3 行 app
    for k in range(3):
        boxes.append(box(0, y, W, 44, "app row %d" % (k + 5), "List · 行高 44px", row_src, cls="row"))
        y += 44 + 2

    # focused 行：n125 44px → HorizontalFlow → Label + ColoredGraphic 16×16
    n_foc = T.one(typ="downloadState", name="FocusedItemAppListType")
    boxes.append(box(0, y + 6, W, 44, "FocusedItemAppListType", "downloadState · " + n_foc,
                     T.src(n_foc, ["MinimumSize", "MaximumSize"]), cls="row sel"))
    n_cg = T.one(typ="ColoredGraphic", name="ContextMenu")
    boxes.append(box(W - 24, y + 6 + 14, 16, 16, "", "ColoredGraphic ContextMenu · " + n_cg,
                     T.src(n_cg, ["Alignment", "Margins"]) + [A("16×16 假定")], cls="dot").copy() | {"y": y + 6 + 14})

    # 右边 48×44 按钮（n117）
    n_btn = T.one(typ="downloadState", name="RecentlyAddedMoveSize")
    pb = T.props(n_btn)
    ms = nums(pb.get("MaximumSize")) or [48.0, 44.0]
    boxes.append(box(8, 560, ms[0] + 2, ms[1], "48×44", "downloadState · " + n_btn + " · RecentlyAddedMoveSize",
                     T.src(n_btn, ["MinimumSize", "MaximumSize"]) +
                     [D("w,h = Min/Max = [%g,%g]（数据里唯一的 48×44 按钮）" % (ms[0], ms[1])),
                      A("位置示意（树里 LayoutInput 指向的 n10x 没解出来）")], cls="btn"))

    boxes.append(box(8, H - 30, 240, 20, "应用列表 · 页 1（ApplicationsPage）", "Panorama 第 2 页",
                     [A("标注")], cls="tag"))
    return {"title": "应用列表（ApplicationsPage）", "sub": "STARTPAGE 的 ApplicationListPane（ApplicationsPage n27）· 行高/分隔线都来自 APPLICATIONSPAGE",
            "w": W, "h": H, "boxes": boxes}


# --------------------------------------------------------------------------- #
# GRIDCELL：格子与尺寸词表
# --------------------------------------------------------------------------- #
def build_gridcell_canvas(G, csizes):
    boxes = []
    """左：1×1 小格（GRIDCELL CellSize {1,1}）；右：TILETEMPLATEFOLDER 的 CellSize 词表。"""
    # 1x1 cell: 76x76（与开始屏同一套 CELL）
    n_cs = None
    for nid in G.find(typ="CellSize"):
        p = G.props(nid)
        if p.get("Width") == 1 and p.get("Height") == 1:
            n_cs = nid
    boxes.append(box(20, 20, CELL, CELL, "1×1", "CellSize · " + str(n_cs) + " · GRIDCELL",
                     G.src(n_cs) + [D("CELL = 76（与 layout_startpage 同一套）")], cls="tile c0"))
    # 带 Padding / MinimumSize 的 Root 盒（n14）
    for nid, n in G.nodes.items():
        p = n.get("props") or {}
        if n.get("type") == "downloadState" and p.get("Name") == "Root" and "Padding" in p:
            boxes.append(box(20, 110, CELL, CELL, "Root", "downloadState · " + nid + " · Padding / MinimumSize",
                             G.src(nid, ["Padding", "MinimumSize"]) +
                             [A("Padding [0,0,-1,-1] → 负值按 0 画；1×1 格 = 76×76")], cls="cellpad"))
        if n.get("type") == "downloadState" and p.get("Name") == "Root" and p.get("Layout") == "Anchor":
            boxes.append(box(20, 200, CELL * 2, 26, "Root (Anchor)", "downloadState · " + nid + " · Layout=Anchor",
                             G.src(nid, ["Layout"]), cls="region"))
    # 词表：所有 CellSize（TILETEMPLATEFOLDER）
    y = 260
    for (w, h), (tname, nid, ttree) in sorted(csizes.items()):
        if (w, h) == (1, 1):
            continue
        sw = min(w, 6) * 40 - 4
        sh = min(h, 3) * 28 - 4
        boxes.append(box(20 + (0 if w < 4 else 0), y, sw, sh,
                         "%d×%d" % (w, h), "%s %s" % (tname, nid),
                         ttree.src(nid) + [D("按 40×28 一格缩放（示意比例）")], cls="tile c%d" % (w % len(TILE_COLORS))))
        y += 66
    boxes.append(box(240, 20, 220, 20, "CellSize 词表（TILETEMPLATEFOLDER）", "",
                     [A("分组标题")], cls="tag"))
    return {"title": "GRIDCELL · 格子 / CellSize 词表", "sub": "GRIDCELL 的 CellSize{1,1} + TILETEMPLATEFOLDER 的 7 个 CellSize（2×2 / 3×2 / 3×3 / 4×2 / 6×2 / 6×3）",
            "w": 480, "h": 700, "boxes": boxes}


# --------------------------------------------------------------------------- #
# TILETEMPLATEDEFAULT：按 Alignment 摆一个 1×1 磁贴
# --------------------------------------------------------------------------- #
def build_tile_canvas(T):
    boxes = []
    X0, Y0, SZ = 40, 56, CELL * 2            # 2×2 格 = 152 px

    boxes.append(box(24, 22, 360, 20, "TILETEMPLATEDEFAULT · this:TILETEMPLATEDEFAULT",
                     "1 个 tile 假设 = 2×2 格（152×152）", [A("tile 尺寸假设 2×2 格；TileSize=?sym#3 没解出来")], cls="tag"))

    # tile 本体
    boxes.append(box(X0, Y0, SZ, SZ, "", "", [A("tile 盒 152×152（假设）")], cls="tile c0"))

    # BackgroundGraphic: Layout=Dock, HorizontalAlignment=1 → 撑满
    n_bg = T.one(typ="GroupHeader", name="BackgroundGraphic")
    boxes.append(box(X0 + 2, Y0 + 2, SZ - 4, SZ - 4, "BackgroundGraphic",
                     "GroupHeader · " + n_bg + " · Layout=Dock, HorizontalAlignment=1",
                     T.src(n_bg) + [D("Layout=Dock → 撑满 tile（x,y,w,h 都来自这个 Dock 假设）")], cls="bg"))

    # Badge: Alignment [3,3] → 右下
    n_b = T.one(typ="BadgeCountOrGlyph")
    boxes.append(box(X0 + SZ - 32, Y0 + SZ - 32, 26, 26, "Badge", "BadgeCountOrGlyph · " + n_b,
                     T.src(n_b) + [D("Alignment [3,3] → 右下角；26×26 假定")], cls="badge"))

    # ShortNameTextPanel: Alignment [1,3] → 左下
    n_p = T.one(typ="downloadState", name="ShortNameTextPanel")
    boxes.append(box(X0 + 4, Y0 + SZ - 40, SZ - 60, 34, "ShortNameTextPanel", "downloadState · " + n_p,
                     T.src(n_p) + [D("Alignment [1,3] → 左下；LayoutInput=Client → 撑宽（宽=slightly）"),
                                   A("高 34 假定")], cls="text"))

    # ShortNameText: BoundsType 7, Style -> n9
    n_t = T.one(typ="Invoke_Invoke")
    boxes.append(box(X0 + 8, Y0 + SZ - 30, SZ - 76, 22, "ShortNameText", "Invoke_Invoke · " + n_t + " · BoundsType 7",
                     T.src(n_t, ["BoundsType", "Style"]) + [A("w/h 假定")], cls="text small"))

    # Style → RecentlyAlpha 的 callout
    n_s = T.one(typ="RecentlyAlpha")
    boxes.append(box(220, Y0, 236, 88, "Style → RecentlyAlpha (" + n_s + ")",
                     "FontFace / FontSize = ?static.* （静态属性没解出来）",
                     T.src(n_s) + [D("ShortNameText.Style = \"%s\" → 这是它的 Style 对象" % n_s)], cls="callout"))

    # 其它节点：HighContrastBorder（没尺寸）
    n_hb = T.one(typ="GroupHeader", name="HighContrastBorder")
    boxes.append(box(220, Y0 + 100, 236, 30, "HighContrastBorder", "GroupHeader · " + n_hb + " · StretchingPolicy=1",
                     T.src(n_hb) + [A("无尺寸/可见性属性 → 没画进 tile")], cls="text small"))

    # Alignment 枚举解释表（假设）
    rows = [
        ("[1,1]", "左 / 上（Near）", "StaticBackgroundGraphic n87、BackgroundParallax n46"),
        ("[1,3]", "左 / 下（Near·Far）", "ShortNameTextPanel n7 → ShortNameText n8"),
        ("[3,3]", "右 / 下（Far）", "BadgeCountOrGlyph n6"),
        ("[3,2]", "右 / 中", "GridRearrangeActive n100"),
        ("[2,2]", "中 / 中", "Label FocusedItem n23"),
        ("[4,4]", "Client（撑满）", "GroupHeader FilterListHelper n28"),
    ]
    boxes.append(box(24, 248, 400, 20, "Alignment 枚举解释（假设，没有 enum 表）", "", [A("枚举含义是假设")], cls="tag"))
    yy = 272
    for v, mean, who in rows:
        boxes.append(box(24, yy, 52, 22, v, "", [A("枚举含义是**假设**")], cls="tag"))
        boxes.append(box(84, yy, 420, 22, mean + "   ← " + who, "", [A("假设")], cls="tag2"))
        yy += 26
    return {"title": "TILETEMPLATEDEFAULT · 一个磁贴（按 Alignment 摆）",
            "sub": "TILETEMPLATEDEFAULT 的 9 个节点：this:TILETEMPLATEDEFAULT → GroupHeader Root →{ HighContrastBorder, BackgroundGraphic →{ Badge, ShortNameTextPanel → ShortNameText(Style→RecentlyAlpha) } }",
            "w": 480, "h": 470, "boxes": boxes}


# --------------------------------------------------------------------------- #
# HTML
# --------------------------------------------------------------------------- #
CSS = r"""
:root{--bg:#000;--fg:#fff;--dim:#8a8f98;--line:#23262b;--accent:#0078d4}
*{box-sizing:border-box}
html,body{margin:0;background:#000;color:#fff}
body{font:12px/1.45 "Segoe UI",-apple-system,BlinkMacSystemFont,Roboto,Helvetica,Arial,sans-serif;padding:0 0 70px}
header{padding:12px 18px 10px;border-bottom:1px solid var(--line)}
h1{font-size:14px;margin:0 0 4px;letter-spacing:.07em;text-transform:uppercase;font-weight:600}
h1 .nm{color:var(--accent);margin-left:8px}
.sub{color:var(--dim);font-size:11.5px;margin:0 0 6px}
.legend{display:flex;gap:12px;flex-wrap:wrap;font-size:11px;color:var(--dim)}
.legend b{color:#fff;font-weight:600}
.k-data{color:#7be07b}.k-derived{color:#ffc857}.k-assumed{color:#ff9f43}
main{padding:14px 18px}
.stage{display:flex;gap:28px;flex-wrap:wrap;align-items:flex-start}
.canv h2{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--dim);margin:0 0 3px;font-weight:600}
.canv .cap{font-size:11px;color:#5f6870;margin:0 0 6px;max-width:480px}
.page{position:relative;border:1px solid #2a2f35;background:#050607;overflow:hidden}
.bx{position:absolute;overflow:hidden;border:1px solid #3a4048;background:#101317;font-size:10.5px;
    color:#e6ebf0;padding:2px 4px;cursor:pointer;transition:outline-color .1s}
.bx:hover{outline:2px solid var(--accent);z-index:9}
.bx .bl{display:block;font-weight:600;font-size:10.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.bx .bs{display:block;font-size:9.5px;color:#8a8f98;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.bx.tile{color:#fff;border-color:rgba(255,255,255,.35);background:#0078d4}
.bx.tile .bl{font-size:10px}.bx.tile .bs{color:#dce7f0}
.bx.c0{background:#0078d4}.bx.c1{background:#00b7c3}.bx.c2{background:#00cc6a}.bx.c3{background:#c79500}
.bx.c4{background:#c2404d}.bx.c5{background:#6a66c9}.bx.c6{background:#c46a00}.bx.c7{background:#2f7fb8}
.bx.c8{background:#8e7bd6}.bx.c9{background:#1c8f8a}.bx.c10{background:#4d8a37}.bx.c11{background:#96448f}
.bx.bg{border-color:#2f3a44;background:#0a0d10;color:#9fb0bd}
.bx.region{border:1px dashed #333b44;background:transparent;color:#7d8b97}
.bx.divider{background:#1a1f25;border-color:#2a333c;color:#8a8f98}
.bx.nav{background:#0d1116;border-color:#2a333c;color:#8a8f98}
.bx.dot{background:#fff;border:none;padding:0;border-radius:50%}
.bx.header{background:#1d1a2e;border-color:#3a3560;color:#cfc6ff}
.bx.row{background:#101418;border-color:#232b33;color:#9aa7b5}
.bx.row.sel{border-color:#4a6b8a;background:#12202c}
.bx.text{background:transparent;border:none;color:#e6ebf0;padding:2px 4px}
.bx.text.small{font-size:9px;color:#a9b6c2}
.bx.text.style{color:#ff7ad9;border:1px dashed #5a3f5a}
.bx.tag{background:transparent;border:none;color:#8a8f98;font-size:11px;padding:0}
.bx.tag2{background:transparent;border:none;color:#9aa7b5;font-size:11px;padding:0}
.bx.btn{background:#1c2733;border-color:#34506b;color:#bfe0ff}
.bx.line{background:#5ac8fa;border:none;padding:0}
.bx.grouplbl{background:transparent;border:none;color:#b69cff;font-weight:600;padding:2px 4px}
.bx.search{background:#161b21;border-color:#2b333c;color:#9aa7b5}
.bx.badge{background:#c2404d;border-color:#fff;color:#fff}
.bx.cellpad{border:1px dashed #5a4a2a;background:#191408;color:#e0c98a}
.bx.callout{border:1px dashed #5a3f5a;background:#120d12;color:#ff9ee0}
#tip{position:fixed;left:0;top:0;max-width:460px;background:#0b0e11;border:1px solid #3a4652;
     padding:6px 9px;font-size:11px;line-height:1.5;display:none;z-index:50;pointer-events:none;
     box-shadow:0 4px 18px rgba(0,0,0,.7)}
#tip .th{font-weight:600;color:#fff;margin-bottom:3px;white-space:normal}
#tip .row{white-space:normal;color:#b8c4d0}
#tip .k{font-family:ui-monospace,Menlo,Consolas,monospace;color:#7cc0f5}
#tip .d{color:#ffc857}#tip .a{color:#ff9f43}#tip .s{color:#7be07b}
#tip hr{border:0;border-top:1px solid #232b33;margin:3px 0}
table.src{border-collapse:collapse;margin-top:18px;font-size:10.5px;width:100%;max-width:1400px}
table.src th{text-align:left;color:var(--dim);font-weight:500;font-size:10px;text-transform:uppercase;
             letter-spacing:.06em;border-bottom:1px solid #23262b;padding:2px 8px 2px 0}
table.src td{border-bottom:1px solid #16191d;padding:2px 8px 2px 0;vertical-align:top;color:#b8c4d0}
table.src td.n{font-family:ui-monospace,Menlo,Consolas,monospace;color:#7cc0f5;white-space:nowrap}
table.src td.h{color:#8a8f98;white-space:nowrap}
table.src tr:hover td{background:#0e1216}
h3{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--dim);margin:22px 0 4px;font-weight:600}
footer{position:fixed;left:0;right:0;bottom:0;background:rgba(0,0,0,.93);border-top:1px solid var(--line);
       font-size:10.5px;color:#5f6870;padding:4px 18px}
"""

JS = r"""
(function(){
  var D = JSON.parse(document.getElementById('data').textContent);
  var stage = document.getElementById('stage');
  function esc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');}
  D.canvases.forEach(function(cv, ci){
    var wrap = document.createElement('div'); wrap.className = 'canv';
    var h = '<h2>' + esc(cv.title) + '</h2><div class="cap">' + esc(cv.sub||'') + '</div>';
    h += '<div class="page" style="width:'+cv.w+'px;height:'+cv.h+'px">';
    cv.boxes.forEach(function(b, bi){
      h += '<div class="bx ' + (b.cls||'') + '" style="left:'+b.x+'px;top:'+b.y+'px;width:'+b.w+'px;height:'+b.h+'px"' +
           ' data-c="'+ci+'" data-b="'+bi+'">' +
           (b.label ? '<span class="bl">'+esc(b.label)+'</span>' : '') +
           (b.sub ? '<span class="bs">'+esc(b.sub)+'</span>' : '') + '</div>';
    });
    h += '</div>';
    wrap.innerHTML = h;
    stage.appendChild(wrap);
  });

  var tip = document.getElementById('tip');
  function showTip(b, ev){
    var h = '<div class="th">' + esc(b.label||'(无标签)') + ' <span style="color:#7f8a94;font-weight:400">' + esc(b.sub||'') + '</span></div>';
    var rows = (b.src||[]);
    if (!rows.length) h += '<div class="row" style="color:#8a8f98">（没有来源记录）</div>';
    rows.forEach(function(e){
      if (e.how === 'data'){
        h += '<div class="row"><span class="s">data</span> <span class="k">' + esc(e.n) + '</span> ' + esc(e.t||'') +
             ' · ' + esc(e.p) + ' = <span class="k">' + esc(e.raw) + '</span></div>';
      } else if (e.how === 'derived'){
        h += '<div class="row"><span class="d">derived</span> ' + esc(e.note) + '</div>';
      } else {
        h += '<div class="row"><span class="a">assumed</span> ' + esc(e.note) + '</div>';
      }
    });
    if (b.tip) h += '<hr><div class="row">' + esc(b.tip) + '</div>';
    tip.innerHTML = h;
    tip.style.display = 'block';
    var tw = tip.offsetWidth, th = tip.offsetHeight;
    var x = Math.min(ev.clientX + 14, window.innerWidth - tw - 8);
    var y = Math.min(ev.clientY + 14, window.innerHeight - th - 8);
    tip.style.left = Math.max(4, x) + 'px';
    tip.style.top = Math.max(4, y) + 'px';
  }
  stage.addEventListener('mousemove', function(ev){
    var el = ev.target.closest('.bx');
    if (!el){ tip.style.display = 'none'; return; }
    var cv = D.canvases[+el.getAttribute('data-c')];
    var b = cv.boxes[+el.getAttribute('data-b')];
    showTip(b, ev);
  });
  stage.addEventListener('mouseleave', function(){ tip.style.display = 'none'; });
})();
"""


def render_page(title, canvases, tables, notes):
    data = json.dumps({"canvases": canvases}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    tabs = ""
    for tb in tables:
        tabs += "<h3>%s</h3><table class='src'><tr><th>box</th><th>node</th><th>type</th><th>prop</th><th>raw</th><th>how</th></tr>" % tb["title"]
        for r in tb["rows"]:
            tabs += "<tr><td>%s</td><td class='n'>%s</td><td>%s</td><td>%s</td><td class='n'>%s</td><td class='h'>%s</td></tr>" % (
                r[0], r[1], r[2], r[3], r[4], r[5])
        tabs += "</table>"
    notes_h = "".join("<li>%s</li>" % n for n in notes)
    return """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title><style>%s</style></head>
<body>
<header>
  <h1>UIX 布局近似<span class="nm">%s</span></h1>
  <p class="sub">按 trees/*.json 的 Width/Height/MinimumSize/MaximumSize/Margins/Padding/Alignment/Layout/CellSize 摆出来的 2D 预览（480×800 假设画布）。hover 任意盒子看它的每一个尺寸/位置的来源。</p>
  <div class="legend">
    <span><b class="k-data">data</b> = 树里节点的属性原值（node·type·prop·raw）</span>
    <span><b class="k-derived">derived</b> = 由数据算出来的</span>
    <span><b class="k-assumed">assumed</b> = 我们补的假设（画布/tile 间隙/没尺寸的盒子…）</span>
  </div>
</header>
<main>
  <div class="stage" id="stage"></div>
  %s
  <h3>说明</h3><ul style="color:#8a8f98;font-size:11px;line-height:1.7;max-width:1100px">%s</ul>
</main>
<div id="tip"></div>
<footer>uix_layout.py · trees/*.json (uix-tree/1) · 单文件、数据内联 · 近似布局（非真实排版引擎）</footer>
<script id="data" type="application/json">%s</script>
<script>%s</script>
</body></html>""" % (title, CSS, title, tabs, notes_h, data, JS)


def src_table(canvases, title="来源表 · 每个盒子的每个数字都是哪来的"):
    rows = []
    for cv in canvases:
        for b in cv["boxes"]:
            for e in b["src"]:
                if e["how"] == "data":
                    rows.append((b["label"] or "(无)", e["n"], e["t"] or "", e["p"], e["raw"], "data"))
                else:
                    rows.append((b["label"] or "(无)", "", "", "", e.get("note", ""), e["how"]))
    return {"title": title, "rows": rows}


# --------------------------------------------------------------------------- #
def main(argv):
    outdir = OUTDIR
    if "--out" in argv:
        i = argv.index("--out")
        outdir = argv[i + 1]
    os.makedirs(outdir, exist_ok=True)

    S_ = Tree("STARTPAGE")
    A_ = Tree("APPLICATIONSPAGE")
    G_ = Tree("GRIDCELL")
    T_ = Tree("TILETEMPLATEDEFAULT")
    csizes = cell_size_table()

    # ---- layout_startpage ------------------------------------------------ #
    c1 = build_tiles_canvas(S_, csizes)
    c2 = build_apps_canvas(A_)
    page = render_page(
        "开始屏（STARTPAGE / APPLICATIONSPAGE）", [c1, c2],
        [src_table([c1], "磁贴页 · 来源表"), src_table([c2], "应用列表 · 来源表")],
        [
            "画布 480×800 是**假设**（没从数据里读到屏幕尺寸）；6 列 × CELL 76 + GAP 4 + 2×MARGIN 2 = 480 是我们定的网格。",
            "磁贴实例（哪一行是哪个 app）是数据绑定生成的，树上没有 → 磁贴的「模板名 / 位置」是示意；<b>尺寸</b>来自 CellSize 节点（TILETEMPLATEFOLDER 的 2×2 / 4×2 / 3×2 / 6×2，和 GRIDCELL 的 1×1）。",
            "行高 44px 是数据：APPLICATIONSPAGE 的 n22 Index、n41、n64、n125 的 MinimumSize/MaximumSize 都是 [0,44]；1px 分隔线来自 GroupHeader FilterListHelper 的 Min/Max [0,1]。",
            "Alignment 是两枚举对（[水平, 垂直]）；含义（1=Near/左/上, 2=中, 3=Far/右/下, 4=Client 撑满）是**假设**——没找到 enum 表，但 [1,3]=左下（磁贴标题）、[3,3]=右下（徽标）跟 WP 直觉对得上。",
            "颜色只是为了区分盒子，跟主题色无关。",
        ])
    with open(os.path.join(outdir, "layout_startpage.html"), "w", encoding="utf-8") as f:
        f.write(page)
    print("wrote layout_startpage.html (%d boxes)" % (len(c1["boxes"]) + len(c2["boxes"])))

    # ---- layout_gridcell ------------------------------------------------- #
    c3 = build_gridcell_canvas(G_, csizes)
    page = render_page("GRIDCELL · CellSize", [c3], [src_table([c3])], [
        "GRIDCELL 里能用的尺寸就两个 CellSize：n32 {Width:1, Height:1} 和 n36 {Width:?call.LeftPadding, Height:?call.ScrollerNormalStyle}（后者没解出来）。",
        "TILETEMPLATEFOLDER 的 7 个 CellSize 是「磁贴占几格」的唯一具体数字（2×2 中、4×2 宽、6×3 大、3×3、3×2、6×2）→ 词表。",
        "CellRectangle / CellLocation 的 Left/Top/Right/Bottom/X/Y 全是 ?MathAdd / ?get / ?call.* → 画不出来，只能当「有这些字段」。",
        "下面的 40×28 是缩放比例（示意），不是数据。",
    ])
    with open(os.path.join(outdir, "layout_gridcell.html"), "w", encoding="utf-8") as f:
        f.write(page)
    print("wrote layout_gridcell.html (%d boxes)" % len(c3["boxes"]))

    # ---- layout_tiletemplate -------------------------------------------- #
    c4 = build_tile_canvas(T_)
    page = render_page("TILETEMPLATEDEFAULT · 单磁贴", [c4], [src_table([c4])], [
        "TILETEMPLATEDEFAULT 的 9 个节点：this:TILETEMPLATEDEFAULT → GroupHeader \"Root\" →{ HighContrastBorder, BackgroundGraphic →{ BadgeCountOrGlyph \"Badge\", downloadState \"ShortNameTextPanel\" → Invoke_Invoke \"ShortNameText\" → Style→RecentlyAlpha } }。",
        "Alignment [3,3] / [1,3] 的枚举含义是假设（见表格）；Badge 26×26、文本 30px 高都是 assumed（树里没有像素值）。",
        "TileSize = ?sym#3（符号没解出来）、FontSize = ?static.TileTemplateTileTitleFontSize（静态属性没解出来）→ 只能留着。",
        "高对比边框 HighContrastBorder 没有尺寸/可见性属性 → 没画。",
    ])
    with open(os.path.join(outdir, "layout_tiletemplate.html"), "w", encoding="utf-8") as f:
        f.write(page)
    print("wrote layout_tiletemplate.html (%d boxes)" % len(c4["boxes"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
