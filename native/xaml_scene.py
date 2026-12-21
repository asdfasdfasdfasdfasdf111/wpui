#!/usr/bin/env python3
"""XAML -> WPUI scene JSON (native renderer input).

The XAML is the ORIGINAL UI definition extracted from the phone image
(XBF -> XAML via XbfDump).  This script is only a layout/compile step: it
resolves the XAML's own resources/styles/templates and emits draw ops for
native/main.c.  No UI content is authored here.

Supported subset (what the Cortana pages use):
  Grid (Row/ColumnDefinition, Row/Column/Span, Margin, Alignment, Padding)
  StackPanel (Orientation, Spacing)
  Border (BorderThickness/Brush, Padding, CornerRadius, Background)
  TextBlock (Text, FontSize, Foreground, TextAlignment, Wrapping)
  Image, Rectangle, FontIcon, Button, ContentPresenter, ContentControl
  UserControl/Page root, custom controls by type -> their own XAML file
  ResourceDictionary (inline / MergedDictionaries / ThemeDictionaries Default)
  Style (implicit by TargetType, keyed, BasedOn), ControlTemplate, TemplateBinding
  StaticResource / ThemeResource (system theme from uix/theme_resources.json)
"""
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PRES = '{http://schemas.microsoft.com/winfx/2006/xaml/presentation}'
XNS = '{http://schemas.microsoft.com/winfx/2006/xaml}'
SCALE = 1080 / 480.0          # device px per XAML effective px (Mi4 1080x1920)
LOGICAL_W, LOGICAL_H = 480.0, 1920 / SCALE
DEFAULT_BG = '#FF000000'

# ---- reversed system theme (Windows.UI.Xaml.Resources.dll -> 197.xaml) ----
_theme = None
_styles = None


def load_system_theme():
    global _theme, _styles
    if _theme is None:
        try:
            d = json.load(open(os.path.join(ROOT, 'uix', 'theme_resources.json'), encoding='utf-8'))
            _theme = d.get('theme', {})
            _styles = d.get('styles', {})
        except Exception:
            _theme, _styles = {}, {}
    return _theme, _styles


def strip(tag):
    return tag.split('}')[-1]


def attr(e, name):
    for k, v in e.attrib.items():
        kk = k.split('}')[-1]
        if kk == name or kk.split(':')[-1] == name:
            return v
    return None


def is_prop(tag):
    return '.' in strip(tag)


def color_of(v, ctx):
    """resolve a brush/color value to #AARRGGBB (or None)."""
    if v is None:
        return None
    v = v.strip()
    m = re.match(r'^\{(?:StaticResource|ThemeResource)\s+([^}]+)\}', v)
    if m:
        key = m.group(1).strip()
        if key in ctx['res']:
            return color_of(ctx['res'][key], ctx)
        th, _ = load_system_theme()
        if key in th:
            e = th[key]
            return color_of(e.get('v') if isinstance(e, dict) else e, ctx)
        return None
    if v.startswith('#'):
        return v.upper()
    if v == 'Transparent':
        return '#00000000'
    known = {'Black': '#FF000000', 'White': '#FFFFFFFF'}
    return known.get(v)


class Node:
    __slots__ = ('tag', 'el', 'kids', 'props', 'text', 'x', 'y', 'w', 'h')

    def __init__(self, tag, el=None):
        self.tag = tag
        self.el = el
        self.kids = []
        self.props = {}
        self.text = ''
        self.x = self.y = 0.0
        self.w = self.h = 0.0


def _val(e, name):
    """element property value from attribute or property element."""
    v = attr(e, name)
    if v is not None:
        return v
    for c in e:
        if is_prop(strip(c.tag)) and strip(c.tag).split('.')[-1] == name:
            for cc in c:
                return cc
            return (c.text or '').strip()
    return None


