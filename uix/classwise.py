#!/usr/bin/env python3
"""uix/classwise.py — 「class ↔ 代码段」配对分析（2026-12-18 晚）

读 264 个可读 UIB blob，产出 classwise.json：
  * typeRefs = 本 blob 的 class 列表（name/tag/hash）
  * symbol block（strict = uix_sections.scan_symbol_blocks 的 a==i 版；
    relaxed = 允许 slot 不连续同形块）→ class 投票（member 表 owner type）
  * 段（uix_vm.chunk_of，按 ReturnValue/ReturnVoid 切）
  * 段 → class：段里 symbol 操作数 slot 集合 ⊆ 某 class 的 block slot 集合
  * uib_10 的两条 type-export-definition 记录 + uib_31 一条（见 record_hits）

用法:
  python3 classwise.py            # 写 classwise.json + 打印摘要
  python3 classwise.py --md       # 另写 classwise.md 摘要表
"""
import os, sys, glob, struct, json, collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import uix_sections as S          # noqa: E402
import uix_vm                      # noqa: E402
from uix_tree import module_tables  # noqa: E402


def scan_blocks(d, dt, strict_only):
    """同 uix_sections.scan_symbol_blocks 的形状，但可选放宽 a==i。
    block = u32 n; n*(u16 slot, u16 origin); u32 6n; n*(u32 nameIdx, u16 flag=0x100)"""
    N = len(d); out = []; p = 0
    while p < N - 8:
        n = struct.unpack_from("<I", d, p)[0]
        if (1 <= n <= 400 and p + 4 + 4 * n + 4 + 6 * n <= N
                and struct.unpack_from("<I", d, p + 4 + 4 * n)[0] == 6 * n):
            ok = True; slots = []; origins = []
            for i in range(n):
                a, b = struct.unpack_from("<HH", d, p + 4 + 4 * i)
                if b > 9 or (strict_only and a != i):
                    ok = False; break
                slots.append(a); origins.append(b)
            if ok:
                q = p + 8 + 4 * n; names = []; flags = []
                for i in range(n):
                    ni, fl = struct.unpack_from("<IH", d, q + 6 * i)
                    names.append(dt.get(ni) if ni < len(dt) else None)
                    flags.append(fl)
                if all(x is not None for x in names) and len(set(slots)) == n:
                    out.append(dict(off=p, n=n, slots=slots, origins=origins,
                                    names=names, flags=flags))
                    p = q + 6 * n
                    continue
        p += 1
    return out


def table_ctx(f):
    tab = module_tables(f)
    ti = tab["ti"]; mm = tab["mm"]; mo = tab["mo"]
    own = collections.defaultdict(set)
    for j, mn in enumerate(mm):
        own[mn].add(mo[j])
    return tab["dt"], ti, own


def vote_class(names, tr, ti, own):
    """block 名字 → class 投票。返回 (votes dict classidx->n, exact bool)."""
    v = collections.Counter()
    for nm in names:
        for t in own.get(nm, ()):
            if t < len(ti) and ti[t] in tr:
                v[tr.index(ti[t])] += 1
    return v


def segments_of(vm):
    segs = collections.defaultdict(list)
    for i in vm.ins:
        segs[vm.chunk_of[i.pc]].append(i)
    return segs


def parse_export_records(f, ti, tr, starts):
    """type-export-definition 记录扫描（2026-12-18 晚 4 修好的形状）

    记录（按 typeRefs 顺序出现）:
      u16 depth
      depth>1: u16 baseTypeIndex, u32 baseHash(?)      # 实测：depth>1 多 6 字节
      u32 initProperties / initLocalsInput / initContent   (-1 = 无)
      pad 到 4 字节
      u32 n + n×u32  (initialEvaluateOffsets)
      u32 n + n×u32  (finalEvaluateOffsets)
      u32 n + n×u32  (refreshGroupOffsets)
      ... 后面未解
    判据：任一非 -1 offset 必须落在段起点；全 0 的退化命中去掉。
    """
    d = open(f, "rb").read()
    o, _ = S.parse_uib(f, datatable=table_ctx(f)[0])
    lo = o["sectionsEnd"]
    hi = struct.unpack_from("<I", d, 9)[0]          # objectStart
    lim = struct.unpack_from("<I", d, 13)[0] - hi   # object 区长度（offset 相对 objectStart）
    nti = len(ti)
    out = []
    for p in range(lo, min(hi, len(d)) - 30):
        depth = struct.unpack_from("<H", d, p)[0]
        if not (1 <= depth <= 8):
            continue
        q = p + 2; base = None; extra = None
        if depth > 1:
            base = struct.unpack_from("<H", d, q)[0]; q += 2
            if base >= nti:
                continue
            extra = struct.unpack_from("<I", d, q)[0]; q += 4
        a1, a2, a3 = struct.unpack_from("<III", d, q); q += 12
        if not all(x == 0xFFFFFFFF or x < lim for x in (a1, a2, a3)):
            continue
        if q % 4:
            q = (q + 3) & ~3
        arrs = []; good = True
        for _k in range(3):
            n = struct.unpack_from("<I", d, q)[0]; q += 4
            if n > 200 or q + 4 * n > len(d):
                good = False; break
            vs = list(struct.unpack_from("<%dI" % n, d, q)) if n else []
            q += 4 * n
            if any(v >= lim for v in vs):
                good = False; break
            arrs.append(vs)
        if not good:
            continue
        offs = [x for x in (a1, a2, a3) + tuple(arrs[0]) + tuple(arrs[1]) + tuple(arrs[2])
                if x != 0xFFFFFFFF]
        if (a1, a2, a3) == (0, 0, 0):
            continue
        if not offs:
            continue
        if not all(x in starts for x in offs):
            continue
        out.append(dict(p=p, depth=depth, base=base, extra=extra,
                        initProps=a1, initLocals=a2, initContent=a3,
                        initialEval=arrs[0], finalEval=arrs[1], refresh=arrs[2],
                        offs=offs))
    return out


