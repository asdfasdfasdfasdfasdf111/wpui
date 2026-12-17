#!/usr/bin/env python3
"""把从 XBF 2.1 反解出来的 UWP XAML 渲染成 HTML（近似）。
只支持复刻里真正用到的子集：Grid / StackPanel / Border / TextBlock / Rectangle /
FontIcon / Image / Button / TextBox / HyperlinkButton / 自定义控件（当容器）…
"""
import re, sys, html
import xml.etree.ElementTree as ET

NS = '{http://schemas.microsoft.com/winfx/2006/xaml/presentation}'
X  = '{http://schemas.microsoft.com/winfx/2006/xaml}'

# 深色主题（Cortana 在 W10M 10586 的默认）近似值
THEME = {
    'SystemBaseHighColor': '#FFFFFFFF', 'SystemAltHighColor': '#FF000000',
    'SystemBaseMediumColor': '#B3FFFFFF', 'SystemBaseLowColor': '#59FFFFFF',
    'SystemChromeLowColor': '#FF1F1F1F', 'SystemChromeHighColor': '#FF2B2B2B',
    'SystemChromeMediumLowColor': '#FF1B1B1B', 'SystemChromeMediumColor': '#FF222222',
    'SystemBaseMediumLowColor': '#66FFFFFF', 'SystemChromeDisabledLowColor': '#FF7A7A7A',
    'SystemAccentColor': '#FF0078D4', 'SystemColorButtonTextColor': '#FFFFFFFF',
    'SystemColorWindowTextColor': '#FFFFFFFF', 'SystemColorHighlightColor': '#FF0078D4',
    'SystemAltMediumLowColor': '#FF000000', 'SystemAltLowColor': '#FF000000',
    'SystemListLowColor': '#19FFFFFF', 'SystemListMediumColor': '#33FFFFFF',
}

STYLE_FONT = {  # 题目里出现的几个系统文字样式（近似）
    'SubtitleTextBlockStyle': 24, 'BodyTextBlockStyle': 15, 'CaptionTextBlockStyle': 12,
    'BaseTextBlockStyle': 15, 'TitleTextBlockStyle': 46, 'HeaderTextBlockStyle': 32,
    'TitleTextBlockStyle2': 40, 'BodyStrongTextBlockStyle': 15,
}

SKIP_ATTR = {'x:Class', 'x:Uid', 'Style', 'x:Name', 'xmlns', 'Name', 'AutomationProperties.AutomationId',
             'AutomationProperties.Name', 'AutomationProperties.LabeledBy', 'AutomationProperties.LiveSetting'}
SKIP_TAG_SUFFIX = ('Run',)


def strip_ns(t):
    return t.split('}')[-1]


def is_prop_elem(tag):
    return '.' in tag


def get_attr(e, name, default=None):
    for k, v in e.attrib.items():
        if k.split('}')[-1].split(':')[-1] == name or k == name:
            return v
    return default


def color_of(v, resources):
    """把 {ThemeResource X} / {StaticResource X} / #AARRGGBB 变成 CSS 颜色"""
    if v is None:
        return None
    m = re.match(r'^\{(?:ThemeResource|StaticResource)\s+([^}]+)\}', v.strip())
    if m:
        key = m.group(1).strip()
        if key in resources:
            return color_of(resources[key], resources)
        if key in THEME:
            return THEME[key]
        return None
    if v.startswith('#'):
        h = v[1:]
        if len(h) == 8:  # AARRGGBB -> rgba
            a, r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(h[6:8], 16)
            return f'rgba({r},{g},{b},{a/255:.3f})'
        if len(h) == 6:
            return '#' + h
    if v in ('Transparent', 'transparent'):
        return 'transparent'
    known = {'Black': '#000', 'White': '#fff', 'Red': '#f00', 'Blue': '#00f'}
    return known.get(v)


def collect_resources(root):
    """收集 ResourceDictionary 里 SolidColorBrush x:Key / Color / Double 等"""
    res = {}
    for el in root.iter():
        k = get_attr(el, 'Key')
        if not k:
            continue
        t = strip_ns(el.tag)
        if t == 'SolidColorBrush':
            c = get_attr(el, 'Color')
            if c:
                res[k] = c
        elif t in ('Color',):
            res[k] = (el.text or '').strip()
        elif t in ('Double',) and (el.text or '').strip():
            res[k] = el.text.strip()
    return res


def grid_defs(parent, kind):
    """row/column definitions"""
    out = []
    for ch in parent:
        if strip_ns(ch.tag) == f'{kind}Definitions' or strip_ns(ch.tag).endswith(f'.{kind}Definitions'):
            for d in ch:
                out.append(d)
    return out


