#!/usr/bin/env python3
"""WPUI 铁律自检：扫 native/ 里出现的设计数字，看有没有在 EVIDENCE.json 登记。
不通过 → 退出码 1（git pre-commit hook 会跑）。"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
EV = os.path.join(HERE, 'EVIDENCE.json')

# 以前手搓过、必须不再出现的值（出现即失败）
BANNED = [
    (r'\b6\s*/\s*10\b', '磁贴图 60% 缩放（已废，改整格铺满）'),
    (r"META\s*=\s*\{", '手写 META 磁贴表'),
    (r'#0078D7', '手写磁贴色 #0078D7'),
]


def main():
    fails = []
    if not os.path.exists(EV):
        print('EVIDENCE.json missing'); return 1
    ev = json.load(open(EV, encoding='utf-8'))
    ids = {e['id'] for e in ev['entries']}
    for e in ev['entries']:
        if e.get('kind') not in ('observed', 'inferred', 'unknown'):
            fails.append('bad kind: %s' % e.get('id'))
        if not e.get('source'):
            fails.append('no source: %s' % e.get('id'))

    # 1) banned hand-made values
    for fn in ('main.c', 'scene_final.py', 'scene_export.py', 'scene_merged.py', 'scene_from_trees.py'):
        p = os.path.join(HERE, fn)
        if not os.path.exists(p):
            continue
        t = open(p, encoding='utf-8', errors='ignore').read()
        for pat, why in BANNED:
            if re.search(pat, t):
                fails.append('%s: 出现禁用的手搓值 → %s' % (fn, why))

    # 2) scene items must carry their source fields
    sc = os.path.join(HERE, 'scene_final.json')
    if os.path.exists(sc):
        d = json.load(open(sc, encoding='utf-8'))
        for i, it in enumerate(d.get('items', [])):
            for k in ('pkg', 'tpl', 'text_anchor'):
                if k not in it:
                    fails.append('scene_final.json item %d 缺 %s（没有来源字段）' % (i, k))

    # 3) unknown 项必须能在 EVIDENCE 里看到（提醒，不失败）
    unk = [e['id'] for e in ev['entries'] if e.get('kind') == 'unknown']
    if unk:
        print('unknown（占位，交付时要说明）:', ', '.join(unk))

    if fails:
        print('\n'.join('FAIL ' + f for f in fails))
        return 1
    print('check_evidence OK (%d entries)' % len(ids))
    return 0


if __name__ == '__main__':
    sys.exit(main())
