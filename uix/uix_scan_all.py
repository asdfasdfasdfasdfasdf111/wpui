#!/usr/bin/env python3
"""uix_scan_all.py — 全量 UIB 对象区(opcode) 反汇编统计 + 资源名映射。

数据来源:
  sysui/inventory.json  (708 个 UIB blob 的索引; 264 个「可读」= 216 savedPath + 48 existingPath)

对每个可读 blob:
  * 用 uix_disasm.disasm(data, objectStart, objectEnd) 线性走完对象区
  * 统计: 指令数 / opcode 直方图 / 跳转目标(42..48,56)是否都落在对象区内、
    且是否落在「指令起始偏移」上(对象区偏移是相对 objectStart 的)
  * 失败: 没走到 objectEnd、撞到 BAD-OPCODE / UNKNOWN-LEN(例如 op5 变长)

另外做一件事(可选, 需要 /Volumes/MainOS 挂载):
  给 PE 的 .rsrc 资源目录建 (name -> data file offset) 表, 与 inventory 的 blob offset
  做精确相等匹配 => 每个 blob 的 .uix 资源名。**不靠出现顺序**, 靠资源数据区的文件偏移。
  全 708 个 blob 都能 1:1 对上(见 uix_blob_names.json)。

产物(写在本目录):
  uix_objcode_stats.json
  uix_objcode_stats.md
  uix_blob_names.json        (仅当能读到 dll 时)

用法:
  python3 uix_scan_all.py            # 扫描 + 起名
  python3 uix_scan_all.py --no-names # 只扫描, 不碰 /Volumes/MainOS
"""
import json
import os
import struct
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from uix_disasm import disasm, load_layouts  # noqa: E402

INV = os.path.join(HERE, 'sysui', 'inventory.json')
OUT_JSON = os.path.join(HERE, 'uix_objcode_stats.json')
OUT_MD = os.path.join(HERE, 'uix_objcode_stats.md')
OUT_NAMES = os.path.join(HERE, 'uix_blob_names.json')

MAXN = 400000  # uixmobile uib_17 有 10516 条指令, disasm 默认 maxn=10000 会截断

# 跳转族 opcode: 42..48 + 56 (56 = u8 kind + u32 target, 同一个 handler 族)
JUMP_OPS = (42, 43, 44, 45, 46, 47, 48, 56)

# opcode 家族(粗分, 依 opcode_layouts.json 的 name_guess; 只是分类用的标签)
FAMILIES = {
    'construct': (1, 2, 3, 4, 5, 6, 7),
    'symbol':    (8, 9, 10, 11),
    'property':  tuple(range(12, 23)),
    'method':    tuple(range(23, 31)),
    'misc':      tuple(range(31, 42)),
    'jump':      (42, 43, 44, 45, 46, 47, 48, 56),
    'other':     (49, 50, 51, 52, 53, 54, 55, 57, 58, 59, 60, 61),
}


# ---------------------------------------------------------------- inventory

def load_inventory():
    with open(INV, 'r', encoding='utf-8') as f:
        return json.load(f)


def readable_blobs(inv):
    """inventory 里「有字节可读」的 blob: savedPath (相对 sysui/) 或 existingPath (相对 sysui/)。"""
    out = []
    for rec in inv['blobs']:
        p = None
        if rec.get('savedPath'):
            p = os.path.join(HERE, 'sysui', rec['savedPath'])
        elif rec.get('existingPath'):
            p = os.path.normpath(os.path.join(HERE, 'sysui', rec['existingPath']))
        if p and os.path.isfile(p):
            out.append((rec, p))
    return out


# ---------------------------------------------------------------- PE .rsrc naming