def main():
    files = (sorted(glob.glob(os.path.join(HERE, "startmenu", "uib_*.bin")))
             + sorted(glob.glob(os.path.join(HERE, "sysui", "blobs", "*", "uib_*.bin"))))
    st = collections.Counter()
    out = {"schema": "uix-classwise/1",
           "note": "class↔segment pairing evidence; see classwise.md",
           "summary": {}, "blobs": {}}

    for f in files:
        rel = os.path.relpath(f, HERE)
        dt, ti, own = table_ctx(f)
        if dt is None:
            continue
        try:
            o, _ = S.parse_uib(f, datatable=dt)
            tr = [r["name"] for r in o["sections"]["typeRefs"]["records"]]
            trv = [r["val"] for r in o["sections"]["typeRefs"]["records"]]
        except Exception:
            continue
        if not tr:
            continue
        st["blobs"] += 1
        d = open(f, "rb").read()
        sb = scan_blocks(d, dt, True)
        rb = scan_blocks(d, dt, False)
        st["blocks_strict"] += len(sb)
        st["blocks_relaxed"] += len(rb)

        # class member-name sets
        class_members = []
        for cn in tr:
            mem = set()
            for t, name in enumerate(ti):
                if name == cn:
                    mem |= own.get(t, set())
            class_members.append(mem)

        blocks_out = []
        cls_slots = {}
        for b in sb:
            v = vote_class(b["names"], tr, ti, own)
            best = max(v.values()) if v else 0
            tied = [c for c, x in v.items() if x == best] if best else []
            item = dict(off=b["off"], n=b["n"], slots=b["slots"],
                        names=b["names"], vote_best=best,
                        vote_total=sum(v.values()),
                        class_=None, class_name=None, vote_tied=tied,
                        exact=(best == b["n"]))
            if best and len(tied) == 1:
                item["class_"] = tied[0]
                item["class_name"] = tr[tied[0]]
                cls_slots.setdefault(tied[0], set()).update(b["slots"])
                st["vote_unique"] += 1
                st["vote_exact"] += 1 if best == b["n"] else 0
            elif best:
                st["vote_ambiguous"] += 1
            else:
                st["vote_none"] += 1
            blocks_out.append(item)

        # segments
        try:
            vm = uix_vm.load(f)
            vm.run()
        except Exception:
            st["vm_fail"] += 1
            continue
        segs = segments_of(vm)
        cls_seg = collections.defaultdict(list)
        seg_out = []
        for c, ins in sorted(segs.items()):
            slots = sorted({i.f["symbol"] for i in ins if i.f.get("symbol") is not None})
            cands = [ci for ci, sl in cls_slots.items() if set(slots) and set(slots) <= sl]
            assigned = None
            st["segments"] += 1
            if not slots:
                st["seg_nosym"] += 1
            elif len(cands) == 1:
                assigned = cands[0]; st["seg_assigned"] += 1
                cls_seg[tr[assigned]].append(c)
            elif len(cands) > 1:
                st["seg_ambiguous"] += 1
            else:
                st["seg_unassigned"] += 1
            seg_out.append(dict(seg=c, pc0=min(i.pc for i in ins),
                                pc1=max(i.pc for i in ins), n=len(ins),
                                slots=slots, cands=cands, class_=assigned,
                                class_name=(tr[assigned] if assigned is not None else None)))

        starts = {min(i.pc for i in v): c for c, v in segs.items()}
        rec = parse_export_records(f, ti, tr, set(starts))
        obj = dict(classes=[dict(i=i, name=n, hash=hex(trv[i])) for i, n in enumerate(tr)],
                   blocks=blocks_out,
                   segments=seg_out,
                   class_segments=dict(cls_seg))
        rec_assigned = {}
        if rec:
            st["blobs_with_record"] += 1
            st["records"] += len(rec)
            ordered = (len(rec) == len(tr))
            if ordered:
                st["blobs_record_full"] += 1
            for i, h in enumerate(rec):
                if ordered:
                    h["class"] = tr[i]
                    segs_of = sorted(starts[o] for o in h["offs"] if o in starts)
                    rec_assigned[tr[i]] = segs_of
                else:
                    h["class"] = None
            obj["export_records"] = rec
            obj["class_segments_record"] = rec_assigned
            # 交叉校验：record 的 (class,段) 是否在该段的 slot 候选集里
            have = {x["class_name"] for x in blocks_out if x["class_name"]}
            complete = set(tr) <= have
            if ordered and complete:
                bypc = {s["pc0"]: s for s in seg_out}
                tot = 0; hit = 0
                for i, h in enumerate(rec):
                    for o in h["offs"]:
                        s = bypc.get(o)
                        if not s:
                            continue
                        tot += 1
                        if i in s["cands"]:
                            hit += 1
                obj["cross_check"] = {"record_segments": tot, "in_slot_cands": hit}
                st["cross_total"] += tot; st["cross_hit"] += hit
                if tot and hit == tot:
                    st["cross_full"] += 1
        out["blobs"][rel] = obj

    out["summary"] = dict(st)
    out["summary"]["caveat"] = "seg_assigned/seg_ambiguous are only valid for complete-block blobs (4); trust export_records/class_segments_record"
    with open(os.path.join(HERE, "classwise.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(json.dumps(dict(st), ensure_ascii=False, indent=1))
    return out


if __name__ == "__main__":
    main()
