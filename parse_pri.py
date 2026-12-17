#!/usr/bin/env python3
"""把 `makepri dump` 出来的 XML（由 GitHub Actions windows-latest 产出）转成
   {"/localaccount/title": "..."} 形式的 JSON，供浏览器里代替 WinJS.Resources。"""
import xml.etree.ElementTree as ET, json, sys, os

def parse(xml_path, lang):
    root = ET.parse(xml_path).getroot()
    out = {}
    def walk(node, path):
        for ch in node:
            if ch.tag == 'ResourceMapSubtree':
                walk(ch, path + [ch.attrib['name']])
            elif ch.tag == 'NamedResource':
                best = None
                for c in ch.findall('Candidate'):
                    q = c.attrib.get('qualifiers', '')
                    if q == 'Language-' + lang:
                        best = c
                if best is None:
                    for c in ch.findall('Candidate'):
                        q = c.attrib.get('qualifiers', '')
                        if 'Language-' not in q:
                            best = c; break
                if best is not None:
                    v = best.find('Value')
                    if v is not None and v.text is not None:
                        key = ('/' + '/'.join(path[1:] + [ch.attrib['name']])).lower()
                        out[key] = v.text
    for rm in root.findall('ResourceMap'):
        walk(rm, [rm.attrib['name']])
    return out

def parse_tree(xml_path, lang):
    root = ET.parse(xml_path).getroot()
    tree = {}
    def walk(node, path):
        for ch in node:
            if ch.tag == 'ResourceMapSubtree':
                walk(ch, path + [ch.attrib['name']])
            elif ch.tag == 'NamedResource':
                best = None
                for c in ch.findall('Candidate'):
                    if c.attrib.get('qualifiers', '') == 'Language-' + lang: best = c
                if best is None:
                    for c in ch.findall('Candidate'):
                        if 'Language-' not in c.attrib.get('qualifiers', ''): best = c; break
                if best is not None:
                    v = best.find('Value')
                    if v is not None and v.text is not None and len(path) > 1:
                        tree.setdefault('/'.join(path[1:]).lower(), {})[ch.attrib['name']] = v.text
    for rm in root.findall('ResourceMap'):
        walk(rm, [rm.attrib['name']])
    return tree

src = sys.argv[1] if len(sys.argv) > 1 else '/tmp/priout/CloudExperienceHost.resources.xml'
here = os.path.dirname(os.path.abspath(__file__))
for lang in ('ZH-CN', 'EN-US'):
    d = parse(src, lang)
    p = os.path.join(here, 'oobe', f'strings.{lang.lower()}.json')
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    tr = parse_tree(src, lang)
    p2 = os.path.join(here, 'oobe', f'strings.{lang.lower()}.tree.json')
    json.dump(tr, open(p2, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(lang, len(d), 'tree subtrees', len(tr))
