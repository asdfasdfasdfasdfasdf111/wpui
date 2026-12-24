#!/usr/bin/env python3
"""Final start scene: real tile positions (LayoutModification.xml) + GUID->package mapping
(from Provisioning provxml) + real tile art (appx manifest Square150x150Logo -> tiles/*.png)."""
import json, os, re, sys, zipfile, io
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'uix'))
import uix_layout as L

SX = 1080 / 480.0
CELL = L.CELL * SX; GAP = L.GAP * SX; MARGIN = L.MARGIN * SX; TOP = L.GRID_TOP * SX
TPL = {(1, 1): 'TILETEMPLATEDEFAULT', (2, 2): 'TILETEMPLATEDEFAULT',
       (4, 2): 'TILETEMPLATEMUSICVIDEO', (6, 2): 'TILETEMPLATELARGE'}

PROV_ROOTS = ['/Volumes/MainOS/Windows/System32/Provisioning',
              '/Volumes/MainOS/PROGRAMS/CommonFiles/Provisioning',
              '/Volumes/MainOS/Windows/System32/Migrators']
XAPS = '/Volumes/MainOS/PROGRAMS/CommonFiles/xaps/'


def prov_files():
    out = []
    for r in PROV_ROOTS:
        for dp, dn, fn in os.walk(r):
            for f in fn:
                out.append(os.path.join(dp, f))
    return out


def guid_to_pkg(guids):
    files = prov_files()
    out = {}
    for g in guids:
        needle = g.lower().encode()
        for p in files:
            try:
                data = open(p, 'rb').read().lower()
                if needle in data:
                    out[g.lower()] = os.path.basename(p)
                    break
            except Exception:
                pass
    return out


def appid_index():
    """Application Id -> (pkg, square150 basename)  (AUMID suffix is the Application Id)"""
    idx = {}
    for f in os.listdir(XAPS):
        if not (f.endswith('.appx') or f.endswith('.appxbundle')):
            continue
        try:
            z = zipfile.ZipFile(XAPS + f)
            inner = [n for n in z.namelist() if n.endswith('.appx') and 'language' not in n and 'scale' not in n]
            zz = zipfile.ZipFile(io.BytesIO(z.read(inner[0]))) if inner else z
            m = zz.read('AppxManifest.xml').decode('utf-8', 'ignore')
        except Exception:
            continue
        pkg = f.split('.appx')[0]
        for am in re.finditer(r'<Application\b[^>]*Id="([^"]+)"[^>]*>(.{0,4000}?)</Application>', m, re.S):
            aid, seg = am.group(1), am.group(2)
            sq = re.search(r'Square150x150Logo="([^"]+)"', seg)
            idx.setdefault(aid, (pkg, sq.group(1).replace('\\', '/').split('/')[-1] if sq else ''))
    return idx


def aumid_prefix_index(prefixes):
    """AUMID package prefix (e.g. Microsoft.CommsPhone) -> pkg, by searching manifest text."""
    out = {}
    lows = [p.lower() for p in prefixes]
    for f in os.listdir(XAPS):
        if not (f.endswith('.appx') or f.endswith('.appxbundle')):
            continue
        try:
            z = zipfile.ZipFile(XAPS + f)
            inner = [n for n in z.namelist() if n.endswith('.appx') and 'language' not in n and 'scale' not in n]
            zz = zipfile.ZipFile(io.BytesIO(z.read(inner[0]))) if inner else z
            m = zz.read('AppxManifest.xml').decode('utf-8', 'ignore').lower()
        except Exception:
            continue
        for p in lows:
            if p in m:
                out.setdefault(p, f.split('.appx')[0])
    return out


def manifest_meta():
    """package name -> (displayName, square150 basename)"""
    meta = {}
    for f in os.listdir(XAPS):
        if not (f.endswith('.appx') or f.endswith('.appxbundle')):
            continue
        try:
            z = zipfile.ZipFile(XAPS + f)
            inner = [n for n in z.namelist() if n.endswith('.appx') and 'language' not in n and 'scale' not in n]
            zz = zipfile.ZipFile(io.BytesIO(z.read(inner[0]))) if inner else z
            m = zz.read('AppxManifest.xml').decode('utf-8', 'ignore')
        except Exception:
            continue
        pkg = f.split('.appx')[0]
        dn = re.search(r'DisplayName="([^"]+)"', m)
        sq = re.search(r'Square150x150Logo="([^"]+)"', m)
        meta[pkg] = (dn.group(1) if dn else '', sq.group(1).replace('\\', '/').split('/')[-1] if sq else '')
    return meta


