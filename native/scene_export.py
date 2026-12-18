#!/usr/bin/env python3
"""Export the reversed WP Start-screen layout to a flat scene.json for the native shell.

Data sources (all reversed from the phone image, nothing hand-invented):
  ../shell/LayoutModification.xml  20 tiles: Size / Column / Row
  ../tiles/*.png                   real tile artwork
  ../theme.json                    29 Phone*Color theme entries
  ../uix/trees/*.json              reversed UIX object trees (class-grouped)
"""
import json, os, xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# (col,row) -> (label, glyph, colour, tile png)   [from shell/build_start.py META]
META = {
 (0,0):  ('电话',   '\uE717', '#0078D7', 'Comms__BaseMedTile.scale-200.png'),
 (1,0):  ('入门',   '\uEA80', '#00838F', 'Microsoft__GetStartedMedTile.scale-100.png'),
 (0,1):  ('消息',   '\uE8BD', '#107C10', None),
 (1,1):  ('相机',   '\uE722', '#4A4A4A', 'Microsoft__WindowsCameraMedTile.scale-200.png'),
 (2,0):  ('天气',   '\uE706', '#0078D7', 'MSNWeather__Weather_TileMediumSquare.scale-100.png'),
 (0,2):  ('照片',   '\uE91B', '#B4009E', 'Microsoft__PhotosMedTile.scale-100.png'),
 (2,2):  ('邮件',   '\uE715', '#0078D7', 'Microsoft__HxMailSmallTile.scale-100.png'),
 (4,2):  ('日历',   '\uE787', '#C50F1F', 'Microsoft__HxCalendarSmallTile.scale-100.png'),
 (0,4):  ('商店',   '\uE719', '#0078D7', 'Microsoft__StoreMedTile.scale-200.png'),
 (2,4):  ('设置',   '\uE713', '#4A4A4A', 'systemsettings__SettingsMedTile.scale-200.png'),
 (4,4):  ('Edge',   '\uE774', '#00838F', 'MicrosoftEdge__MicrosoftEdgeSquare150x150.scale-100.png'),
 (0,6):  ('音乐',   '\uE8D6', '#CA5010', 'MicrosoftMusic__Logo.scale-100.png'),
 (2,6):  ('地图',   '\uE707', '#107C10', 'Microsoft__MapsMedTile.scale-200.png'),
 (4,6):  ('Xbox',   '\uE7FC', '#107C10', 'Microsoft.XboxIdentityProvider__Logo.png'),
 (0,8):  ('文件',   '\uE8B7', '#CA5010', 'Microsoft.Windows.FileExplorer__SquareTile150x150.scale-200.png'),
 (2,8):  ('计算器', '\uE8EF', '#5C2D91', 'Microsoft__CalculatorMedTile.scale-100.png'),
 (4,8):  ('闹钟',   '\uE823', '#0078D7', 'Microsoft__AlarmsMedTile.scale-200.png'),
 (0,10): ('人脉',   '\uE716', '#00838F', 'Comms__PeopleMedTile.scale-200.png'),
 (2,10): ('便签',   '\uE70B', '#7A7574', 'Microsoft__OneNoteSmallTile.scale-200.png'),
 (4,10): ('Cortana','\uE721', '#0078D7', 'Microsoft.Windows.Cortana__StoreLogo.png'),
}

def tiles():
    x = open(os.path.join(ROOT, 'shell', 'LayoutModification.xml'), encoding='utf-8-sig').read()
    x = x[x.index('<LayoutModificationTemplate'):]
    root = ET.fromstring(x)
    out = []
    for g in root.iter():
        if g.tag.endswith('Group'):
            for t in g:
                col = int(t.attrib.get('Column', 0)); row = int(t.attrib.get('Row', 0))
                size = t.attrib.get('Size', '1x1')
                w, h = size.split('x')
                out.append(dict(col=col, row=row, w=int(w), h=int(h)))
    return out

def main():
    W, H = 1080, 1920
    MARGIN, GAP, TOP = 8, 8, 140
    cell = (W - 2 * MARGIN - 5 * GAP) / 6.0
    theme = json.load(open(os.path.join(ROOT, 'theme.json'), encoding='utf-8'))
    items = []
    for t in tiles():
        key = (t['col'], t['row'])
        label, glyph, colour, img = META.get(key, ('', '', '#0078D7', None))
        items.append(dict(
            x=int(MARGIN + t['col'] * (cell + GAP)),
            y=int(TOP + t['row'] * (cell + GAP)),
            w=int(t['w'] * cell + (t['w'] - 1) * GAP),
            h=int(t['h'] * cell + (t['h'] - 1) * GAP),
            color=colour, label=label, glyph=glyph,
            img=('tiles/' + img) if img else ''))
    scene = dict(w=W, h=H, bg='#000000', cell=cell, top=TOP,
                 theme=theme, items=items)
    out = os.path.join(HERE, 'scene.json')
    json.dump(scene, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
    print('scene.json', len(items), 'tiles, cell=%.1f' % cell)

if __name__ == '__main__':
    main()