def _pe_sections(d):
    e = struct.unpack_from('<I', d, 0x3c)[0]
    if d[e:e + 4] != b'PE\0\0':
        raise ValueError('not PE')
    nsec = struct.unpack_from('<H', d, e + 6)[0]
    optsz = struct.unpack_from('<H', d, e + 20)[0]
    opt = e + 24
    magic = struct.unpack_from('<H', d, opt)[0]
    dd = opt + (96 if magic == 0x10b else 112)  # PE32 vs PE32+
    res_rva, res_size = struct.unpack_from('<II', d, dd + 2 * 8)
    secs = []
    so = opt + optsz
    for i in range(nsec):
        b = d[so + i * 40: so + i * 40 + 40]
        vsize, va, rsize, rptr = struct.unpack_from('<IIII', b, 8)
        secs.append((va, vsize, rptr, rsize))
    return secs, res_rva, res_size


def pe_resource_entries(path):
    """-> [(resource_name, rva, size, file_offset), ...]  (叶节点才有 data entry)"""
    with open(path, 'rb') as f:
        d = f.read()
    secs, res_rva, res_size = _pe_sections(d)
    if not res_rva:
        return []

    def r2o(rva):
        for va, vsize, rptr, rsize in secs:
            if va <= rva < va + max(vsize, rsize):
                return rptr + (rva - va)
        return None

    base = r2o(res_rva)
    out = []

    def walk(off, trail):
        _c, _t, _a, _b, n_named, n_id = struct.unpack_from('<IIHHHH', d, off)
        for i in range(n_named + n_id):
            nid, sub = struct.unpack_from('<II', d, off + 16 + i * 8)
            if nid & 0x80000000:                       # 名字 (UTF-16LE, u16 长度前缀)
                o = base + (nid & 0x7fffffff)
                ln = struct.unpack_from('<H', d, o)[0]
                nm = d[o + 2:o + 2 + ln * 2].decode('utf-16le', 'ignore')
            else:                                      # 数字 id
                nm = '#%d' % nid
            if sub & 0x80000000:                       # 子目录
                walk(base + (sub & 0x7fffffff), trail + [nm])
            else:                                      # leaf -> IMAGE_RESOURCE_DATA_ENTRY
                rva, size, _cp, _rsv = struct.unpack_from('<IIII', d, base + sub)
                out.append((trail + [nm], rva, size, r2o(rva)))
    walk(base, [])
    return out


def build_name_map(inv, verbose=True):
    """(dll, blob file offset) -> .uix 资源名。 靠 PE 资源数据区偏移精确相等, 不用顺序猜。"""
    dll_path = {x['dll']: x.get('dllPath') for x in inv['dlls']}
    by_off = defaultdict(dict)
    for r in inv['blobs']:
        by_off[r['dll']][r['offset']] = r
    named = {}
    unresolved_dll = []
    for dll, offs in by_off.items():
        p = dll_path.get(dll)
        if not p or not os.path.isfile(p):
            unresolved_dll.append((dll, 'dllPath missing'))
            continue
        try:
            ents = pe_resource_entries(p)
        except Exception as ex:                         # noqa: BLE001
            unresolved_dll.append((dll, repr(ex)))
            continue
        for trail, rva, size, foff in ents:
            if foff is not None and foff in offs:
                # 资源层级是 type(#10) -> name(ACTIVECALL.UIX) -> lang(#1033)
                nm = trail[1] if len(trail) > 1 else trail[0]
                named[(dll, foff)] = nm
    if verbose and unresolved_dll:
        print('[names] dll 打不开:', len(unresolved_dll), unresolved_dll[:5])
    return named


# ---------------------------------------------------------------- per-blob scan