def _norm(x):
    return re.sub(r'[^a-z0-9]', '', x.lower())


def extra_sq(pkg):
    """provxml package name -> Square150x150Logo basename for packages not in xaps/:
    system apps (Windows/SystemApps/<pkg>_<hash>/AppxManifest.xml) and WP8.1 XAPs
    (WMAppManifest IconicTile IconImageURI). Matches by name token (e.g.
    CortanaMobileApp -> Microsoft.Windows.Cortana, OneDriveWPB -> Microsoft.OneDrive)."""
    if not pkg:
        return ''
    sysdir = '/Volumes/MainOS/Windows/SystemApps/'
    try:
        for d in os.listdir(sysdir):
            base = d.split('_')[0]
            if pkg.lower() in base.lower() or base.lower().split('.')[-1] in pkg.lower():
                m = open(os.path.join(sysdir, d, 'AppxManifest.xml'), encoding='utf-8', errors='ignore').read()
                sq = re.search(r'Square150x150Logo="([^"]+)"', m)
                if sq:
                    return sq.group(1).replace('\\', '/').split('/')[-1]
    except Exception:
        pass
    try:
        for f in os.listdir(XAPS):
            if not (f.endswith('.appx') or f.endswith('.appxbundle')):
                continue
            base = f.split('.appx')[0]
            if pkg.lower() in base.lower() or base.lower().split('.')[-1] in pkg.lower():
                z = zipfile.ZipFile(XAPS + f)
                inner = [n for n in z.namelist() if n.endswith('.appx') and 'language' not in n and 'scale' not in n]
                zz = zipfile.ZipFile(io.BytesIO(z.read(inner[0]))) if inner else z
                m = zz.read('AppxManifest.xml').decode('utf-8', 'ignore')
                sq = re.search(r'Square150x150Logo="([^"]+)"', m)
                if sq:
                    return sq.group(1).replace('\\', '/').split('/')[-1]
    except Exception:
        pass
    xp = XAPS + pkg + '.xap'
    if os.path.isfile(xp):
        try:
            z = zipfile.ZipFile(xp)
            m = z.read('WMAppManifest.xml').decode('utf-8', 'ignore')
            s = re.search(r'<IconImageURI[^>]*>([^<]+)</IconImageURI>', m)
            if s:
                return s.group(1).replace('\\', '/').split('/')[-1]
            s = re.search(r'<IconPath[^>]*>([^<]+)</IconPath>', m)
            if s:
                return s.group(1).replace('\\', '/').split('/')[-1]
        except Exception:
            pass
    return ''


def find_tile_png(pkg, basename):
    """match tiles/<prefix>__<basename> by package-derived prefix (dots removed)"""
    if not basename:
        return ''
    stem = _norm(basename.rsplit('.', 1)[0])
    np = _norm(pkg)
    cands = []
    for f in os.listdir(os.path.join(ROOT, 'tiles')):
        head, _, tail = f.partition('__')
        if not tail:
            continue
        if _norm(tail.split('.scale')[0]) != stem:
            continue
        nh = _norm(head)
        if nh and (np.startswith(nh) or nh.startswith(np) or nh in np):
            cands.append(f)
    return ('tiles/' + sorted(cands)[0]) if cands else ''


def tpl_anchors(tpl):
    """read Alignment from the reversed tile-template tree -> anchor codes"""
    try:
        d = json.load(open(os.path.join(ROOT, 'uix', 'trees', tpl + '.json'), encoding='utf-8'))
    except Exception:
        return 'lb', 'rb'
    al = {'1': 'l', '2': 'c', '3': 'r', '4': 'f'}
    def code(v):
        if not isinstance(v, list) or len(v) != 2:
            return None
        return ('l' if v[0] == 1 else 'r' if v[0] == 3 else 'c') + ('t' if v[1] == 1 else 'b' if v[1] == 3 else 'c')
    ta = ba = None
    for nid, n in d.get('nodes', {}).items():
        p = n.get('props') or {}
        if n.get('type') == 'BadgeCountOrGlyph':
            ba = ba or code(p.get('Alignment'))
        if p.get('Name') in ('ShortNameTextPanel', 'TitleTextPanel'):
            ta = ta or code(p.get('Alignment'))
    return ta or 'lb', ba or 'rb'


