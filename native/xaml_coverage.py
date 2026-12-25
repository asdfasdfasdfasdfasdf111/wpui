#!/usr/bin/env python3
"""XAML -> ops coverage sweep over xaml-all/ (388 pages).

Runs native/xaml_scene.py on every page (per-file 25s timeout) and writes
/tmp/cov.json: {rows: [(n_ops, n_text_ops, path)], errs: [...], slow: [...], total}.
"""
import glob, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
files=sorted(glob.glob('xaml-all/**/*.xaml', recursive=True))
rows=[]; errs=[]; slow=[]
for f in files:
    try:
        r=subprocess.run([sys.executable,'native/xaml_scene.py',f,'/tmp/_cov.json'],capture_output=True,timeout=25)
    except subprocess.TimeoutExpired:
        slow.append(f); continue
    if r.returncode!=0:
        errs.append(f); continue
    try: d=json.load(open('/tmp/_cov.json'))
    except Exception: errs.append(f); continue
    ops=d.get('ops') or []
    texts=[o for o in ops if o['t']=='text' and (o.get('text') or '').strip()]
    rows.append((len(ops), len(texts), os.path.relpath(f,'xaml-all')))
json.dump({'rows':rows,'errs':errs,'slow':slow,'total':len(files)}, open('/tmp/cov.json','w'))
print('parsed',len(rows),'errs',len(errs),'slow',len(slow),'of',len(files), flush=True)