def collect_resources(rd, ctx, seen=None):
    """collect ResourceDictionary entries into ctx['res'] (key -> value string/obj)."""
    seen = seen or set()
    for c in rd:
        tag = strip(c.tag)
        if tag == 'ResourceDictionary.MergedDictionaries':
            for m in c:
                src = attr(m, 'Source')
                if src and src not in seen:
                    seen.add(src)
                    p = os.path.join(ctx['dir'], src)
                    if os.path.exists(p):
                        try:
                            mr = ET.parse(p).getroot()
                            collect_resources(mr, ctx, seen)
                        except Exception:
                            pass
            continue
        if tag == 'ResourceDictionary.ThemeDictionaries':
            for d in c:
                if attr(d, 'Key') == 'Default':
                    for e in d:
                        k = attr(e, 'Key')
                        if k:
                            ctx['res'][k] = _res_value(e, ctx)
            continue
        k = attr(c, 'Key')
        if k:
            ctx['res'][k] = _res_value(c, ctx)
        elif strip(c.tag) == 'Style':
            tt = attr(c, 'TargetType')
            if tt:
                ctx.setdefault('implicit', {})[tt] = c
    return ctx


def _res_value(e, ctx):
    tag = strip(e.tag)
    if tag == 'SolidColorBrush':
        return attr(e, 'Color')
    if tag == 'Color':
        return (e.text or '').strip()
    if tag in ('Double', 'Thickness', 'GridLength'):
        return attr(e, 'Value') or (e.text or '').strip()
    if tag == 'Style':
        return e
    if tag in ('ControlTemplate', 'DataTemplate'):
        return e
    if tag == 'FontFamily':
        return attr(e, 'Value') or (e.text or '').strip()
    if tag == 'FontWeight':
        return attr(e, 'Value') or (e.text or '').strip()
    if tag == 'LinearGradientBrush':
        stops = []
        for s in e.iter():
            if strip(s.tag) == 'GradientStop':
                stops.append((attr(s, 'Offset') or '0', attr(s, 'Color') or '#FFFFFFFF'))
        return 'gradient:' + ';'.join('%s=%s' % (o, c) for o, c in stops)
    return attr(e, 'Value') or (e.text or '').strip()


def resolve_str(v, ctx):
    """resolve {StaticResource}/{ThemeResource}/{TemplateBinding} to a string."""
    if v is None:
        return None
    if not isinstance(v, str):
        return v
    v = v.strip()
    m = re.match(r'^\{(?:StaticResource|ThemeResource)\s+([^}]+)\}', v)
    if m:
        key = m.group(1).strip()
        if key in ctx['res']:
            r = ctx['res'][key]
            if isinstance(r, str):
                return resolve_str(r, ctx)
            return r
        th, _ = load_system_theme()
        if key in th:
            e = th[key]
            return resolve_str(e.get('v') if isinstance(e, dict) else e, ctx)
        return None
    m = re.match(r'^\{(?:TemplateBinding|Binding)\s+([^,}]+)', v)
    if m:
        prop = m.group(1).strip()
        if ctx.get('tpl_el') is not None:
            tv = _val(ctx['tpl_el'], prop)
            if tv is not None:
                return resolve_str(tv, ctx)
        return None
    if v.startswith('{'):
        return None
    return v


def style_of(el, ctx):
    """effective style setters for an element (explicit or implicit by TargetType)."""
    tag = strip(el.tag)
    tname = tag.split(':')[-1]
    st = None
    sv = attr(el, 'Style')
    if sv:
        m = re.match(r'^\{(?:StaticResource|ThemeResource)\s+([^}]+)\}', sv)
        if m:
            st = ctx['res'].get(m.group(1).strip())
    if st is None:
        for k, v in ctx['res'].items():
            if isinstance(v, ET.Element) and strip(v.tag) == 'Style' and attr(v, 'TargetType') == tag:
                st = v
                break
    if st is None:
        st = ctx.get('implicit', {}).get(tag)
    if st is None:
        # TargetType may be 'local:Chrome' while the element tag is just 'Chrome'
        for tt, sv in (ctx.get('implicit') or {}).items():
            if tt.split(':')[-1] == tag:
                st = sv
                break
    if st is None:
        _, sys_styles = load_system_theme()
        s = sys_styles.get(tname)
        if s:
            return s.get('setters', [])
    out = []
    if isinstance(st, ET.Element):
        b = attr(st, 'BasedOn')
        if b:
            m = re.match(r'^\{(?:StaticResource|ThemeResource)\s+([^}]+)\}', b)
            if m and m.group(1).strip() in ctx['res']:
                base = ctx['res'][m.group(1).strip()]
                if isinstance(base, ET.Element):
                    out.extend(_setters(base))
        out.extend(_setters(st))
    return out


