#!/usr/bin/env python3
"""XAML page -> PNG screenshot.

Pipeline (all from reversed data, nothing hand-authored):
  原版 XAML (from the XBF in the image / xaml-all/)
    -> native/xaml_scene.py   (Style/ControlTemplate/TemplateBinding/Grid/VisualState/$ text -> ops)
    -> native/wpui            (SDL2 renderer, ops mode)
    -> <out>.png

Usage:
  python3 native/xaml_shot.py <page.xaml> <out.png> [--state Group=State] [--t 0.3]
"""
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    args = sys.argv[1:]
    if len(args) < 2:
        print(__doc__)
        return 2
    src, out = args[0], args[1]
    extra = []
    if '--state' in args:
        i = args.index('--state'); extra += ['--state', args[i + 1]]
    if '--t' in args:
        i = args.index('--t'); extra += ['--t', args[i + 1]]
    tmp = tempfile.mkdtemp(prefix='wpui_shot_')
    scene = os.path.join(tmp, 'scene.json')
    bmp = os.path.join(tmp, 'shot.bmp')
    subprocess.run([sys.executable, os.path.join(HERE, 'xaml_scene.py'), src, scene] + extra, check=True)
    exe = os.path.join(HERE, 'wpui')
    env = dict(os.environ, SDL_VIDEODRIVER='dummy')
    subprocess.run([exe, scene, bmp,
                    os.path.join(ROOT, 'fonts', 'msyh.ttc'),
                    os.path.join(ROOT, 'fonts', 'segmdl2.ttf')], check=True, env=env)
    from PIL import Image
    Image.open(bmp).save(out)
    n = len(json.load(open(scene, encoding='utf-8')).get('ops') or [])
    print('saved', out, '(%d ops)' % n)
    return 0


if __name__ == '__main__':
    sys.exit(main())
