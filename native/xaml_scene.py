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
                    for s in base:
                        if strip(s.tag) == 'Setter':
                            out.append([attr(s, 'Property'), attr(s, 'Value')])
        for s in st:
            if strip(s.tag) == 'Setter':
                out.append([attr(s, 'Property'), attr(s, 'Value')])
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
        v = _res_value(v, ctx)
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
        n.text = t or ''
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


def layout(n, x, y, w, h):
    n.x, n.y, n.w, n.h = x, y, w, h
    p = n.props
    ml, mt, mr, mb = inset(p.get('Margin'))
    bx, by = x + ml, y + mt
    bw, bh = max(0.0, w - ml - mr), max(0.0, h - mt - mb)
    if p.get('Width') is not None:
        bw = min(bw, f(p['Width']))
    if p.get('Height') is not None:
        bh = min(bh, f(p['Height']))
    pl, pt, pr, pb = inset(p.get('Padding')) if p.get('Padding') else inset(p.get('BorderThickness'))
    cx, cy, cw, ch = bx + pl, by + pt, max(0.0, bw - pl - pr), max(0.0, bh - pt - pb)

    if n.tag == 'Grid':
        cols = p.get('ColumnDefinitions') or [{'size': '1*'}]
        rows = p.get('RowDefinitions') or [{'size': 'Auto'}]
        cw_, rh_ = grid_sizes(cols, rows, cw, ch, n, 0), None
        colw = grid_sizes_cols(cols, cw, n)
        rowh = grid_sizes_rows(rows, ch, n)
        for k in n.kids:
            if k is None:
                continue
            r = int(f(k.props.get('Grid.Row'), 0))
            c = int(f(k.props.get('Grid.Column'), 0))
            rs = int(f(k.props.get('Grid.RowSpan'), 1))
            cs = int(f(k.props.get('Grid.ColumnSpan'), 1))
            kx = cx + sum(colw[:c])
            ky = cy + sum(rowh[:r])
            kw = sum(colw[c:c + cs]) if cs else (colw[c] if c < len(colw) else cw)
            kh = sum(rowh[r:r + rs]) if rs else (rowh[r] if r < len(rowh) else ch)
            layout(k, kx, ky, kw, kh)
    elif n.tag == 'StackPanel':
        horiz = (p.get('Orientation') or 'Vertical') == 'Horizontal'
        sp = f(p.get('Spacing'), 0)
        pos = cx
        for k in n.kids:
            if k is None:
                continue
            if horiz:
                kw = measure_w(k, cw)
                layout(k, pos, cy, kw, ch)
                pos += kw + sp
            else:
                kh = measure_h(k, ch)
                layout(k, cx, pos, cw, kh)
                pos += kh + sp
    elif n.tag == 'Border':
        for k in n.kids:
            if k is not None:
                layout(k, cx, cy, cw, ch)
    else:
        for k in n.kids:
            if k is not None:
                layout(k, cx, cy, cw, ch)


def grid_sizes_cols(cols, total, n):
    out = []
    fixed = 0.0
    stars = 0.0
    for d in cols:
        s = str(d.get('size'))
        if is_star(s):
            stars += star_w(s)
            out.append(None)
        else:
            w = f(s, 0.0)
            out.append(w)
            fixed += w
    rem = max(0.0, total - fixed)
    for i, v in enumerate(out):
        if v is None:
            out[i] = rem * star_w(cols[i]['size']) / stars if stars else rem
    return out


def grid_sizes_rows(rows, total, n):
    return grid_sizes_cols(rows, total, n)


def grid_sizes(cols, rows, cw, ch, n, _):
    return None


def measure_w(k, avail):
    p = k.props
    if p.get('Width') is not None:
        return f(p['Width']) + sum(inset(p.get('Margin'))[0::2])
    if k.tag == 'TextBlock':
        return text_width(k.text, f(p.get('FontSize'), 15)) + sum(inset(p.get('Margin'))[0::2])
    return avail


def measure_h(k, avail):
    p = k.props
    if p.get('Height') is not None:
        return f(p['Height']) + sum(inset(p.get('Margin'))[1::2])
    if k.tag == 'TextBlock':
        return f(p.get('FontSize'), 15) * 1.4 + sum(inset(p.get('Margin'))[1::2])
    return avail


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
