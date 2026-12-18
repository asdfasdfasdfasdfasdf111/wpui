#!/usr/bin/env python3
"""uix/tree_view.py — 把 `trees/*.json`（uix-tree/1，uix_tree.py 的近似对象树）变成
**单文件 standalone HTML**（数据内联，file:// 双击可看，无 fetch / 无外部依赖）。

用法：
  python3 tree_view.py                 # 生成 4 个核心树 (CORE) + index.html
  python3 tree_view.py --all           # trees/ 下全部 *.json 都生成
  python3 tree_view.py trees/STARTPAGE.json      # 只生成一个
  python3 tree_view.py --no-pc         # 不重跑 uix_tree 拿每节点 pc
  python3 tree_view.py --no-blobj      # 不读 blobj/*.json（就没有「类型出现在哪些 pc」）

产物：uix/tree_view/<NAME>.html  +  uix/tree_view/index.html

做的增强（都是可选的，失败就当没有）：
  * 每节点 pc —— 重跑 uix_tree.build_tree(source)（同源同种子，doc 若与 trees/*.json
    逐字节一致才用），tvm.nodes[i-1].pc → 节点 n{i} 的构造 pc（相对 objectStart）。
  * 类型→pc 列表 —— 从 blobj/*.json 的 `constructs`（{pc,type,name,dep}）按 relpath 对上 source，
    给出「这个 type 在 bytecode 的哪些 pc 被构造过」。
  * blobj 摘要（insns/steps/counts）也带进页面。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TREES = os.path.join(HERE, "trees")
BLOBS = os.path.join(HERE, "blobj")
OUTDIR = os.path.join(HERE, "tree_view")


# --------------------------------------------------------------------------- #
# 可选增强
# --------------------------------------------------------------------------- #
def node_pcs(doc):
    """重跑 uix_tree.build_tree 拿每节点 pc（n{i} <-> tvm.nodes[i-1]）。失败给 {}。"""
    try:
        import uix_tree
        src = os.path.join(HERE, doc["source"])
        d2, tvm = uix_tree.build_tree(src, doc.get("name"))
        def _sig(ns):                      # 只比 type/typeIndex/props（新 uix_tree 多了 "class" 键;
            def t(v):                      #  this: 节点的名字新旧版不一样: 模板名 vs class 名 -> 都归一成 this)
                s = v.get("type")
                return "this" if isinstance(s, str) and s.startswith("this:") else s
            return {k: (t(v), v.get("typeIndex"), v.get("props")) for k, v in ns.items()}
        if _sig(d2.get("nodes") or {}) != _sig(doc.get("nodes") or {}):
            return {}                      # 现在重跑出来的树和文件里的不一致 -> 不敢用
        out = {}
        for n in tvm.nodes:
            out["n%d" % n.id] = (n.pc if (n.pc is not None and n.pc >= 0) else None)
        if not all(k in out for k in doc["nodes"]):
            return {}
        return out
    except Exception:
        return {}


_BLOB_INDEX = None


def _blob_index():
    """relpath -> 精简 blobj 记录（只留构造 pc/摘要），只扫一遍目录（--all 时 200 个树用）。"""
    global _BLOB_INDEX
    if _BLOB_INDEX is None:
        _BLOB_INDEX = {}
        if os.path.isdir(BLOBS):
            for fn in sorted(os.listdir(BLOBS)):
                if not fn.endswith(".json"):
                    continue
                try:
                    with open(os.path.join(BLOBS, fn), "r", encoding="utf-8") as f:
                        d = json.load(f)
                except Exception:
                    continue
                rp = d.get("relpath")
                if rp:
                    _BLOB_INDEX[rp] = {
                        "insns": d.get("insns"), "steps": d.get("steps"),
                        "counts": d.get("counts"), "dll": d.get("dll"),
                        "index": d.get("index"), "note": d.get("note"),
                        "constructs": d.get("constructs") or [],
                    }
    return _BLOB_INDEX


def find_blobj(doc):
    """按 relpath == source 找 blobj 记录。"""
    return _blob_index().get(doc.get("source"))


def dll_of_source(src):
    """'sysui/blobs/ShellChrome/uib_93.bin' -> 'ShellChrome.dll'; 'startmenu/uib_10.bin' -> 'startmenu.dll'."""
    parts = (src or "").split("/")
    if "blobs" in parts:
        i = parts.index("blobs")
        if i + 1 < len(parts) and parts[i + 1]:
            return parts[i + 1] + ".dll"
    if parts and parts[0]:
        return parts[0].replace(".dll", "") + ".dll"
    return "?"


def enrich(doc, use_pc=True, use_blobj=True):
    nodes = {}
    for k, n in doc["nodes"].items():
        nodes[k] = {"type": n.get("type"), "typeIndex": n.get("typeIndex"),
                    "props": n.get("props") or {}}
    pc = node_pcs(doc) if use_pc else {}
    for k, v in pc.items():
        if k in nodes:
            nodes[k]["pc"] = v

    blob = None
    type_pc = {}
    if use_blobj:
        b = find_blobj(doc)
        if b:
            blob = {
                "insns": b.get("insns"), "steps": b.get("steps"),
                "counts": b.get("counts"), "dll": b.get("dll"), "index": b.get("index"),
                "note": b.get("note"),
            }
            for c in (b.get("constructs") or []):
                nm = c.get("name") or ""
                if nm:
                    type_pc.setdefault(nm, []).append(c.get("pc"))
            for k in type_pc:
                type_pc[k] = sorted(x for x in type_pc[k] if isinstance(x, int))

    data = {
        "schema": "uix-tree-view/1",
        "name": doc.get("name"),
        "source": doc.get("source"),
        "meta": doc.get("meta") or {},
        "classes": doc.get("classes") or [],
        "roots": doc.get("roots") or [],
        "rootInfo": doc.get("rootInfo") or [],
        "nodes": nodes,
        "typePc": type_pc,
        "blob": blob,
        "dll": (blob or {}).get("dll") or dll_of_source(doc.get("source")),
        "hasPc": bool(pc),
    }
    return data


# --------------------------------------------------------------------------- #
# HTML
# --------------------------------------------------------------------------- #
CSS = r"""
:root{--bg:#f5f5f8;--fg:#1c1c22;--muted:#6a6a78;--line:#d9d9e2;--accent:#2b6cb0;--sel:#dcecff;--hover:#eef3fb;}
*{box-sizing:border-box}
html,body{height:100%}
body{margin:0;font:13px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
     color:var(--fg);background:var(--bg);display:flex;flex-direction:column}
header{padding:8px 14px;border-bottom:1px solid var(--line);background:#fff}
h1{font-size:16px;margin:0 0 2px}
h1 .nm{color:var(--accent)}
.stats{font-size:12px;color:var(--muted)}
.stats b{color:var(--fg)}
.warn{margin-top:4px;font-size:11.5px;color:#7a4b00;background:#fff6df;border:1px solid #f0dca6;
      border-radius:4px;padding:4px 6px;white-space:normal}
main{flex:1;display:flex;min-height:0}
aside{width:46%;min-width:320px;max-width:60%;border-right:1px solid var(--line);display:flex;flex-direction:column;background:#fff}
.tools{padding:6px 8px;border-bottom:1px solid var(--line);display:flex;gap:4px;flex-wrap:wrap;align-items:center}
.tools input{flex:1;min-width:120px;font:inherit;padding:3px 6px;border:1px solid var(--line);border-radius:4px}
.tools button{font:inherit;padding:3px 7px;border:1px solid var(--line);background:#fff;border-radius:4px;cursor:pointer}
.tools button:hover{background:var(--hover)}
#find{font-size:11.5px;color:var(--muted);padding:3px 8px;border-bottom:1px solid var(--line);display:none}
#find .hit{padding:1px 4px;cursor:pointer;color:var(--fg)}
#find .hit:hover{background:var(--hover)}
#tree{overflow:auto;flex:1;padding:4px 0 20px}
.n{white-space:nowrap}
.row{display:flex;gap:4px;align-items:baseline;padding:0 6px 0 4px;cursor:pointer;border-radius:3px}
.row:hover{background:var(--hover)}
.row.sel{background:var(--sel)}
.tw{display:inline-block;width:11px;text-align:center;color:var(--muted);flex:none}
.nid{color:var(--muted);font-family:ui-monospace,Menlo,Consolas,monospace;font-size:11.5px}
.nty{font-weight:600}
.nc{color:var(--muted);font-size:11px}
.kids{margin-left:14px;border-left:1px dotted #c9c9d4;padding-left:2px}
section#detail{flex:1;overflow:auto;padding:10px 16px 40px}
h2{font-size:15px;margin:0 0 2px}
h2 .t{color:var(--accent)}
.sub{color:var(--muted);font-size:12px;margin-bottom:6px}
.crumb{font-size:11.5px;color:var(--muted);margin-bottom:6px}
.crumb a{color:var(--accent);cursor:pointer}
h3{font-size:12.5px;margin:14px 0 4px;border-bottom:1px solid var(--line);padding-bottom:2px}
table.props{border-collapse:collapse;width:100%;table-layout:fixed}
table.props td{padding:2px 6px;border-bottom:1px solid #ececf3;vertical-align:top;word-break:break-word}
table.props td.k{width:26%;font-weight:600}
table.props tr:hover{background:var(--hover)}
a.ref{color:var(--accent);cursor:pointer;text-decoration:underline dotted;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:11.5px}
.muted{color:var(--muted)}
.blank{color:var(--muted);padding:20px}
code{background:#f0f0f5;padding:0 3px;border-radius:3px}
.tag{display:inline-block;background:#eef3fb;border:1px solid #cfe0f5;border-radius:3px;padding:0 4px;font-size:11px}
footer{font-size:11px;color:var(--muted);padding:4px 14px;border-top:1px solid var(--line);background:#fff}
"""

JS = r"""
const D = window.__TREE__;
const nodes = D.nodes;
const idset = new Set(Object.keys(nodes));
const roots = D.roots || [];

function esc(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}

/* ---- 引用关系：props 里指向节点 id 的值就是“子节点” ---- */
const refsOf = {}, backOf = {}, kidsOf = {};
for (const id of Object.keys(nodes)) {
  const n = nodes[id] || {};
  const rr = [];
  for (const [p, v] of Object.entries(n.props || {})) {
    if (typeof v === 'string' && idset.has(v)) rr.push({prop: p, target: v});
    else if (Array.isArray(v)) for (const x of v) if (typeof x === 'string' && idset.has(x)) rr.push({prop: p, target: x});
  }
  refsOf[id] = rr;
  for (const r of rr) (backOf[r.target] = backOf[r.target] || []).push({from: id, prop: r.prop});
  const seen = new Set(), ks = [];
  for (const r of rr) if (!seen.has(r.target)) { seen.add(r.target); ks.push(r.target); }
  kidsOf[id] = ks;
}
const parentOf = {};
for (const id of Object.keys(nodes)) for (const k of (kidsOf[id] || [])) if (!(k in parentOf)) parentOf[k] = id;

/* 从 roots 可达到的节点 / 孤儿 */
const reach = new Set(); { const st = [...roots];
  while (st.length) { const x = st.pop(); if (reach.has(x)) continue; reach.add(x);
    for (const k of (kidsOf[x] || [])) if (!reach.has(k)) st.push(k); } }
const orphans = Object.keys(nodes).filter(id => !reach.has(id));

let selected = null;
let q = '';
const expanded = new Set(roots);       /* 默认展开 root 这一层 */
const rootSet = new Set(roots);
const rootInfo = {}; (D.rootInfo || []).forEach(r => rootInfo[r.id] = r);

const treeEl = document.getElementById('tree');
const findEl = document.getElementById('find');
const detailEl = document.getElementById('detail');
const qEl = document.getElementById('q');

function matchList() {
  const qq = q.trim().toLowerCase();
  if (!qq) return null;
  const out = [];
  for (const id of Object.keys(nodes)) {
    const n = nodes[id] || {}; const why = [];
    if (id.toLowerCase().includes(qq)) why.push('id');
    if ((n.type || '').toLowerCase().includes(qq)) why.push('type');
    for (const [p, v] of Object.entries(n.props || {})) {
      if (p.toLowerCase().includes(qq)) why.push('prop:' + p);
      else if (typeof v === 'string' && v.toLowerCase().includes(qq)) why.push('val:' + p);
      else if (Array.isArray(v) && v.some(x => typeof x === 'string' && x.toLowerCase().includes(qq))) why.push('val:' + p);
    }
    if (why.length) out.push({id: id, why: why.slice(0, 3)});
  }
  return out;
}

function ancestorsOf(id) {
  const s = new Set(); let cur = id, n = 0;
  while (cur && n++ < 500) { s.add(cur); cur = parentOf[cur]; }
  return s;
}

function treeHTML(ids, vis, path, seen) {
  let h = '';
  for (const id of ids) {
    if (vis && !vis.has(id)) continue;
    if (seen.has(id)) {                    /* DAG 里的重复引用 / 回环：只画一行占位，不再展开 */
      const cyc = path.has(id);
      h += `<div class="n" data-id="${esc(id)}"><div class="row"><span class="tw">${cyc ? '↺' : '↗'}</span>`
         + `<span class="nid">${esc(id)}</span><span class="nty muted">${esc((nodes[id] || {}).type || '')}</span>`
         + `<span class="nc">${cyc ? '(cycle)' : '(重复引用，已见上方)'}</span></div></div>`;
      continue;
    }
    seen.add(id);
    const n = nodes[id] || {};
    const ks = kidsOf[id] || [];
    const isExp = vis ? vis.has(id) : expanded.has(id);
    h += `<div class="n" data-id="${esc(id)}"><div class="row${id === selected ? ' sel' : ''}">`
       + `<span class="tw">${ks.length ? (isExp ? '▾' : '▸') : '·'}</span>`
       + `<span class="nid">${esc(id)}</span><span class="nty">${esc(n.type || '')}</span>`
       + (ks.length ? `<span class="nc">${ks.length}</span>` : '')
       + `</div>`;
    if (isExp && ks.length) {
      path.add(id);
      h += `<div class="kids">` + treeHTML(ks, vis, path, seen) + `</div>`;
      path.delete(id);
    }
    h += `</div>`;
  }
  return h;
}

function renderTree() {
  const m = matchList();
  let vis = null, hits = '';
  if (m) {
    vis = new Set();
    for (const x of m) for (const a of ancestorsOf(x.id)) vis.add(a);
    hits = `${m.length} 个匹配（树里显示匹配 + 它们的祖先）：` +
      m.slice(0, 200).map(x => `<div class="hit" data-id="${esc(x.id)}">${esc(x.id)} <b>${esc((nodes[x.id] || {}).type || '')}</b> <span class="muted">${esc(x.why.join(', '))}</span></div>`).join('');
    findEl.style.display = m.length ? 'block' : 'none';
    findEl.innerHTML = hits;
  } else {
    findEl.style.display = 'none'; findEl.innerHTML = '';
  }
  const seen = new Set();
  let h = treeHTML(roots, vis, new Set(), seen);
  if (!vis && orphans.length) {
    h += `<div class="n"><div class="row"><span class="tw">·</span><span class="nty muted">非 root 可达 (${orphans.length})</span></div><div class="kids">`
       + treeHTML(orphans, null, new Set(), seen) + `</div></div>`;
  }
  treeEl.innerHTML = h || '<div class="blank">没有匹配</div>';
}

function fmtVal(v) {
  const LIM = 110;
  if (v === null) return '<span class="muted">null</span>';
  if (Array.isArray(v)) {
    if (!v.length) return '[]';
    const items = v.map(x => (typeof x === 'string' && idset.has(x))
      ? `<a class="ref" data-id="${esc(x)}">${esc(x)}</a>` : esc(shortScalar(x)));
    const N = 24;
    let s = items.slice(0, N).join(', ');
    if (items.length > N) s += `, … <span class="muted">+${items.length - N}</span>`;
    return '[' + s + ']';
  }
  if (typeof v === 'string' && idset.has(v)) return `<a class="ref" data-id="${esc(v)}">${esc(v)}</a>`;
  if (typeof v === 'object') return esc(JSON.stringify(v).slice(0, LIM));
  let s = (typeof v === 'string') ? ('"' + v + '"') : String(v);
  if (s.length > LIM) return `<span title="${esc(s)}">${esc(s.slice(0, LIM))}…<span class="muted"> (${s.length} chars)</span></span>`;
  return esc(s);
}
function shortScalar(x) {
  if (x === null) return 'null';
  if (typeof x === 'string') return x.length > 60 ? x.slice(0, 60) + '…' : ('"' + x + '"');
  if (typeof x === 'object') return JSON.stringify(x).slice(0, 60);
  return String(x);
}

function crumb(id) {
  const ch = []; let cur = id, n = 0;
  while (cur && n++ < 100) { ch.unshift(cur); cur = parentOf[cur]; }
  return ch.map(x => x === id ? `<b>${esc(x)}</b>` : `<a data-id="${esc(x)}">${esc(x)}</a>`).join(' › ');
}

function renderDetail() {
  if (!selected) { detailEl.innerHTML = '<div class="blank">← 左边点一个节点（或搜索）看它的 props / Children / pc。</div>'; return; }
  const id = selected, n = nodes[id] || {}, ks = kidsOf[id] || [];
  const tp = (D.typePc && n.type && D.typePc[n.type]) || null;
  const back = backOf[id] || [];
  let h = `<h2>${esc(id)} · <span class="t">${esc(n.type || '?')}</span></h2>`;
  h += `<div class="sub">typeIndex ${n.typeIndex === null || n.typeIndex === undefined ? '—' : esc(n.typeIndex)}`
     + (n.pc !== undefined && n.pc !== null ? ` · 构造 pc <b>${esc(n.pc)}</b>` : '')
     + ` · props ${Object.keys(n.props || {}).length} · 子节点 ${ks.length}`
     + (rootSet.has(id) ? ` · <span class="tag">root</span>` : '') + `</div>`;
  h += `<div class="crumb">路径: ${crumb(id)}</div>`;
  if (tp) h += `<div class="sub">这个 type 在 bytecode 里被构造的 pc: <code>${tp.join(', ')}</code> (${tp.length} 次，来自 blobj constructs)</div>`;
  else h += `<div class="sub muted">该 type 在 blobj constructs 里没有同名记录（type 名可能来自成员名，或未落到 blobj）</div>`;

  h += `<h3>props (${Object.keys(n.props || {}).length})</h3>`;
  const pk = Object.keys(n.props || {});
  if (!pk.length) h += '<div class="muted">（无属性）</div>';
  else {
    h += '<table class="props">';
    for (const p of pk) h += `<tr><td class="k">${esc(p)}</td><td>${fmtVal(n.props[p])}</td></tr>`;
    h += '</table>';
  }

  h += `<h3>Children (${ks.length})</h3>`;
  if (!ks.length) h += '<div class="muted">（无）</div>';
  else {
    h += '<table class="props">';
    for (const r of (refsOf[id] || [])) h += `<tr><td class="k">${esc(r.prop)}</td><td><a class="ref" data-id="${esc(r.target)}">${esc(r.target)}</a></td></tr>`;
    h += '</table>';
  }

  h += `<h3>被引用 (${back.length})</h3>`;
  if (!back.length) h += '<div class="muted">（无 —— 所以它是 root/孤儿）</div>';
  else {
    h += '<table class="props">';
    for (const b of back) h += `<tr><td class="k">${esc(b.from)}.${esc(b.prop)}</td><td><a class="ref" data-id="${esc(b.from)}">${esc(b.from)}</a></td></tr>`;
    h += '</table>';
  }
  detailEl.innerHTML = h;
}

function select(id) {
  if (!idset.has(id)) return;
  selected = id;
  if (!expanded.has(id)) expanded.add(id);
  renderTree(); renderDetail();
  /* 展开祖先，让选中的节点在树里可见 */
  let cur = parentOf[id], n = 0;
  while (cur && n++ < 200) { expanded.add(cur); cur = parentOf[cur]; }
}

treeEl.addEventListener('click', (e) => {
  const row = e.target.closest('.row');
  if (!row) return;
  const box = row.parentElement;
  const id = box && box.dataset ? box.dataset.id : null;
  if (e.target.closest('.tw')) {
    if (id) { if (expanded.has(id)) expanded.delete(id); else expanded.add(id); renderTree(); }
    return;
  }
  if (id) select(id);
});
detailEl.addEventListener('click', (e) => {
  const a = e.target.closest('a.ref, .crumb a');
  if (a && a.dataset && a.dataset.id) select(a.dataset.id);
});
findEl.addEventListener('click', (e) => {
  const hit = e.target.closest('.hit');
  if (hit && hit.dataset.id) select(hit.dataset.id);
});

qEl.addEventListener('input', () => { q = qEl.value; renderTree(); });
document.getElementById('exp').addEventListener('click', () => { for (const id of Object.keys(nodes)) expanded.add(id); renderTree(); });
document.getElementById('col').addEventListener('click', () => { expanded.clear(); renderTree(); });
document.getElementById('rootsonly').addEventListener('click', () => { expanded.clear(); for (const r of roots) expanded.add(r); renderTree(); });

renderTree(); renderDetail();
if (roots.length) select(roots[0]);
"""


def esc_html(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def render_html(data):
    meta = data.get("meta") or {}
    name = data.get("name") or "?"
    nm = (data.get("nodes") or {})
    n_nodes = len(nm)
    n_roots = len(data.get("roots") or [])
    n_classes = len(data.get("classes") or [])
    blob = data.get("blob") or {}
    warns = esc_html("; ".join(x for x in [
        "insns %s" % meta.get("insns"), "steps %s" % meta.get("steps"),
        "warnCount %s" % meta.get("warnCount")] if x))
    data_js = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    data_js = data_js.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")

    header = (
        '<header>'
        '<h1>UIX 对象树 — <span class="nm">%s</span></h1>'
        '<div class="stats">nodes <b>%d</b> · roots <b>%d</b> · classes <b>%d</b>'
        ' · source <code>%s</code> · %s'
        '%s</div>'
        '<div class="warn">⚠ <b>这是逆向来的对象树（近似）</b>：由 <code>uix_tree.py</code> 在 <code>uix_vm</code> 之上'
        '「执行」UIX 对象区字节码得到，不是运行时真对象树。没有 export 入口偏移表 → 按控制流块扫描；分支条件多为 UNK；'
        '没有真类型系统（静态属性/方法返回值为 <code>?</code>）；同一 blob 的多个 class 共用一个 <code>this</code>。'
        '节点 id 的编号只是创建顺序 <code>n1..nN</code>。</div>'
        '</header>'
    ) % (esc_html(name), n_nodes, n_roots, n_classes, esc_html(data.get("source") or ""), warns,
         (" · blob %s#%s" % (esc_html(blob.get("dll") or ""), esc_html(blob.get("index")))) if blob else "")

    if not data.get("hasPc"):
        header = header.replace("节点 id 的编号只是创建顺序 <code>n1..nN</code>。",
                                "节点 id 的编号只是创建顺序 <code>n1..nN</code>。（本页没拿到每节点 pc：uix_tree 不可用）")

    body = (
        '<main>'
        '<aside>'
        '<div class="tools">'
        '<input id="q" type="search" placeholder="搜索 type / 属性名 / 值 / 节点 id">'
        '<button id="exp" title="展开全部">展开</button>'
        '<button id="col" title="折叠全部">折叠</button>'
        '<button id="rootsonly" title="只展开 roots">roots</button>'
        '</div>'
        '<div id="find"></div>'
        '<div id="tree"></div>'
        '</aside>'
        '<section id="detail"></section>'
        '</main>'
        '<footer>uix_tree.py (uix-tree/1) → tree_view.py · 左：树（点 ▸ 展开，点名字看详情）· '
        '右：props / Children / pc · 树里的“子节点”= props 里值恰好是节点 id 的项（Children/Content/Source/… 都算）。</footer>'
        '<script>window.__TREE__ = ' + data_js + ';</script>'
        '<script>' + JS + '</script>'
    )
    return ("<!doctype html>\n<html lang=\"zh-CN\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            "<title>UIX 对象树 · %s</title>\n<style>%s</style>\n</head>\n<body>\n%s\n%s\n</body>\n</html>\n"
            % (esc_html(name), CSS, header, body))


INDEX_CSS = """
:root{--bg:#f5f5f8;--fg:#1c1c22;--muted:#6a6a78;--line:#d9d9e2;--accent:#2b6cb0;}
body{margin:0;font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;color:var(--fg);background:var(--bg)}
header{padding:14px 22px;background:#fff;border-bottom:1px solid var(--line)}
h1{margin:0 0 4px;font-size:20px}
.note{font-size:12.5px;color:#7a4b00;background:#fff6df;border:1px solid #f0dca6;border-radius:5px;padding:8px 10px;margin-top:8px;max-width:900px}
.tools{position:sticky;top:0;z-index:5;background:#fff;border-bottom:1px solid var(--line);padding:8px 22px;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.tools input{font:inherit;padding:4px 8px;border:1px solid var(--line);border-radius:5px;min-width:260px;flex:1;max-width:420px}
.tools select,.tools button{font:inherit;padding:4px 8px;border:1px solid var(--line);border-radius:5px;background:#fff}
.tools button{cursor:pointer}
.tools button:hover{background:#eef3fb}
#cnt{color:var(--muted);font-size:12.5px}
main{padding:10px 22px 30px}
.grp{margin:14px 0 22px}
.gh{font-size:15px;font-weight:700;padding:4px 0;border-bottom:2px solid var(--accent);margin-bottom:2px}
.gh .sub{font-weight:400;color:var(--muted);font-size:12px;margin-left:8px}
table{border-collapse:collapse;width:100%;background:#fff}
th,td{padding:4px 9px;border-bottom:1px solid var(--line);text-align:left;font-size:13px}
th{background:#f0f0f6;font-size:12px;color:var(--muted);font-weight:600;cursor:pointer;user-select:none;white-space:nowrap}
th:hover{color:var(--fg)}
th.num,td.num{text-align:right;font-variant-numeric:tabular-nums}
td.nm a{font-weight:700;text-decoration:none}
td.nm a:hover{text-decoration:underline}
td.src{color:var(--muted);font-size:11.5px;font-family:ui-monospace,Menlo,Consolas,monospace}
td.dll{color:var(--muted);font-size:12px}
.k0{color:var(--accent)} .muted{color:var(--muted)}
footer{padding:10px 22px;color:var(--muted);font-size:12px}
"""

INDEX_JS = r"""
const T = window.__INDEX__;
const $ = id => document.getElementById(id);
let q = "", sortKey = "name", sortDir = 1, groupBy = "dll";
const KEYS = ["name", "dll", "nodes", "roots", "classes", "insns", "steps", "source"];
const BUCKET_ORDER = ["0 (空)", "1-9", "10-49", "50-99", "100-249", "250-499", "500+"];

function esc(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function cmp(a, b){
  const k = sortKey;
  if (k === "name" || k === "dll" || k === "source") {
    return String(a[k] || "").localeCompare(String(b[k] || "")) * sortDir;
  }
  return ((a[k] || 0) - (b[k] || 0)) * sortDir;
}
function bucket(n){
  if (!n) return "0 (空)";
  if (n < 10) return "1-9";
  if (n < 50) return "10-49";
  if (n < 100) return "50-99";
  if (n < 250) return "100-249";
  if (n < 500) return "250-499";
  return "500+";
}
function matches(r){
  if (!q) return true;
  return (r.name + " " + r.file + " " + r.dll + " " + r.source).toLowerCase().indexOf(q) >= 0;
}
function headHTML(){
  const cols = [["name","名字"],["dll","dll"],["nodes","nodes"],["roots","roots"],["classes","classes"],
                ["insns","insns"],["steps","steps"],["source","source"]];
  return "<tr>" + cols.map(([k, t]) => {
    const num = ["nodes","roots","classes","insns","steps"].indexOf(k) >= 0;
    const ind = (k === sortKey) ? (sortDir > 0 ? " ▲" : " ▼") : "";
    return `<th class="${num ? "num" : ""}" data-k="${k}">${t}${ind}</th>`;
  }).join("") + "</tr>";
}
function rowHTML(r){
  return "<tr>"
    + `<td class="nm"><a href="${esc(r.file)}">${esc(r.name)}</a>`
      + (r.file !== r.name + ".html" ? ` <span class="muted">(${esc(r.file.replace(/\.html$/, ""))})</span>` : "")
      + "</td>"
    + `<td class="dll">${esc(r.dll)}</td>`
    + `<td class="num">${r.nodes}</td><td class="num">${r.roots}</td><td class="num">${r.classes}</td>`
    + `<td class="num">${r.insns}</td><td class="num">${r.steps}</td>`
    + `<td class="src">${esc(r.source)}</td></tr>`;
}
function render(){
  const rows = T.filter(matches).slice().sort(cmp);
  const sumN = rows.reduce((a, r) => a + r.nodes, 0);
  $("cnt").textContent = `${rows.length} / ${T.length} 个树 · ${sumN.toLocaleString()} 个节点（当前筛选）`;
  let h = "";
  const hd = headHTML();
  if (groupBy === "none") {
    h += `<div class="grp"><div class="gh">全部<span class="sub">${rows.length} 个 · ${sumN} 节点</span></div>`
       + `<table><thead>${hd}</thead><tbody>${rows.map(rowHTML).join("")}</tbody></table></div>`;
  } else {
    let groups = {};
    for (const r of rows) { const k = (groupBy === "dll") ? r.dll : bucket(r.nodes); (groups[k] = groups[k] || []).push(r); }
    let keys = Object.keys(groups);
    if (groupBy === "size") keys.sort((a, b) => BUCKET_ORDER.indexOf(a) - BUCKET_ORDER.indexOf(b));
    else keys.sort((a, b) => a.localeCompare(b));
    for (const k of keys) {
      const g = groups[k];
      const sn = g.reduce((a, r) => a + r.nodes, 0);
      h += `<div class="grp"><div class="gh">${esc(k)}<span class="sub">${g.length} 个 · ${sn} 节点</span></div>`
         + `<table><thead>${hd}</thead><tbody>${g.map(rowHTML).join("")}</tbody></table></div>`;
    }
    if (!keys.length) h = `<div class="muted">没有匹配 “${esc(q)}” 的树</div>`;
  }
  $("list").innerHTML = h;
}
$("q").addEventListener("input", e => { q = e.target.value.trim().toLowerCase(); render(); });
$("sort").addEventListener("change", e => { sortKey = e.target.value; render(); });
$("dir").addEventListener("click", () => { sortDir = -sortDir; $("dir").textContent = sortDir > 0 ? "升序 ▲" : "降序 ▼"; render(); });
$("grp").addEventListener("change", e => { groupBy = e.target.value; render(); });
$("list").addEventListener("click", e => {
  const th = e.target.closest("th[data-k]");
  if (th) { const k = th.dataset.k; if (sortKey === k) sortDir = -sortDir; else { sortKey = k; sortDir = (k === "nodes" || k === "roots" || k === "classes" || k === "insns" || k === "steps") ? -1 : 1; } $("sort").value = k; render(); }
});
render();
"""


def render_index(datas):
    """全量可搜索/可排序导航（按 dll / 节点数桶 归组）。"""
    items = []
    for d in datas:
        meta = d.get("meta") or {}
        items.append({
            "name": d.get("name") or "",
            "file": d.get("file") or ((d.get("name") or "") + ".html"),
            "dll": d.get("dll") or "?",
            "source": d.get("source") or "",
            "nodes": len(d.get("nodes") or {}),
            "roots": len(d.get("roots") or []),
            "classes": len(d.get("classes") or []),
            "insns": meta.get("insns") or 0,
            "steps": meta.get("steps") or 0,
        })
    by_dll = {}
    for it in items:
        by_dll.setdefault(it["dll"], 0)
        by_dll[it["dll"]] += 1
    total_nodes = sum(it["nodes"] for it in items)
    data_js = json.dumps(items, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    data_js = data_js.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    dll_txt = " · ".join("%s %d" % (k, v) for k, v in sorted(by_dll.items()))
    html_s = (
        "<!doctype html>\n<html lang=\"zh-CN\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        "<title>UIX 对象树可视化 — 索引</title>\n<style>%s</style>\n</head>\n<body>\n"
        "<header><h1>UIX 对象树可视化 — 全量索引（%d 个树）</h1>"
        "<div>由 <code>tree_view.py</code> 生成：把 <code>trees/*.json</code>（uix-tree/1）变成单文件 HTML，数据内联，file:// 直接开。"
        "共 <b>%d</b> 个树 · <b>%s</b> 个节点 · %s</div>"
        "<div class=\"note\">⚠ <b>这是逆向来的对象树（近似）</b>，不是运行时真对象树："
        "由 uix_tree.py 在 uix_vm 之上「执行」UIX 对象区字节码（块级覆盖扫描，无 export 入口表）；"
        "分支条件多为 UNK、没有真类型系统、同 blob 的多个 class 共用一个 <code>this</code>。</div></header>\n"
        "<div class=\"tools\">"
        "<input id=\"q\" type=\"search\" placeholder=\"搜索 名字 / dll / source\">"
        "<select id=\"sort\">"
        "<option value=\"name\">按名字</option><option value=\"nodes\">按 nodes</option>"
        "<option value=\"roots\">按 roots</option><option value=\"classes\">按 classes</option>"
        "<option value=\"insns\">按 insns</option><option value=\"steps\">按 steps</option>"
        "<option value=\"dll\">按 dll</option></select>"
        "<button id=\"dir\">升序 ▲</button>"
        "<select id=\"grp\"><option value=\"dll\">按 dll 归组</option>"
        "<option value=\"size\">按节点数桶归组</option><option value=\"none\">不分组</option></select>"
        "<span id=\"cnt\"></span></div>\n"
        "<main><div id=\"list\"></div></main>\n"
        "<footer>uix/tree_view/index.html · 表头可点排序 · 每页：左树 + 右详情（props / Children / 被引用 / pc）+ 顶部搜索</footer>\n"
        "<script>window.__INDEX__ = " + data_js + ";</script>\n"
        "<script>" + INDEX_JS + "</script>\n"
        "</body></html>\n"
    ) % (INDEX_CSS, len(items), len(items), total_nodes, dll_txt)
    return html_s


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #
def load_tree(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


CORE = ["STARTPAGE", "APPLICATIONSPAGE", "GRIDCELL", "TILETEMPLATEDEFAULT"]


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    use_pc = "--no-pc" not in argv
    use_blobj = "--no-blobj" not in argv

    if args:
        paths = [os.path.abspath(a) for a in args]
    elif "--all" in argv:
        paths = [os.path.join(TREES, f) for f in sorted(os.listdir(TREES))
                 if f.endswith(".json")]
    else:                                   # 默认 = 4 个核心树
        paths = [os.path.join(TREES, n + ".json") for n in CORE
                 if os.path.isfile(os.path.join(TREES, n + ".json"))]
    os.makedirs(OUTDIR, exist_ok=True)

    datas = []
    for p in paths:
        doc = load_tree(p)
        data = enrich(doc, use_pc=use_pc, use_blobj=use_blobj)
        out = os.path.join(OUTDIR, os.path.splitext(os.path.basename(p))[0] + ".html")
        data["file"] = os.path.basename(out)
        html_s = render_html(data)
        with open(out, "w", encoding="utf-8") as f:
            f.write(html_s)
        datas.append(data)
        print("%-22s nodes=%4d roots=%3d  -> %s  (%d KB, pc=%s, typePc=%d)"
              % (data["name"], len(data["nodes"]), len(data["roots"]), os.path.relpath(out, HERE),
                 len(html_s) // 1024, "yes" if data["hasPc"] else "no", len(data["typePc"])))

    if not args:                      # 只生成单个树时不覆盖 index（index 只反映 trees/ 全量）
        idx = os.path.join(OUTDIR, "index.html")
        with open(idx, "w", encoding="utf-8") as f:
            f.write(render_index(datas))
        print("index -> %s (%d KB)" % (os.path.relpath(idx, HERE), os.path.getsize(idx) // 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
