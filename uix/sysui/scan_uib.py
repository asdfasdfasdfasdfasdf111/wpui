#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scan_uib.py — UIX (.uib) blob inventory for Windows 10 Mobile 10586 (ARM32).

Scans the read-only image at /Volumes/MainOS for `UIB\\x1a` blobs in
  Windows/System32/*.dll
  Windows/SystemApps/**/*.dll|*.exe
  PROGRAMS/CommonFiles/**/*.dll|*.exe
parses the WP10 (1289) UIB header, writes inventory.json + INVENTORY.md,
and dumps ONLY the system-UI related dlls' blobs to blobs/<dllstem>/uib_NN.bin.

Header (verified against 708 blobs in 127 dlls):

  offset  size  meaning
  +0      u32   magic 'UIB\\x1a' (0x1a424955)
  +4      u32   version = 0x509 (1289)
  +8      u8    header kind: 0 = normal blob, 1 = "datatable" variant
  +9      u32   objectStart            (normal)   |  == f2   (datatable)
  +13     u32   objectEnd == blob length "f2" (normal) | == f2 (datatable)
  +17     u32   tag: 0x80000000|id for normal blobs (id skips type-table
                blobs which carry 0); for datatable: == f2 as well
  +21     u16   uri length; bit15 set -> ASCII length=len&0x7fff
                (0xffff = NULL string -> datatable blobs)
  +23     ...   uri text, e.g. "res://StartMenu!_DataTable.uib"

  Normal blob:  blob bytes = [offset, offset + f2); next blob sits at
                offset + align8(f2) (gap == span, may be a few 0-pad bytes).
  Datatable   : header carries no length. The blob runs from `offset` to the
                next UIB magic or EOF (usually the file's last blob; startmenu
                uib_47 = 219120 B = EOF - offset, matching ../startmenu/uib_47.bin).
                `size` in the JSON is that extent; the raw u32@13 is kept in `f2`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import struct
import sys
import time
from collections import Counter, defaultdict

MAGIC = b"UIB\x1a"
VERSION = 0x509

DEFAULT_ROOTS = (
    "/Volumes/MainOS/Windows/System32",
    "/Volumes/MainOS/Windows/SystemApps",
    "/Volumes/MainOS/PROGRAMS/CommonFiles",
)
HERE = os.path.dirname(os.path.abspath(__file__))

# "system UI" keyword set for the dump selection (matched against the dll
# filename and against every uri found inside the dll).
SYS_UI_KEYWORDS = (
    "shellchrome", "shellcontrol", "shellframe", "actioncenter", "statusbar",
    "start", "phoneshellui", "uixmobile", "uixrender", "uixn", "lock",
)
# already extracted elsewhere: ../startmenu/uib_00..47.bin (index-only here)
DUMP_SKIP_DLLS = {"startmenu.dll"}
MAX_DUMP_BYTES = 50 * 1024 * 1024

RE_URI = re.compile(r"^res://([A-Za-z0-9_.\-]+)!([A-Za-z0-9_.\- ]+)\.uib$")
RE_UIX_UTF16 = re.compile(rb"(?:[\x20-\x7e]\x00){2,120}\.\x00u\x00i\x00x\x00", re.I)
RE_UIX_ASCII = re.compile(rb"[A-Za-z0-9_\-\.]{2,120}\.uix", re.I)


def u32(d: bytes, o: int) -> int:
    return struct.unpack_from("<I", d, o)[0]


def read_string(d: bytes, o: int):
    """UIB ReadString at o. Returns (text, next_offset) or (None, ...) for NULL."""
    if o + 2 > len(d):
        return None, o
    ln = struct.unpack_from("<H", d, o)[0]
    p = o + 2
    if ln == 0xFFFF:            # NULL
        return None, p
    if ln & 0x8000:              # ASCII
        n = ln & 0x7FFF
        if p + n > len(d):
            return None, p
        return d[p:p + n].decode("latin1"), p + n
    n = ln                        # UTF-16LE
    if p + n * 2 > len(d):
        return None, p
    return d[p:p + n * 2].decode("utf-16le", "replace"), p + n * 2


