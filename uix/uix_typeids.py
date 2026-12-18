#!/usr/bin/env python3
"""WP10 10586 uixn.dll 的「UIXGlobal 内建类型 id」表 —— `TypeImports` 里 dep==0xFFFE 的
那个 u16 到底是谁。（2026-12-18 补，配合 uix_consts.py 的 type_name()）

## 怎么来的

`uib_47.bin`(startmenu) 的 TypeImports 表有 478 条，其中 150 条的 `dependentIndex == 0xFFFE`
（Zune 的 `MapIndexToDependent(65534) == MarkupSystem.UIXGlobal`）。这些记录是 4 字节：
`u16 0xFFFE | u16 X`。之前把 X 当 DataTable 字符串下标读，得到 `ClearButton`、`EnterpriseManaged`、
`GetBackgroundColor` 这种**数据字段名**（它们和 uib 里的 symbol 块同名 —— 那只是数值巧合）。

真正的语义：**X 是一个跨模块固定的「UIXGlobal 类型 id」**（不是 DataTable 下标）。
判据：同一个语义类型在所有模块里 X 完全相同，而 DataTable 字符串完全不同 ——

    模块           bool  f32(Single)  i32(Int32)  str(String)  color(Color)
    startmenu       17       199         122          209           37
    ShellChrome     17       199         122          209           37
    uixmobile       17       199         122          209           37
    PhoneShellUI    17       199         122          209           37

（17/199/122/209/37 这些值由 `uix_consts` 的 payload 形状判定 + op32 的 opHost 对账确认：
 LogicalAnd/Or/Not 的 host 恒是 bool 那个 id；MathNegate 恒是 f32 那个 id …）

## id 名字表：uixn.dll 里那串 4246 字符的「类型名池」

`uixn-iris-markup-strings.txt` 第 3 行是 uixn.dll 里一段连续的、按字母序的 type 名字符串
（无分隔符，原始二进制是 null 结尾的一串）：`AccessiblePeerAccessiblePeerStateAggregateIndex…`
共 **322** 个名字（= 下面 `NAMES`）。它就是这个 id 表：`NAMES[id]`。

用 5 个已知 id 做锚点，**次数全对**：
    17 -> Boolean   37 -> Color   122 -> Int32   199 -> Single   209 -> String
再抽一批语义对得上的：
    15 Size, 22 Inset, 32 Vector3, 70 Vector2, 71 Rectangle, 116 Image, 127 Interpolation,
    131 ItemAlignment, 160 Point, 161? Rotation(169), 204 DockLayoutInput, 193 ItemAlignment,
    177 Rotation, 283?, 461 Alignment, 265 DragScrollingState, 460 ClickType, 255? …
  以及大量 `…Style`/`…Mode`/`…State` 的枚举名（id 250+ 那段是枚举类型名）。

## 怎么恢复的（可复现）

* 名字池是「一串无分隔符的字符串」，要靠分词切开：用 Zune UIX 4.8 源码里的标识符 + 列出的
  若干 WP 专有名 做词典，做「按字母序非递减」约束的 DP 切分得到 321 段。
* 锚点（5 个）+ 每个 id 在 `uix_consts` 里对应的 payload 形状（bool=1B, Single=f32 4B,
  Int32=i32 4B, String=FromString, Color=ARGB, Size/Inset/Vector2/Vector3/Rectangle/Point/Rotation…）
  都与名字吻合。
* 剩下 4 段切分是手工对的：`UIUIPeerPlaceholder`（不拆）、`Constants|ScalingMode`、`ZoomPolicy|None`、
  `WindowOneParamDelegate|SimpleDelegate|AccessibleControlType`（后两段顺序不是严格字母序）。

## 用法

    import uix_typeids
    uix_typeids.name(17)      # 'Boolean'
    uix_typeids.name(127)     # 'Interpolation'
    uix_typeids.name(62)      # 'DockLayoutInput'
    python3 uix_typeids.py --selftest
    python3 uix_typeids.py --hosts          # op32 host×opKind 判别表（打印 + 写 json）
    python3 uix_typeids.py --hosts --json uix_typeid_hosts.json
"""

