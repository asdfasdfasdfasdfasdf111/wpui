#!/usr/bin/env python3
"""从原镜像的 LayoutModification.xml + tiles/ 真 tile logo 生成开始屏幕 HTML
   （theme: dark / light 两种）"""
import xml.etree.ElementTree as ET, os, io

HERE = os.path.dirname(os.path.abspath(__file__))
XML = os.path.join(HERE, 'LayoutModification.xml')

# (col,row) -> (名字, MDL2 字形, 底色, 真 tile logo 文件 or None)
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
    x = open(XML, encoding='utf-8-sig').read()
    x = x[x.index('<LayoutModificationTemplate'):]
    root = ET.fromstring(x)
    out = []
    for g in root.iter():
        if g.tag.endswith('Group'):
            for t in g:
                out.append((int(t.attrib['Column']), int(t.attrib['Row']),
                            *[int(v) for v in t.attrib['Size'].split('x')]))
    return out

TPL = '''<!doctype html><html lang="zh"><head><meta charset="utf-8"><title>WP10M Start — 原装布局 ({mode})</title>
<style>
@font-face{{font-family:'Segoe MDL2 Assets';src:url(../fonts/segmdl2.ttf)}}
@font-face{{font-family:'Segoe UI';src:url(../fonts/segoeui.ttf)}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:{bg};color:{fg};font-family:'Segoe UI','PingFang SC',sans-serif;width:540px;height:960px;overflow:hidden}}
.status{{display:flex;justify-content:space-between;align-items:center;height:30px;padding:6px 12px 0;font-size:11.5px;color:{fg}}}
.hdr{{display:flex;align-items:center;gap:14px;padding:6px 14px 8px;font-size:21px}}
.hdr .ham{{font-family:'Segoe MDL2 Assets';font-size:18px}}
.hdr .sp{{flex:1}}
.hdr .sr{{font-family:'Segoe MDL2 Assets';font-size:16px}}
.grid{{display:grid;grid-template-columns:repeat(6,81px);grid-auto-rows:81px;gap:6px;padding:0 12px}}
.t{{position:relative;overflow:hidden}}
.t .gl{{position:absolute;left:8px;top:7px;font-family:'Segoe MDL2 Assets';font-size:26px;line-height:1;color:#fff}}
.t img{{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:46%;max-height:60%}}
.t .nm{{position:absolute;left:7px;bottom:5px;font-size:11.5px;color:#fff}}
</style></head><body>
<div class="status"><span>21:37</span><span>LTE ▮▮▮ 82%</span></div>
<div class="hdr"><span class="ham">&#xE700;</span><span>开始</span><span class="sp"></span><span class="sr">&#xE721;</span></div>
<div class="grid">
{body}
</div></body></html>'''

def render(mode):
    dark = mode == 'dark'
    bg, fg = ('#000000', '#FFFFFF') if dark else ('#FFFFFF', 'rgba(0,0,0,.87)')
    rows = []
    for col, row, w, h in tiles():
        nm, gl, color, img = META[(col, row)]
        inner = (f'<img src="../tiles/{img}" alt="">' if img else f'<span class="gl">{gl}</span>')
        rows.append(f'<div class="t" style="grid-column:{col+1}/span {w};grid-row:{row+1}/span {h};background:{color}">'
                    f'{inner}<span class="nm">{nm}</span></div>')
    return TPL.format(mode=mode, bg=bg, fg=fg, body='\n'.join(rows))

open(os.path.join(HERE, 'start.html'), 'w').write(render('dark'))
open(os.path.join(HERE, 'start-light.html'), 'w').write(render('light'))
print('ok', len(tiles()))
