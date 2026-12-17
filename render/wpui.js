/* WPUI — 浏览器端 UWP-XAML → HTML 渲染器（xaml2html.py 的 JS 版）
   用法：<script src="wpui.js"></script>
         WPUI.render(element, xamlText)  // 或用 <wp-page src="xaml"></wp-page>
*/
(function (global) {
  const THEME = {
    SystemBaseHighColor: '#FFFFFFFF', SystemAltHighColor: '#FF000000',
    SystemBaseMediumColor: '#B3FFFFFF', SystemBaseLowColor: '#59FFFFFF',
    SystemChromeLowColor: '#FF1F1F1F', SystemChromeHighColor: '#FF2B2B2B',
    SystemChromeMediumLowColor: '#FF1B1B1B', SystemChromeMediumColor: '#FF222222',
    SystemBaseMediumLowColor: '#66FFFFFF', SystemChromeDisabledLowColor: '#FF7A7A7A',
    SystemAccentColor: '#FF0078D4', SystemColorButtonTextColor: '#FFFFFFFF',
    SystemColorWindowTextColor: '#FFFFFFFF', SystemColorHighlightColor: '#FF0078D4',
    SystemAltMediumLowColor: '#FF000000', SystemAltLowColor: '#FF000000',
    SystemListLowColor: '#19FFFFFF', SystemListMediumColor: '#33FFFFFF'
  };
  const STYLE_FONT = {
    SubtitleTextBlockStyle: 24, BodyTextBlockStyle: 15, CaptionTextBlockStyle: 12,
    BaseTextBlockStyle: 15, TitleTextBlockStyle: 46, HeaderTextBlockStyle: 32,
    BodyStrongTextBlockStyle: 15
  };

  function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  function attrs(el) {
    const m = {};
    for (const a of Array.from(el.attributes)) m[a.name] = a.value;
    return m;
  }
  function A(m, name) {           // 取属性：先精确，再按 ':' 后缀
    if (name in m) return m[name];
    for (const k in m) if (k.endsWith(':' + name)) return m[k];
    return null;
  }

  function colorOf(v, res) {
    if (!v) return null;
    const mm = /^\{(?:ThemeResource|StaticResource)\s+([^}]+)\}/.exec(v.trim());
    if (mm) {
      const key = mm[1].trim();
      if (res && key in res) return colorOf(res[key], res);
      if (key in THEME) return THEME[key];
      return null;
    }
    if (v[0] === '#') {
      const h = v.slice(1);
      if (h.length === 8) {
        const a = parseInt(h.slice(0, 2), 16), r = parseInt(h.slice(2, 4), 16),
              g = parseInt(h.slice(4, 6), 16), b = parseInt(h.slice(6, 8), 16);
        return `rgba(${r},${g},${b},${(a / 255).toFixed(3)})`;
      }
      if (h.length === 6) return '#' + h;
    }
    if (v === 'Transparent' || v === 'transparent') return 'transparent';
    const named = { Black: '#000', White: '#fff', Red: '#f00', Blue: '#00f' };
    return named[v] || null;
  }

  function collectResources(root) {
    const res = {};
    for (const el of root.querySelectorAll('*')) {
      const m = attrs(el);
      const k = m['x:Key'];
      if (!k) continue;
      const t = el.localName;
      if (t === 'SolidColorBrush' && m.Color) res[k] = m.Color;
      else if (t === 'Color') res[k] = (el.textContent || '').trim();
      else if (t === 'Double') res[k] = (el.textContent || '').trim();
    }
    return res;
  }

  function sizeCss(v) {
    if (!v) return null;
    v = v.trim();
    if (v === 'Auto' || v === 'auto') return 'auto';
    if (v === '*') return '1fr';
    if (v.endsWith('*')) return v.slice(0, -1) + 'fr';
    if (/^\d+(\.\d+)?$/.test(v)) return v + 'px';
    return v;
  }
  function pxs(v) {
    return v.replace(/,/g, ' ').split(/\s+/).map(x => /^-?\d+(\.\d+)?$/.test(x) ? x + 'px' : x).join(' ');
  }

  const CONTENT_PROPS = new Set(['Children', 'Child', 'Content', 'Items']);

  function renderEl(el, res, depth) {
    const tag = el.localName;
    if (tag.indexOf('.') >= 0) {                       // property element
      const tail = tag.split('.').pop();
      if (CONTENT_PROPS.has(tail)) {
        let s = '';
        for (const c of Array.from(el.children)) s += renderEl(c, res, depth);
        return s;
      }
      return '';
    }
    if (tag === 'VisualStateManager.VisualStateGroups' || tag === 'RowDefinition' || tag === 'ColumnDefinition') return '';
    if (tag === 'ResourceDictionary' || tag.endsWith('Resources')) return '';

    const m = attrs(el);
    let style = '';
    const name = A(m, 'Name');
    const idattr = name ? ` id="${esc(name)}"` : '';

    if (tag === 'Grid') {
      const cols = [], rows = [];
      for (const ch of Array.from(el.children)) {
        const t = ch.localName;
        if (t.endsWith('ColumnDefinitions')) for (const d of Array.from(ch.children)) cols.push(d);
        if (t.endsWith('RowDefinitions')) for (const d of Array.from(ch.children)) rows.push(d);
      }
      const ct = cols.map(d => sizeCss(A(attrs(d), 'Width') || '1*') || '1fr').join(' ') || '1fr';
      const rt = rows.map(d => sizeCss(A(attrs(d), 'Height') || 'Auto') || 'auto').join(' ') || 'auto';
      style += `display:grid;grid-template-columns:${ct};grid-template-rows:${rt};`;
    } else if (tag === 'StackPanel') {
      const ori = A(m, 'Orientation') || 'Vertical';
      style += 'display:flex;flex-direction:' + (ori === 'Horizontal' ? 'row' : 'column') + ';';
    } else if (tag === 'Border') {
      style += 'display:block;';
    }

    const w = A(m, 'Width'), h = A(m, 'Height'), mw = A(m, 'MaxWidth'), mh = A(m, 'MaxHeight'),
          mnw = A(m, 'MinWidth'), mnh = A(m, 'MinHeight'), margin = A(m, 'Margin'), pad = A(m, 'Padding'),
          ha = A(m, 'HorizontalAlignment'), va = A(m, 'VerticalAlignment'), op = A(m, 'Opacity');
    if (w) style += `width:${sizeCss(w)};`;
    if (h) style += `height:${sizeCss(h)};`;
    if (mw) style += `max-width:${sizeCss(mw)};`;
    if (mh) style += `max-height:${sizeCss(mh)};`;
    if (mnw) style += `min-width:${sizeCss(mnw)};`;
    if (mnh) style += `min-height:${sizeCss(mnh)};`;
    if (margin) style += `margin:${pxs(margin)};`;
    if (pad) style += `padding:${pxs(pad)};`;
    if (ha === 'Center') style += 'justify-self:center;';
    else if (ha === 'Right') style += 'justify-self:end;';
    else if (ha === 'Stretch') style += 'justify-self:stretch;';
    if (va === 'Center') style += 'align-self:center;';
    else if (va === 'Bottom') style += 'align-self:end;';
    if (op) style += `opacity:${op};`;

    const gr = A(m, 'Grid.Row') || A(m, 'Row'), gc = A(m, 'Grid.Column') || A(m, 'Column');
    if (gr != null) style += `grid-row:${parseInt(gr) + 1};`;
    if (gc != null) style += `grid-column:${parseInt(gc) + 1};`;
    if (A(m, 'RowSpan')) style += `grid-row:span ${A(m, 'RowSpan')};`;
    if (A(m, 'ColumnSpan')) style += `grid-column:span ${A(m, 'ColumnSpan')};`;

    const bg = A(m, 'Background');
    if (bg) { const c = colorOf(bg, res); if (c) style += `background:${c};`; }
    const fg = A(m, 'Foreground');
    if (fg) { const c = colorOf(fg, res); if (c) style += `color:${c};`; }
    const br = A(m, 'BorderBrush');
    if (br) {
      const c = colorOf(br, res);
      if (c) style += `border:${(A(m, 'BorderThickness') || '1').replace(/,/g, ' ')} solid ${c};`;
    }
    const cr = A(m, 'CornerRadius');
    if (cr) style += `border-radius:${cr.replace(/,/g, ' ')};`;
    let fs = A(m, 'FontSize');
    const st = A(m, 'Style') || '';
    const sm = /(SubtitleTextBlockStyle|BodyTextBlockStyle|CaptionTextBlockStyle|BaseTextBlockStyle|TitleTextBlockStyle|HeaderTextBlockStyle)/.exec(st);
    if (!fs && sm) fs = String(STYLE_FONT[sm[1]] || 15);
    if (fs) style += `font-size:${fs};`;
    const fw = A(m, 'FontWeight');
    if (fw) style += `font-weight:${fw};`;
    const ta = A(m, 'TextAlignment');
    if (ta) style += `text-align:${ta.toLowerCase()};`;
    const tw = A(m, 'TextWrapping');
    if (tw && tw !== 'NoWrap') style += 'white-space:pre-wrap;word-break:break-word;';

    if (tag === 'TextBlock') {
      let txt = A(m, 'Text') || '';
      if (!txt) {
        for (const ch of Array.from(el.children)) {
          if (ch.localName === 'TextBlock.Text') {
            for (const b of Array.from(ch.children)) {
              const p = A(attrs(b), 'Path');
              if (p) txt = `⟨${p}⟩`;
            }
          }
        }
      }
      if (!txt) {                       // Run / LineBreak
        let s = '';
        for (const ch of Array.from(el.children)) {
          if (ch.localName === 'Run') s += esc(A(attrs(ch), 'Text') || '');
          else if (ch.localName === 'LineBreak') s += '<br>';
        }
        if (s) txt = null, style += '';
        if (s) return `<div class="tb"${idattr} data-xaml="TextBlock" style="${style}">${s}</div>`;
      }
      // Foreground 线性渐变
      for (const ch of Array.from(el.children)) {
        if (ch.localName === 'TextBlock.Foreground') {
          const g = ch.children[0];
          if (g && g.localName === 'LinearGradientBrush') {
            const stops = [];
            for (const s of Array.from(g.querySelectorAll('*'))) {
              if (s.localName === 'GradientStop') {
                const c = colorOf(A(attrs(s), 'Color'), res) || '#fff';
                let o = A(attrs(s), 'Offset');
                if (!o) o = stops.length ? '1' : '0';
                stops.push([o, c]);
              }
            }
            if (stops.length) {
              const css = stops.map(([o, c]) => /^[\d.]+$/.test(o) ? `${c} ${(parseFloat(o) * 100).toFixed(0)}%` : `${c} ${o}`).join(', ');
              style += `background:linear-gradient(90deg,${css});-webkit-background-clip:text;background-clip:text;color:transparent;`;
            }
          }
        }
      }
      return `<div class="tb"${idattr} data-xaml="TextBlock" style="${style}">${esc(txt)}</div>`;
    }

    if (tag === 'Rectangle') {
      const f = A(m, 'Fill'); if (f) { const c = colorOf(f, res); if (c) style += `background:${c};`; }
      const rad = A(m, 'RadiusX'); if (rad) style += `border-radius:${rad}px;`;
      style += 'display:block;';
      return `<div${idattr} data-xaml="Rectangle" style="${style}"></div>`;
    }

    if (tag === 'FontIcon') {
      let g = A(m, 'Glyph') || '';
      return `<div${idattr} data-xaml="FontIcon" style="${style}line-height:1;">${esc(g)}</div>`;
    }

    if (tag === 'Image') {
      const src = A(m, 'Source') || '';
      style += 'object-fit:contain;';
      return `<img${idattr} data-xaml="Image" src="${esc(src)}" style="${style}">`;
    }

    if (tag === 'Button' || tag === 'HyperlinkButton') {
      let kids = '';
      for (const c of Array.from(el.children)) kids += renderEl(c, res, depth + 1);
      if (tag === 'HyperlinkButton') return `<a${idattr} data-xaml="HyperlinkButton" style="${style};color:#3BF;text-decoration:none;">${kids}</a>`;
      return `<div${idattr} data-xaml="Button" style="background:#2F2F2F;border:1px solid #555;border-radius:2px;padding:8px 14px;${style}">${kids}</div>`;
    }

    if (tag === 'TextBox' || /SearchBox$/.test(tag)) {
      const ph = A(m, 'PlaceholderText') || A(m, 'Text') || '';
      return `<div${idattr} data-xaml="${esc(tag)}" style="display:flex;align-items:center;${style}border:1px solid #8a8a8a;border-radius:4px;padding:12px 16px;"><span style="color:#9a9a9a">${esc(ph)}</span></div>`;
    }

    let kids = '';
    for (const c of Array.from(el.children)) kids += renderEl(c, res, depth + 1);
    if (style) return `<div${idattr} data-xaml="${esc(tag)}" style="${style}">${kids}</div>`;
    return kids;
  }



  // ---------------- VisualState / Storyboard ----------------
  function collectStates(doc) {
    const groups = [];
    const all = doc.getElementsByTagName('*');
    for (const el of Array.from(all)) {
      if (el.localName !== 'VisualStateGroup') continue;
      const gname = A(attrs(el), 'Name') || '';
      const states = [];
      for (const s of Array.from(el.getElementsByTagName('*'))) {
        if (s.localName === 'VisualState') states.push(A(attrs(s), 'Name'));
      }
      if (states.length) groups.push({ group: gname, states });
    }
    return groups;
  }

  function propKind(tp) {
    if (!tp) return null;
    const s = tp.replace(/[()]/g, '').toLowerCase();
    if (s.indexOf('visibility') >= 0) return 'visibility';
    if (s.indexOf('opacity') >= 0) return 'opacity';
    if (s.indexOf('foreground') >= 0) return 'color';
    if (s.indexOf('background') >= 0) return 'background';
    if (s.indexOf('fill') >= 0) return 'background';
    if (s.indexOf('borderbrush') >= 0 || s.indexOf('stroke') >= 0) return 'borderColor';
    if (s.indexOf('width') >= 0) return 'width';
    if (s.indexOf('height') >= 0) return 'height';
    if (s.indexOf('margin') >= 0) return 'margin';
    if (s.indexOf('glyph') >= 0) return 'text';
    if (s.indexOf('scalex') >= 0) return 'scaleX';
    if (s.indexOf('scaley') >= 0) return 'scaleY';
    if (s.indexOf('translatey') >= 0 || s.indexOf('translatetransfom.y') >= 0) return 'translateY';
    if (s.indexOf('translatex') >= 0) return 'translateX';
    if (s.indexOf('cornerradius') >= 0) return 'borderRadius';
    if (s.indexOf('hittestvisible') >= 0) return 'pointerEvents';
    if (s.indexOf('horizontalalignment') >= 0) return 'justifySelf';
    if (s.indexOf('textalignment') >= 0) return 'textAlign';
    if (s.indexOf('verticalalignment') >= 0) return 'alignSelf';
    return null;
  }

  function setCss(el, kind, value, res) {
    if (!kind || !el) return;
    switch (kind) {
      case 'visibility':
        if (String(value).toLowerCase() === 'collapsed') el.style.display = 'none';
        else el.style.display = '';
        break;
      case 'opacity': el.style.opacity = value; break;
      case 'color': el.style.color = colorOf(value, res) || value; break;
      case 'background': el.style.background = colorOf(value, res) || value; break;
      case 'borderColor': el.style.borderColor = colorOf(value, res) || value; break;
      case 'width': el.style.width = /^\d/.test(value) ? value + 'px' : value; break;
      case 'height': el.style.height = /^\d/.test(value) ? value + 'px' : value; break;
      case 'margin': el.style.margin = pxs(value); break;
      case 'borderRadius': el.style.borderRadius = value; break;
      case 'text': el.textContent = value; break;
      case 'pointerEvents': el.style.pointerEvents = (String(value).toLowerCase() === 'false') ? 'none' : ''; break;
      case 'justifySelf': el.style.justifySelf = String(value).toLowerCase(); break;
      case 'alignSelf': el.style.alignSelf = String(value).toLowerCase(); break;
      case 'textAlign': el.style.textAlign = String(value).toLowerCase(); break;
      case 'scaleX': el.style.transform = 'scaleX(' + value + ')'; break;
      case 'scaleY': el.style.transform = 'scaleY(' + value + ')'; break;
      case 'translateY': el.style.transform = 'translateY(' + value + 'px)'; break;
      case 'translateX': el.style.transform = 'translateX(' + value + 'px)'; break;
    }
  }

  function secs(t) {  // "0:0:0.2" / "00:00:00.200" → 秒
    if (!t) return 0;
    const parts = String(t).split(':').map(parseFloat);
    if (parts.length === 3) return parts[0] * 3600 + parts[1] * 60 + parts[2];
    if (parts.length === 2) return parts[0] * 60 + parts[1];
    return parts[0] || 0;
  }

  function kfValue(kf) { return A(attrs(kf), 'Value'); }

  function applyState(container, stateName) {
    const st = container.__wpui; if (!st) return false;
    let vs = null;
    for (const el of Array.from(st.doc.getElementsByTagName('*'))) {
      if (el.localName === 'VisualState' && A(attrs(el), 'Name') === stateName) { vs = el; break; }
    }
    if (!vs) return false;
    const res = st.resources;

    // VisualState.Setters: <Setter Target="Name.Visibility" Value="Collapsed" />
    for (const el of Array.from(vs.getElementsByTagName('*'))) {
      if (el.localName !== 'Setter') continue;
      const m = attrs(el);
      const tgt = A(m, 'Target') || '';
      const dot = tgt.lastIndexOf('.');
      const nm = tgt.slice(0, dot), prop = tgt.slice(dot + 1);
      const t = container.querySelector('#' + CSS.escape(nm));
      const k = propKind(prop);
      if (t && k) setCss(t, k, A(m, 'Value'), res);
    }

    // Storyboard 动画（含 KeyFrames）
    for (const el of Array.from(vs.getElementsByTagName('*'))) {
      const ln = el.localName;
      const m = attrs(el);
      if (ln === 'ObjectAnimationUsingKeyFrames' || ln === 'DoubleAnimationUsingKeyFrames' || ln.indexOf('KeyFrames') > 0) {
        const tname = A(m, 'TargetName'), tprop = A(m, 'TargetProperty');
        if (!tname || !tprop) continue;
        const t = container.querySelector('#' + CSS.escape(tname)) || document.getElementById(tname);
        if (!t) continue;
        const k = propKind(tprop);
        if (!k) continue;
        for (const kf of Array.from(el.getElementsByTagName('*'))) {
          if (!kf.localName.endsWith('KeyFrame')) continue;
          const v = kfValue(kf);
          if (v != null) setCss(t, k, v, res);
        }
      } else if (ln === 'DoubleAnimation') {
        const tname = A(m, 'TargetName'), tprop = A(m, 'TargetProperty');
        if (!tname) continue;
        const t = container.querySelector('#' + CSS.escape(tname)) || document.getElementById(tname);
        if (!t) continue;
        const k = propKind(tprop); if (!k) continue;
        const to = A(m, 'To'), from = A(m, 'From');
        if (to == null) continue;
        if (k === 'opacity') {
          const dur = Math.max(1, secs(A(m, 'Duration')) * 1000);
          try { t.animate([{ opacity: from != null ? from : getComputedStyle(t).opacity }, { opacity: to }], { duration: dur, fill: 'forwards' }); } catch (e) {}
        } else setCss(t, k, to, res);
      }
    }
    st.lastState = stateName;
    return true;
  }

  function render(container, xamlText) {
    const doc = new DOMParser().parseFromString(xamlText, 'application/xml');
    if (doc.querySelector('parsererror')) {
      container.innerHTML = '<pre style="color:#f66">XML parse error</pre>';
      return;
    }
    const root = doc.documentElement;
    const res = collectResources(root);
    container.innerHTML = renderEl(root, res, 0);
    container.__wpui = { rootEl: root, doc: doc, resources: res, states: collectStates(doc) };
  }

  // <wp-page src="xxx.xaml"></wp-page>
  class WpPage extends HTMLElement {
    connectedCallback() {
      const src = this.getAttribute('src');
      if (!src) return;
      fetch(src).then(r => r.text()).then(t => render(this, t))
        .catch(e => { this.innerHTML = '<pre style="color:#f66">' + esc(e) + '</pre>'; });
    }
  }
  if (global.customElements) customElements.define('wp-page', WpPage);

  global.WPUI = { render, collectResources, renderEl, applyState, collectStates };
})(window);