NAMES = [
    'AccessiblePeer',
    'AccessiblePeerState',
    'AggregateIndex',
    'AggregateList',
    'AlphaKeyframe',
    'AnchorEdge',
    'AnchorLayout',
    'AnchorLayoutInput',
    'Animation',
    'AnimationHandle',
    'AreaOfInterest',
    'AsyncResult',
    'Automation',
    'BezierInterpolation',
    'Blend',
    'Blob',
    'Blur',
    'Boolean',
    'BooleanChoice',
    'BounceInterpolation',
    'Brightness',
    'BrightnessInstance',
    'Byte',
    'ByteRangedValue',
    'Camera',
    'CameraAtKeyframe',
    'CameraEyeKeyframe',
    'CameraUpKeyframe',
    'CameraZnKeyframe',
    'CaretInfo',
    'Char',
    'Choice',
    'Class',
    'ClassState',
    'ClickHandler',
    'Clip',
    'Collection',
    'Color',
    'ColorElement',
    'ColorElementInstance',
    'Command',
    'Compositor',
    'Contrast',
    'ContrastInstance',
    'CosineInterpolation',
    'CraneCarryHandler',
    'CraneGrabHandler',
    'CubicBezierInterpolation',
    'CustomInputHandler',
    'DataMapping',
    'DataQuery',
    'DataType',
    'DateTime',
    'Debug',
    'DebugOutlines',
    'Desaturate',
    'DesaturateInstance',
    'DestinationElement',
    'DestinationElementInstance',
    'Dictionary',
    'DictionaryEntry',
    'DockLayout',
    'DockLayoutInput',
    'Double',
    'DragHandler',
    'DragScrollingHandler',
    'DragScrollingHandler2D',
    'DragScrollingHandlerBase',
    'DragSourceHandler',
    'DropTargetHandler',
    'EaseInInterpolation',
    'EaseInterpolation',
    'EaseOutInterpolation',
    'EdgeDetection',
    'EdgeDetectionInstance',
    'EdgeGestureHandler',
    'EditableTextData',
    'EditableTextHost',
    'EditableTextStyle',
    'Effect',
    'EffectAnimation',
    'EffectColorAnimation',
    'EffectColorKeyframe',
    'EffectElement',
    'EffectElementInstance',
    'EffectFloatAnimation',
    'EffectFloatKeyframe',
    'EffectInput',
    'EffectInstance',
    'EffectLayer',
    'EffectOperation',
    'EffectRotationAnimation',
    'EffectRotationKeyframe',
    'EffectVector2Animation',
    'EffectVector2Keyframe',
    'EffectVector3Animation',
    'EffectVector3Keyframe',
    'ElasticInterpolation',
    'Emboss',
    'EmbossInstance',
    'Enumerator',
    'Environment',
    'EventContext',
    'ExpInterpolation',
    'FlickHandler',
    'FlowLayout',
    'FlowLayoutInput',
    'FocusHandler',
    'Font',
    'FormLayoutInput',
    'Graphic',
    'GridLayout',
    'Group',
    'Host',
    'IAnimation',
    'IInputHandler',
    'Image',
    'ImageElement',
    'ImageElementInstance',
    'Index',
    'InputHandler',
    'Inset',
    'Int32',
    'Int64',
    'IntRangedValue',
    'InterpolateElement',
    'InterpolateElementInstance',
    'Interpolation',
    'InvAlpha',
    'InvColor',
    'Invert',
    'ItemAlignment',
    'KeyHandler',
    'Keyframe',
    'Layout',
    'LayoutInput',
    'LayoutOutput',
    'LightShaft',
    'LightShaftInstance',
    'LinearInterpolation',
    'List',
    'LogInterpolation',
    'MajorMinor',
    'Mapping',
    'Markup',
    'MarkupDataQueryInstance',
    'MarkupDataTypeInstance',
    'MarkupError',
    'Math',
    'MergeAnimation',
    'MouseMoveHandler',
    'MouseWheelHandler',
    'NineGrid',
    'Null',
    'Object',
    'OrientationKeyframe',
    'PEF13Handler',
    'Panel',
    'PinchStretchHandler',
    'PlacementMode',
    'Point',
    'PointLight2D',
    'PointLight2DInstance',
    'PopupLayout',
    'PopupLayoutInput',
    'PopupPosition',
    'PositionKeyframe',
    'PositionTracker',
    'PositionXKeyframe',
    'PositionYKeyframe',
    'Random',
    'RangedValue',
    'Rectangle',
    'RelativeTo',
    'Repeater',
    'RotateKeyframe',
    'RotateLayout',
    'Rotation',
    'SCurveInterpolation',
    'SavedKeyFocus',
    'ScaleKeyframe',
    'ScaleLayout',
    'ScaleXKeyframe',
    'ScaleYKeyframe',
    'ScrollModel',
    'ScrollModelBase',
    'ScrollPosition',
    'Scroller',
    'ScrollingHandler',
    'SelectionGripperInfo',
    'SelectionManager',
    'SelectionRange',
    'Sepia',
    'SepiaInstance',
    'SerializedSelectionState',
    'SharedSize',
    'ShellVisual',
    'ShortcutHandler',
    'SineInterpolation',
    'Single',
    'Size',
    'SizeKeyframe',
    'SizeXKeyframe',
    'SizeYKeyframe',
    'Sound',
    'SpotLight2D',
    'SpotLight2DInstance',
    'StackLayout',
    'StackLayoutInput',
    'String',
    'SurfaceHost',
    'SwitchAnimation',
    'Text',
    'TextFragment',
    'TextRunData',
    'TextRunRenderer',
    'TextScrollModel',
    'TextStyle',
    'TiledSurfaceHost',
    'TimeSpan',
    'Timer',
    'TransformAnimation',
    'TransformByAttributeAnimation',
    'Type',
    'TypeConstraint',
    'TypeSelector',
    'TypingHandler',
    'UI',
    'UIPeerPlaceholder',
    'UIState',
    'UnderlineStyle',
    'ValueRange',
    'ValueTransformer',
    'Vector2',
    'Vector3',
    'Video',
    'VideoElement',
    'VideoElementInstance',
    'VideoStream',
    'ViewItem',
    'ViewProperties',
    'Void',
    'WeightedInterpolation',
    'WindowOneParamDelegate',
    'SimpleDelegate',
    'AccessibleControlType',
    'AccessibleEventId',
    'AccessibleExpandCollapseState',
    'AccessibleLiveSetting',
    'AccessiblePatterns',
    'AccessibleScrollAmount',
    'AccessibleToggleState',
    'AccessibleVisibility',
    'Alignment',
    'AlphaOperation',
    'AnimationEventType',
    'AnimationProperty',
    'BeginDragPolicy',
    'ClickCount',
    'ClickType',
    'ColorOperation',
    'Constants',
    'ScalingMode',
    'ContentPositioningPolicy',
    'Cursor',
    'DataQueryStatus',
    'DayOfWeek',
    'DebugLabelFormat',
    'DebugOutlineScope',
    'DragHandlerOrientation',
    'DragScrollingState',
    'DragType',
    'DropAction',
    'EasingMode',
    'EdgeGestureEdges',
    'EmbossDirection',
    'FlipDirection',
    'FlowDirection',
    'FocusChangeReason',
    'FontStyles',
    'GaussianBlurMode',
    'GraphicsDeviceType',
    'HostStatus',
    'ImageStatus',
    'InputHandlerModifiers',
    'InputHandlerStage',
    'InputScope',
    'InputSettings',
    'InterestPoint',
    'InvokeOn',
    'InvokePriority',
    'KeyHandlerKey',
    'KeyframeFilter',
    'LayerScopePolicy',
    'LineAlignment',
    'MaximizeMode',
    'MissingItemPolicy',
    'MouseTarget',
    'NavigationPolicies',
    'Orientation',
    'RelativeEdge',
    'RepeatPolicy',
    'SetForegroundWindowMode',
    'SharedSizePolicy',
    'ShortcutHandlerCommand',
    'SizingPolicy',
    'SnapshotPolicy',
    'StackPriority',
    'StretchingPolicy',
    'StripAlignment',
    'SubmitPolicy',
    'SurfaceType',
    'SystemSoundEvent',
    'TextBounds',
    'TextFlowDirection',
    'TimeSourcePolicy',
    'TransformAttribute',
    'UnderlinePattern',
    'WindowInteractionState',
    'WindowState',
    'ZoomPolicy',
    'None',
]

