#!/usr/bin/env python3
"""XAML state animation -> GIF.

Renders one VisualState's storyboard at N sample times through xaml_scene.py
(--state/--t) + native/wpui, and assembles the frames into a GIF.

Usage:
  python3 native/xaml_frames.py <page.xaml> <Group=State> <out.gif> [--frames 16] [--dur 0.4]
"""
import os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def main():
    a = sys.argv[1:]
    if len(a) < 3:
        print(__doc__); return 2
    src, state, out = a[0], a[1], a[2]
    nframes = int(a[a.index('--frames') + 1]) if '--frames' in a else 16
    dur = float(a[a.index('--dur') + 1]) if '--dur' in a else 0.4
    tmp = tempfile.mkdtemp(prefix='wpui_frames_')
    frames = []
    for i in range(nframes):
        t = dur * i / max(1, nframes - 1)
        scene = os.path.join(tmp, 's%02d.json' % i)
        bmp = os.path.join(tmp, 'f%02d.bmp' % i)
        subprocess.run([sys.executable, os.path.join(HERE, 'xaml_scene.py'), src, scene,
                        '--state', state, '--t', str(t)], check=True, capture_output=True)
        env = dict(os.environ, SDL_VIDEODRIVER='dummy')
        subprocess.run([os.path.join(HERE, 'wpui'), scene, bmp,
                        os.path.join(ROOT, 'fonts', 'msyh.ttc'),
                        os.path.join(ROOT, 'fonts', 'segmdl2.ttf')],
                       check=True, capture_output=True, env=env)
        frames.append(bmp)
    from PIL import Image
    ims = [Image.open(f).convert('RGB').resize((270, 480)) for f in frames]
    ims[0].save(out, save_all=True, append_images=ims[1:], duration=int(1000 * dur / nframes), loop=0)
    print('saved', out, '(%d frames over %.2fs)' % (nframes, dur))
    return 0


if __name__ == '__main__':
    sys.exit(main())