def scan_blob(rec, path):
    with open(path, 'rb') as f:
        d = f.read()
    obj_s, obj_e = struct.unpack_from('<II', d, 9)
    res = {
        'dll': rec['dll'], 'index': rec['index'], 'kind': rec['kind'],
        'savedPath': rec.get('savedPath') or rec.get('existingPath'),
        'size': len(d), 'objectStart': obj_s, 'objectEnd': obj_e,
        'objBytes': obj_e - obj_s, 'tag': rec.get('tag'), 'uri': rec.get('uri'),
    }
    if rec['kind'] != 'blob' or rec['headerType'] != 0:
        res['status'] = 'skip-datatable'      # headerType=1: objectStart/End 三 u32 相等, 不是对象区
        return res, None
    if obj_e == obj_s:
        # tag=0 的类型表/常量表: 三 u32 相等, 对象区为空 (objectStart==objectEnd==size)
        res['status'] = 'skip-empty-object'
        return res, None
    if obj_e < obj_s or obj_e > len(d):
        res['status'] = 'skip-bad-range'
        return res, None

    ins, end = disasm(d, obj_s, obj_e, maxn=MAXN)
    hist = Counter()
    jump_in = jump_out = jump_interior = 0
    bad = []
    starts = set(off for off, _o, _h, _n in ins)
    for off, op, opl, note in ins:
        hist[op] += 1
        if note and ('BAD-OPCODE' in str(note) or str(note).startswith('UNKNOWN-LEN')):
            bad.append((off, op, str(note)[:60]))
            continue
        if op in JUMP_OPS and opl:
            tgt = struct.unpack('<I', bytes.fromhex(opl)[-4:])[0]
            abs_t = obj_s + tgt                                # 目标相对 objectStart
            if not (obj_s <= abs_t < obj_e):
                jump_out += 1
            else:
                jump_in += 1
                if abs_t not in starts:
                    jump_interior += 1

    res.update({
        'nInstr': len(ins),
        'hist': {str(k): v for k, v in sorted(hist.items())},
        'jumps': {'in': jump_in, 'out': jump_out, 'interior': jump_interior},
        'endPos': end,
    })
    if end == obj_e and not bad:
        res['status'] = 'ok'
    elif end == obj_e and bad:
        res['status'] = 'ok-with-warning'
    else:
        res['status'] = 'incomplete'
    if bad:
        res['warnings'] = bad[:5]
    return res, ins


# ---------------------------------------------------------------- report

def family_of(op):
    for fam, ops in FAMILIES.items():
        if op in ops:
            return fam
    return 'other'


def build_reports(inv, rows, names):
    lay = load_layouts()
    name_of = {o['op']: (o.get('name_guess') or '') for o in lay.values()}
    conf_of = {o['op']: (o.get('name_confidence') or '') for o in lay.values()}

    total_hist = Counter()
    for r in rows:
        for k, v in r.get('hist', {}).items():
            total_hist[int(k)] += v
    total_instr = sum(total_hist.values())

    ok_rows = [r for r in rows if r['status'].startswith('ok')]
    fail_rows = [r for r in rows if not r['status'].startswith('ok') and not r['status'].startswith('skip-')]

    stats = {
        'schema': 'uix-objcode-scan/1',
        'inventory': 'sysui/inventory.json',
        'blobsTotal': len(inv['blobs']),
        'blobsReadable': len(rows),
        'blobsScanned': len(ok_rows),
        'blobsFailed': len(fail_rows),
        'blobsSkippedDatatable': sum(1 for r in rows if r['status'] == 'skip-datatable'),
        'blobsSkippedEmptyObject': sum(1 for r in rows if r['status'] == 'skip-empty-object'),
        'instructions': total_instr,
        'opcodeHistogram': [
            {'op': op, 'count': c, 'share': round(c / total_instr, 5) if total_instr else 0,
             'name_guess': name_of.get(op, ''), 'name_confidence': conf_of.get(op, '')}
            for op, c in total_hist.most_common()
        ],
        'familyShare': None,
        'jumps': {
            'in': sum(r['jumps']['in'] for r in ok_rows if 'jumps' in r),
            'out': sum(r['jumps']['out'] for r in ok_rows if 'jumps' in r),
            'interior': sum(r['jumps']['interior'] for r in ok_rows if 'jumps' in r),
        },
        'blobs': rows,
    }
    fam = Counter()
    for op, c in total_hist.items():
        fam[family_of(op)] += c
    stats['familyShare'] = {k: round(v / total_instr, 4) for k, v in fam.most_common()} if total_instr else {}

    # 可疑模板: 按家族占比排序
    def share(r, ops):
        n = r.get('nInstr') or 0
        if not n:
            return 0.0
        return sum(v for k, v in r.get('hist', {}).items() if int(k) in ops) / n

    sus = []
    for r in ok_rows:
        n = r['nInstr']
        if n < 30:
            continue
        sus.append({
            'key': '%s#%d' % (r['dll'], r['index']),
            'name': r.get('resname'),
            'nInstr': n,
            'construct': round(share(r, FAMILIES['construct']), 3),
            'symbol': round(share(r, FAMILIES['symbol']), 3),
            'property': round(share(r, FAMILIES['property']), 3),
            'method': round(share(r, FAMILIES['method']), 3),
            'jump': round(share(r, FAMILIES['jump']), 3),
            'bytes': r['objBytes'],
        })
    per_dll = {}
    for r in ok_rows:
        d = per_dll.setdefault(r['dll'], {'dll': r['dll'], 'blobs': 0, 'instr': 0, 'bytes': 0, 'hist': Counter()})
        d['blobs'] += 1
        d['instr'] += r['nInstr']
        d['bytes'] += r['objBytes']
        for k, v in r.get('hist', {}).items():
            d['hist'][int(k)] += v
    stats['perDll'] = [dict(dll=d['dll'], blobs=d['blobs'], instr=d['instr'], bytes=d['bytes'],
                            topOps=[int(k) for k, _ in d['hist'].most_common(6)])
                       for d in sorted(per_dll.values(), key=lambda x: -x['instr'])]

    stats['suspicious'] = {
        'constructHeavy': sorted(sus, key=lambda x: -x['construct'])[:15],
        'symbolHeavy': sorted(sus, key=lambda x: -x['symbol'])[:15],
        'propertyHeavy': sorted(sus, key=lambda x: -x['property'])[:15],
        'methodHeavy': sorted(sus, key=lambda x: -x['method'])[:15],
        'jumpHeavy': sorted(sus, key=lambda x: -x['jump'])[:15],
    }
    return stats, sus


