#!/usr/bin/env python3
"""交互版磁贴 Demo：原装布局 + 真 tile logo + 点磁贴进真实 XAML 页面（wpui.js 渲染）"""
import json, os
from build_start import META, tiles

HERE = os.path.dirname(os.path.abspath(__file__))

ALT = {(2,0): '27° 晴', (4,2): '12月17日', (2,2): '3 封未读'}
PKG = {'消息': 'Messaging', '照片': 'Photos', '邮件': 'Outlook', '日历': 'Outlook',
       'Edge': 'Edge', '音乐': 'Music', 'Xbox': 'XboxIdp', 'Cortana': 'Cortana'}
PREF = {'Music': 'MediaTransportControls.xaml', 'Video': 'Pages/TvDetailsPage.xaml',
        'Outlook': 'wordxaml/view/controls/findbar.xaml', 'Messaging': 'SkypeApp/Controls/Setup.xaml',
        'Edge': 'Settings.xaml', 'Feedback': 'UIF/Views/StartUpPage.xaml',
        'Cortana': 'Views/ReactiveCat1Control.xaml', 'XboxIdp': 'Pages/CreateAccountView.xaml'}

data = []
for col, row, w, h in tiles():
    nm, gl, color, img = META[(col, row)]
    data.append(dict(col=col, row=row, w=w, h=h, name=nm, glyph=gl, color=color,
                     img=('../tiles/' + img) if img else None,
                     alt=ALT.get((col, row)), pkg=PKG.get(nm)))

