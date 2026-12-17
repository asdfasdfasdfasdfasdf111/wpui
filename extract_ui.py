#!/usr/bin/env python3
"""从手机镜像的 xaps 里把所有自带 app（appx/appxbundle）的 UI 定义抽出来：
   - *.xbf  → 用 XbfDump 转成 XAML
   - *.xaml → 原文照抄（这些 app 直接以文本 XAML 发布）
输出到 WPUI/xaml-all/<包名>/... 并写 manifest.json
"""
import zipfile, io, os, sys, json, subprocess, glob

XAPS = '/Volumes/MainOS/PROGRAMS/CommonFiles/xaps'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'xaml-all')
DOTNET = '/usr/local/share/dotnet/dotnet'
XBFDUMP = '/Users/apple/Downloads/cortana-xbf-recon/tools/XbfDump/bin/Release/net10.0/XbfDump.dll'

manifest = []
for f in sorted(glob.glob(os.path.join(XAPS, '*.appx')) + glob.glob(os.path.join(XAPS, '*.appxbundle'))):
    base = os.path.splitext(os.path.basename(f))[0]
    try:
        z = zipfile.ZipFile(f)
    except Exception as e:
        print('ERR', base, e); continue
    inner = [n for n in z.namelist() if n.endswith('.appx') and 'language' not in n and 'scale' not in n]
    if not inner:
        inner = [None]
    for nm in inner[:1]:
        try:
            if nm is None:
                src = z; sub = ''
            else:
                src = zipfile.ZipFile(io.BytesIO(z.read(nm))); sub = nm[:-5]
            for e in src.namelist():
                if not (e.endswith('.xbf') or e.endswith('.xaml')):
                    continue
                kind = 'xbf' if e.endswith('.xbf') else 'xaml'
                dest = os.path.join(OUT, base, (e[:-4] + '.xaml') if kind == 'xbf' else e)
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                data = src.read(e)
                if kind == 'xbf':
                    tmp = dest[:-4] + '.xbf'
                    open(tmp, 'wb').write(data)
                    r = subprocess.run([DOTNET, XBFDUMP, tmp, 'xaml'], capture_output=True)
                    open(dest, 'w', encoding='utf-8').write(r.stdout.decode('utf-8', 'replace'))
                    if r.returncode != 0:
                        print('xbf fail', base, e, r.stderr[:120])
                    os.remove(tmp)
                else:
                    open(dest, 'wb').write(data)
                manifest.append({'pkg': base, 'path': e, 'kind': kind, 'bytes': len(data)})
        except Exception as ex:
            print('ERR inner', base, nm, ex)

json.dump(manifest, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'manifest.json'), 'w'), ensure_ascii=False, indent=1)
from collections import Counter
c = Counter(m['pkg'] for m in manifest)
print('total', len(manifest), 'xbf', sum(1 for m in manifest if m['kind']=='xbf'), 'xaml', sum(1 for m in manifest if m['kind']=='xaml'))
for k, v in c.most_common(30): print(' ', v, k)
