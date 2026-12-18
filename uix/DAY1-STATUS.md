# UIX 逆向 · DAY1 进度（2026-12-18 晚）

## 已打通的链条（全部有字节级证据，见 README.md 各节）
| 步骤 | 状态 | 关键文件 |
|---|---|---|
| 格式参照（Zune UIX 4.8 源码） | ✅ | /tmp/irisrepo |
| UIB 头 / TOC | ✅ | uix_sections.py |
| 708 个 blob 命名（PE 资源偏移 1:1） | ✅ | uix_blob_names.json |
| 对象区线性反汇编（235/235，220,452 条） | ✅ | uix_disasm.py, opcode_layouts.json |
| opcode 语义（61 条）+ 栈式 VM | ✅ | uix_opcode_semantics.py, uix_vm.py |
| TypeImports（478）/ members（1317）/ symbolBlocks | ✅ | uix_sections.py |
| 常量表（每模块 datatable：startmenu 1364 条…） | ✅ | uix_consts.py |
| 全量蓝图（235 blob → JSON） | ✅ | blobj/ (254 files) |

## 关键发现
- opcode 表 61 条（Zune 47）→ WP10 版本号 1289（Zune 1012）
- 跳转 target 相对 objectStart（3121/3121 命中指令边界）
- op16 PropertyAssign 弹 2 个（parent+value）
- op37 = PushConstant（u16 → 常量表）；op32 的 u16 是「内建类型槽」（bool=4,int=16,double=21…）
- op46 JumpIfDictionaryContains(sym,u32)；op8 lookup / op9-11 write / op12-22 property
- DataTable: stringCount 3173（不是 75843 —— 那是 stringBlobSize）
- constants 表在每个模块的 datatable 里（startmenu uib_47 0x8fa2, count 1364）

## 正在做
- uix-vm：VM 从 trace 升级成「真执行 → 对象树」（trees/*.json）
## 待做
- 对象树 → 渲染（UIX 控件类型 → HTML/Canvas）
- 开始屏：STARTPAGE(uib_10) + APPLICATIONSPAGE(uib_00) + TileTemplate*
- 系统界面：ShellChrome(状态栏/AC/锁屏)、PhoneShellUI、uixmobile 控件库、ANIMATIONS
- 「入口偏移表」仍未解（目前 VM 用覆盖式扫描近似）