def _setters(style_el):
    out = []
    for s in style_el:
        if strip(s.tag) != 'Setter':
            continue
        pn = attr(s, 'Property')
        v = attr(s, 'Value')
        if v is None:
            for c in s:
                if strip(c.tag).endswith('Setter.Value'):
                    for cc in c:
                        v = cc
                        break
                    break
        out.append([pn, v])
    return out


def prop(el, name, ctx):
    """resolved property: attribute -> property element -> style setter."""
    v = _val(el, name)
    if v is None:
        for p, sv in style_of(el, ctx):
            if p == name:
                v = sv
                break
    if isinstance(v, ET.Element):
        return v
    return resolve_str(v, ctx)


def children_of(el):
    """direct visual children (including inside X.Children/X.Content)."""
    out = []
    for c in el:
        tag = strip(c.tag)
        if is_prop(tag):
            tail = tag.split('.')[-1]
            if tail in ('Children', 'Content', 'Child', 'Items') or tail.endswith('Children'):
                out.extend(children_of(c))
            continue
        out.append(c)
    return out


def build(el, ctx, depth=0):
    """build Node tree from a XAML element."""
    if depth > 40:
        return None
    tag = strip(el.tag)
    n = Node(tag, el)

    # custom control / UserControl -> its template or its XAML file
    tpl = prop(el, 'Template', ctx)
    if tpl is None:
        for p, sv in style_of(el, ctx):
            if p == 'Template':
                if isinstance(sv, ET.Element):
                    tpl = sv
                else:
                    m = re.match(r'^\{(?:StaticResource|ThemeResource)\s+([^}]+)\}', sv or '')
                    if m:
                        tpl = ctx['res'].get(m.group(1).strip())
                break
    if isinstance(tpl, ET.Element):
        tctx = dict(ctx)
        tctx['tpl_el'] = el
        body = None
        for c in tpl:
            t = strip(c.tag)
            if t.endswith('ControlTemplate.Template') or t.endswith('Template'):
                body = children_of(c)
                break
        if body is None:
            body = children_of(tpl)
        if body:
            built = build(body[0], tctx, depth + 1)
            if built:
                # template root gets the templated element's geometry props
                for k in ('Width', 'Height', 'Margin', 'HorizontalAlignment', 'VerticalAlignment',
                          'Background', 'Foreground', 'Padding', 'BorderThickness', 'BorderBrush',
                          'Opacity', 'CornerRadius'):
                    v = prop(el, k, ctx)
                    if v is not None and k not in built.props:
                        built.props[k] = v
                built.props['_templated'] = True
                return built

    # known container/leaf types
    if tag in ('UserControl', 'Page', 'ContentControl', 'ContentPresenter'):
        content = None
        for c in el:
            if is_prop(strip(c.tag)) and strip(c.tag).split('.')[-1] in ('Content', 'Child'):
                content = children_of(c)
                break
        if content is None:
            content = children_of(el)
        if content:
            n.kids = [build(content[0], ctx, depth + 1)]
        n.props['_content'] = True
    else:
        for c in children_of(el):
            b = build(c, ctx, depth + 1)
            if b is not None:
                n.kids.append(b)

    if tag == 'TextBlock':
        t = prop(el, 'Text', ctx)
        if t is None:
            parts = []
            for c in el:
                ct = strip(c.tag)
                if ct == 'TextBlock.Text':
                    for cc in c:
                        if strip(cc.tag) == 'Binding':
                            parts.append('')
                        else:
                            parts.append(cc.text or '')
                    if not parts:
                        parts.append((c.text or '').strip())
                elif ct == 'Run':
                    parts.append(attr(c, 'Text') or '')
            t = ''.join(parts)
        n.text = (t or '')
    if n.text.startswith('$'):
        n.text = n.text[1:]
    n.props = {
        'Width': prop(el, 'Width', ctx), 'Height': prop(el, 'Height', ctx),
        'MinWidth': prop(el, 'MinWidth', ctx), 'MinHeight': prop(el, 'MinHeight', ctx),
        'MaxWidth': prop(el, 'MaxWidth', ctx), 'MaxHeight': prop(el, 'MaxHeight', ctx),
        'Margin': prop(el, 'Margin', ctx), 'Padding': prop(el, 'Padding', ctx),
        'HorizontalAlignment': prop(el, 'HorizontalAlignment', ctx),
        'VerticalAlignment': prop(el, 'VerticalAlignment', ctx),
        'Background': prop(el, 'Background', ctx), 'Foreground': prop(el, 'Foreground', ctx),
        'BorderBrush': prop(el, 'BorderBrush', ctx), 'BorderThickness': prop(el, 'BorderThickness', ctx),
        'CornerRadius': prop(el, 'CornerRadius', ctx), 'Opacity': prop(el, 'Opacity', ctx),
        'FontSize': prop(el, 'FontSize', ctx), 'FontWeight': prop(el, 'FontWeight', ctx),
        'TextAlignment': prop(el, 'TextAlignment', ctx), 'TextWrapping': prop(el, 'TextWrapping', ctx),
        'Grid.Row': prop(el, 'Grid.Row', ctx) or prop(el, 'Row', ctx),
        'Grid.Column': prop(el, 'Grid.Column', ctx) or prop(el, 'Column', ctx),
        'Grid.RowSpan': prop(el, 'Grid.RowSpan', ctx),
        'Grid.ColumnSpan': prop(el, 'Grid.ColumnSpan', ctx),
        'Orientation': prop(el, 'Orientation', ctx), 'Spacing': prop(el, 'Spacing', ctx),
        'Source': prop(el, 'Source', ctx), 'Glyph': prop(el, 'Glyph', ctx),
        'Fill': prop(el, 'Fill', ctx), 'Stroke': prop(el, 'Stroke', ctx),
        'RadiusX': prop(el, 'RadiusX', ctx), 'Stretch': prop(el, 'Stretch', ctx),
        'RowDefinitions': _grid_defs(el, 'Row'), 'ColumnDefinitions': _grid_defs(el, 'Column'),
    }
    if tag == 'TextBlock' and n.props.get('FontSize') is None:
        # implicit BaseTextBlockStyle (reversed system style: FontSize 15)
        n.props['FontSize'] = '15'
    if tag == 'TextBlock' and n.props.get('Foreground') is None:
        n.props['Foreground'] = '#FFFFFFFF'
    return n


