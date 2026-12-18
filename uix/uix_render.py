#!/usr/bin/env python3
"""uix_render.py — trees/*.json (uix-tree/1) → 单文件 standalone HTML **嵌套盒子**视图。

用法：
  python3 uix_render.py                    # trees/ 下 4 棵树 → render/<NAME>.html + render/index.html
  python3 uix_render.py trees/STARTPAGE.json
  python3 uix_render.py --out render

产物：uix/render/<NAME>.html（数据内联在 <script type="application/json"> 里，
file:// 双击就能开，无 fetch / 无 CDN / 无外部依赖）。

画法：
  * 每个节点 = 一个 div 盒：左边一道**类型色条**，头部 = 类型名 + Name + 节点 id + typeIndex，
    下面一排 chip = 该节点的标量属性（Name/Width/Height/Layout/Alignment/Margins/…，
    未知值 `?…` 变灰斜体）。
  * 子节点（Children / Content / Keyframes / Source / Input … 这类 **值是节点 id 数组** 的属性）
    嵌在父盒子的 .kids 里，带一道父色竖导轨 → 层级一眼看得出。
  * 单值引用属性（Style→n9、Layout→n6、Margins→n17 …）画成链接 chip（点一下跳到那个盒子）；
    如果那个对象**只**被引用、本身不在 roots 里，就把它当「软子节点」挂在引用者下面
    （`Style →` 虚线框），这样 TILETEMPLATEDEFAULT 的 n9 (RecentlyAlpha) 也能看见。
  * 每个盒子能折叠（点头部）。工具栏：展开/折叠全部、折叠到 N 层、
    搜索（type / 属性 / 值 / id），图例（类型 → 颜色 + 计数）。
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TREES = os.path.join(HERE, "trees")
OUTDIR = os.path.join(HERE, "render")

# 生成顺序：最干净的 TILETEMPLATEDEFAULT 先来
DEFAULT_ORDER = ["TILETEMPLATEDEFAULT", "STARTPAGE", "APPLICATIONSPAGE", "GRIDCELL"]

# --------------------------------------------------------------------------- #
# 类型 → 颜色（黑底上要能分清；命中不到就按名字 hash 挑一个）
# --------------------------------------------------------------------------- #
TYPE_RULES = [
    ("this:", "#ffffff"),          # 该 blob 的 class 实例（this）
    ("groupheader", "#b69cff"),
    ("header", "#b69cff"),
    ("title", "#b69cff"),
    ("style", "#ff7ad9"),
    ("anim", "#ff7ad9"),
    ("keyframe", "#ff7ad9"),
    ("interpolation", "#ff7ad9"),
    ("timer", "#ff7ad9"),
    ("gridcell", "#0078d4"),
    ("grid", "#4ca8ff"),
    ("tile", "#4ca8ff"),
    ("cell", "#35d0c0"),
    ("list", "#5ac8fa"),
    ("label", "#7be07b"),
    ("text", "#7be07b"),
    ("image", "#ffc857"),
    ("graphic", "#ffc857"),
    ("icon", "#ffc857"),
    ("glyph", "#ffc857"),
    ("badge", "#ffc857"),
    ("button", "#ff9f43"),
    ("invoke", "#ff9f43"),
    ("click", "#ff9f43"),
    ("command", "#ff9f43"),
    ("menu", "#ff9f43"),
    ("state", "#9aa7b5"),
    ("model", "#9aa7b5"),
    ("helper", "#9aa7b5"),
    ("download", "#9aa7b5"),
    ("scroller", "#9aa7b5"),
    ("border", "#c0c4cc"),
    ("shadow", "#c0c4cc"),
    ("panel", "#c0c4cc"),
]
FALLBACK = ["#4ca8ff", "#35d0c0", "#7be07b", "#ffc857", "#ff9f43",
            "#ff6b6b", "#ff7ad9", "#b69cff", "#9aa7b5", "#c0c4cc"]

# chip 里排前面的「关键属性」
KEY_PROPS = ["Width", "Height", "Layout", "LayoutInput", "Alignment", "Margins",
             "Padding", "MinimumSize", "MaximumSize", "Style", "Orientation",
             "Visible", "AutomationId", "Source", "Value", "Type", "FontSize",
             "FontFace", "Time", "Interpolation", "Key", "Stretch", "Margin"]


def color_for(t):
    tl = (t or "").lower()
    for sub, c in TYPE_RULES:
        if sub in tl:
            return c
    h = 0
    for ch in (t or "?"):
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    return FALLBACK[h % len(FALLBACK)]


# --------------------------------------------------------------------------- #
# 模型：节点 / 引用拆成 child(数组引用) · link(单值引用) · scalar(标量)
# --------------------------------------------------------------------------- #
def analyze(doc):
    nodes = doc.get("nodes") or {}
    ids = set(nodes)

    def isref(v):
        return isinstance(v, str) and v in ids

    model = {}
    for nid, n in nodes.items():
        props = n.get("props") or {}
        child, link, scalar = [], [], []
        for k, v in props.items():
            if isinstance(v, list) and v and all(isref(x) for x in v):
                child.append([k, v])
            elif isref(v):
                link.append([k, v])
            else:
                scalar.append([k, v])
        model[nid] = {"t": n.get("type") or "?", "ti": n.get("typeIndex"),
                      "child": child, "link": link, "scalar": scalar}

    roots = [r for r in (doc.get("roots") or []) if r in model]

    # 1) roots + child 闭包
    visited, st = set(), list(roots)
    while st:
        c = st.pop()
        if c in visited:
            continue
        visited.add(c)
        for _p, kids in model[c]["child"]:
            st.extend(k for k in kids if k in model)

    # 2) 只被单值引用到的节点（Style→n9 这种）：挂到第一个引用它的已访问节点下面
    attached, unattached = {}, []
    changed = True
    while changed:
        changed = False
        for nid in model:
            if nid in visited:
                continue
            par = None
            for pid in model:                       # 文档顺序里第一个引用者
                if pid in visited and nid != pid:
                    if any(v == nid for _p, v in model[pid]["link"]):
                        par = pid
                        break
            if par is not None:
                prop = next(p for p, v in model[par]["link"] if v == nid)
                attached[nid] = {"p": par, "prop": prop}
                visited.add(nid)
                for _p, kids in model[nid]["child"]:
                    for k in kids:
                        if k in model and k not in visited:
                            visited.add(k)
                            attached.setdefault(k, {"p": nid, "prop": "Children"})
                changed = True
    unattached = [n for n in model if n not in visited]
    for n in unattached:
        visited.add(n)

    colors, counts = {}, {}
    for nid, n in model.items():
        t = n["t"]
        counts[t] = counts.get(t, 0) + 1
        colors[t] = color_for(t)

    return {
        "nodes": model,
        "roots": roots,
        "attached": attached,
        "unattached": unattached,
        "colors": colors,
        "counts": counts,
    }


# --------------------------------------------------------------------------- #
# HTML
# --------------------------------------------------------------------------- #
CSS = r"""
:root{--bg:#000;--fg:#fff;--dim:#8a8f98;--line:#23262b;--panel:#0b0c0e;--accent:#0078d4}
*{box-sizing:border-box}
html,body{margin:0;background:var(--bg);color:var(--fg)}
body{font:13px/1.45 "Segoe UI",-apple-system,BlinkMacSystemFont,Roboto,Helvetica,Arial,sans-serif;
     -webkit-font-smoothing:antialiased;padding-bottom:60px}
header{position:sticky;top:0;z-index:5;background:rgba(0,0,0,.95);border-bottom:1px solid var(--line);
       padding:10px 16px 8px;backdrop-filter:blur(4px)}
h1{font-size:15px;margin:0 0 3px;letter-spacing:.06em;font-weight:600;text-transform:uppercase}
h1 .nm{color:var(--accent);margin-left:6px}
.stats{font-size:11.5px;color:var(--dim)}
.stats b{color:#fff;font-weight:600}
.note{margin-top:5px;font-size:11px;color:#b9a06a;border-left:2px solid #b9a06a;padding-left:7px}
.tools{display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin-top:7px}
.tools button{font:inherit;font-size:11.5px;color:#fff;background:#14171a;border:1px solid #33383e;
              padding:3px 9px;cursor:pointer;border-radius:0}
.tools button:hover{background:#23282d;border-color:#5a636c}
.tools input{font:inherit;font-size:11.5px;color:#fff;background:#0f1113;border:1px solid #33383e;
             padding:3px 8px;min-width:190px;border-radius:0}
.tools input:focus{outline:none;border-color:var(--accent)}
#hitcount{font-size:11px;color:var(--dim)}
.legend{display:flex;gap:5px 10px;flex-wrap:wrap;margin-top:6px;font-size:10.5px;color:var(--dim)}
.legend .lg{display:inline-flex;align-items:center;gap:4px}
.legend i{width:9px;height:9px;display:inline-block}
.legend .more{display:none}
.legend.open .more{display:inline-flex}
.legend .lgbtn{font:inherit;font-size:10.5px;color:var(--dim);background:none;border:1px dashed #33383e;cursor:pointer;padding:0 5px}
main{padding:14px 16px 30px;max-width:1500px}
section{margin-bottom:22px}
h2{font-size:11.5px;font-weight:600;color:var(--dim);letter-spacing:.09em;text-transform:uppercase;
   margin:0 0 8px;border-bottom:1px solid var(--line);padding-bottom:4px}
h2 .c{color:#5b636b}

/* ---- 节点盒 ---- */
.node{border:1px solid #20242a;border-left:3px solid var(--c,#888);background:#0c0e10;
      margin:0 0 4px;min-width:0}
.node.soft{border-left-style:double;background:#08090a;border-color:#1a1d21;border-left-color:var(--c,#888)}
.node > .head{display:flex;align-items:baseline;gap:6px;flex-wrap:wrap;padding:4px 8px 4px 6px;
              cursor:pointer;user-select:none;background:linear-gradient(90deg,color-mix(in srgb,var(--c,#888) 16%,#0c0e10) 0%,#0c0e10 46%)}
.node.soft > .head{background:transparent}
.node > .head:hover{background-color:#14181c}
.node.sel > .head{background-color:#1a2430}
.tw{display:inline-block;width:10px;flex:none;color:var(--dim);font-size:10px;align-self:center}
.ty{font-weight:600;font-size:12.5px;color:var(--c,#fff);word-break:break-word}
.node.self .ty{color:#fff}
.nm{font-size:12px;color:#fff;font-weight:600}
.nm::before{content:"“"} .nm::after{content:"”"}
.ti{font:10px/1 ui-monospace,Menlo,Consolas,monospace;color:#5f6870}
.nid{font:10.5px/1 ui-monospace,Menlo,Consolas,monospace;color:var(--dim);margin-left:auto;padding-left:8px}
.cnt{font-size:10px;color:#59626b;border:1px solid #2a2f35;padding:0 4px}

.props{padding:2px 8px 5px 22px;display:flex;flex-wrap:wrap;gap:3px 5px}
.props:empty{display:none}
.chip{font-size:11px;border:1px solid #22262b;padding:0 5px;color:#cfd6dd;background:#0f1214;
      max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.chip .k{color:#7f8a94;margin-right:3px}
.chip.unk .v{color:#8a8f98;font-style:italic}
.chip.ref{cursor:pointer;border-color:#2a3a4a}
.chip.ref .k{color:#6fa8d8}
.chip.ref .v{color:#7cc0f5;text-decoration:underline dotted}
.chip.more{color:var(--dim);background:transparent;border-style:dashed}
.props.collapsed > .chip.extra{display:none}

.kids{margin-left:12px;padding-left:10px;border-left:2px solid color-mix(in srgb,var(--c,#888) 42%,#15181c)}
.collapsed > .kids{display:none}
.via{font-size:10px;color:#6c757e;letter-spacing:.04em;margin:5px 0 2px;text-transform:uppercase}
.via.soft{color:#7a6a9a}
.via .arrow{color:#4c5560}
.refbox{border:1px dashed #3a4048;padding:1px 7px;font-size:11px;color:#7cc0f5;cursor:pointer;
        display:inline-block;margin:0 0 4px}
.refbox:hover{background:#141c24}
.empty{color:#4c5560;font-size:11px;padding:4px 0}
footer{position:fixed;left:0;right:0;bottom:0;background:rgba(0,0,0,.92);border-top:1px solid var(--line);
       font-size:10.5px;color:#5f6870;padding:4px 16px;display:flex;gap:14px;flex-wrap:wrap}
footer code{color:#8a8f98}
body.searching .node:not(.hit):not(.anc){display:none}
body.searching .node.hit > .head{box-shadow:inset 0 0 0 1px var(--accent)}
.node.hit > .head .ty{text-decoration:underline}
.flash{animation:fl .9s ease-out}
@keyframes fl{0%{box-shadow:0 0 0 2px var(--accent);background:#16324a}100%{box-shadow:none}}
"""

JS = r"""
(function(){
  var D = JSON.parse(document.getElementById('data').textContent);
  var N = D.nodes, A = D.attached;

  function childrenOf(id){
    var out = [], n = N[id];
    (n.child||[]).forEach(function(c){ c[1].forEach(function(k){ out.push({id:k, via:c[0]}); }); });
    for (var k in A){ if (A[k].p === id) out.push({id:k, via:A[k].prop, soft:true}); }
    return out;
  }
  function esc(s){ return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }

  function fmt(v){
    if (v === null || v === undefined) return 'null';
    if (typeof v === 'string') return v;
    if (typeof v === 'number' || typeof v === 'boolean') return String(v);
    if (Array.isArray(v)) return '[' + v.map(fmt).join(', ') + ']';
    try { return JSON.stringify(v); } catch(e){ return '?'; }
  }
  function isUnk(v){ return typeof v === 'string' && v.charAt(0) === '?'; }

  var seen = {};

  function chip(k, v){
    var s = fmt(v), u = isUnk(v) ? ' unk' : '';
    var full = esc(s);
    var shown = s.length > 46 ? esc(s.slice(0,44)) + '…' : full;
    return '<span class="chip'+u+'" title="'+esc(k)+' = '+full+'"><span class="k">'+esc(k)+'</span><span class="v">'+shown+'</span></span>';
  }

  function renderNode(id, depth, path){
    var n = N[id];
    if (!n) return '<div class="refbox">缺失节点 '+esc(id)+'</div>';
    if (path.indexOf(id) >= 0) return '<div class="refbox" data-jump="'+id+'">↻ 引用回自身 ' + esc(id) + '</div>';
    if (seen[id]) return '<div class="refbox" data-jump="'+id+'">↗ ' + esc(N[id].t) + ' ' + esc(id) + '（同上，点击跳转）</div>';
    seen[id] = 1;

    var c = D.colors[n.t] || '#888';
    var name = null, chips = [], rest = 0;
    var scal = (n.scalar||[]).slice();
    scal.forEach(function(kv){ if (kv[0] === 'Name' && typeof kv[1] === 'string') name = kv[1]; });
    scal = scal.filter(function(kv){ return !(kv[0] === 'Name'); });
    var KP = D.keyProps || [];
    scal.sort(function(a,b){
      var ia = KP.indexOf(a[0]), ib = KP.indexOf(b[0]);
      return (ia<0?999:ia) - (ib<0?999:ib);
    });
    var MAXC = 8;
    scal.forEach(function(kv, i){
      var h = chip(kv[0], kv[1]);
      if (i >= MAXC){ h = h.replace('class="chip', 'class="chip extra'); rest++; }
      chips.push(h);
    });
    var links = (n.link||[]).map(function(kv){
      return '<span class="chip ref" data-jump="'+esc(kv[1])+'" title="'+esc(kv[0])+' → '+esc(kv[1])+' ('+esc(N[kv[1]] ? N[kv[1]].t : '?')+')">'+
             '<span class="k">'+esc(kv[0])+'</span><span class="v">→ '+esc(kv[1])+'</span></span>';
    });
    var more = rest ? '<button class="chip more" data-more="1" data-n="'+rest+'">＋'+rest+' 属性</button>' : '';
    var kids = childrenOf(id);
    var head = '<div class="head">' +
        '<span class="tw">' + (kids.length ? '▾' : '·') + '</span>' +
        '<span class="ty">' + esc(n.t) + '</span>' + (name ? '<span class="nm">' + esc(name) + '</span>' : '') +
        (n.ti !== null && n.ti !== undefined ? '<span class="ti">#'+n.ti+'</span>' : '') +
        (kids.length ? '<span class="cnt">'+kids.length+'</span>' : '') +
        '<span class="nid">'+esc(id)+'</span></div>';

    var kidsH = '';
    if (kids.length){
      path.push(id);
      kidsH = '<div class="kids">';
      kids.forEach(function(k){
        if (k.via && k.via !== 'Children') kidsH += '<div class="via'+(k.soft?' soft':'')+'">'+esc(k.via)+' <span class="arrow">'+(k.soft?'⇒':'↓')+'</span></div>';
        kidsH += renderNode(k.id, depth+1, path);
      });
      kidsH += '</div>';
      path.pop();
    }

    return '<div class="node'+(depth===0?' root':'')+'" data-id="'+esc(id)+'" style="--c:'+c+'">' +
      head +
      ((chips.length||links.length) ? '<div class="props">'+chips.join('')+links.join('')+more+'</div>' : '') +
      kidsH + '</div>';
  }

  var rootIds = D.roots.concat(D.unattached||[]);
  var host = document.getElementById('tree');
  var path = [];
  var html = '';
  D.roots.forEach(function(id){ html += renderNode(id, 0, path); });
  // 不在 roots、也没被任何属性引用到的（如 self-ref 的 n101）单独列在最后
  if ((D.unattached||[]).length){
    html += '<div class="via soft" style="margin-top:14px">UNATTACHED · 不在 roots 也没被引用到（' + D.unattached.length + '）</div>';
    D.unattached.forEach(function(id){ html += renderNode(id, 0, path); });
  }
  host.innerHTML = html;

  // ---- 交互 ----
  host.addEventListener('click', function(ev){
    var more = ev.target.closest('[data-more]');
    if (more){ var p = more.closest('.props'); p.classList.toggle('collapsed');
      more.textContent = p.classList.contains('collapsed') ? ('＋' + more.getAttribute('data-n') + ' 属性') : '收起'; return; }
    var jump = ev.target.closest('[data-jump]');
    if (jump){
      var t = host.querySelector('.node[data-id="'+jump.getAttribute('data-jump')+'"]');
      if (t){ t.classList.remove('collapsed'); t.scrollIntoView({block:'center'}); t.classList.remove('flash'); void t.offsetWidth; t.classList.add('flash'); }
      return;
    }
    var h = ev.target.closest('.head');
    if (!h) return;
    var nd = h.parentElement;
    nd.classList.toggle('collapsed');
    nd.querySelector(':scope > .head .tw').textContent = nd.classList.contains('collapsed') ? '▸' : (nd.querySelector(':scope > .head .cnt') ? '▾' : '·');
    document.querySelectorAll('.node.sel').forEach(function(x){ x.classList.remove('sel'); });
    nd.classList.add('sel');
  });

  function setAll(collapse){
    host.querySelectorAll('.node').forEach(function(nd){
      if (!nd.querySelector(':scope > .head .cnt')) return;
      nd.classList.toggle('collapsed', collapse);
      nd.querySelector(':scope > .head .tw').textContent = collapse ? '▸' : '▾';
    });
  }
  function collapseDepth(n){
    host.querySelectorAll('.node').forEach(function(nd){
      var d = 0, p = nd.parentElement;
      while (p){ if (p.classList && p.classList.contains('node')) d++; p = p.parentElement; }
      var has = !!nd.querySelector(':scope > .head .cnt');
      if (!has) return;
      var c = d >= n;
      nd.classList.toggle('collapsed', c);
      nd.querySelector(':scope > .head .tw').textContent = c ? '▸' : '▾';
    });
  }
  var lgb = document.getElementById('lgbtn');
  if (lgb) lgb.onclick = function(){ var el = lgb.parentElement; el.classList.toggle('open');
    lgb.style.display = el.classList.contains('open') ? 'none' : ''; };
  document.getElementById('exp').onclick = function(){ setAll(false); };
  document.getElementById('col').onclick = function(){ setAll(true); };
  document.getElementById('dep').onclick = function(){ collapseDepth(1); };

  // 搜索
  var box = document.getElementById('q'), hc = document.getElementById('hitcount');
  function search(q){
    q = q.trim().toLowerCase();
    host.querySelectorAll('.node').forEach(function(nd){ nd.classList.remove('hit','anc'); });
    if (!q){ document.body.classList.remove('searching'); hc.textContent=''; return; }
    document.body.classList.add('searching');
    var hit = 0;
    host.querySelectorAll('.node').forEach(function(nd){
      var id = nd.getAttribute('data-id'), n = N[id];
      var hay = (n.t + ' ' + id + ' ' + (n.ti===null?'':n.ti));
      (n.scalar||[]).forEach(function(kv){ hay += ' ' + kv[0] + '=' + fmt(kv[1]); });
      if (hay.toLowerCase().indexOf(q) >= 0){
        nd.classList.add('hit'); hit++;
        var p = nd.parentElement;
        while (p){ if (p.classList && p.classList.contains('node')){ p.classList.add('anc'); p.classList.remove('collapsed'); var tw = p.querySelector(':scope > .head .tw'); if (tw) tw.textContent = '▾'; } p = p.parentElement; }
      }
    });
    hc.textContent = hit + ' 命中';
    if (!hit) setAll(true);
  }
  box.addEventListener('input', function(){ search(box.value); });
  box.addEventListener('keydown', function(e){ if (e.key === 'Escape'){ box.value=''; search(''); } });

  // 初始：折到第 2 层以内（干净点）；#expand 全部展开（截图/分享用）
  collapseDepth(2);
  if (location.hash === '#expand') setAll(false);
})();
"""


def esc_html(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def render_html(doc, model):
    name = doc.get("name") or "?"
    meta = doc.get("meta") or {}
    classes = doc.get("classes") or []
    counts = model["counts"]
    colors = model["colors"]

    items = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    LEGEND_CAP = 12
    legend_parts = []
    for i, (t, c) in enumerate(items):
        cls = "lg" if i < LEGEND_CAP else "lg more"
        legend_parts.append('<span class="%s" title="%s"><i style="background:%s"></i>%s ×%d</span>'
                            % (cls, esc_html(t), colors[t], esc_html(t), c))
    legend = "".join(legend_parts)
    if len(items) > LEGEND_CAP:
        legend += '<button class="lgbtn" id="lgbtn">＋%d 类型</button>' % (len(items) - LEGEND_CAP)
    classes_s = " · ".join(esc_html(c) for c in classes) if classes else "-"

    data = json.dumps({
        "nodes": model["nodes"], "roots": model["roots"], "attached": model["attached"],
        "unattached": model["unattached"], "colors": colors, "keyProps": KEY_PROPS,
    }, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    stats = []
    stats.append("nodes <b>%d</b>" % len(model["nodes"]))
    stats.append("roots <b>%d</b>" % len(model["roots"]))
    stats.append("classes <b>%d</b>" % len(classes))
    if "insns" in meta:
        stats.append("insns <b>%s</b>" % esc_html(meta.get("insns")))
    if "steps" in meta:
        stats.append("steps <b>%s</b>" % esc_html(meta.get("steps")))
    if "warnCount" in meta:
        stats.append("warn <b>%s</b>" % esc_html(meta.get("warnCount")))
    if doc.get("source"):
        stats.append("source <code>%s</code>" % esc_html(doc.get("source")))
    if model["attached"]:
        stats.append("attached(单值引用) <b>%d</b>" % len(model["attached"]))
    if model["unattached"]:
        stats.append("unattached <b>%d</b>" % len(model["unattached"]))

    note = meta.get("note") or ""
    note_h = ('<div class="note">⚠ 近似树：%s</div>' % esc_html(note)) if note else ""

    return """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>UIX 对象树 · %(name)s</title>
<style>%(css)s</style>
</head>
<body>
<header>
  <h1>UIX 对象树<span class="nm">%(name)s</span></h1>
  <div class="stats">%(stats)s</div>
  %(note)s
  <div class="tools">
    <button id="exp">展开全部</button>
    <button id="col">折叠全部</button>
    <button id="dep">折叠到 2 层</button>
    <input id="q" type="search" placeholder="搜索 type / 属性 / 值 / 节点 id">
    <span id="hitcount"></span>
  </div>
  <div class="legend">%(legend)s</div>
</header>
<main>
  <section>
    <h2>roots <span class="c">(%(nroots)d) · 每个 root 一棵树；子盒缩进 + 父色竖导轨 = 一层</span></h2>
    <div id="tree"></div>
  </section>
</main>
<footer>
  <span>classes: %(classes)s</span>
  <span>左色条 = 节点 type；<code>→ nX</code> 是单值引用（点它跳转）；<code>⇒</code> = 被引用对象（挂在引用者下面）</span>
  <span>uix-tree/1 · 近似对象树（VM 实跑，非编译器导出）</span>
</footer>
<script id="data" type="application/json">%(data)s</script>
<script>%(js)s</script>
</body>
</html>
""" % {
        "name": esc_html(name), "css": CSS, "stats": " · ".join(stats), "note": note_h,
        "legend": legend, "nroots": len(model["roots"]), "classes": classes_s,
        "data": data, "js": JS,
    }


def render_index(entries):
    rows = []
    for e in entries:
        rows.append(
            '<tr><td><a href="%s.html">%s</a></td><td>%d</td><td>%d</td><td>%d</td><td class="d">%s</td></tr>'
            % (esc_html(e["name"]), esc_html(e["name"]), e["nodes"], e["roots"],
               e["classes"], esc_html(e["source"])))
    return """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>UIX 对象树 · render</title>
<style>
body{margin:0;background:#000;color:#fff;font:13px/1.5 "Segoe UI",-apple-system,Helvetica,Arial,sans-serif;padding:24px 28px}
h1{font-size:15px;letter-spacing:.08em;text-transform:uppercase;font-weight:600;margin:0 0 14px}
table{border-collapse:collapse;font-size:13px}
td,th{padding:4px 14px 4px 0;border-bottom:1px solid #20242a;text-align:left}
th{color:#8a8f98;font-weight:500;font-size:11px;text-transform:uppercase;letter-spacing:.06em}
a{color:#4ca8ff;text-decoration:none} a:hover{text-decoration:underline}
.d{color:#8a8f98}
p{color:#8a8f98;font-size:12px;max-width:800px}
</style></head><body>
<h1>UIX 对象树 — 嵌套盒视图</h1>
<table><tr><th>tree</th><th>nodes</th><th>roots</th><th>classes</th><th>source</th></tr>%s</table>
<p>由 <code>uix_render.py</code> 从 <code>trees/*.json</code>（schema uix-tree/1）生成；黑底 WP 风格，单文件、file:// 可开。
每个节点 = 一个可折叠盒子，左色条 = type，子盒 = Children / Content / Keyframes 等数组引用。</p>
</body></html>""" % ("".join(rows))


def load_tree(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def main(argv):
    outdir = OUTDIR
    args = [a for a in argv[1:]]
    do_all = False
    if "-h" in args or "--help" in args:
        print(__doc__)
        return 0
    if "--out" in args:
        i = args.index("--out")
        outdir = args[i + 1] if i + 1 < len(args) else OUTDIR
        del args[i:i + 2]
    if "--all" in args:
        args.remove("--all")
        do_all = True
    os.makedirs(outdir, exist_ok=True)

    paths = []
    if args:
        for a in args:
            paths.append(a if os.path.isabs(a) else os.path.join(HERE, a))
    elif do_all:
        for nm in DEFAULT_ORDER:
            p = os.path.join(TREES, nm + ".json")
            if os.path.exists(p):
                paths.append(p)
        for fn in sorted(os.listdir(TREES)):
            if fn.endswith(".json") and fn[:-5] not in DEFAULT_ORDER:
                paths.append(os.path.join(TREES, fn))
    else:
        # 核心 4 棵（TILETEMPLATEDEFAULT 先来）；其余树看 --all
        for nm in DEFAULT_ORDER:
            p = os.path.join(TREES, nm + ".json")
            if os.path.exists(p):
                paths.append(p)

    entries, used = [], set()
    for p in paths:
        doc = load_tree(p)
        stem = os.path.splitext(os.path.basename(p))[0]
        name = doc.get("name") or stem
        if name in used:          # CONTROLS.json / CONTROLS__uixmobile.json 这种同名
            name = stem
        used.add(name)
        model = analyze(doc)
        html = render_html(doc, model)
        dest = os.path.join(outdir, name + ".html")
        with open(dest, "w", encoding="utf-8") as f:
            f.write(html)
        entries.append({"name": name, "nodes": len(model["nodes"]), "roots": len(model["roots"]),
                        "classes": len(doc.get("classes") or []), "source": doc.get("source") or ""})
        print("wrote %s  (%d nodes, %d roots, %d attached, %d unattached, %d bytes)"
              % (dest, len(model["nodes"]), len(model["roots"]), len(model["attached"]),
                 len(model["unattached"]), len(html)))

    if len(entries) > 1:
        idx = os.path.join(outdir, "index.html")
        with open(idx, "w", encoding="utf-8") as f:
            f.write(render_index(entries))
        print("wrote " + idx)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