def write_json(stats, path):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(stats, f, ensure_ascii=False, indent=1, sort_keys=False)
        f.write('\n')


def main():
    inv = load_inventory()
    do_names = '--no-names' not in sys.argv
    names = {}
    if do_names:
        try:
            names = build_name_map(inv)
        except Exception as ex:                         # noqa: BLE001
            print('[names] 失败:', repr(ex))
            names = {}
    rows = []
    for rec, path in readable_blobs(inv):
        r, _ins = scan_blob(rec, path)
        r['_offset'] = rec['offset']
        if names:
            r['resname'] = names.get((rec['dll'], rec['offset']))
        rows.append(r)

    rows.sort(key=lambda r: (r['dll'], r['index']))
    for r in rows:
        r.pop('_offset', None)

    stats, sus = build_reports(inv, rows, names)
    stats['namesAssigned'] = sum(1 for r in rows if r.get('resname'))
    write_json(stats, OUT_JSON)

    if names:
        allnames = []
        for b in inv['blobs']:
            allnames.append({
                'dll': b['dll'], 'index': b['index'], 'offset': b['offset'],
                'kind': b['kind'], 'size': b['size'], 'resname': names.get((b['dll'], b['offset'])),
            })
        write_json({'schema': 'uix-blob-names/1', 'note': 'PE .rsrc 资源数据区 offset == inventory blob offset (精确)', 'blobs': allnames}, OUT_NAMES)

    write_md(stats, inv, sus, allnames if names else None)

    print('readable', len(rows), 'scanned-ok', stats['blobsScanned'],
          'failed', stats['blobsFailed'], 'datatable-skip', stats['blobsSkippedDatatable'],
          'empty-object-skip', stats['blobsSkippedEmptyObject'])
    print('instructions', stats['instructions'])
    print('top opcodes:', [(x['op'], x['count']) for x in stats['opcodeHistogram'][:10]])
    print('jumps:', stats['jumps'])
    print('names assigned:', stats['namesAssigned'], '/', len(rows))
    for r in rows:
        if not r['status'].startswith('ok') and not r['status'].startswith('skip-'):
            print('FAIL', r['dll'], r['index'], r['status'], r.get('endPos'), '/', r['objectEnd'])