def _grid_defs(el, kind):
    out = []
    for c in el:
        t = strip(c.tag)
        if t.endswith(kind + 'Definitions'):
            for d in c:
                out.append({'size': attr(d, 'Height') or attr(d, 'Width') or 'Auto'})
    return out


# ----------------------------- layout -----------------------------

def f(v, d=0.0):
    try:
        return float(v)
    except Exception:
        return d


def inset(v, d=(0, 0, 0, 0)):
    """parse 'l,t,r,b' or 'l,t' -> (l,t,r,b)."""
    if v is None:
        return d
    parts = str(v).replace(',', ' ').split()
    try:
        nums = [float(x) for x in parts]
    except Exception:
        return d
    if len(nums) == 1:
        return (nums[0],) * 4
    if len(nums) == 2:
        return (nums[0], nums[1], nums[0], nums[1])
    if len(nums) >= 4:
        return (nums[0], nums[1], nums[2], nums[3])
    return d


def is_star(s):
    return isinstance(s, str) and (s.endswith('*') or s == '*')


def star_w(s):
    try:
        return float(str(s).rstrip('*')) if str(s) not in ('*', '') else 1.0
    except Exception:
        return 1.0


def _font_px(p):
    return f(p.get('FontSize'), 15)


def _lines(text, px, maxw):
    """wrap text into lines for measurement (CJK + latin)."""
    if not text:
        return 1
    if maxw <= 0:
        return text.count('\n') + 1
    lines = 0
    for para in text.split('\n'):
        w = 0.0
        n = 1
        for ch in para:
            cw = text_width(ch, px)
            if w + cw > maxw and w > 0:
                n += 1
                w = 0.0
            w += cw
        lines += n
    return max(1, lines)


