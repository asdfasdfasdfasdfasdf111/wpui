#!/usr/bin/env python3
"""Extract each tile's real artwork from its appx (Square150x150Logo -> Assets/Logo.scale-*.png)."""
import io, json, os, re, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
XAPS = '/Volumes/MainOS/PROGRAMS/CommonFiles/xaps/'
OUT = os.path.join(HERE, 'tiles')
os.makedirs(OUT, exist_ok=True)


def bundles():
    out = {}
    for f in os.listdir(XAPS):
        if f.endswith('.appx') or f.endswith('.appxbundle'):
            out[f.split('.appx')[0]] = XAPS + f
    return out


def open_pkg(path):
    z = zipfile.ZipFile(path)
    inner = [n for n in z.namelist() if n.endswith('.appx') and 'language' not in n and 'scale' not in n]
    return zipfile.ZipFile(io.BytesIO(z.read(inner[0]))) if inner else z


def manifest(zz):
    return zz.read('AppxManifest.xml').decode('utf-8', 'ignore')


def main():
    pk = bundles()
    # index: Application Id -> (pkg, square150 path)
    byid = {}
    for pkg, path in pk.items():
        try:
            zz = open_pkg(path); m = manifest(zz)
        except Exception:
            continue
        for am in re.finditer(r'<Application\b[^>]*Id="([^"]+)"[^>]*>(.{0,1200}?)</Application>', m, re.S):
            aid, seg = am.group(1), am.group(2)
            sq = re.search(r'Square150x150Logo="([^"]+)"', seg)
            byid.setdefault(aid, (pkg, sq.group(1) if sq else ''))
    sc = json.load(open(os.path.join(HERE, 'scene_final.json'), encoding='utf-8'))
    hits = 0
    for it in sc['items']:
        pkg = it.get('pkg') or ''
        sq = it.get('sq') or ''
        if pkg in pk and not sq:
            try:
                zz = open_pkg(pk[pkg]); m = manifest(zz)
                s = re.search(r'Square150x150Logo="([^"]+)"', m)
                sq = s.group(1) if s else ''
            except Exception:
                pass
        if not (pkg in pk and sq):
            continue
        zz = open_pkg(pk[pkg])
        want = sq.replace('\\', '/')
        stem = os.path.basename(want).rsplit('.', 1)[0].lower()
        cand = [n for n in zz.namelist()
                if os.path.basename(n).lower() == want.lower().rsplit('/', 1)[-1]
                or os.path.basename(n).lower().startswith(stem + '.scale-')]
        if not cand:
            continue
        cand.sort(key=lambda n: ('200' not in n, n))
        data = zz.read(cand[0])
        fn = re.sub(r'[^A-Za-z0-9]', '_', pkg) + '.png'
        open(os.path.join(OUT, fn), 'wb').write(data)
        it['img'] = 'native/tiles/' + fn
        hits += 1
    json.dump(sc, open(os.path.join(HERE, 'scene_final.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print('tile art extracted:', hits, 'of', len(sc['items']))


if __name__ == '__main__':
    main()