def load_appnames():
    """uix/appnames.json: zh-CN display names read from each package's zh-hans resources.pri."""
    try:
        return json.load(open(os.path.join(ROOT, 'uix', 'appnames.json'), encoding='utf-8'))
    except Exception:
        return {}


def zh_label(names, pkg, aumid):
    """pick the localized display name; Outlook mail/calendar share a package."""
    if pkg == 'Microsoft.Office.Outlook':
        key = 'Microsoft.Office.Outlook#calendar' if 'Calendar' in (aumid or '') else 'Microsoft.Office.Outlook#mail'
        return (names.get(key) or {}).get('zh', '')
    return (names.get(pkg) or {}).get('zh', '')


def main():
    names = load_appnames()
    x = open(os.path.join(ROOT, 'shell', 'LayoutModification.xml'), encoding='utf-8-sig').read()
    x = x[x.index('<LayoutModificationTemplate'):]
    root = ET.fromstring(x)
    rows = []
    for g in root.iter():
        if g.tag.endswith('Group'):
            for t in g:
                rows.append(dict(col=int(t.attrib.get('Column', 0)), row=int(t.attrib.get('Row', 0)),
                                 size=t.attrib.get('Size', '1x1'),
                                 aumid=t.attrib.get('AppUserModelID', ''),
                                 guid=(t.attrib.get('ProductID', '') or '').strip('{}').lower()))
    gmap = guid_to_pkg([r['guid'] for r in rows if r['guid']])
    meta = manifest_meta()
    aidx = appid_index()
    pidx = aumid_prefix_index([r['aumid'].split('_')[0] for r in rows if r['aumid']])
    items = []
    for r in rows:
        w, h = (int(v) for v in r['size'].split('x'))
        pkg = ''
        if r['guid']:
            fn = gmap.get(r['guid'], '')
            pkg = fn.replace('mpap_', '').replace('MPAP_', '').replace('_001.provxml', '').replace('_003.provxml', '').replace('_041.provxml', '').replace('_006.provxml', '')
        elif r['aumid']:
            pkg = r['aumid'].split('_')[0]
            if pkg not in meta and pkg.lower() in pidx:
                pkg = pidx[pkg.lower()]
            if pkg not in meta:
                aid = r['aumid'].split('!')[-1]
                if aid and aid != 'App' and aid in aidx:
                    pkg = aidx[aid][0]
        if pkg and pkg not in meta:
            lp = pkg.lower()
            for k in meta:
                if k.lower().startswith(lp) or lp.startswith(k.lower()):
                    pkg = k; break
        dn, sq = meta.get(pkg, ('', ''))
        if not sq:
            sq = extra_sq(pkg)
        tpl = TPL.get((w, h), 'TILETEMPLATEDEFAULT')
        ta, ba = tpl_anchors(tpl)
        items.append(dict(
            x=int(MARGIN + r['col'] * (CELL + GAP)), y=int(TOP + r['row'] * (CELL + GAP)),
            w=int(w * CELL + (w - 1) * GAP), h=int(h * CELL + (h - 1) * GAP),
            color='#0078D4',
            label=(zh_label(names, pkg, r['aumid']) or (re.sub(r'(\.Stub|\.phone|\.appx)$', '', pkg).split('.')[-1] if pkg else r['size']))[:60], glyph='',
            pkg=pkg, sq=sq, aumid=r['aumid'], tpl=tpl,
            text_anchor=ta, badge_anchor=ba,
            img=find_tile_png(pkg, sq)))
    json.dump(dict(w=1080, h=1920, bg='#000000', items=items,
                   source='LayoutModification.xml + Provisioning provxml GUID map + appx manifest tile art + zh-hans resources.pri display names'),
              open(os.path.join(HERE, 'scene_final.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    n_img = sum(1 for i in items if i['img'])
    print('scene_final.json', len(items), 'tiles; with image:', n_img)
    for i in items[:8]:
        print('  ', i['label'], i['img'])


if __name__ == '__main__':
    main()