def measure(n, avail_w, avail_h):
    """intrinsic size of a node."""
    if n is None:
        return 0.0, 0.0
    p = n.props
    ml, mt, mr, mb = inset(p.get('Margin'))
    aw = max(0.0, avail_w - ml - mr)
    ah = max(0.0, avail_h - mt - mb)
    pl, pt, pr, pb = inset(p.get('Padding')) if p.get('Padding') else inset(p.get('BorderThickness'))
    tag = n.tag
    if p.get('Width') is not None:
        w = f(p['Width'])
    elif tag == 'TextBlock':
        w = min(aw, max(text_width(line, _font_px(p)) for line in (n.text or '').split('\n')))
    elif tag in ('Rectangle', 'Image'):
        w = aw if p.get('Stretch') in (None, 'Stretch') else 0.0
    else:
        w = aw
    if p.get('Height') is not None:
        h = f(p['Height'])
    elif tag == 'TextBlock':
        h = _lines(n.text or '', _font_px(p), aw) * _font_px(p) * 1.32
    elif tag in ('StackPanel',):
        horiz = (p.get('Orientation') or 'Vertical') == 'Horizontal'
        sp = f(p.get('Spacing'), 0)
        ws, hs = 0.0, 0.0
        for k in n.kids:
            if k is None:
                continue
            kw, kh = measure(k, aw, ah)
            if horiz:
                ws += kw + sp
                hs = max(hs, kh)
            else:
                hs += kh + sp
                ws = max(ws, kw)
        w, h = (ws - sp if n.kids else 0.0), (hs - sp if n.kids else 0.0)
        if p.get('Width') is not None:
            w = f(p['Width'])
        if p.get('Height') is not None:
            h = f(p['Height'])
    elif tag == 'Grid':
        cols = p.get('ColumnDefinitions') or [{'size': '1*'}]
        rows = p.get('RowDefinitions') or [{'size': 'Auto'}]
        colw = [0.0 if is_star(str(d['size'])) else f(d['size']) for d in cols]
        rowh = [0.0 if is_star(str(d['size'])) else f(d['size']) for d in rows]
        for k in n.kids:
            if k is None:
                continue
            r = int(f(k.props.get('Grid.Row'), 0))
            c = int(f(k.props.get('Grid.Column'), 0))
            kw, kh = measure(k, aw, ah)
            if 0 <= c < len(colw):
                colw[c] = max(colw[c], kw)
            if 0 <= r < len(rowh):
                rowh[r] = max(rowh[r], kh)
        w = sum(colw) + pl + pr
        h = sum(rowh) + pt + pb
    elif tag in ('Border', 'ScrollViewer', 'ContentControl', 'ContentPresenter'):
        ws, hs = 0.0, 0.0
        for k in n.kids:
            kw, kh = measure(k, max(0.0, aw - pl - pr), max(0.0, ah - pt - pb))
            ws = max(ws, kw)
            hs = max(hs, kh)
        w, h = ws + pl + pr, hs + pt + pb
    else:
        w, h = aw, 0.0
    # min/max
    if p.get('MinWidth') is not None:
        w = max(w, f(p['MinWidth']))
    if p.get('MinHeight') is not None:
        h = max(h, f(p['MinHeight']))
    if p.get('MaxWidth') is not None:
        w = min(w, f(p['MaxWidth']))
    if p.get('MaxHeight') is not None:
        h = min(h, f(p['MaxHeight']))
    return w + ml + mr, h + mt + mb