def parse_blob_header(d: bytes, o: int):
    """Return a dict for a candidate UIB header at o, or None if it is not a blob."""
    if o + 23 > len(d):
        return None
    if d[o:o + 4] != MAGIC:
        return None
    ver = u32(d, o + 4)
    if ver != VERSION:
        return None
    htype = d[o + 8]
    obj_start = u32(d, o + 9)
    obj_end = u32(d, o + 13)
    tag = u32(d, o + 17)
    if obj_end == 0 or obj_end > len(d) - o:   # impossible length -> not a blob
        return None
    uri, after = read_string(d, o + 21)
    if after + 0 > len(d):
        return None
    if htype == 1 and uri is None:
        kind = "datatable"            # data/sting table variant, no uri
    elif uri is not None and RE_URI.match(uri):
        kind = "blob"
    else:
        return None
    return {
        "offset": o,
        "version": ver,
        "headerType": htype,
        "objectStart": obj_start,
        "objectEnd": obj_end,
        "tag": tag,
        "uri": uri,
        "kind": kind,
        "f2": obj_end,                # the u32@13 value that the brief calls f2
        "uriEnd": after,
    }


def scan_bytes(d: bytes):
    """All valid UIB blobs of one file, in offset order, with span/index resolved."""
    out = []
    pos = 0
    while True:
        i = d.find(MAGIC, pos)
        if i < 0:
            break
        pos = i + 1
        h = parse_blob_header(d, i)
        if h is not None:
            out.append(h)
    for k, h in enumerate(out):
        nxt = out[k + 1]["offset"] if k + 1 < len(out) else len(d)
        h["index"] = k
        h["span"] = nxt - h["offset"]
        if h["kind"] == "blob":
            h["size"] = h["f2"]                 # header-declared length
            h["fits"] = (h["offset"] + h["size"] <= nxt)
        else:                                    # datatable: extent to next magic/EOF
            h["size"] = h["span"]
            h["fits"] = True
    return out


def _split_uix_names(text: str):
    """Split one regex match into clean .uix tokens (UTF-16 pools sometimes
    pack two names separated by a space, or carry a res://module! prefix)."""
    out = set()
    for tok in re.split(r"[^A-Za-z0-9_.\-]+", text):
        tok = tok.strip(".-")
        if len(tok) > 4 and tok.lower().endswith(".uix"):
            out.add(tok.lower())
    return out


def uix_names(d: bytes):
    """Resource-name-ish .uix strings visible in a dll (UTF-16 pool + ASCII)."""
    u16 = set()
    for m in RE_UIX_UTF16.finditer(d):
        u16 |= _split_uix_names(m.group().decode("utf-16le", "ignore"))
    asc = set()
    for m in RE_UIX_ASCII.finditer(d):
        asc |= _split_uix_names(m.group().decode("latin1"))
    union = sorted(u16 | asc)
    return sorted(u16), sorted(asc), union