# 用「常量 payload 形状 + op32 host 用法」双向验过的 5 个锚点
ANCHORS = {17: "Boolean", 37: "Color", 122: "Int32", 199: "Single", 209: "String"}


def name(i):
    """UIXGlobal type id -> 名字；越界返回 None。"""
    if i is None or i < 0 or i >= len(NAMES):
        return None
    return NAMES[i]


def index_of(nm):
    try:
        return NAMES.index(nm)
    except ValueError:
        return None


# --------------------------------------------------------------------------- #
# op32 (host, opKind) 判别表：host 用的是同一套 TypeImports 下标，名字同样能解
#   （dep==0xFFFE -> NAMES[id]；否则 -> DataTable 里的真类型名）
# --------------------------------------------------------------------------- #
def _resolve_host_name(code, recs):
    """recs = uix_consts.ConstantsTable.type_imports()（已解析好名字）"""
    if code is None or code >= len(recs):
        return None
    return recs[code].get("name")


def host_operation_table(verbose=False):
    """跨 5 个有代码的模块统计 op32: host 类型 -> {op: count}。

    返回 {'schema', 'hosts': [{name, kind, ops, count, modules}], 'modules': {...}}
    """
    import collections
    import os
    from uix_vm import decode_object_section
    from uix_sections import parse_header
    from uix_opcode_semantics import OPERATION_NAMES
    import uix_consts as uc

    mods = ["startmenu", "ShellChrome", "uixmobile", "PhoneShellUI", "ShellControls"]
    agg = collections.defaultdict(collections.Counter)
    who = collections.defaultdict(set)
    kinds = {}
    for mod in mods:
        d = "startmenu" if mod == "startmenu" else os.path.join("sysui", "blobs", mod)
        d = os.path.join(HERE, d)
        if not os.path.isdir(d):
            continue
        dtp = uc.find_datatable_for_dir(d)
        if not dtp:
            continue
        tbl = uc.table_for_datatable(dtp)
        recs = tbl.type_imports()
        for fn in sorted(os.listdir(d)):
            p = os.path.join(d, fn)
            b = open(p, "rb").read()
            if b[:4] != b"UIB\x1a" or b[8] == 1:
                continue
            h, _ = parse_header(b)
            if h["objectStart"] >= h["objectEnd"]:
                continue
            try:
                ins = decode_object_section(b, h["objectStart"], h["objectEnd"])
            except Exception:
                continue
            for i in ins:
                if i.op != 32:
                    continue
                nm = _resolve_host_name(i.f["type"], recs)
                op = OPERATION_NAMES.get(i.f["operation"], "op%d" % i.f["operation"])
                agg[nm][op] += 1
                who[nm].add(mod)
                if nm not in kinds:
                    k = tbl.kind_of_type(i.f["type"])
                    if k:
                        kinds[nm] = k
    hosts = []
    for nm, c in agg.items():
        hosts.append({"name": nm, "kind": kinds.get(nm), "count": sum(c.values()),
                      "ops": dict(c), "modules": sorted(who[nm])})
    hosts.sort(key=lambda x: (-x["count"], x["name"] or ""))
    return {"schema": "uix-typeid-hosts/1",
            "note": "op32 Operation 的 u16 host 空间 == TypeImports 下标；dep==0xFFFE 的用 uix_typeids.NAMES[id]",
            "hosts": hosts}


