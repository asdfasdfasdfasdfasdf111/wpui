#!/usr/bin/env python3
"""读取 PRI 的 [def_hnamesx] 名字表（层次名）与 res_map2 统计。

逆向结论（详见 uix/pri-format.md，2026-12-26）：

  记录 = u16 full_len, u16 seg_first_char, u16 (0x2000|seg_len), u16 str_off,
         u16 id, u16 flag             （12 字节/条，连续排列）
  · full_len  = 完整路径长（含 '\\'），seg_len = 最后一段长，full_len-seg_len = 父路径长
  · str_off   = 名字串在「名字串池」内的字节偏移（池基址见 base_of()）
  · id        = 全局名号 0..name_count-1（= [def_hnamesx] 头第 2 个 u32 = res_map2 的 0x30）
  · flag      = 分类（0..155）

  名字串池在 hschema 里；'ms-appx://...' 那两个 UTF-16 串之后是头（含 name_count）。

用法：
  python3 uix/pri_names.py uix/pri/Cortana.pri          # 概况 + 几个例子
  python3 uix/pri_names.py uix/pri/Cortana.pri --dump   # 打 id→名字 表（前 N 条）
"""
import array
import struct
import sys


def sections(d):
    hdr = struct.unpack_from('<8sHHII IHH I', d, 0)
    tbl, base, cnt = hdr[4], hdr[5], hdr[6]
    out = []
    for i in range(cnt):
        off = tbl + i * 32
        nm = d[off:off + 16].rstrip(b'\0 ').decode('ascii', 'ignore')
        _a, _b, o, s = struct.unpack_from('<IIII', d, off + 16)
        out.append((nm, base + o, s))
    return out


def _valid(d, off):
    """一条 hnames 记录是否成立"""
    a, ch, kind, so, ident, flag = struct.unpack_from('<HHHHHH', d, off)
    seg = kind & 0xff          # 低 8 位 = seg_len；高位 0x2000/0x3000 与 0x300 是标志位
    return (kind <= 0x3fff and 2 <= seg <= a <= 200
            and ch != 0 and so < len(d))


def hnames_array(d):
    """-> (start, count)：hnames 记录数组的起点/条数。
    从 [def_hnamesx] 之后扫，找到能连续解出 >=50 条记录的位置。"""
    i = d.find(b'[def_hnamesx]')
    if i < 0:
        raise ValueError('no [def_hnamesx]')
    p = i + 16
    # 扫到 hschema 尾（下一个 section 之前）
    for off in range(p, len(d) - 12, 2):
        if not _valid(d, off):
            continue
        n = 0
        q = off
        while q + 12 <= len(d) and _valid(d, q):
            q += 12
            n += 1
        if n >= 15:
            return off, n
    raise ValueError('hnames record array not found')


def base_of(d, start, count):
    """名字串池基址：让 str_off 解出来的串都是可打印、且长度对得上。
    用第一条记录当锚，在文件里找可能的串位置。"""
    a0, ch0, kind0, so0, ident0, flag0 = struct.unpack_from('<HHHHHH', d, start)
    seg0 = kind0 & 0xfff
    # str_off 指向「最后一段（自己）的串」，长度 = seg_len（不是 full_len）
    for cand in range(0, len(d) - seg0):
        b = cand - so0
        if b < 0:
            continue
        s = d[cand:cand + seg0]
        if len(s) < seg0 or not all(33 <= c <= 126 for c in s):
            continue
        if bytes([s[0]]).upper() != chr(ch0).upper().encode():
            continue
        ok = 0
        for k in range(min(count, 30)):
            aa, cc, kk, ss, ii, ff = struct.unpack_from('<HHHHHH', d, start + 12 * k)
            sg = kk & 0xff
            pos = b + ss
            if 0 <= pos and pos + sg <= len(d) and all(33 <= c <= 126 for c in d[pos:pos + sg]):
                ok += 1
        if ok >= min(count, 30) - 1:
            return b
    raise ValueError('name string pool base not found')


def pool_bases(d, start, count, topk=4):
    """多池基址投票（systemsettings.phone 这种「一个 hnames 里有 2 个串池」的文件用）。

    对样本记录，把「可打印 token 的起点 = base + str_off」全部投一票，取票数最高的几个 base。
    """
    import re
    from collections import Counter
    toks = {}
    for m in re.finditer(rb'[\x21-\x7e]{2,}', d):
        toks.setdefault(m.end() - m.start(), []).append(m.start())
    v = Counter()
    for k in range(min(count, 80)):
        a, ch, kind, so, ident, flag = struct.unpack_from('<HHHHHH', d, start + 12 * k)
        seg = kind & 0xff
        for p in toks.get(seg, []):
            v[p - so] += 1
    return [b for b, _ in v.most_common(topk)]


def hnames(path):
    """-> (records, base)：records = [(id, full_len, seg_len, str_off, flag, name)]"""
    d = open(path, 'rb').read()
    start, count = hnames_array(d)
    try:
        base = base_of(d, start, count)
        bases = [base]
    except ValueError:
        bases = pool_bases(d, start, count)
        if not bases:
            raise
        base = bases[0]
    recs = []
    for k in range(count):
        a, ch, kind, so, ident, flag = struct.unpack_from('<HHHHHH', d, start + 12 * k)
        seg = kind & 0xff
        name = None
        for b in bases:
            s = d[b + so:b + so + seg]
            if all(33 <= c <= 126 for c in s):
                name = s.split(b'\0')[0].decode('latin1')
                break
        if name is None:
            s = d[bases[0] + so:bases[0] + so + seg]
            name = s.split(b'\0')[0].decode('latin1')
        recs.append((ident, a, seg, so, flag, name))
    return recs, base


def resmap2(d):
    rm = [s for s in sections(d) if s[0].startswith('[mrm_res_map2')][0]
    o = rm[1]
    nc = struct.unpack_from('<I', d, o + 0x30)[0]
    ec = struct.unpack_from('<I', d, o + 0x34)[0]
    e0 = o + 0x84 + 4 * nc
    ents = [struct.unpack_from('<HHI', d, e0 + 8 * i) for i in range(ec)]
    return nc, ec, ents


def main(argv):
    path = argv[1] if len(argv) > 1 else 'uix/pri/Cortana.pri'
    recs, base = hnames(path)
    d = open(path, 'rb').read()
    nc, ec, ents = resmap2(d)
    ids = [r[0] for r in recs]
    print('file       ', path)
    print('hnames recs', len(recs), 'unique ids', len(set(ids)), 'id range', min(ids), max(ids))
    print('name base  ', hex(base))
    print('res_map2   name_count', nc, 'entries', ec,
          'distinct name_idx', len(set(e[0] for e in ents)))
    res = sorted({r[0] for r in recs if r[0] < 615})
    print('ids 0..614 ->', len(res), 'records (resource-name range)')
    if '--dump' in argv:
        byid = {}
        for r in recs:
            byid.setdefault(r[0], r)
        for i in sorted(byid)[:int(argv[argv.index('--dump') + 1]) if '--dump' in argv and argv.index('--dump') + 1 < len(argv) and argv[argv.index('--dump') + 1].isdigit() else 40]:
            r = byid[i]
            print('%4d %-42s flag %3d' % (i, r[5][:42], r[4]))


if __name__ == '__main__':
    main(sys.argv)