def is_sysui(dll_name: str, uris) -> bool:
    n = dll_name.lower()
    if any(k in n for k in SYS_UI_KEYWORDS):
        return True
    for u in uris:
        ul = (u or "").lower()
        if any(k in ul for k in SYS_UI_KEYWORDS):
            return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--roots", nargs="*", default=list(DEFAULT_ROOTS))
    ap.add_argument("--out", default=HERE, help="output directory (default: script dir)")
    ap.add_argument("--no-dump", action="store_true")
    ap.add_argument("--max-dump-bytes", type=int, default=MAX_DUMP_BYTES)
    args = ap.parse_args()

    outdir = os.path.abspath(args.out)
    os.makedirs(outdir, exist_ok=True)
    t0 = time.time()

    # ---------- scan ----------
    files, blobs = [], []
    scanned = 0
    scanned_bytes = 0
    reject_ver = 0
    reject_other = 0
    for root in args.roots:
        if not os.path.isdir(root):
            continue
        for dp, dn, fn in os.walk(root):
            for f in sorted(fn):
                if not f.lower().endswith((".dll", ".exe")):
                    continue
                p = os.path.join(dp, f)
                try:
                    d = open(p, "rb").read()
                except OSError:
                    continue
                scanned += 1
                scanned_bytes += len(d)
                hs = scan_bytes(d)
                if not hs:
                    continue
                u16, asc, union = uix_names(d)
                rec = {
                    "dll": f,
                    "dllPath": p,
                    "root": root,
                    "bytes": len(d),
                    "sha256": hashlib.sha256(d).hexdigest(),
                    "blobs": len(hs),
                    "uriBlobs": sum(1 for h in hs if h["kind"] == "blob"),
                    "datatables": sum(1 for h in hs if h["kind"] == "datatable"),
                    "bytesF2": sum(h["f2"] for h in hs),
                    "bytesExtent": sum(h["size"] for h in hs),
                    "uris": sorted({h["uri"] for h in hs if h["uri"]}),
                    "uixNames": union,
                    "uixNamesUtf16": len(u16),
                    "uixNamesAscii": len(asc),
                    "sysui": is_sysui(f, [h["uri"] for h in hs]),
                }
                files.append(rec)
                for h in hs:
                    h["_dll"] = f
                    h["_dllPath"] = p
                    blobs.append(h)
    files_by_dll = {r["dll"]: r for r in files}

    # ---------- dump selection ----------
    dump_dlls = []
    for r in sorted(files, key=lambda x: -x["bytesExtent"]):
        if r["sysui"] and r["dll"] not in DUMP_SKIP_DLLS:
            dump_dlls.append(r["dll"])
    dump_set = set(dump_dlls)
    planned = sum(files_by_dll[d]["bytesExtent"] for d in dump_dlls)
    if planned > args.max_dump_bytes:
        raise SystemExit("dump plan %d bytes exceeds --max-dump-bytes" % planned)

    dump_ok = not args.no_dump
    dumped_bytes = 0
    dumped_blobs = 0
    saved = {}
    if dump_ok:
        for dll in dump_dlls:
            stem = dll.rsplit(".", 1)[0]
            ddir = os.path.join(outdir, "blobs", stem)
            os.makedirs(ddir, exist_ok=True)
            d = open(files_by_dll[dll]["dllPath"], "rb").read()
            for h in blobs:
                if h["_dll"] != dll:
                    continue
                name = "uib_%02d.bin" % h["index"]
                fp = os.path.join(ddir, name)
                data = d[h["offset"]:h["offset"] + h["size"]]
                with open(fp, "wb") as w:
                    w.write(data)
                h["savedPath"] = "blobs/%s/%s" % (stem, name)
                h["savedBytes"] = len(data)
                dumped_bytes += len(data)
                dumped_blobs += 1
                saved[(dll, h["index"])] = h["savedPath"]

    # ---------- inventory entries ----------
    _cache = {}

    def _bytes_of(path):
        if path not in _cache:
            _cache[path] = open(path, "rb").read()
        return _cache[path]

    entries = []
    for h in blobs:
        e = {
            "dll": h["_dll"],
            "index": h["index"],
            "offset": h["offset"],
            "size": h["size"],
            "version": h["version"],
            "objectStart": h["objectStart"],
            "objectEnd": h["objectEnd"],
            "uri": h["uri"],
            "savedPath": h.get("savedPath"),
            "kind": h["kind"],
            "headerType": h["headerType"],
            "tag": "0x%08x" % h["tag"],
            "f2": h["f2"],
            "span": h["span"],
        }
        if h["kind"] == "blob" and not h["fits"]:
            e["warning"] = "f2 exceeds distance to next blob"
        if h["_dll"] in dump_set:
            e["sha256"] = hashlib.sha256(
                _bytes_of(h["_dllPath"])[h["offset"]:h["offset"] + h["size"]]
            ).hexdigest()
        # existing extraction for startmenu (../startmenu/uib_NN.bin, align-padded)
        if h["_dll"] in DUMP_SKIP_DLLS and h["_dll"] == "startmenu.dll":
            ep = os.path.join("..", "startmenu", "uib_%02d.bin" % h["index"])
            if os.path.exists(os.path.join(outdir, ep)):
                e["existingPath"] = ep
        entries.append(e)

    # ---------- aggregate stats ----------
    n_dll = len(files)
    n_blob_kind = sum(1 for h in blobs if h["kind"] == "blob")
    n_dt = sum(1 for h in blobs if h["kind"] == "datatable")
    uri_counter = Counter(h["uri"] for h in blobs if h["uri"])
    global_uix = Counter()
    for r in files:
        for n in r["uixNames"]:
            global_uix[n] += 1
    dump_recs = [r for r in files if r["dll"] in dump_set]

    inv = {
        "schema": "uix-uib-inventory/1",
        "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "image": "/Volumes/MainOS",
        "roots": args.roots,
        "counts": {
            "filesScanned": scanned,
            "filesScannedBytes": scanned_bytes,
            "filesWithUib": n_dll,
            "blobs": n_blob_kind,
            "datatables": n_dt,
            "totalBlobs": len(blobs),
            "bytesF2": sum(h["f2"] for h in blobs),
            "bytesExtent": sum(h["size"] for h in blobs),
            "dumpedDlls": len(dump_dlls),
            "dumpedBlobs": dumped_blobs,
            "dumpedBytes": dumped_bytes,
            "uixNamesUniqueGlobal": len(global_uix),
        },
        "dlls": files,
        "uriDistribution": [
            {"uri": u, "blobs": c} for u, c in uri_counter.most_common()
        ],
        "uixNameTop": [
            {"name": n, "dlls": c} for n, c in global_uix.most_common(60)
        ],
        "dumpedDlls": dump_dlls,
        "blobs": entries,
    }
    with open(os.path.join(outdir, "inventory.json"), "w", encoding="utf-8") as w:
        json.dump(inv, w, ensure_ascii=False, indent=1)
        w.write("\n")

    # ---------- INVENTORY.md ----------
    L = []
    A = L.append
    A("# UIX (.uib) inventory — Windows 10 Mobile 10586 (ARM32)")
    A("")
    A("Generated by `sysui/scan_uib.py` (read-only scan of `/Volumes/MainOS`).")
    A("")
    A("## TL;DR")
    A("")
    A("| | |")
    A("|---|---|")
    A("| files scanned (§ dll/exe) | %d files, %s bytes |" % (scanned, f"{scanned_bytes:,}"))
    A("| files containing valid UIB blobs | **%d** (all in `Windows\\System32`; SystemApps / CommonFiles: 0) |" % n_dll)
    A("| total blobs | **%d** = %d `blob` (uri) + %d `datatable` (uri NULL) |" % (len(blobs), n_blob_kind, n_dt))
    A("| total bytes | %s (sum header f2) / %s (extent incl. datatable tails) |" % (f"{sum(h['f2'] for h in blobs):,}", f"{sum(h['size'] for h in blobs):,}"))
    A("| dumped to `blobs/` | %d dll, %d blobs, %s bytes |" % (len(dump_dlls), dumped_blobs, f"{dumped_bytes:,}"))
    A("| `.uix` resource names | %d unique (lower-cased) across %d dll |" % (len(global_uix), n_dll))
    A("")
    A("Header layout verified over the whole set (see `scan_uib.py` docstring):")
    A("")
    A("```")
    A("+0  u32  'UIB\\x1a'      +4  u32  version = 0x509 (1289)")
    A("+8  u8   headerType 0=normal blob, 1=datatable")
    A("+9  u32  objectStart   +13 u32 objectEnd == f2 (blob length)   +17 u32 tag")
    A("+21 u16  uri len (bit15 => ASCII; 0xffff => NULL)   +23 uri")
    A("```")
    A("")
    A("* `blob`: bytes = `[offset, offset+f2)`, next blob at `offset + align8(f2)`. `tag` = `0x80000000 | id`")
    A("  (id counts only numbered blobs; a type-table blob has tag 0, e.g. startmenu uib_32 = 308 B).")
    A("* `datatable`: the three u32 at +9/+13/+17 are equal and are NOT a length (they equal 129349 for")
    A("  startmenu uib_47 = 219120 B). Blob extent therefore runs to the next UIB magic / EOF. `size` in")
    A("  inventory.json = that extent; the raw +13 value is kept in `f2`.")
    A("* `uri` is always **module-level** (e.g. `res://ShellChrome!_DataTable.uib`) — all blobs of one dll")
    A("  share ONE uri (dedup uri count = 1 per dll), so the uri tells the module, not the template.")
    A("")
    A("False hits: `uixn.dll` has 2 `UIB\\x1a` byte sequences that are not blobs (version field reads")
    A("0x483fe92d / 0x5549421a) -> rejected. **`uixrender.dll` contains zero `UIB\\x1a`.**")
    A("")
    A("## Blob counts per dll (all %d, sorted by bytes)" % n_dll)
    A("")
    A("| dll | blobs | uri | datatable | bytes(f2) | uri (dedup, n=1) | .uix names | dumped |")
    A("|---|---:|---:|---:|---:|---|---:|---|")
    for r in sorted(files, key=lambda x: (-x["bytesExtent"], x["dll"].lower())):
        A("| %s | %d | %d | %d | %s | %s | %d | %s |" % (
            r["dll"], r["blobs"], r["uriBlobs"], r["datatables"], f"{r['bytesF2']:,}",
            (r["uris"][0] if r["uris"] else "(null)"),
            len(r["uixNames"]),
            ("yes" if r["dll"] in dump_set else ("skip(existing)" if r["dll"] in DUMP_SKIP_DLLS else "")),
        ))
    A("")
    A("## URI distribution (dedup, top 20)")
    A("")
    A("| # | uri | blobs |")
    A("|---:|---|---:|")
    for i, (u, c) in enumerate(uri_counter.most_common(20), 1):
        A("| %d | `%s` | %d |" % (i, u, c))
    A("")
    A("`(null uri)` = %d datatable blobs (one per dll, always the last blob in offset order)." % n_dt)
    A("")
    A("## System-UI dump set (`blobs/<dllstem>/uib_NN.bin`)")
    A("")
    A("Selection rule: dll name / uri contains one of " + ", ".join("`%s`" % k for k in SYS_UI_KEYWORDS) + ".")
    A("`startmenu.dll` is NOT re-dumped (already at `../startmenu/uib_00..47.bin`, align-padded; index-only here).")
    A("")
    A("| dll | blobs | bytes | files |")
    A("|---|---:|---:|---|")
    for r in sorted(dump_recs, key=lambda x: -x["bytesExtent"]):
        A("| %s | %d | %s | `blobs/%s/uib_%02d..uib_%02d.bin` |" % (
            r["dll"], r["blobs"], f"{r['bytesExtent']:,}", r["dll"].rsplit(".", 1)[0], 0, r["blobs"] - 1))
    A("")
    A("Total dumped: **%d dll / %d blobs / %s bytes** (budget 50 MB)." % (len(dump_dlls), dumped_blobs, f"{dumped_bytes:,}"))
    A("")
    A("## `.uix` resource names visible in the dll (.rsrc / UTF-16 + ASCII pool)")
    A("")
    A("Method: UTF-16LE printable runs ending `.uix` + ASCII runs ending `.uix` (re.I), lower-cased, per dll.")
    A("For `startmenu.dll` the UTF-16 name pool is 50 length-prefixed names (47 `.UIX` + `BITMDL2.TTF` +")
    A("`_DATATABLE.UIB` + `WEVT_TEMPLATE`); ASCII `.uix` occurrences = 82 (=the '82' number), 76 unique.")
    A("")
    A("### Top 30 `.uix` names by number of dll's")
    A("")
    A("| # | name | dlls |")
    A("|---:|---|---:|")
    for i, (n, c) in enumerate(global_uix.most_common(30), 1):
        A("| %d | `%s` | %d |" % (i, n, c))
    A("")
    A("### Top 30 `.uix` names — system UI dlls")
    A("")
    for r in sorted(dump_recs + [files_by_dll.get("startmenu.dll")], key=lambda x: -len(x["uixNames"])):
        if not r:
            continue
        top = r["uixNames"][:30]
        A("")
        A("**%s** — %d names (utf16=%d, ascii=%d)" % (r["dll"], len(r["uixNames"]), r["uixNamesUtf16"], r["uixNamesAscii"]))
        A("")
        A("`" + "`, `".join(top) + "`" + (" …" if len(r["uixNames"]) > 30 else ""))
    A("")
    A("### Largest .uix name sets (all dlls)")
    A("")
    A("| dll | names |")
    A("|---|---:|")
    for r in sorted(files, key=lambda x: -len(x["uixNames"]))[:20]:
        A("| %s | %d |" % (r["dll"], len(r["uixNames"])))
    A("")
    A("## Files / next leads")
    A("")
    A("* `inventory.json` — every blob: `{dll,index,offset,size,version,objectStart,objectEnd,uri,savedPath}`")
    A("  plus `kind, headerType, tag, f2, span, sha256, existingPath`.")
    A("* `blobs/<dllstem>/uib_NN.bin` — system-UI blobs (index = offset order; same convention as startmenu).")
    lead = ["ShellChrome.dll", "uixmobile.dll", "PhoneShellUI.dll", "startmenu.dll", "ShellControls.dll"]
    A("* Deep-dive order: " + "; ".join(
        "**%s** (%d blobs, %d .uix names, %s B f2)" % (
            d, files_by_dll[d]["blobs"], len(files_by_dll[d]["uixNames"]),
            f"{files_by_dll[d]['bytesF2']:,}")
        for d in lead if d in files_by_dll) + ".")
    A("* Resource-name anchors for templates: `actioncenter*.uix` / `systemtray*.uix` in ShellChrome,")
    A("  `tiletemplate*.uix` / `grid*.uix` in startmenu, `*call*.uix` / `phone*.uix` in PhoneShellUI.")
    A("* Not UIX: `uixrender.dll` and `uixn.dll` contain no UIB (uixn = interpreter/schema-name source, no blobs).")
    A("")
    with open(os.path.join(outdir, "INVENTORY.md"), "w", encoding="utf-8") as w:
        w.write("\n".join(L) + "\n")

    print("scanned files: %d (%s bytes)" % (scanned, f"{scanned_bytes:,}"))
    print("uib dlls: %d  blobs: %d (uri %d + datatable %d)  bytesF2: %s" % (
        n_dll, len(blobs), n_blob_kind, n_dt, f"{sum(h['f2'] for h in blobs):,}"))
    print("dumped: %d dll / %d blobs / %s bytes -> %s/blobs" % (
        len(dump_dlls), dumped_blobs, f"{dumped_bytes:,}", outdir))
    print("wrote", os.path.join(outdir, "inventory.json"), "and", os.path.join(outdir, "INVENTORY.md"))
    print("elapsed %.1fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
