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


# ---- x:Uid -> resources.pri strings (Cortana PRI: en-US block index == zh-CN block index) ----
_PRI_TEXT = None


def pri_text_map():
    """English text -> zh-CN text, aligned by dataitem item index (same string table,
    different language; verified: en-US block 153 and zh-CN block 3 both have 615 items,
    'Right now'@8 -> '立即', 'Monday'@223 -> '星期一', ...)."""
    global _PRI_TEXT
    if _PRI_TEXT is not None:
        return _PRI_TEXT
    _PRI_TEXT = {}
    try:
        import sys as _sys
        _sys.path.insert(0, os.path.join(ROOT, 'uix'))
        import pri
        d = open(os.path.join(ROOT, 'uix', 'pri', 'Cortana.pri'), 'rb').read()
        blocks = pri.strings(d)
        en = zh = None
        for i, b in enumerate(blocks):
            if len(b) == 3 and b and i > 0 and len(blocks[i - 1]) > 10:
                if b[0] == 'en-US':
                    en = blocks[i - 1]
                elif b[0] == 'zh-CN':
                    zh = blocks[i - 1]
        if en and zh and len(en) == len(zh):
            for a, b in zip(en, zh):
                a = (a or '').strip()
                b = (b or '').strip()
                if a and b and a != b and '\ufffd' not in b:
                    _PRI_TEXT.setdefault(a, b)
    except Exception:
        pass
    return _PRI_TEXT


_PRI_FUZZY = None


def pri_lookup(text):
    """x:Uid $English text -> zh-CN. Exact match first; if the XAML snapshot wording
    drifted from the PRI (e.g. 'break through' vs 'ring through'), accept a very close
    match (difflib ratio >= 0.85) -- marked inferred in uix/pri-format.md."""
    global _PRI_FUZZY
    t = (text or '').strip()
    m = pri_text_map()
    if t in m:
        return m[t]
    if _PRI_FUZZY is None:
        try:
            import sys as _sys
            _sys.path.insert(0, os.path.join(ROOT, 'uix'))
            import pri
            d = open(os.path.join(ROOT, 'uix', 'pri', 'Cortana.pri'), 'rb').read()
            blocks = pri.strings(d)
            en = zh = None
            for i, b in enumerate(blocks):
                if len(b) == 3 and b and i > 0 and len(blocks[i - 1]) > 10:
                    if b[0] == 'en-US':
                        en = blocks[i - 1]
                    elif b[0] == 'zh-CN':
                        zh = blocks[i - 1]
            _PRI_FUZZY = list(zip(en, zh)) if en and zh else []
        except Exception:
            _PRI_FUZZY = []
    try:
        import difflib
        best = None
        for a, b in _PRI_FUZZY:
            r = difflib.SequenceMatcher(None, t, (a or '').strip()).ratio()
            if best is None or r > best[0]:
                best = (r, b)
        if best and best[0] >= 0.85 and best[1]:
            return best[1].strip()
    except Exception:
        pass
    return None


# ---- reversed control templates from Windows.UI.Xaml.Resources.dll (uix/xamlres) ----
_theme_idx = None
_theme_cache = {}


def _theme_index():
    """control type name -> xamlres file (prefer the Win10 ThemeResource variant)."""
    global _theme_idx
    if _theme_idx is not None:
        return _theme_idx
    idx = {}
    d = os.path.join(ROOT, 'uix', 'xamlres')
    if os.path.isdir(d):
        for fn in sorted(os.listdir(d)):
            if not fn.endswith('.xaml'):
                continue
            try:
                txt = open(os.path.join(d, fn), encoding='utf-8', errors='ignore').read()
            except Exception:
                continue
            for m in re.finditer(r'<Style\s+TargetType="([^"]+)"', txt):
                t = m.group(1).split(':')[-1]
                # rank: ThemeResource variant (2) > StaticResource variant (1) > Phone (0)
                if 'ThemeResource' in txt:
                    rank = 2
                elif 'StaticResource' in txt:
                    rank = 1
                else:
                    rank = 0
                cur = idx.get(t)
                if cur is None or rank > cur[1]:
                    idx[t] = (fn, rank)
    _theme_idx = idx
    return idx