HTML = r'''<!doctype html><html lang="zh"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>WP10M 磁贴 Demo</title>
<style>
@font-face{font-family:'Segoe MDL2 Assets';src:url(../fonts/segmdl2.ttf)}
@font-face{font-family:'Segoe UI';src:url(../fonts/segoeui.ttf)}
*{box-sizing:border-box;margin:0;padding:0;-webkit-tap-highlight-color:transparent}
html,body{height:100%;background:#0c0c0f;overflow:hidden;font-family:'Segoe UI','PingFang SC',sans-serif}
#stage{position:fixed;inset:0;display:flex;align-items:center;justify-content:center}
#phone{position:relative;width:540px;height:960px;transform-origin:center center;background:#000;overflow:hidden;
  box-shadow:0 24px 80px rgba(0,0,0,.7);color:#fff}
#phone.light{background:#fff;color:rgba(0,0,0,.87)}
.status{display:flex;justify-content:space-between;align-items:center;height:30px;padding:6px 12px 0;font-size:11.5px}
.hdr{display:flex;align-items:center;gap:14px;padding:6px 14px 8px;font-size:21px}
.hdr .ham{font-family:'Segoe MDL2 Assets';font-size:18px;cursor:pointer}
.hdr .sp{flex:1}
.hdr .sr{font-family:'Segoe MDL2 Assets';font-size:16px;cursor:pointer}
#start{position:absolute;inset:0;display:flex;flex-direction:column}
.scroll{flex:1;overflow-y:auto;overscroll-behavior:contain}
.grid{display:grid;grid-template-columns:repeat(6,81px);grid-auto-rows:81px;gap:6px;padding:0 12px 16px}
.t{position:relative;overflow:hidden;cursor:pointer;transition:transform .1s,filter .1s}
.t:active,.t.down{transform:scale(.94);filter:brightness(1.2)}
.t .faces{position:absolute;inset:0;transform-style:preserve-3d;transition:transform .55s cubic-bezier(.2,.8,.2,1)}
.t.flip .faces{transform:rotateY(180deg)}
.face{position:absolute;inset:0;backface-visibility:hidden;-webkit-backface-visibility:hidden}
.face.b{transform:rotateY(180deg)}
.face img{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:62%;height:auto;max-height:74%;object-fit:contain}
.face .gl{position:absolute;left:8px;top:7px;font-family:'Segoe MDL2 Assets';font-size:26px;line-height:1;color:#fff}
.face .nm{position:absolute;left:7px;bottom:5px;font-size:11.5px;color:#fff}
.face.b .big{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);font-size:20px;color:#fff;white-space:nowrap}
.face.b .nm2{position:absolute;left:7px;bottom:5px;font-size:11px;color:rgba(255,255,255,.8)}
.badge{position:absolute;right:6px;top:6px;background:#fff;color:#000;border-radius:50%;width:17px;height:17px;
  font-size:10px;font-weight:600;display:flex;align-items:center;justify-content:center}
/* ---- 应用页 ---- */
#app{position:absolute;inset:0;display:none;flex-direction:column;background:#000;color:#fff;will-change:transform}
#app.light{background:#fff;color:rgba(0,0,0,.87)}
#app.light .chip{border-color:#c9c9d2;color:#333}
#app.light .chip.on{background:#0078d7;border-color:#0078d7;color:#fff}
#app.light .pcount{color:#777}
#app .bar{display:flex;align-items:center;gap:10px;padding:26px 14px 8px;font-size:16px}
#app .back{font-family:'Segoe MDL2 Assets';font-size:16px;cursor:pointer;padding:6px 8px 6px 0}
#app .sp{flex:1}
#app .pcount{font-size:11px;color:#8b8b96}
.chips{display:flex;gap:6px;overflow-x:auto;padding:2px 14px 8px;flex:none}
.chip{flex:none;font-size:11.5px;padding:4px 9px;border:1px solid #3a3a44;border-radius:12px;color:#bdbdc8;cursor:pointer;white-space:nowrap}
.chip.on{background:#0078d7;border-color:#0078d7;color:#fff}
#xamlHost{flex:1;overflow:auto;padding:4px 14px 20px}
#ph{flex:1;display:none;flex-direction:column;align-items:center;justify-content:center;gap:16px;padding:0 40px;text-align:center}
#ph .ic{width:96px;height:96px;border-radius:4px;display:flex;align-items:center;justify-content:center;font-size:52px;color:#fff}
#ph .ic img{width:60%;height:auto;object-fit:contain}
#ph .nm{font-size:26px}
#ph .hint{font-size:12.5px;color:#8b8b96;line-height:1.7}
#toast{position:absolute;left:50%;bottom:40px;transform:translateX(-50%);background:rgba(40,40,46,.95);
  color:#e6e6ee;font-size:12.5px;padding:9px 14px;border-radius:6px;opacity:0;transition:opacity .2s;pointer-events:none}
#toast.on{opacity:1}
</style></head><body>
<div id="stage"><div id="phone">
  <div id="start">
    <div class="status"><span id="clock">22:46</span><span>LTE ▮▮▮ 82%</span></div>
    <div class="hdr"><span class="ham" id="ham">&#xE700;</span><span>开始</span><span class="sp"></span><span class="sr" id="srch">&#xE721;</span></div>
    <div class="scroll"><div class="grid" id="grid"></div></div>
  </div>
  <div id="app">
    <div class="bar"><span class="back" id="back">&#xE72B;</span><span id="appName"></span><span class="sp"></span><span class="pcount" id="pcount"></span></div>
    <div class="chips" id="chips"></div>
    <div id="xamlHost"></div>
    <div id="ph"><div class="ic" id="phIcon"></div><div class="nm" id="phName"></div>
      <div class="hint" id="phHint">这个应用在镜像里没有解出 XAML 页面<br>（只有 8 个包有：音乐/视频/照片/Outlook/消息/Edge/反馈/Cortana）</div></div>
  </div>
  <div id="toast"></div>
</div></div>
<script src="../render/wpui.js"></script>
<script src="../xaml-bundle.js"></script>
<script>
const TILES = __DATA__;
const PREF = __PREF__;
const phone = document.getElementById('phone');
const grid = document.getElementById('grid');
const startEl = document.getElementById('start'), appEl = document.getElementById('app');
let SCALE = 1;

function fit(){
  SCALE = Math.min(innerWidth/540, innerHeight/960, 1.15);
  phone.style.transform = 'scale(' + SCALE + ')';
  phone.style.marginLeft = ((SCALE-1)*540/2) + 'px';
  phone.style.marginTop  = ((SCALE-1)*960/2) + 'px';
}
addEventListener('resize', fit); fit();

const tileEls = [];
TILES.forEach(t => {
  const el = document.createElement('div');
  el.className = 't';
  el.style.cssText = `grid-column:${t.col+1}/span ${t.w};grid-row:${t.row+1}/span ${t.h};background:${t.color}`;
  const main = t.img ? `<img src="${t.img}" alt="">` : `<span class="gl">${t.glyph}</span>`;
  el.innerHTML = `<div class="faces">
      <div class="face f">${main}<span class="nm">${t.name}</span>${t.name==='消息'?'<span class="badge">3</span>':''}</div>
      ${t.alt ? `<div class="face b"><span class="big">${t.alt}</span><span class="nm2">${t.name}</span></div>` : '<div class="face b"></div>'}
    </div>`;
  el.addEventListener('pointerdown', () => el.classList.add('down'));
  el.addEventListener('pointerup',   () => el.classList.remove('down'));
  el.addEventListener('pointercancel', () => el.classList.remove('down'));
  el.addEventListener('click', () => openTile(t, el));
  grid.appendChild(el); tileEls.push(el);
});
setInterval(() => document.querySelectorAll('.t.card, .t').forEach(el => {
  if (el.querySelector('.face.b .big')) el.classList.toggle('flip');
}), 4500);

function tick(){
  const d = new Date();
  document.getElementById('clock').textContent = String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0');
}
tick(); setInterval(tick, 1000);

/* ---- 打开磁贴 ---- */
let curPkg = null;
const LIGHT_APPS = {Outlook:1};
function openTile(t, el){
  document.getElementById('appName').textContent = t.name;
  appEl.classList.toggle('light', !!(t.pkg && LIGHT_APPS[t.pkg]));
  const b = t.pkg && window.WPUI_BUNDLE ? WPUI_BUNDLE[t.pkg] : null;
  const chips = document.getElementById('chips'), host = document.getElementById('xamlHost'), ph = document.getElementById('ph');
  if (b){
    curPkg = t.pkg;
    chips.style.display = 'flex'; host.style.display = 'block'; ph.style.display = 'none';
    document.getElementById('pcount').textContent = b.pages.length + ' 页';
    chips.innerHTML = '';
    const pref = PREF[t.pkg];
    let sel = 0;
    b.pages.forEach((p, i) => {
      const c = document.createElement('span');
      c.className = 'chip'; c.textContent = p[0].split('/').pop().replace('.xaml','');
      c.title = p[0];
      if (p[0] === pref) sel = i;
      c.onclick = () => { [...chips.children].forEach(x => x.classList.remove('on')); c.classList.add('on'); showPage(b, i); };
      chips.appendChild(c);
    });
    if (!pref) sel = 0;
    chips.children[sel].classList.add('on');
    showPage(b, sel);
  } else {
    curPkg = null;
    chips.style.display = 'none'; host.style.display = 'none'; ph.style.display = 'flex';
    const ic = document.getElementById('phIcon'); ic.style.background = t.color;
    ic.innerHTML = t.img ? `<img src="${t.img}">` : `<span style="font-family:'Segoe MDL2 Assets'">${t.glyph}</span>`;
    document.getElementById('phName').textContent = t.name;
    document.getElementById('pcount').textContent = '';
  }
  showApp(el);
}
function showPage(b, i){
  const host = document.getElementById('xamlHost');
  host.innerHTML = '';
  try { WPUI.render(host, b.pages[i][1]); } catch(e){ host.textContent = 'render error: ' + e; }
}
/* 从磁贴处放大展开（WP 的 turnstile 感） */
function showApp(el){
  appEl.style.display = 'flex';
  const pr = phone.getBoundingClientRect(), r = el.getBoundingClientRect();
  const x = (r.left - pr.left)/SCALE, y = (r.top - pr.top)/SCALE, w = r.width/SCALE, h = r.height/SCALE;
  appEl.style.transformOrigin = '0 0';
  appEl.animate([
    { transform:`translate(${x}px,${y}px) scale(${w/540},${h/960})`, opacity:.35 },
    { transform:'translate(0,0) scale(1,1)', opacity:1 }
  ], { duration: 300, easing:'cubic-bezier(.2,.8,.2,1)' })
    .onfinish = () => { appEl.style.transformOrigin = ''; };
}
function closeApp(){
  const a = appEl.animate([{opacity:1},{opacity:0}], {duration:150});
  a.onfinish = () => { appEl.style.display = 'none'; appEl.style.opacity = 1; };
}
document.getElementById('back').addEventListener('click', closeApp);
addEventListener('keydown', e => { if (e.key === 'Escape') closeApp(); });

document.getElementById('ham').addEventListener('click', () => {
  phone.classList.toggle('light');
  toast(phone.classList.contains('light') ? '浅色主题（PhoneBackgroundColor #FFFFFFFF）' : '深色主题');
});
document.getElementById('srch').addEventListener('click', () => toast('搜索（Demo 未接）'));
let tmr;
function toast(msg){ const el=document.getElementById('toast'); el.textContent=msg; el.classList.add('on');
  clearTimeout(tmr); tmr=setTimeout(()=>el.classList.remove('on'),1800); }
</script></body></html>'''

out = HTML.replace('__DATA__', json.dumps(data, ensure_ascii=False)).replace('__PREF__', json.dumps(PREF, ensure_ascii=False))
open(os.path.join(HERE, 'tiles-demo.html'), 'w', encoding='utf-8').write(out)
print('tiles-demo.html', len(out))
