#!/usr/bin/env python3
import os, glob, json, html
HERE = os.path.dirname(os.path.abspath(__file__))
files = sorted(glob.glob(os.path.join(HERE, 'xaml-all', '**', '*.xaml'), recursive=True))
groups = {}
for f in files:
    rel = os.path.relpath(f, os.path.join(HERE, 'xaml-all'))
    pkg = rel.split(os.sep)[0]
    if pkg == 'Windows':
        pkg = 'SystemApps/' + rel.split(os.sep)[2] if len(rel.split(os.sep)) > 2 else 'Windows'
    groups.setdefault(pkg, []).append(rel)

oobe = sorted(glob.glob(os.path.join(HERE, 'oobe', 'CloudExperienceHost', '**', '*.html'), recursive=True))
rows = ''.join(f'<tr><td>{html.escape(k)}</td><td class="n">{len(v)}</td><td>' + ', '.join(html.escape(os.path.basename(x)) for x in v[:6]) + (' …' if len(v) > 6 else '') + '</td></tr>' for k, v in sorted(groups.items(), key=lambda kv: -len(kv[1])))
orows = ''.join(f'<tr><td>{html.escape(os.path.relpath(p, os.path.join(HERE, "oobe/CloudExperienceHost")))}</td></tr>' for p in oobe)

page = f'''<!doctype html><meta charset="utf-8"><title>WPUI · Windows Phone UI 解包目录</title>
<style>body{{background:#0c0c10;color:#dcdce2;font-family:"PingFang SC",sans-serif;padding:36px 44px;max-width:1200px}}
h1{{font-weight:500;font-size:26px}} h2{{font-size:15px;color:#8a8a94;font-weight:500;margin:30px 0 10px}}
table{{border-collapse:collapse;width:100%;font-size:13px}} td{{padding:6px 10px;border-bottom:1px solid #1e1e24;vertical-align:top}}
td.n{{text-align:right;color:#6e7a8a;font-family:ui-monospace,monospace}} code{{color:#9ad}}
.sub{{color:#8a8a94;font-size:13px;margin:6px 0 0}}</style>
<h1>WPUI · Windows Phone UI 解包目录</h1>
<div class="sub">W10M 10586 镜像 · 共 {len(files)} 个 XAML 页面（77 个系统 app 内 XBF → XAML；xaps 里 8 个 app 的 XBF/xaml）+ OOBE（CloudExperienceHost，原生 HTML）</div>
<div class="sub" style="margin-top:14px">打开 <a style="color:#3BF" href="viewer.html">viewer.html</a> 可在浏览器里逐个渲染 388 个 XAML（fetch 需 http，本地起 <code>python3 -m http.server</code>）</div>
<h2>XAML 页面（按包）</h2>
<table><tr><th>包</th><th>页数</th><th>示例</th></tr>{rows}</table>
<h2>OOBE / 初次启动（CloudExperienceHost，HTML）· {len(oobe)} 个页面</h2>
<table>{orows}</table>
'''
open(os.path.join(HERE, 'index.html'), 'w', encoding='utf-8').write(page)
print('wrote index.html', len(page), 'groups', len(groups), 'files', len(files), 'oobe', len(oobe))