def size_css(v):
    if v is None:
        return None
    v = v.strip()
    if v in ('Auto', 'auto'): return 'auto'
    if v == '*': return '1fr'
    if v.endswith('*'): return v[:-1] + 'fr'
    if re.match(r'^\d+(\.\d+)?$', v): return v + 'px'
    return v


def thumb(v):
    return v


def render(e, resources, depth=0):
    tag = strip_ns(e.tag)
    if is_prop_elem(tag):
        # 只有 Children/Content/Child/Items 这类是“内容包裹”，其它（Resources/RowDefinitions/
        # RenderTransform/VisualStateGroups/Storyboard…）一律忽略
        tail = tag.split('.')[-1]
        if tail in ('Children', 'Child', 'Content', 'Items') or tail.endswith('Children') or tail == 'Content':
            return ''.join(render(c, resources, depth) for c in e)
        return ''
    if tag == 'VisualStateManager.VisualStateGroups' or tag in ('RowDefinition', 'ColumnDefinition'):
        return ''
    if tag == 'ResourceDictionary' or tag.endswith('Resources'):
        return ''

    style = ''
    cls = ''
    name = get_attr(e, 'Name')
    idattr = f' id="{html.escape(name)}"' if name else ''

    # --- layout ---
    if tag == 'Grid':
        cols = grid_defs(e, 'Column')
        rows = grid_defs(e, 'Row')
        ct = ' '.join(size_css(get_attr(d, 'Width', '1*')) or '1fr' for d in cols) or '1fr'
        rt = ' '.join(size_css(get_attr(d, 'Height', 'Auto')) or 'auto' for d in rows) or 'auto'
        style = f'display:grid;grid-template-columns:{ct};grid-template-rows:{rt};'
    elif tag == 'StackPanel':
        ori = get_attr(e, 'Orientation', 'Vertical')
        style = 'display:flex;flex-direction:' + ('row' if ori == 'Horizontal' else 'column') + ';'
    elif tag == 'Border':
        style = 'display:block;'

    # --- geometry / common attrs ---
    w, h = get_attr(e, 'Width'), get_attr(e, 'Height')
    mw, mh = get_attr(e, 'MaxWidth'), get_attr(e, 'MaxHeight')
    mnw, mnh = get_attr(e, 'MinWidth'), get_attr(e, 'MinHeight')
    margin = get_attr(e, 'Margin')
    pad = get_attr(e, 'Padding')
    ha = get_attr(e, 'HorizontalAlignment')
    va = get_attr(e, 'VerticalAlignment')
    op = get_attr(e, 'Opacity')
    if w: style += f'width:{size_css(w)};'
    if h: style += f'height:{size_css(h)};'
    if mw: style += f'max-width:{size_css(mw)};'
    if mh: style += f'max-height:{size_css(mh)};'
    if mnw: style += f'min-width:{size_css(mnw)};'
    if mnh: style += f'min-height:{size_css(mnh)};'
    def pxs(v):
        return ' '.join((x + 'px') if re.match(r'^-?\d+(\.\d+)?$', x) else x for x in v.replace(',', ' ').split())
    if margin: style += f'margin:{pxs(margin)};'
    if pad: style += f'padding:{pxs(pad)};'
    if ha == 'Center': style += 'justify-self:center;'
    elif ha == 'Right': style += 'justify-self:end;'
    elif ha == 'Stretch': style += 'justify-self:stretch;'
    if va == 'Center': style += 'align-self:center;'
    elif va == 'Bottom': style += 'align-self:end;'
    if op: style += f'opacity:{op};'

    gr, gc = get_attr(e, 'Row'), get_attr(e, 'Column')
    if gr is not None: style += f'grid-row:{int(gr)+1};'
    if gc is not None: style += f'grid-column:{int(gc)+1};'
    if get_attr(e, 'Grid.Row'): style += f'grid-row:{int(get_attr(e,"Grid.Row"))+1};'
    if get_attr(e, 'Grid.Column'): style += f'grid-column:{int(get_attr(e,"Grid.Column"))+1};'

    # --- appearance ---
    bg = get_attr(e, 'Background')
    if bg:
        c = color_of(bg, resources)
        if c: style += f'background:{c};'
    fg = get_attr(e, 'Foreground')
    if fg:
        c = color_of(fg, resources)
        if c: style += f'color:{c};'
    br = get_attr(e, 'BorderBrush')
    if br:
        c = color_of(br, resources)
        if c:
            bt = get_attr(e, 'BorderThickness', '1').replace(',', ' ')
            style += f'border:{bt} solid {c};'
    cr = get_attr(e, 'CornerRadius')
    if cr: style += f'border-radius:{cr if cr.endswith("%") else cr.replace(",", " ")};'
    fs = get_attr(e, 'FontSize')
    st = get_attr(e, 'Style') or ''
    m = re.search(r'(SubtitleTextBlockStyle|BodyTextBlockStyle|CaptionTextBlockStyle|BaseTextBlockStyle|TitleTextBlockStyle|HeaderTextBlockStyle)', st)
    if not fs and m: fs = str(STYLE_FONT.get(m.group(1), 15))
    if fs: style += f'font-size:{fs}px;'
    fw = get_attr(e, 'FontWeight')
    if fw: style += f'font-weight:{fw};'
    ta = get_attr(e, 'TextAlignment')
    if ta: style += 'text-align:' + ta.lower() + ';'
    tw = get_attr(e, 'TextWrapping')
    if tw and tw != 'NoWrap': style += 'white-space:pre-wrap;word-break:break-word;'

    # --- element specific ---
    if tag == 'TextBlock':
        txt = get_attr(e, 'Text') or ''
        if not txt:
            # <TextBlock.Text> 里的 <Binding Path=..> → 用占位
            for ch in e:
                if strip_ns(ch.tag) == 'TextBlock.Text':
                    for b in ch:
                        p = get_attr(b, 'Path')
                        if p: txt = f'⟨{p}⟩'
        # 前景渐变
        for ch in e:
            if strip_ns(ch.tag) == 'TextBlock.Foreground':
                g = list(ch)[0] if len(ch) else None
                if g is not None and strip_ns(g.tag) == 'LinearGradientBrush':
                    stops = []
                    for s in g.iter():
                        if strip_ns(s.tag) == 'GradientStop':
                            c = color_of(get_attr(s, 'Color'), resources) or '#fff'
                            off = get_attr(s, 'Offset') or ('0' if not stops else '1')
                            stops.append((off, c))
                    if stops:
                        css = ', '.join(f'{c} {float(o)*100:.0f}%' if re.match(r'^[\d.]+$', o or '') else f'{c} {o}' for o, c in stops)
                        style += (f'background:linear-gradient(90deg,{css});-webkit-background-clip:text;'
                                  f'background-clip:text;color:transparent;')
        inner = html.escape(txt) if txt else ''
        # inline children (Run etc.)
        if not txt:
            parts = []
            for ch in e:
                t = strip_ns(ch.tag)
                if t == 'Run':
                    parts.append(html.escape(get_attr(ch, 'Text') or ''))
                elif t == 'LineBreak':
                    parts.append('<br>')
            inner = ''.join(parts)
        return f'<div class="tb"{idattr} data-xaml="TextBlock" style="{style}">{inner}</div>'

    if tag == 'Rectangle':
        f = get_attr(e, 'Fill'); rad = get_attr(e, 'RadiusX')
        s2 = style
        if f:
            c = color_of(f, resources)
            if c: s2 += f'background:{c};'
        if rad: s2 += f'border-radius:{rad}px;'
        s2 += 'display:block;'
        return f'<div style="{s2}"></div>'

    if tag == 'FontIcon':
        g = get_attr(e, 'Glyph') or ''
        # Codepoint → char（MDL2 在网页用文字代替）
        try:
            ch_ = chr(int(g.replace('&#x', '').replace(';', ''), 16)) if 'x' in g else g
        except Exception:
            ch_ = g
        s2 = style + 'line-height:1;'
        return f'<div style="{s2}">{html.escape(ch_)}</div>'

    if tag == 'Image':
        src = get_attr(e, 'Source') or ''
        style += 'object-fit:contain;'
        return f'<img src="{html.escape(src)}" style="{style}">'

    if tag == 'Button' or tag == 'HyperlinkButton':
        kids = ''.join(render(c, resources, depth + 1) for c in e)
        if tag == 'HyperlinkButton':
            return f'<a style="{style};color:#3BF;text-decoration:none;">{kids}</a>'
        return (f'<div style="background:#2F2F2F;border:1px solid #555;border-radius:2px;'
                f'padding:8px 14px;{style}">{kids}</div>')

    if tag == 'TextBox' or tag.endswith('CortanaSearchBox') or tag.endswith('SearchBox'):
        ph = get_attr(e, 'PlaceholderText') or get_attr(e, 'Text') or ''
        return (f'<div{idattr} data-xaml="{html.escape(tag)}" style="display:flex;align-items:center;{style};'
                f'border:1px solid #8a8a8a;border-radius:4px;padding:12px 16px;">'
                f'<span style="color:#9a9a9a">{html.escape(ph)}</span></div>')

    # 默认：容器
    kids = ''.join(render(c, resources, depth + 1) for c in e)
    if style:
        return f'<div{idattr} data-xaml="{html.escape(tag)}" style="{style}">{kids}</div>'
    return kids