# only real controls get the theme template; Page/UserControl/Grid/... keep the page's own tree
_THEME_TEMPLATE_TAGS = {
    'Button', 'ToggleSwitch', 'CheckBox', 'RadioButton', 'Slider', 'TextBox', 'ComboBox',
    'ListViewItem', 'GridViewItem', 'TimePicker', 'DatePicker',
    'AutoSuggestBox', 'HyperlinkButton', 'RepeatButton', 'ToggleButton',
    'MenuFlyoutItem', 'AppBarButton',
}


def theme_style_for(tag):
    """the implicit Style element for a control type from the reversed theme resources."""
    if tag not in _THEME_TEMPLATE_TAGS:
        return None
    idx = _theme_index()
    ent = idx.get(tag)
    if not ent:
        return None
    fn, _rank = ent
    if fn not in _theme_cache:
        try:
            root = ET.parse(os.path.join(ROOT, 'uix', 'xamlres', fn)).getroot()
            _theme_cache[fn] = root
        except Exception:
            _theme_cache[fn] = None
    root = _theme_cache[fn]
    if root is None:
        return None
    for c in root:
        if strip(c.tag) == 'Style' and (attr(c, 'TargetType') or '').split(':')[-1] == tag and not attr(c, 'Key'):
            return c
    return None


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
    if isinstance(v, ET.Element):
        tag = strip(v.tag)
        if tag == 'SolidColorBrush':
            return color_of(attr(v, 'Color'), ctx)
        if tag == 'Color':
            return (v.text or '').strip()
        if tag == 'LinearGradientBrush':
            stops = []
            for st in v.iter():
                if strip(st.tag) == 'GradientStop':
                    stops.append((attr(st, 'Offset') or '0', attr(st, 'Color') or '#FFFFFFFF'))
            return 'gradient:' + ';'.join('%s=%s' % (o, c) for o, c in stops)
        return None
    v = str(v).strip()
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


