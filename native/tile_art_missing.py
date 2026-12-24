#!/usr/bin/env python3
"""Tile art for packages whose artwork lives outside xaps/*.appx (the 3 tiles tile_art.py misses).

Sources (all read from the image / xaps):
- CortanaMobileApp -> Windows/SystemApps/Microsoft.Windows.Cortana_cw5n1h2txyewy/AppxManifest.xml
  Square150x150Logo=Assets\Icons\MediumTile.png -> Assets/Icons/MediumTile.scale-400.png (600x600)
- OneDriveWPB -> Microsoft.OneDrive.appxbundle (inner Microsoft.OneDrive.App_17.3.2.0_ARM.appx)
  Square150x150Logo=Assets\Tiles\OneDriveMedTile.png -> Assets/Tiles/OneDriveMedTile.scale-200.png (300x300)
- 889eb42f5eca4481ac89e91ad9827a9a (QQ, WP8.1 XAP) -> WMAppManifest.xml <TemplateIconic>
  <IconImageURI>Assets\Tiles\IconicTileMediumLarge.png (160x202, white silhouette on accent tile)
"""
import io, json, os, re, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
XAPS = '/Volumes/MainOS/PROGRAMS/CommonFiles/xaps/'
SYS = '/Volumes/MainOS/Windows/SystemApps/'
OUT = os.path.join(HERE, 'tiles')


def sanitize(pkg):
    return re.sub(r'[^A-Za-z0-9]', '_', pkg) + '.png'


def extract_cortana():
    d = SYS + 'Microsoft.Windows.Cortana_cw5n1h2txyewy/'
    m = open(d + 'AppxManifest.xml', encoding='utf-8', errors='ignore').read()
    sq = re.search(r'Square150x150Logo="([^"]+)"', m).group(1).replace('\\', '/')
    stem = os.path.basename(sq).rsplit('.', 1)[0]
    cands = [os.path.join(d, 'Assets/Icons', f) for f in os.listdir(d + 'Assets/Icons')
             if f.startswith(stem + '.scale-')]
    cands.sort(key=lambda p: ('400' not in p, '200' not in p, p))
    data = open(cands[0], 'rb').read()
    return 'CortanaMobileApp', sq, data, cands[0]


def extract_onedrive():
    z = zipfile.ZipFile(XAPS + 'Microsoft.OneDrive.appxbundle')
    inner = [n for n in z.namelist() if n.endswith('.appx') and 'language' not in n and 'scale' not in n][0]
    zz = zipfile.ZipFile(io.BytesIO(z.read(inner)))
    m = zz.read('AppxManifest.xml').decode('utf-8', 'ignore')
    sq = re.search(r'Square150x150Logo="([^"]+)"', m).group(1).replace('\\', '/')
    stem = os.path.basename(sq).rsplit('.', 1)[0]
    cands = [n for n in zz.namelist() if os.path.basename(n).startswith(stem + '.scale-')]
    cands.sort(key=lambda n: ('200' not in n, n))
    return 'OneDriveWPB', sq, zz.read(cands[0]), inner + '!' + cands[0]


def extract_qq(pkg):
    x = zipfile.ZipFile(XAPS + pkg + '.xap')
    m = x.read('WMAppManifest.xml').decode('utf-8', 'ignore')
    uri = re.search(r'<IconImageURI[^>]*>([^<]+)</IconImageURI>', m).group(1).replace('\\', '/')
    return pkg, uri.split('/')[-1], x.read(uri.replace('/', '\\')), pkg + '.xap!' + uri


def main():
    sc = json.load(open(os.path.join(HERE, 'scene_final.json'), encoding='utf-8'))
    jobs = []
    for it in sc['items']:
        if it.get('img'):
            continue
        pkg = it.get('pkg') or ''
        if pkg == 'CortanaMobileApp':
            jobs.append(extract_cortana())
        elif pkg == 'OneDriveWPB':
            jobs.append(extract_onedrive())
        elif os.path.isfile(XAPS + pkg + '.xap'):
            jobs.append(extract_qq(pkg))
    for pkg, sq, data, src in jobs:
        fn = sanitize(pkg)
        open(os.path.join(OUT, fn), 'wb').write(data)
        for it in sc['items']:
            if it.get('pkg') == pkg and not it.get('img'):
                it['img'] = 'native/tiles/' + fn
                it['sq'] = sq
                it['img_src'] = src
                print('extracted', pkg, '->', fn, sq, '<-', src)
    json.dump(sc, open(os.path.join(HERE, 'scene_final.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print('with image:', sum(1 for i in sc['items'] if i.get('img')), 'of', len(sc['items']))


if __name__ == '__main__':
    main()
