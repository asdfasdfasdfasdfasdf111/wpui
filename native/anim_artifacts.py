#!/usr/bin/env python3
"""渲 layer 入场/退场 动画的 GIF + 关键帧条带（用 headless 逐帧渲染）。

入场：`WPUI_T=<秒>`，参数来自 native/scene_anim.json 的 anim（ANIMATIONS.json n273..n277 + n267）。
退场：`WPUI_OUT=<秒>`（n254/n256 + n279..n283）。
用法：python3 native/anim_artifacts.py
产物：native/wpui_anim_turnstile.gif / wpui_anim_turnstile_strip.png / wpui_anim_layerout.gif
"""
import os, subprocess, sys, tempfile
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BIN = os.path.join(HERE, 'wpui')
SCENE = os.path.join(HERE, 'scene_anim.json')
FONT = os.path.join(ROOT, 'fonts', 'msyh.ttc')
ICON = os.path.join(ROOT, 'fonts', 'segmdl2.ttf')

def frame(env_key, t, out):
    env = dict(os.environ, SDL_VIDEODRIVER='dummy', **{env_key: '%g' % t})
    subprocess.run([BIN, SCENE, out, FONT, ICON], env=env,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    return Image.open(out).convert('RGB')

def make(env_key, frames, gif, strip_times, strip):
    ims, td = [], tempfile.mkdtemp()
    for i, t in enumerate(frames):
        ims.append(frame(env_key, t, os.path.join(td, 'f%03d.bmp' % i)))
    ims[0].save(gif, save_all=True, append_images=ims[1:], duration=33, loop=0, optimize=True)
    keys = [frame(env_key, t, os.path.join(td, 'k%03d.bmp' % i)) for i, t in enumerate(strip_times)]
    w, h = 216, 384
    out = Image.new('RGB', (w * len(keys), h))
    for i, im in enumerate(keys):
        out.paste(im.resize((w, h)), (w * i, 0))
    out.save(strip)
    print(gif, len(ims), 'frames;', strip, len(keys), 'keys')

if __name__ == '__main__':
    # 入场：0 -> 0.033*11 + 0.35 = 0.713 s
    in_t = [round(0.02 + i * 0.03, 3) for i in range(24)]
    make('WPUI_T', in_t, os.path.join(HERE, 'wpui_anim_turnstile.gif'),
         [0.03, 0.10, 0.20, 0.30, 0.45, 0.80], os.path.join(HERE, 'wpui_anim_turnstile_strip.png'))
    # 退场：0 -> 0.033*11 + 0.128 = 0.491 s
    out_t = [round(0.01 + i * 0.02, 3) for i in range(20)]
    make('WPUI_OUT', out_t, os.path.join(HERE, 'wpui_anim_layerout.gif'),
         [0.02, 0.06, 0.12, 0.20, 0.40], os.path.join(HERE, 'wpui_anim_layerout_strip.png'))