def write_md(stats, inv, sus, allnames=None):
    L = []
    A = L.append
    A('# UIB 对象区(opcode) 全量扫描 — `uix_scan_all.py`')
    A('')
    A('对 `sysui/inventory.json` 里**所有有字节可读**的 blob（`savedPath` 216 + `existingPath` 48 = 264）跑 `uix_disasm.disasm(objectStart, objectEnd)`。')
    A('')
    A('| | |')
    A('|---|---:|')
    A('| inventory 全部 blob | %d |' % stats['blobsTotal'])
    A('| 可读 blob | %d |' % stats['blobsReadable'])
    A('| 对象区反汇编成功 | **%d** |' % stats['blobsScanned'])
    A('| 失败 / 没走完 | **%d** |' % stats['blobsFailed'])
    A('| datatable（跳过，无对象区） | %d |' % stats['blobsSkippedDatatable'])
    A('| tag=0 类型表（objectStart==objectEnd，对象区为空） | %d |' % stats.get('blobsSkippedEmptyObject', 0))
    A('| 指令总数 | %d |' % stats['instructions'])
    A('| 跳转目标 落区内 / 区外 / 落非指令起点 | %d / %d / %d |' % (
        stats['jumps']['in'], stats['jumps']['out'], stats['jumps']['interior']))
    A('| 起了资源名的 blob | %d |' % stats['namesAssigned'])
    A('')
    A('> 注：`disasm()` 默认 `maxn=10000`；`uixmobile/uib_17` 有 10516 条指令会被截断，脚本用 `maxn=400000`。')
    A('')
    if allnames:
        nm_named = sum(1 for b in allnames if b['resname'])
        A('## 起名：PE `.rsrc` 资源数据区 offset 精确对齐')
        A('')
        A('方法（不是靠名字表顺序猜）：`scan_uib.py` 给的 `inventory.json` 里每个 blob 有 **dll 内文件偏移 `offset`**；')
        A('对 dll 做 PE 资源目录解析（type `#10` → name → lang `#1033`），叶节点')
        A('`IMAGE_RESOURCE_DATA_ENTRY.OffsetToData`(RVA) 折成文件偏移后与 `offset` 做 **`==` 相等匹配** → 资源名。')
        A('')
        A('| | |')
        A('|---|---:|')
        A('| 全 inventory blob 起了名 | **%d / %d** |' % (nm_named, len(allnames)))
        A('| 其中可读（264 个）| **%d / %d** |' % (stats['namesAssigned'], stats['blobsReadable']))
        A('')
        A('* 映射是 1:1 的（无重名、无多对一）；说明 PE 资源表里的 `.uix` 项**就是**这些 UIB blob 的载体，')
        A('  inventory 里没被 dump 的 444 个 blob 也能这样起名 → `uix_blob_names.json`（708 条）。')
        A('* `inventory.json` 的 `dlls[].uixNames` 是**排过序去重**的（lower-case），顺序跟 blob 顺序无对应关系')
        A('  → 按「名字出现顺序」对不上；**按偏移对得上，所以用偏移**。')
        A('* datatable（uri=NULL、headerType=1）在资源里就叫 `_DATATABLE.UIB`（127 个全是）。')
        A('* tag=0 的「类型表」其实是普通 `.uix`（例如 `startmenu#32 = TOKENTEMPLATES.UIX`、`ShellChrome#0 = SPLASHSTRINGS.UIX`、')
        A('  `uixmobile#39 = SYSTEMASSETS.UIX`）——它们 objectStart==objectEnd，没有对象区。')
        A('')
        A('### 关键块（按名字直查，可读的 264 个里）')
        A('')
        kws = [('开始屏', ('STARTPAGE', 'APPLICATIONSPAGE', 'APPLICATIONSLIST', 'CASUAL', 'FOLDER', 'GRID')),
               ('磁贴', ('TILE',)),
               ('状态栏 / 托盘', ('STATUSTRAY', 'SYSTEMTRAY')), 
               ('Action Center', ('ACTIONCENTER',)),
               ('锁屏', ('LOCK', 'DEVICELOCK')),
               ('电话 / 拨号', ('CALL', 'DIAL', 'KEYPAD', 'PHONE')),
               ('输入法候选', ('CANDIDATE',))]
        for label, kws2 in kws:
            hits = [r for r in stats['blobs'] if r.get('resname') and any(k in r['resname'].upper() for k in kws2)]
            if not hits:
                A('* **%s**: 可读集里没有名字命中' % label)
                continue
            A('* **%s** (%d): ' % (label, len(hits)) + ', '.join('`%s#%d %s`' % (r['dll'].replace('.dll',''), r['index'], r['resname']) for r in hits[:14])
              + (' …' if len(hits) > 14 else ''))
        A('')
    A('## 热 opcode（全量）')
    A('')
    A('| op | 次数 | 占比 | name_guess | 置信 |')
    A('|---:|---:|---:|---|---|')
    for x in stats['opcodeHistogram']:
        A('| %d | %d | %.2f%% | %s | %s |' % (x['op'], x['count'], x['share'] * 100, x['name_guess'], x['name_confidence']))
    A('')
    A('家族占比：' + ', '.join('%s %.1f%%' % (k, v * 100) for k, v in stats['familyShare'].items()))
    A('')
    A('## 可疑模板（家族占比 Top）')
    A('')
    for key, title in (('constructHeavy', '构造族 (op1-7) 占比最高'),
                       ('symbolHeavy', '符号族 (op8-11) 占比最高'),
                       ('propertyHeavy', '属性族 (op12-22)'),
                       ('methodHeavy', '方法族 (op23-30)'),
                       ('jumpHeavy', '跳转族 (42-48,56)')):
        A('### %s' % title)
        A('')
        A('| blob | resname | 指令 | 占比 | bytes |')
        A('|---|---|---:|---:|---:|')
        for s in stats['suspicious'][key]:
            A('| %s | %s | %d | %.3f | %d |' % (s['key'], s['name'] or '-', s['nInstr'], s[key.replace('Heavy', '')], s['bytes']))
        A('')
    A('### 磁贴类模板（名字含 TILE）的 opcode 形状')
    A('')
    A('| blob | resname | objBytes | nInstr | top 6 op |')
    A('|---|---|---:|---:|---|')
    for r in stats['blobs']:
        if r.get('resname') and 'TILE' in r['resname'].upper() and r.get('nInstr'):
            top = ', '.join('%d×%d' % (int(k), v) for k, v in sorted(r['hist'].items(), key=lambda kv: -kv[1])[:6])
            A('| %s#%d | %s | %d | %d | %s |' % (r['dll'].replace('.dll', ''), r['index'], r['resname'], r['objBytes'], r['nInstr'], top))
    A('')
    A('### 每 dll 汇总')
    A('')
    A('| dll | 成功 blob | 指令 | objBytes | 热 op |')
    A('|---|---:|---:|---:|---|')
    for d in stats.get('perDll', []):
        A('| %s | %d | %d | %d | %s |' % (d['dll'], d['blobs'], d['instr'], d['bytes'], ', '.join(str(x) for x in d['topOps'])))
    A('')
    A('## 逐 blob')
    A('')
    A('| dll | idx | resname | status | objBytes | nInstr | top op | jumps in/out/int |')
    A('|---|---:|---|---|---:|---:|---|---|')
    for r in stats['blobs']:
        top = ', '.join('%d×%d' % (int(k), v) for k, v in sorted(r.get('hist', {}).items(), key=lambda kv: -kv[1])[:4])
        j = r.get('jumps', {})
        A('| %s | %d | %s | %s | %d | %d | %s | %d/%d/%d |' % (
            r['dll'], r['index'], r.get('resname') or '-', r['status'], r['objBytes'],
            r.get('nInstr', 0), top or '-', j.get('in', 0), j.get('out', 0), j.get('interior', 0)))
    A('')
    with open(OUT_MD, 'w', encoding='utf-8') as f:
        f.write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()
