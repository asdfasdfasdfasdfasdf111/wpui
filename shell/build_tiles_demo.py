#!/usr/bin/env python3
"""交互版磁贴 Demo：原装布局（LayoutModification.xml）+ 真 tile logo，可点按/翻牌/进应用。"""
import json, os
from build_start import META, tiles

HERE = os.path.dirname(os.path.abspath(__file__))

ALT = {  # 反面内容（live tile）
 (2,0): '27° 晴',
 (4,2): '12月17日',
 (2,2): '3 封未读',
}

data = []
for col, row, w, h in tiles():
    nm, gl, color, img = META[(col, row)]
    data.append(dict(col=col, row=row, w=w, h=h, name=nm, glyph=gl, color=color,
                     img=('../tiles/' + img) if img else None, alt=ALT.get((col, row))))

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
  box-shadow:0 24px 80px rgba(0,0,0,.7)}
#phone.light{background:#fff;color:rgba(0,0,0,.87)}
.screen{position:absolute;inset:0;display:flex;flex-direction:column;transition:transform .28s cubic-bezier(.1,.9,.2,1),opacity .28s}
.screen.out{transform:translateX(-12%);opacity:0;pointer-events:none}
/* ---- 状态栏 + 标题 ---- */
.status{display:flex;justify-content:space-between;align-items:center;height:30px;padding:6px 12px 0;font-size:11.5px;color:#fff}
#phone.light .status{color:rgba(0,0,0,.87)}
.hdr{display:flex;align-items:center;gap:14px;padding:6px 14px 8px;font-size:21px;color:#fff}
#phone.light .hdr{color:rgba(0,0,0,.87)}
.hdr .ham{font-family:'Segoe MDL2 Assets';font-size:18px;cursor:pointer}
.hdr .sp{flex:1}
.hdr .sr{font-family:'Segoe MDL2 Assets';font-size:16px;cursor:pointer}
/* ---- 网格 ---- */
.scroll{flex:1;overflow-y:auto;overscroll-behavior:contain;-webkit-overflow-scrolling:touch}
.grid{display:grid;grid-template-columns:repeat(6,81px);grid-auto-rows:81px;gap:6px;padding:0 12px 16px}
.t{position:relative;overflow:hidden;cursor:pointer;transform-origin:center;transition:transform .1s,filter .1s}
.t:active,.t.down{transform:scale(.94);filter:brightness(1.25)}
.t .faces{position:absolute;inset:0;transform-style:preserve-3d;transition:transform .55s cubic-bezier(.2,.8,.2,1)}
.t.flip .faces{transform:rotateY(180deg)}
.face{position:absolute;inset:0;backface-visibility:hidden;-webkit-backface-visibility:hidden}
.face.b{transform:rotateY(180deg)}
.face img{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:46%;max-height:60%}
.face .gl{position:absolute;left:8px;top:7px;font-family:'Segoe MDL2 Assets';font-size:26px;line-height:1;color:#fff}
.face .nm{position:absolute;left:7px;bottom:5px;font-size:11.5px;color:#fff}
.face.b .big{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);font-size:20px;color:#fff;white-space:nowrap}
.face.b .nm2{position:absolute;left:7px;bottom:5px;font-size:11px;color:rgba(255,255,255,.8)}
.badge{position:absolute;right:6px;top:6px;background:#fff;color:#000;border-radius:50%;width:17px;height:17px;
  font-size:10px;font-weight:600;display:flex;align-items:center;justify-content:center}
/* ---- 应用占位页 ---- */
#app{background:#000;color:#fff}
#app .bar{display:flex;align-items:center;gap:12px;padding:30px 16px 10px;font-size:17px}
#app .back{font-family:'Segoe MDL2 Assets';font-size:16px;cursor:pointer;padding:8px 10px 8px 0}
#app .body{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:18px;text-align:center;padding:0 40px}
#app .icon{width:96px;height:96px;border-radius:4px;display:flex;align-items:center;justify-content:center;font-size:52px;color:#fff}
#app .icon img{width:60%;max-height:60%}
#app .nm{font-size:26px}
#app .hint{font-size:12.5px;color:#8b8b96;line-height:1.7}
#toast{position:absolute;left:50%;bottom:40px;transform:translateX(-50%);background:rgba(40,40,46,.95);
  color:#e6e6ee;font-size:12.5px;padding:9px 14px;border-radius:6px;opacity:0;transition:opacity .2s;pointer-events:none}
#toast.on{opacity:1}
</style></head><body>
<div id="stage"><div id="phone">
  <!-- 开始屏幕 -->
  <div class="screen" id="start">
    <div class="status"><span id="clock">22:46</span><span id="right">LTE ▮▮▮ 82%</span></div>
    <div class="hdr"><span class="ham" id="ham">&#xE700;</span><span>开始</span><span class="sp"></span><span class="sr" id="srch">&#xE721;</span></div>
    <div class="scroll"><div class="grid" id="grid"></div></div>
  </div>
  <!-- 应用占位 -->
  <div class="screen out" id="app">
    <div class="bar"><span class="back" id="back">&#xE72B;</span><span id="appName"></span></div>
    <div class="body">
      <div class="icon" id="appIcon"></div>
      <div class="nm" id="appTitle"></div>
      <div class="hint">这是磁贴 Demo 的占位页<br>（真页面可以用 wpui.js 渲染 xaml-all 里的 388 个 XAML）</div>
    </div>
  </div>
  <div id="toast"></div>
</div></div>
<script>
const TILES = __DATA__;
const phone = document.getElementById('phone');
const grid = document.getElementById('grid');

/* 自适应缩放 */
function fit(){
  const s = Math.min(innerWidth/540, innerHeight/960, 1.15);
  phone.style.transform = 'scale(' + s + ')';
  phone.style.marginLeft = ((s-1)*540/2) + 'px';
  phone.style.marginTop  = ((s-1)*960/2) + 'px';
}
addEventListener('resize', fit); fit();

/* 生成磁贴 */
TILES.forEach((t, i) => {
  const el = document.createElement('div');
  el.className = 't' + (t.alt ? ' card' : '');
  el.style.cssText = `grid-column:${t.col+1}/span ${t.w};grid-row:${t.row+1}/span ${t.h};background:${t.color}`;
  const main = t.img ? `<img src="${t.img}" alt="">` : `<span class="gl">${t.glyph}</span>`;
  el.innerHTML = `<div class="faces">
      <div class="face f">${main}<span class="nm">${t.name}</span>${t.name==='消息'?'<span class="badge">3</span>':''}</div>
      ${t.alt ? `<div class="face b"><span class="big">${t.alt}</span><span class="nm2">${t.name}</span></div>` : '<div class="face b"></div>'}
    </div>`;
  el.addEventListener('pointerdown', () => el.classList.add('down'));
  el.addEventListener('pointerup',   () => el.classList.remove('down'));
  el.addEventListener('pointercancel', () => el.classList.remove('down'));
  el.addEventListener('click', () => openApp(t));
  grid.appendChild(el);
});

/* live tile 翻牌：每 4.5 秒翻一次 */
setInterval(() => {
  document.querySelectorAll('.t.card').forEach(el => el.classList.toggle('flip'));
}, 4500);

/* 时钟 */
function tick(){
  const d = new Date();
  document.getElementById('clock').textContent =
     String(d.getHours()).padStart(2,'0') + ':' + String(d.getMinutes()).padStart(2,'0');
}
tick(); setInterval(tick, 1000);

/* 应用开合 */
const startScreen = document.getElementById('start'), appScreen = document.getElementById('app');
function openApp(t){
  document.getElementById('appName').textContent = t.name;
  document.getElementById('appTitle').textContent = t.name;
  const ic = document.getElementById('appIcon');
  ic.style.background = t.color;
  ic.innerHTML = t.img ? `<img src="${t.img}" alt="">` : `<span style="font-family:'Segoe MDL2 Assets'">${t.glyph}</span>`;
  startScreen.classList.add('out');
  appScreen.classList.remove('out');
}
function goBack(){ appScreen.classList.add('out'); startScreen.classList.remove('out'); }
document.getElementById('back').addEventListener('click', goBack);
addEventListener('keydown', e => { if (e.key === 'Escape') goBack(); });

/* 汉堡：切浅色主题；搜索：提示 */
document.getElementById('ham').addEventListener('click', () => {
  phone.classList.toggle('light');
  toast(phone.classList.contains('light') ? '浅色主题（PhoneBackgroundColor #FFFFFFFF）' : '深色主题');
});
document.getElementById('srch').addEventListener('click', () => toast('搜索（Demo 未接）'));
let tmr;
function toast(msg){
  const el = document.getElementById('toast');
  el.textContent = msg; el.classList.add('on');
  clearTimeout(tmr); tmr = setTimeout(() => el.classList.remove('on'), 1800);
}
</script></body></html>'''

out = HTML.replace('__DATA__', json.dumps(data, ensure_ascii=False))
open(os.path.join(HERE, 'tiles-demo.html'), 'w', encoding='utf-8').write(out)
print('tiles-demo.html', len(out))