def layout(n, x, y, w, h):
    """arrange: assign x/y/w/h to each node."""
    if n is None:
        return
    n.x, n.y, n.w, n.h = x, y, w, h
    p = n.props
    ml, mt, mr, mb = inset(p.get('Margin'))
    bx, by = x + ml, y + mt
    bw, bh = max(0.0, w - ml - mr), max(0.0, h - mt - mb)
    pl, pt, pr, pb = inset(p.get('Padding')) if p.get('Padding') else inset(p.get('BorderThickness'))
    cx, cy, cw, ch = bx + pl, by + pt, max(0.0, bw - pl - pr), max(0.0, bh - pt - pb)
    tag = n.tag

    if tag == 'Grid':
        cols = p.get('ColumnDefinitions') or [{'size': '1*'}]
        rows = p.get('RowDefinitions') or [{'size': 'Auto'}]
        colw = _track(cols, cw, n, 'c', cw)
        rowh = _track(rows, ch, n, 'r', ch)
        for k in n.kids:
            if k is None:
                continue
            r = int(f(k.props.get('Grid.Row'), 0))
            c = int(f(k.props.get('Grid.Column'), 0))
            rs = int(f(k.props.get('Grid.RowSpan'), 1)) or 1
            cs = int(f(k.props.get('Grid.ColumnSpan'), 1)) or 1
            kx = cx + sum(colw[:c])
            ky = cy + sum(rowh[:r])
            kw = sum(colw[c:c + cs]) if c < len(colw) else cw
            kh = sum(rowh[r:r + rs]) if r < len(rowh) else ch
            layout(k, kx, ky, kw, kh)
    elif tag == 'StackPanel':
        horiz = (p.get('Orientation') or 'Vertical') == 'Horizontal'
        sp = f(p.get('Spacing'), 0)
        pos = cx if horiz else cy
        for k in n.kids:
            if k is None:
                continue
            if horiz:
                kw, kh = measure(k, cw, ch)
                layout(k, pos, cy, kw, ch)
                pos += kw + sp
            else:
                kw, kh = measure(k, cw, ch)
                layout(k, cx, pos, cw, kh)
                pos += kh + sp
    elif tag == 'ScrollViewer':
        yy = cy
        for k in n.kids:
            if k is None:
                continue
            kw, kh = measure(k, cw, 1e9)
            layout(k, cx, yy, cw, kh)
            yy += kh
    elif tag == 'Border':
        for k in n.kids:
            if k is not None:
                layout(k, cx, cy, cw, ch)
    elif tag in ('ContentControl', 'ContentPresenter', 'UserControl', 'Page'):
        for k in n.kids:
            if k is not None:
                layout(k, cx, cy, cw, ch)
    else:
        for k in n.kids:
            if k is not None:
                layout(k, cx, cy, cw, ch)


def _track(defs, total, n, kind, avail):
    """resolve Auto / star / fixed tracks."""
    sizes = []
    fixed = 0.0
    stars = 0.0
    for d in defs:
        s = str(d.get('size'))
        if is_star(s):
            stars += star_w(s)
            sizes.append(None)
        else:
            w = f(s, 0.0)
            sizes.append(w)
            fixed += w
    # Auto = max measured child in that row/col
    auto = [0.0] * len(sizes)
    for k in n.kids:
        if k is None:
            continue
        idx = int(f(k.props.get('Grid.Row' if kind == 'r' else 'Grid.Column'), 0))
        if 0 <= idx < len(sizes) and sizes[idx] is not None:
            kw, kh = measure(k, avail, 1e9 if kind == 'c' else avail)
            auto[idx] = max(auto[idx], kh if kind == 'r' else kw)
    for i, v in enumerate(sizes):
        if v is None:
            continue
        if v == 0.0 and str(defs[i].get('size')) in ('Auto', 'auto'):
            sizes[i] = auto[i]
            fixed += auto[i]
    rem = max(0.0, total - fixed)
    for i, v in enumerate(sizes):
        if v is None:
            sizes[i] = rem * star_w(defs[i]['size']) / stars if stars else rem
    return sizes