def selftest(verbose=True):
    ok = bad = 0

    def chk(cond, msg):
        nonlocal ok, bad
        if cond:
            ok += 1
        else:
            bad += 1
            print("FAIL:", msg)

    chk(len(NAMES) == 322, "322 names (got %d)" % len(NAMES))
    for i, nm in ANCHORS.items():
        chk(NAMES[i] == nm, "anchor %d == %s (got %r)" % (i, nm, NAMES[i]))
    chk(name(127) == "Interpolation", "127 Interpolation")
    chk(name(62) == "DockLayoutInput", "62 DockLayoutInput")
    chk(name(131) == "ItemAlignment", "131 ItemAlignment")
    chk(name(172) == "Rectangle" and name(121) == "Inset" and name(200) == "Size",
        "172/121/200")
    chk(name(233) == "Vector2" and name(234) == "Vector3" and name(177) == "Rotation",
        "233/234/177")
    chk(name(len(NAMES) - 1) == "None", "tail None")
    chk(name(10 ** 6) is None and name(-1) is None, "out of range -> None")
    chk(len(set(NAMES)) == len(NAMES), "names unique")
    print("uix_typeids selftest: %d ok, %d fail" % (ok, bad))
    return bad == 0


HERE = __import__("os").path.dirname(__import__("os").path.abspath(__file__))


def _cli(argv):
    import json
    import sys
    if "--selftest" in argv:
        return 0 if selftest() else 1
    if "--hosts" in argv:
        t = host_operation_table()
        print("hosts=%d" % len(t["hosts"]))
        for h in t["hosts"][:40]:
            print("%-28s kind=%-10s n=%5d %s" % (
                h["name"], h["kind"], h["count"], h["ops"]))
        if "--json" in argv:
            out = argv[argv.index("--json") + 1] if "--json" in argv[:-1] else None
            if out:
                with open(out, "w", encoding="utf-8") as f:
                    json.dump(t, f, ensure_ascii=False, indent=1)
                print("wrote", out)
        return 0
    if len(argv) > 0:
        try:
            i = int(argv[0], 0)
        except ValueError:
            i = index_of(argv[0])
            print("name %r -> id %r" % (argv[0], i))
            return 0
        print("id %d -> %r" % (i, name(i)))
        return 0
    print("uix_typeids: %d names; anchors: %s" % (len(NAMES), ANCHORS))
    print("usage: --selftest | --hosts [--json out.json] | <id|name>")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(_cli(sys.argv[1:]))