def resolve_str(v, ctx, _depth=0):
    """resolve {StaticResource}/{ThemeResource}/{TemplateBinding} to a string."""
    if v is None:
        return None
    if not isinstance(v, str):
        return v
    if _depth > 8:
        return None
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
                return resolve_str(tv, ctx, _depth + 1)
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
        ts = theme_style_for(tname)
        if isinstance(ts, ET.Element):
            st = ts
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
    tstack = ctx.get('_tpl_stack') or []
    if tag in tstack or depth > 14:
        tpl = None
    if isinstance(tpl, ET.Element):
        tctx = dict(ctx)
        tctx['tpl_el'] = el
        tctx['_tpl_stack'] = tstack + [tag]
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

    # custom UserControl (e.g. local:Chrome / GreetingsControl / SearchBoxControl) -> its XAML file
    if tpl is None and tag not in _KNOWN_TAGS:
        cf = _custom_control_file(tag, ctx)
        if cf:
            try:
                cel = ET.parse(cf).getroot()
                cctx = dict(ctx)
                cctx['dir'] = os.path.dirname(cf)
                cctx['tpl_el'] = el
                cctx['_tpl_stack'] = tstack + [tag]
                built = build(cel, cctx, depth + 1)
                if built is not None:
                    for k in ('Width', 'Height', 'Margin', 'HorizontalAlignment', 'VerticalAlignment',
                              'Grid.Row', 'Grid.Column', 'Grid.RowSpan', 'Grid.ColumnSpan', 'Opacity'):
                        v = prop(el, k, ctx)
                        if v is not None:
                            built.props[k] = v
                    built.props['_custom'] = True
                    return built
            except Exception:
                pass

    # known container/leaf types
    if tag in ('UserControl', 'Page', 'ContentControl', 'ContentPresenter'):
        content = None
        for c in el:
            if is_prop(strip(c.tag)) and strip(c.tag).split('.')[-1] in ('Content', 'Child'):
                content = children_of(c)
                break
        if content is None:
            content = children_of(el)
        textnode = None
        if not content:
            # Content="{TemplateBinding Header}" / Content="text" -> a text block
            cv = prop(el, 'Content', ctx)
            if isinstance(cv, ET.Element):
                content = [cv]
            elif isinstance(cv, str) and cv.strip():
                t = cv.strip()
                if t.startswith('$'):
                    t = t[1:]
                    m = pri_lookup(t)
                    if m:
                        t = m
                textnode = Node('TextBlock', el)
                textnode.text = t
                textnode.props = {
                    '_name': '', 'Width': prop(el, 'Width', ctx), 'Height': prop(el, 'Height', ctx),
                    'MinWidth': None, 'MinHeight': None, 'MaxWidth': None, 'MaxHeight': None,
                    'Margin': prop(el, 'Margin', ctx), 'Padding': None,
                    'HorizontalAlignment': prop(el, 'HorizontalAlignment', ctx),
                    'VerticalAlignment': prop(el, 'VerticalAlignment', ctx),
                    'Background': None, 'Foreground': prop(el, 'Foreground', ctx),
                    'BorderBrush': None, 'BorderThickness': None, 'CornerRadius': None, 'Opacity': None,
                    'FontSize': prop(el, 'FontSize', ctx), 'FontWeight': prop(el, 'FontWeight', ctx),
                    'TextAlignment': None, 'TextWrapping': prop(el, 'TextWrapping', ctx),
                    'Grid.Row': None, 'Grid.Column': None, 'Grid.RowSpan': None, 'Grid.ColumnSpan': None,
                    'Orientation': None, 'Spacing': None, 'Source': None, 'Glyph': None,
                    'Fill': None, 'Stroke': None, 'RadiusX': None, 'Stretch': None,
                    'RowDefinitions': [], 'ColumnDefinitions': [],
                }
                if textnode.props['FontSize'] is None:
                    textnode.props['FontSize'] = '15'
                if textnode.props['Foreground'] is None:
                    textnode.props['Foreground'] = '#FFFFFFFF'
        if textnode is None and not content and ctx.get('tpl_el') is not None:
            content = children_of(ctx['tpl_el'])
        if textnode is not None:
            n.kids = [textnode]
        elif content:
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
        t = pri_lookup(n.text)
        if t:
            n.text = t
    n.props = {
        '_name': attr(el, 'Name') or attr(el, 'x:Name') or '',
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


_KNOWN_TAGS = {
    'Grid', 'StackPanel', 'Border', 'TextBlock', 'Image', 'Rectangle', 'FontIcon', 'Button',
    'ContentPresenter', 'ContentControl', 'UserControl', 'Page', 'ScrollViewer', 'Canvas',
    'Ellipse', 'Line', 'Path', 'Run', 'Binding', 'VisualStateManager', 'ItemsControl',
    'ListView', 'GridView', 'ListViewItem', 'GridViewItem', 'ToggleSwitch', 'CheckBox',
    'RadioButton', 'Slider', 'TextBox', 'ComboBox', 'TimePicker', 'DatePicker', 'Pivot',
    'AutoSuggestBox', 'HyperlinkButton', 'RepeatButton', 'ToggleButton', 'AppBarButton',
    'MenuFlyoutItem', 'Flyout', 'FlyoutPresenter', 'ContentDialog', 'Storyboard',
    'VisualState', 'VisualStateGroup', 'VisualTransition', 'DoubleAnimation',
    'ObjectAnimationUsingKeyFrames', 'DoubleAnimationUsingKeyFrames', 'DiscreteObjectKeyFrame',
    'DiscreteDoubleKeyFrame', 'SplineDoubleKeyFrame', 'LinearDoubleKeyFrame', 'SolidColorBrush',
    'LinearGradientBrush', 'GradientStop', 'Color', 'Double', 'Thickness', 'Style', 'Setter',
    'ControlTemplate', 'DataTemplate', 'ResourceDictionary', 'TranslateTransform',
    'CompositeTransform', 'ScaleTransform', 'RotateTransform', 'RenderTransform',
    'RectangleGeometry', 'EasingFunction', 'QuadraticEase', 'CubicEase', 'SineEase',
    'ThemeTransition', 'EntranceThemeTransition', 'AddDeleteThemeTransition',
    'ReorderThemeTransition', 'ContentThemeTransition', 'FadeInThemeAnimation',
    'FadeOutThemeAnimation', 'PointerDownThemeAnimation', 'PointerUpThemeAnimation',
}


def _custom_control_file(tag, ctx):
    """custom UserControl type -> its own XAML file (e.g. Views/GreetingsControl.xaml)."""
    d = ctx.get('dir') or ''
    cands = [d, os.path.join(d, 'Views'), os.path.join(d, 'Controls'), os.path.join(d, 'UserControls'),
             os.path.join(d, 'View')]
    for base in cands:
        p = os.path.join(base, tag + '.xaml')
        if os.path.isfile(p):
            return p
    return None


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
        rows = p.get('RowDefinitions') or [{'size': '1*'}]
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
    """arrange: assign x/y/w/h to each node.

    slot = the rect the parent gives us; Margin insets the slot; an explicit
    Width/Height overrides the slot size; Horizontal/VerticalAlignment then
    positions the node inside the (margin-inset) slot -- WPF arrange semantics.
    """
    if n is None:
        return
    p = n.props
    ml, mt, mr, mb = inset(p.get('Margin'))
    sx, sy = x + ml, y + mt
    sw, sh = max(0.0, w - ml - mr), max(0.0, h - mt - mb)
    nw = f(p['Width']) if p.get('Width') is not None else sw
    nh = f(p['Height']) if p.get('Height') is not None else sh
    ha = p.get('HorizontalAlignment') or 'Stretch'
    va = p.get('VerticalAlignment') or 'Stretch'
    if ha == 'Center':
        sx += (sw - nw) / 2.0
    elif ha == 'Right':
        sx += sw - nw
    if va == 'Center':
        sy += (sh - nh) / 2.0
    elif va == 'Bottom':
        sy += sh - nh
    n.x, n.y, n.w, n.h = sx, sy, nw, nh
    x, y, w, h = sx, sy, nw, nh
    bx, by = x, y
    bw, bh = w, h
    pl, pt, pr, pb = inset(p.get('Padding')) if p.get('Padding') else inset(p.get('BorderThickness'))
    cx, cy, cw, ch = bx + pl, by + pt, max(0.0, bw - pl - pr), max(0.0, bh - pt - pb)
    tag = n.tag

    if tag == 'Grid':
        cols = p.get('ColumnDefinitions') or [{'size': '1*'}]
        rows = p.get('RowDefinitions') or [{'size': '1*'}]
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


_FONT_CACHE = {}


def text_width(s, px):
    try:
        from PIL import ImageFont
        k = max(1, int(round(px)))
        fnt = _FONT_CACHE.get(k)
        if fnt is None:
            fp = os.path.join(ROOT, 'fonts', 'msyh.ttc')
            fnt = ImageFont.truetype(fp, k)
            _FONT_CACHE[k] = fnt
        return float(fnt.getlength(s or ''))
    except Exception:
        return len(s or '') * px * 0.6


# ----------------------------- draw ops -----------------------------

def emit(n, ops, cur_name=''):
    if n is None:
        return
    p = n.props
    tag = n.tag
    nm = p.get('_name') or cur_name
    def op(o):
        o['name'] = nm
        ops.append(o)
    # background / border
    bg = color_of(p.get('Background'), {'res': {}, 'dir': ''})
    br = color_of(p.get('BorderBrush'), {'res': {}, 'dir': ''})
    if bg and bg != '#00000000':
        op({'t': 'rect', 'x': n.x * SCALE, 'y': n.y * SCALE, 'w': n.w * SCALE, 'h': n.h * SCALE, 'fill': bg})
    if br and br != '#00000000':
        bt = inset(p.get('BorderThickness'), (1, 1, 1, 1))
        op({'t': 'rect', 'x': n.x * SCALE, 'y': n.y * SCALE, 'w': n.w * SCALE, 'h': n.h * SCALE,
                    'stroke': br, 'sw': max(bt) * SCALE})
    if tag == 'TextBlock':
        col = color_of(p.get('Foreground'), {'res': {}, 'dir': ''}) or '#FFFFFFFF'
        op({'t': 'text', 'x': n.x * SCALE, 'y': n.y * SCALE, 'w': n.w * SCALE, 'h': n.h * SCALE,
                    'text': n.text, 'size': f(p.get('FontSize'), 15) * SCALE, 'color': col,
                    'align': (p.get('TextAlignment') or 'Left').lower()})
    elif tag == 'Image':
        src = p.get('Source')
        if src and not str(src).startswith('{'):
            op({'t': 'img', 'x': n.x * SCALE, 'y': n.y * SCALE, 'w': n.w * SCALE, 'h': n.h * SCALE,
                        'src': str(src)})
    elif tag == 'Rectangle':
        fill = color_of(p.get('Fill'), {'res': {}, 'dir': ''})
        if fill:
            op({'t': 'rect', 'x': n.x * SCALE, 'y': n.y * SCALE, 'w': n.w * SCALE, 'h': n.h * SCALE,
                        'fill': fill})
    elif tag == 'FontIcon':
        g = p.get('Glyph') or ''
        if g:
            op({'t': 'text', 'x': n.x * SCALE, 'y': n.y * SCALE, 'w': n.w * SCALE, 'h': n.h * SCALE,
                        'text': g, 'size': f(p.get('FontSize'), 16) * SCALE,
                        'color': color_of(p.get('Foreground'), {'res': {}, 'dir': ''}) or '#FFFFFFFF',
                        'align': 'center'})
    for k in n.kids:
        emit(k, ops, nm)



# ----------------------------- XAML animations -----------------------------

def _duration(v):
    """'0:0:0.5' / '0:0:0.5' -> seconds"""
    if v is None:
        return None
    v = str(v).strip()
    if v in ('Automatic', 'Forever'):
        return None
    if ':' not in v:
        try: return float(v)
        except Exception: return None
    parts = v.split(':')
    try:
        nums = [float(x) for x in parts]
    except Exception:
        return None
    while len(nums) < 3:
        nums.insert(0, 0.0)
    return nums[0] * 3600 + nums[1] * 60 + nums[2]


def _norm_prop(tp):
    if not tp:
        return None
    t = str(tp)
    if 'Opacity' in t: return 'opacity'
    if 'TranslateTransform.Y' in t or t == 'Y': return 'dy'
    if 'TranslateTransform.X' in t or t == 'X': return 'dx'
    if 'ScaleX' in t: return 'sx'
    if 'ScaleY' in t: return 'sy'
    if 'Width' in t: return 'w'
    if 'Height' in t: return 'h'
    if 'Foreground' in t: return 'color'
    if 'Background' in t or 'Fill' in t: return 'fill'
    if 'BorderBrush' in t or 'Stroke' in t: return 'stroke'
    if 'Visibility' in t: return 'vis'
    if 'Margin' in t: return 'margin'
    return None


def _ease_of(anim):
    """EasingFunction child -> (kind, mode)"""
    for c in anim:
        t = strip(c.tag)
        if t.endswith('EasingFunction'):
            for e in c:
                et = strip(e.tag)
                if 'Ease' in et:
                    return et, (attr(e, 'EasingMode') or 'EaseOut')
    return None, None


def _num(v):
    try:
        return float(str(v).strip())
    except Exception:
        return None


def _val_of(v):
    """animation value -> number / color string"""
    if v is None:
        return None
    s = str(v).strip()
    n = _num(s)
    if n is not None:
        return n
    if s.startswith('#') or s in ('Transparent', 'Black', 'White'):
        return s
    m = re.match(r'^\{(?:StaticResource|ThemeResource)\s+([^}]+)\}', s)
    if m:
        return s
    return s


def parse_anim(anim, out):
    """parse one animation element into a track dict."""
    tn = attr(anim, 'TargetName')
    tp = attr(anim, 'TargetProperty')
    if not tn or not tp:
        return
    prop = _norm_prop(tp)
    if prop is None:
        return
    tag = strip(anim.tag)
    keys = []
    ease_kind = ease_mode = None
    if tag in ('DoubleAnimation', 'ColorAnimation'):
        dur = _duration(attr(anim, 'Duration')) or 0.0
        frm = _num(attr(anim, 'From'))
        to = _num(attr(anim, 'To'))
        if tag == 'ColorAnimation':
            frm = _val_of(attr(anim, 'From')); to = _val_of(attr(anim, 'To'))
        if to is not None:
            keys.append([0.0, frm if frm is not None else None])
            keys.append([dur, to])
        ease_kind, ease_mode = _ease_of(anim)
    elif tag in ('DoubleAnimationUsingKeyFrames', 'ColorAnimationUsingKeyFrames',
                 'ObjectAnimationUsingKeyFrames', 'PointAnimationUsingKeyFrames'):
        for kf in anim.iter():
            kt = strip(kf.tag)
            if not kt.endswith('KeyFrame'):
                continue
            t = _duration(attr(kf, 'KeyTime'))
            if t is None:
                t = 0.0
            v = attr(kf, 'Value')
            if v is None:
                for c in kf:
                    if strip(c.tag).endswith('Value'):
                        for cc in c:
                            v = attr(cc, 'Color') or attr(cc, 'Value') or (cc.text or '')
                            break
                        break
            keys.append([t, _val_of(v)])
    else:
        return
    if keys:
        out.append({'target': tn, 'prop': prop, 'keys': keys,
                    'ease': ease_kind, 'easeMode': ease_mode})


def collect_states(el, out, path=()):
    """find VisualStateGroup elements anywhere -> [{group, states:[{name,tracks}]}]

    path = 从根到该元素的子元素下标链（'0/2/1'）；同名 owner（同 tag/同名 x:Name）时用它区分。
    """
    for i, c in enumerate(el):
        tag = strip(c.tag)
        if is_prop(tag) and tag.endswith('VisualStateGroups'):
            for g in c:
                if strip(g.tag) != 'VisualStateGroup':
                    continue
                gname = attr(g, 'Name') or attr(g, 'x:Name') or ''
                states = []
                st_list = []
                for st in g:
                    t = strip(st.tag)
                    if t.endswith('.States') or t == 'States':
                        st_list.extend([x for x in st if strip(x.tag) == 'VisualState'])
                    elif t == 'VisualState':
                        st_list.append(st)
                for st in st_list:
                    sname = attr(st, 'Name') or attr(st, 'x:Name') or ''
                    tracks = []
                    for sb in st:
                        if strip(sb.tag) == 'VisualState.Storyboard':
                            for sbx in sb:
                                if strip(sbx.tag) == 'Storyboard':
                                    for a in sbx.iter():
                                        at = strip(a.tag)
                                        if at in ('DoubleAnimation', 'DoubleAnimationUsingKeyFrames',
                                                  'ObjectAnimationUsingKeyFrames', 'ColorAnimation',
                                                  'ColorAnimationUsingKeyFrames'):
                                            parse_anim(a, tracks)
                    states.append({'name': sname, 'tracks': tracks})
                if states:
                    # 记「这个 VisualStateGroup 挂在哪个元素上」（同名组很多：29/119 页有重名）
                    owner = attr(el, 'x:Name') or attr(el, 'Name') or strip(el.tag)
                    out.append({'group': gname, 'owner': owner,
                                'path': '/'.join(str(x) for x in path + (i,)),
                                'states': states})
        else:
            collect_states(c, out, path + (i,))



# ----------------------------- animation evaluation -----------------------------

def _ease_apply(p, kind, mode):
    """apply an XAML easing function (EaseOut default)."""
    if p <= 0: return 0.0
    if p >= 1: return 1.0
    if not kind:
        return p
    if 'Quadratic' in kind:
        if mode == 'EaseIn': return p * p
        if mode == 'EaseInOut':
            return 2 * p * p if p < 0.5 else 1 - 2 * (1 - p) * (1 - p)
        return 1 - (1 - p) * (1 - p)
    if 'Cubic' in kind:
        if mode == 'EaseIn': return p * p * p
        if mode == 'EaseInOut':
            return 4 * p * p * p if p < 0.5 else 1 - 4 * (1 - p) ** 3
        return 1 - (1 - p) ** 3
    if 'Sine' in kind:
        import math
        if mode == 'EaseIn': return 1 - math.cos(p * math.pi / 2)
        if mode == 'EaseInOut': return 0.5 - 0.5 * math.cos(p * math.pi)
        return math.sin(p * math.pi / 2)
    return p


def eval_track(track, t, cur=None):
    """evaluate one track at time t -> value or None."""
    keys = track.get('keys') or []
    if not keys:
        return None
    if len(keys) == 1:
        return keys[0][1] if t >= keys[0][0] else None
    # sort by time; a None "from" means "start from the current value"
    ks = sorted(keys, key=lambda k: k[0])
    if ks[0][1] is None:
        ks[0][1] = cur
    first = ks[0]
    if t <= first[0]:
        return first[1]
    for i in range(1, len(ks)):
        a, b = ks[i - 1], ks[i]
        if t <= b[0]:
            if a[1] is None or b[1] is None:
                return b[1] if b[1] is not None else a[1]
            if not isinstance(a[1], (int, float)) or not isinstance(b[1], (int, float)):
                return b[1]
            span = b[0] - a[0]
            p = 0.0 if span <= 0 else (t - a[0]) / span
            e = _ease_apply(p, track.get('ease'), track.get('easeMode'))
            return a[1] + (b[1] - a[1]) * e
    return ks[-1][1]




def _anim_color(v):
    """resolve a ThemeResource/StaticResource color in an animation value."""
    if not isinstance(v, str):
        return v
    m = re.match(r'^\{(?:ThemeResource|StaticResource)\s+([^}]+)\}', v.strip())
    if not m:
        return v
    key = m.group(1).strip()
    th, _ = load_system_theme()
    e = th.get(key)
    if isinstance(e, dict):
        val = e.get('v')
        if isinstance(val, str) and val.startswith('#'):
            return val
    return v

def apply_state(scene, group, state, t, owner=None):
    """apply the tracks of one VisualState at time t to the scene ops."""
    ops = scene.get('ops') or []
    byname = {}
    for i, o in enumerate(ops):
        n = o.get('name') or ''
        if n:
            byname.setdefault(n, []).append(i)
    applied = 0
    for g in scene.get('states') or []:
        if group and g.get('group') != group:
            continue
        if owner and g.get('owner') != owner and g.get('path') != owner:
            continue
        for st in g.get('states') or []:
            if state and st.get('name') != state:
                continue
            for tr in st.get('tracks') or []:
                for idx in byname.get(tr['target'], []):
                    o = ops[idx]
                    prop = tr['prop']
                    cur = 1.0 if prop == 'opacity' else (o.get('x', 0) if prop == 'dx' else
                          o.get('y', 0) if prop == 'dy' else None)
                    v = eval_track(tr, t, cur)
                    if v is None:
                        continue
                    if prop == 'opacity':
                        o['alpha'] = float(v)
                    elif prop == 'dx':
                        o['x'] = o.get('x', 0) + float(v)
                    elif prop == 'dy':
                        o['y'] = o.get('y', 0) + float(v)
                    elif prop == 'w':
                        o['w'] = float(v)
                    elif prop == 'h':
                        o['h'] = float(v)
                    elif prop == 'fill' and isinstance(v, str):
                        o['fill'] = _anim_color(v)
                    elif prop == 'color' and isinstance(v, str):
                        o['color'] = _anim_color(v)
                    elif prop == 'stroke' and isinstance(v, str):
                        o['stroke'] = _anim_color(v)
                    elif prop == 'vis':
                        o['hidden'] = 1 if str(v).lower() in ('collapsed', '0', 'false') else 0
                    applied += 1
    return applied


def main():
    args = [a for a in sys.argv[1:]]
    state_arg = None
    t_arg = 0.0
    if '--state' in args:
        i = args.index('--state'); state_arg = args[i + 1]; del args[i:i + 2]
    if '--t' in args:
        i = args.index('--t'); t_arg = float(args[i + 1]); del args[i:i + 2]
    src = args[0]
    out = args[1] if len(args) > 1 else src.rsplit('.', 1)[0] + '.scene.json'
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
    states = []
    collect_states(el, states)
    scene = {'w': 1080, 'h': 1920, 'bg': DEFAULT_BG, 'ops': ops,
             'states': states,
             'source': 'XAML: %s' % os.path.relpath(src, ROOT)}
    if state_arg:
        # 支持 `Group=State` 或 `Owner:Group=State`（重名组要指 owner，见 XAML-COVERAGE 的统计）
        lhs, _, st = state_arg.partition('=')
        owner, _, grp = lhs.rpartition(':')
        n = apply_state(scene, grp or None, st or None, t_arg, owner or None)
        scene['anim_applied'] = {'owner': owner or None, 'group': grp, 'state': st, 't': t_arg, 'n': n}
    json.dump(scene, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
    print(out, 'ops', len(ops))


if __name__ == '__main__':
    main()