def text_width(s, px):
    try:
        from PIL import ImageFont
        fp = os.path.join(ROOT, 'fonts', 'msyh.ttc')
        fnt = ImageFont.truetype(fp, max(1, int(round(px))))
        return float(fnt.getlength(s or ''))
    except Exception:
        return len(s or '') * px * 0.6


# ----------------------------- draw ops -----------------------------

def emit(n, ops):
    if n is None:
        return
    p = n.props
    tag = n.tag
    # background / border
    bg = color_of(p.get('Background'), {'res': {}, 'dir': ''})
    br = color_of(p.get('BorderBrush'), {'res': {}, 'dir': ''})
    if bg and bg != '#00000000':
        ops.append({'t': 'rect', 'x': n.x * SCALE, 'y': n.y * SCALE, 'w': n.w * SCALE, 'h': n.h * SCALE, 'fill': bg})
    if br and br != '#00000000':
        bt = inset(p.get('BorderThickness'), (1, 1, 1, 1))
        ops.append({'t': 'rect', 'x': n.x * SCALE, 'y': n.y * SCALE, 'w': n.w * SCALE, 'h': n.h * SCALE,
                    'stroke': br, 'sw': max(bt) * SCALE})
    if tag == 'TextBlock':
        col = color_of(p.get('Foreground'), {'res': {}, 'dir': ''}) or '#FFFFFFFF'
        ops.append({'t': 'text', 'x': n.x * SCALE, 'y': n.y * SCALE, 'w': n.w * SCALE, 'h': n.h * SCALE,
                    'text': n.text, 'size': f(p.get('FontSize'), 15) * SCALE, 'color': col,
                    'align': (p.get('TextAlignment') or 'Left').lower()})
    elif tag == 'Image':
        src = p.get('Source')
        if src and not str(src).startswith('{'):
            ops.append({'t': 'img', 'x': n.x * SCALE, 'y': n.y * SCALE, 'w': n.w * SCALE, 'h': n.h * SCALE,
                        'src': str(src)})
    elif tag == 'Rectangle':
        fill = color_of(p.get('Fill'), {'res': {}, 'dir': ''})
        if fill:
            ops.append({'t': 'rect', 'x': n.x * SCALE, 'y': n.y * SCALE, 'w': n.w * SCALE, 'h': n.h * SCALE,
                        'fill': fill})
    elif tag == 'FontIcon':
        g = p.get('Glyph') or ''
        if g:
            ops.append({'t': 'text', 'x': n.x * SCALE, 'y': n.y * SCALE, 'w': n.w * SCALE, 'h': n.h * SCALE,
                        'text': g, 'size': f(p.get('FontSize'), 16) * SCALE,
                        'color': color_of(p.get('Foreground'), {'res': {}, 'dir': ''}) or '#FFFFFFFF',
                        'align': 'center'})
    for k in n.kids:
        emit(k, ops)


def main():
    src = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else src.rsplit('.', 1)[0] + '.scene.json'
    el = ET.parse(src).getroot()
    ctx = {'res': {}, 'dir': os.path.dirname(os.path.abspath(src)), 'tpl_el': None}
    for c in el:
        if is_prop(strip(c.tag)) and strip(c.tag).endswith('.Resources'):
            for rd in c:
                collect_resources(rd, ctx)
    root = build(el, ctx)
    if root is None:
        print('no visual root')
        return
    # root fills the screen
    layout(root, 0, 0, LOGICAL_W, LOGICAL_H)
    ops = []
    emit(root, ops)
    scene = {'w': 1080, 'h': 1920, 'bg': DEFAULT_BG, 'ops': ops,
             'source': 'XAML: %s' % os.path.relpath(src, ROOT)}
    json.dump(scene, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
    print(out, 'ops', len(ops))


if __name__ == '__main__':
    main()
