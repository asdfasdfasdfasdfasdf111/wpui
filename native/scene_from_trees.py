#!/usr/bin/env python3
"""Build scene.json from the REVERSED UIX object trees (uix_layout.py), not from a hand map.

The boxes come from uix/trees/STARTPAGE.json (StartPage class) + GRIDCELL/TILETEMPLATEFOLDER
CellSize tables — uix_layout.py annotates every box with its source node.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'uix'))
import uix_layout as L   # noqa: E402

# canvas used by uix_layout is 480x800 (assumed there) -> scale to the phone screen 1080x1920
SX = 1080 / 480.0
SY = 1920 / 800.0

CLS_COLOR = {
    'bg': '#000000', 'divider': '#202020', 'region': '#0b0b0b',
    'nav': '#101010', 'dot': '#ffffff', 'tag': '#808080', 'search': '#1c1c1c',
}


def main():
    S_ = L.Tree('STARTPAGE')
    cs = L.cell_size_table()
    c = L.build_tiles_canvas(S_, cs)
    items = []
    for b in c['boxes']:
        cls = b.get('cls') or ''
        col = CLS_COLOR.get(cls)
        if col is None:
            col = '#0078D4' if cls.startswith('tile') else '#303030'
        items.append(dict(
            x=int(b['x'] * SX), y=int(b['y'] * SY),
            w=int(b['w'] * SX), h=int(b['h'] * SY),
            color=col, label=(b.get('label') or '')[:60],
            glyph='', img='',
            sub=(b.get('sub') or '')[:120]))
    scene = dict(w=1080, h=1920, bg='#000000', items=items,
                 source='uix/trees/STARTPAGE.json via uix_layout.build_tiles_canvas')
    json.dump(scene, open(os.path.join(HERE, 'scene_trees.json'), 'w', encoding='utf-8'),
              ensure_ascii=False)
    print('scene_trees.json', len(items), 'boxes from STARTPAGE tree')


if __name__ == '__main__':
    main()
