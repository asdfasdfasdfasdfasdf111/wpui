#!/usr/bin/env python3
"""Merged start scene: REAL tile positions (LayoutModification.xml, from the image)
   + grid geometry / tile template names from the REVERSED UIX trees (uix_layout)."""
import json, os, sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'uix'))
import uix_layout as L   # noqa: E402

SX = 1080 / 480.0
CELL = L.CELL * SX            # 76 * 2.25 = 171  (from TILETEMPLATEFOLDER CellSize 1x1)
GAP = L.GAP * SX
MARGIN = L.MARGIN * SX
TOP = L.GRID_TOP * SX

# tile template by span, from the reversed CellSize table (TILETEMPLATEFOLDER constants)
TPL = {(1, 1): 'TILETEMPLATEDEFAULT', (2, 2): 'TILETEMPLATEDEFAULT',
       (4, 2): 'TILETEMPLATEMUSICVIDEO', (6, 2): 'TILETEMPLATELARGE'}


def tiles():
    x = open(os.path.join(ROOT, 'shell', 'LayoutModification.xml'), encoding='utf-8-sig').read()
    x = x[x.index('<LayoutModificationTemplate'):]
    root = ET.fromstring(x)
    out = []
    for g in root.iter():
        if g.tag.endswith('Group'):
            for t in g:
                col = int(t.attrib.get('Column', 0)); row = int(t.attrib.get('Row', 0))
                w, h = t.attrib.get('Size', '1x1').split('x')
                out.append(dict(col=col, row=row, w=int(w), h=int(h)))
    return out


def main():
    items = []
    for t in tiles():
        w, h = t['w'], t['h']
        items.append(dict(
            x=int(MARGIN + t['col'] * (CELL + GAP)),
            y=int(TOP + t['row'] * (CELL + GAP)),
            w=int(w * CELL + (w - 1) * GAP),
            h=int(h * CELL + (h - 1) * GAP),
            color='#0078D4', label=TPL.get((w, h), 'TILETEMPLATEDEFAULT'),
            glyph='', img=''))
    scene = dict(w=1080, h=1920, bg='#000000', items=items,
                 source='LayoutModification.xml positions + uix_layout geometry/templates')
    json.dump(scene, open(os.path.join(HERE, 'scene_merged.json'), 'w', encoding='utf-8'),
              ensure_ascii=False)
    print('scene_merged.json', len(items), 'tiles  cell=%.0f' % CELL)


if __name__ == '__main__':
    main()
