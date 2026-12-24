# PrePoMax → CalculiX 工作流（磁场传感器 SNMCER 复现）v2

日期：2026-12-24　工作目录：`D:\work\20261021 磁学耐压壳体\tools`
（v2 增补：官方 MCP/Python 自动化、无界面重建、PrePoMax 结果可视化后处理）

> NOTE: the scripts and commands below contain local absolute paths from the
> original workspace (`D:\work\20261021 磁学耐压壳体\...`, `C:\Users\zx312\...`);
> adjust them to your checkout. File names in `prepomax/` are the same as in `tools/`.

## 0. 结论 / 现状

- 用 PrePoMax v3.0.0（1/4 装配模型）→ 导出 inp → 脚本补对称边界/材料/压力 → 用 CalculiX 2.24
  计算 → 与报告表 24（磁场传感器 SNMCER）对比。
- **最佳数值 = 4 mm 网格 SHELLSYM5c/5d**（13,976 个 C3D20/C3D15，61,565 节点），**节点口径**：
  - Umax 0.05031 mm（报告 0.0486，+3.5%）
  - 陶瓷壳 p99.9 22.75 MPa（22.3）、p0.1 −202.4（−185.0）
  - 陶瓷壳 max 38.94（53.1）/ 端盖 max 53.58 / 61.37（81.10）—— 极值对网格/奇异敏感
  - IP 口径：p0.1 −151.6、p99.9 14.49、max 23.45、端盖 56.31 / 62.70
- 注意：4 mm 的 Tie **本就不完整**（1,244 个 "no tied MPC"）→ 有界面应力伪影（见 §4.4）。
- 3 mm compound（共节点，无 Tie）Umax 0.04198、IP p0.1 −115.3（偏小，见 §5）。
- 官方自动化（MCP server / Python API / --script）和 PrePoMax 的 Results 可视化**均已验证**。

## 1. 模型 / 数据

- 源 STEP：`磁场传感器筒体+端盖-0.25.STEP`，1/4 模型：x −10…354，y,z 0…65，r 39…65。
  对应 **SNMCER**（不是 SNECER；SNECER r 0…77）。
- 三件：Solid_part-1 筒体 (x 0–344, r 39–65)、2 左端盖 (−10–46)、3 右端盖 (298–354)。
- 材料：Al2O3 E=370000 ν=0.22；TC4 E=113800 ν=0.342。
- 边界：x=354 端面固定；对称 y=0→U2=0，z=0→U3=0。
- 载荷 15.23 MPa 的**有效面积 46,952 mm²**（4 mm deck 反推）：
  - 端盖全部边界面（CAPP2/3，各 12,109 mm²）
  - 筒体外圆柱 **r=47**（Pressure-1，22,734 mm²）；**不含**内孔 r=39。
- 报告（表 24）：p0.1 −185.0、max 53.1、p99.9 22.3、TC4 max 81.10、Umax 0.0486。

## 2. GUI 路线（cua）已做的操作 / 提示

- File→Import STEP；Material/Section/Step/Fixed-1/Pressure-1；Interaction→Search Contact Pairs（Tie）；
  Mesh Setup → Meshing Parameters → Create Mesh；Analysis→Run；File→Export→Mesh。
- 选中/改值：Meshing Parameters 的数值要**点格→Ctrl+A→键盘输入→Enter**（UIA setValue 不提交）。
- Mesh 菜单只在 **Geometry 标签**可用；Run 之后 **Monitor 窗口**挡菜单（关掉）；每个 cua 调用要重新 getWindows；
  cua 列表可能残留旧窗口 → 用 Win32 EnumWindows 看真实可见窗；Warning 框可用 PowerShell PostMessage(WM_COMMAND,IDOK)。
- Interaction→Search Contact Pairs 对话框：Distance、Adjust mesh 等。

## 3. 官方自动化（v3.0）：MCP server + pmx Python API

### 3.1 启用
- Tools → **Automation Server** → 按提示生成 **access token**（弹两次确认，Enter 才触发）
- Tools → Settings → **Automation**：Address `http://127.0.0.1:8756/mcp`，Port 8756，
  token（secret，43 char）、Read only=No、Echo to Python panel=Yes、Request timeout 30 s、Start with app=No。
- HTTP 必须是 POST JSON-RPC（GET → 405）；头：`Authorization: Bearer <token>`、`MCP-Protocol-Version: 2025-03-26`。

### 3.2 MCP 工具（15）
`get_guide, list_sessions, get_status, describe_api, read_model, read_topology, eval_expression,
run_python, get_call, cancel_call, get_history, run_job, get_job, screenshot, exit_session`

流程：get_status → read_model → read_topology → describe_api → run_python → get_history。
- `describe_api(path)`：`pmx.model.mesh`、`Model.Nodes`（“NodesAPI”有歧义会被拒）、`pmx.view.set_result_field`…
- `run_python(source)`：在 PrePoMax 的 Python 控制台作用域里执行，变量跨调用保留；返回
  output/stderr/error/failed/elapsed/recordedCommands。
- `get_history(include_journal=True)` → `journal.source` = 整段会话的 Python 源码
  （65 条命令，22,841 字符）→ 已存 [prepomax_journal_20261224.py](prepomax_journal_20261224.py)。
- `screenshot` → 返回 PNG（view 视口图，也可给路径）。

### 3.3 命令行（PrePoMax.com）
```
PrePoMax.com --script <py> -g No -x Yes -w <空工作目录> --onPrompt Accept \
             --report report.json --journal j.py --timeout 1800
```
其它：--rpc On|ReadOnly、--rpcPort、--save <pmx>、--file <step>、--noSettingsSave（脚本模式自动）
- **脚本里不能 `pmx.new_model(...)`**（会重置历史）→ 用
  `pmx.model.properties.unit_system='MM_TON_S_C'; model_space='ThreeD'` 然后 `pmx.import_file(step)`。
- **`-w` 工作目录必须是纯 ASCII 路径**：中文路径 → Gmsh `Surface 10006 does not exist` /
  “外部组件发生异常”（Netgen 的 brep 能读，Gmsh 读不了）。
- 用 `pmx.create.selection_by_ids('geometry','parts','parts',[4,5,6])` 做 mesh setup 的区域（不依赖 pick 坐标）。

### 3.4 干净重建脚本 `prepomax_clean_rebuild.py`
`import STEP → add_compound([...3 parts]) → selection_by_ids → add_meshing_parameters(max_size=3.0,
min_size=0, grading=0.3, elements_per_edge=2, elements_per_curve=2, second_order=True, ...)
→ mesh.generate(['Compound-1']) → export_mesh(['Solid_part-6','5','4'], COMP3_clean.inp) → pmx.save(...)`
- 结果 `COMP3_clean.inp` 与 cua 导出的 `COMP3.inp` **逐字节相同（除第 4 行的随机 Hash 行）**：
  10,605,914 bytes / 165,173 行。→ 全自动重建成功（ASCII workdir）。
- 中间踩的坑：空进程无模型 → 设置 properties；`new_model` 禁；中文目录 Gmsh 崩。

## 4. PrePoMax 后处理可视化（已验证）

### 4.1 打开结果 / 结构
```python
pmx.results.open(r'...\run_prepomax_sym3\SHELLSYM5d.frd')   # → 自动 view.current == 'results'
r = pmx.results.current
r.steps.get_ids()                    # [1]；step.increments：id 0 (t=0), id 1 (t=1)
inc = r.steps.first().increments.last()
inc.fields.get_names()               # ['DISP','STRESS','TOSTRAIN','FORC']
f = inc.fields.first()               # Field: name, components, get_data(), get_extremes(component)
f.get_extremes('ALL')                 # FieldExtremes(min, max, min_node_id, max_node_id, unit)
```
- **注意**：`Result.field_outputs` 是空的（count=0），要取 `increment.fields`。
- 数字一致：`DISP.get_extremes('ALL')` → **max 0.05030631 mm, node 14274** ＝ 我们 frd 解析的 Umax 0.05031；
  `STRESS.get_extremes('MISES')` → **214.2424 MPa, node 9** ＝ 自己用 frd 应力张量算的 von Mises 214.2424（node 9）。

### 4.2 视图 / 云图控制
```python
pmx.view.current                 # 'results'
pmx.view.get_result_field()      # {'field_name':'DISP','component_name':'ALL','step_id':1,'increment_id':1}
pmx.view.set_result_field('STRESS','MISES')
pmx.view.set_result_increment(step_id, inc_id)
pmx.view.deformation_factor / deformation_type / result_type ('ColorContours')
pmx.view.undeformed_model        # 'None' | 'WireframeBody' | 'SolidBody'  ← 关键
pmx.view.set_legend_range(...) / reset_legend_range() / set_orientation() / rotate() / zoom_to_fit()
pmx.view.save_image(path, ...)   # 或 MCP screenshot
```
- **`undeformed_model='WireframeBody'` 是“未变形线框”叠加显示**：在 Deformation scale factor 400 时，
  未变形线框与变形云图错位很大 → 看起来错位锯齿/怪线框。设为 **'None'** 后显示正常。
- “黄圈里的竖线”：就是**单元边（网格线）**，变形放大后被拉歪（外表面 r≈47 上 x 方向 87 列 → 87 条环向边
  投影成竖线）。不是裂纹。底部更密观感是 400×变形 + 显示叠加导致。
- 截图：MCP `screenshot` → PNG（存 `tools\prepomax_results_mises.png`, `prepomax_mises_nodeformed.png` 等）。

### 4.3 显示效果
- 默认：DISP: ALL 云图，色标 0→0.05031，Max 0.05031 mm / Node id 14274，Deformation scale factor 400。
- `set_result_field('STRESS','MISES')`：色标 0.3053→214.2 MPa，Max 214.2 MPa / Node id 9。
- 设 undeformed_model=None 后的截图正常（见 prepomax_mises_nodeformed.png）。

### 4.4 重要发现：214 MPa 的 Mises 热点是 Tie 界面伪影
- node 9/26 等 top Mises 节点坐标（317.1,0,40）/（317.1,40,0）：**r=40、x≈300–320 的内孔面**，
  且 16 个 Tie elset 的节点集（11,630 节点）**包含 node 9、26、765** → 是筒体↔右端盖的 Tie 界面。
- 4 mm 的 Tie 有 1,244 个 no tied MPC → 界面连接不完整 → 界面处局部应力斑（绿峰/蓝谷）。
- 对照 3 mm compound（共节点、无 Tie）：nodal Mises **max 98.37 MPa** @ x=16.8, r=47.2（不同位置）。
  → 214 MPa 是 Tie 界面离散化伪影，不能当真实应力引用。
- 对称面 (y=0/z=0) 上成对等值的节点只是 1/4 对称的镜像，不是边界条件加的。

## 5. inp 级脚本链（在 PrePoMax 导出之后）

| 脚本 | 作用 |
|---|---|
| add_sym_bc.py | 按坐标生成 SYM_Y/SYM_Z 的 NSET + 边界（有错 BC 时先删）|
| add_cap_pressure.py | 由 C3D20/C3D15 面拓扑找端盖暴露面 → CAPP2/3_S* elset + DLOAD 15.23 |
| build_compound_deck.py | 从 COMP.inp 拼完整 ccx deck：材料(按 bbox)、对称 BC、FIX_X、全边界面压力 |
| geo_pressure.py | 几何规则选压：端盖全部边界 + 筒体 face 质心 46<r<48（≈ r=47）→ COMP3_G（area 48,695）|
| remap_pressure*.py / remap_forward.py | 4mm 加载面 → compound 的匹配（最近邻/前向；效果差）|
| enlarge_master.py | 把 Tie master 扩为 Solid_part-1 全边界（试过，无效）|
| area_compare.py | 比较各 deck 的加载面积 |
| ccx_workflow.py | 运行 ccx（ccx_i4_static.exe）并解析 frd/dat（Umax、IP 统计）|

- 导出的 `*Static, Solver=Pardiso` → 我们的 ccx_i4_static 不支持 → 改成 `*Static` (Spooles)。
- 材料：PrePoMax 里只有一套 Al2O3 → 用 elset Solid_part-1/2/3 手工分 TC4。
- `*EL PRINT, ELSET=...` + `S` → 积分点统计（dat）；frd 是节点外推（通常更大）。
- frd DISP 行 49 字符：`-1` + 10 字符节点号 + 3×12 字符值（不是 4 分量）；C3D20 连接行折两行（id+16, 4）。

### 关键文件
- run_prepomax_sym\SHELLSYM1-3（20,498节点/4,288单元初版）；sym2\SHELLSYM4c（5mm Gmsh 3,696 单元）；
  **sym3\SHELLSYM5c / 5d（4 mm，13,976 单元，最终结果 + EL PRINT）**；
  sym4\SHELLSYM6*（3 mm，崩）；sym5\SHELLSYM7*（3mm+tie 尝试，崩）
- run_compound\COMP（粗 5,868 单元）、COMP3_*（3 mm compound 27,048 单元）、COMP3_G（几何载荷规则，Umax 0.04198）、
  COMP3_clean（从 STEP 全自动重建，与 COMP3 同）

## 6. 3 mm 崩溃 / compound 路线（要点）

- 3 mm + Tie → ccx 0xC0000005 (exit 3221225477) 11 s，.dat/.frd 0。
  tie 1348 "no tied MPC"（距离 0.011–0.017 > tol 0.01）。tolerance 0.1→1.0、Adjust=Yes、重 Search Contact Pairs
  （Distance 1 mm、Adjust mesh Yes → 新增 -1 约束、删旧）、swap master/slave、扩大 master → 仍崩。
  （4 mm 也有 1244 no tied MPC 但能跑；内存峰值 735MB 不是原因；崩在 decascading 之前。）
- Compound：重启 PrePoMax 后 Geometry→Create Compound Part→Compound-1；Create Mesh（选 Compound-1）；
  Export → COMP.inp。共节点验证：跨子体共享面 360。
- 全边界面压力→ 面积 78,680 vs 46,952 → Umax 0.01025（错，多加载内孔）。
- 载荷映射：最近邻 0.04151(91%面积)→ 放宽容差 0.03227（混入内面）→ 前向 0.02684(52%) →
  **几何规则 0.04198（端盖全边界+筒体 r≈47；面积 48,695）**。
- 3mm compound IP：壳 p0.1 −115.3、p99.9 11.42、max 14.30；端盖 17.85/16.40。
  整体低于 4mm（4mm tie 部分失效 → 偏软 + 应力尖峰）。

## 7. 对比公开项目的改进点（2026-12-24 检索）

| 项目 | 可借鉴 |
|---|---|
| PrePoMax 官方 3.0（Python API/MCP）| 已用（§3）。适合替代 cua：建材料/BC/载荷/网格/导出全可 run_python |
| [calculix-mcp-rs](https://github.com/carlomontec/calculix-mcp-rs)（Rust, 20 tools）| **mesh_check（free nodes / inverted elements / volume）**、**convergence diagnostics (.sta/.cvg)**、JSON run 报告、frd 懒查询、cgx 批处理 → 建议把「网格体检 + 收敛诊断」加入流程（我们 tie 的问题发现太晚）|
| [CalculiX-CrunchiX-MultiSolver](https://github.com/carlomontec/CalculiX-CrunchiX-MultiSolver) | 多 solver（MUMPS/PARDISO/SPOOLES）可选 + JSON telemetry → 可避 spooles 限制 |
| [ccx2paraview](https://github.com/calculix/ccx2paraview) | frd→vtk，ParaView 互通（同事查看/进一步后处理）|
| [PrePoMax-Toolkit](https://github.com/leeqido/PrePoMax-Toolkit)（非官方 fork）| CAD 前处理 Midsurface/Remove Rounds/Close Gaps、螺栓、MCP+agent skill；不是必需（无 release 要 VS 编译，.pmx 不兼容官方）|
| [pycalculix](https://github.com/spacether/pycalculix) | Python 从零建模（Gmsh）——不用，仅参考 |
| [abq2ccx](https://github.com/sandervdbroek/abq2ccx) | 已用；issue #78 的 BUCKLE 保护 |
| [CalculiX-Examples](https://github.com/calculix/CalculiX-Examples) / Dhondtguido/CalculiX | 基准/源码 |

### 具体改进建议（优先级）
1. **把官方 API 全流程化**：用 `pmx`/run_python 取代 cua（已 demo：干净的 `prepomax_clean_rebuild.py` 重建 100% 一致）。
   固定脚本 + `PrePoMax.com --script -g No -w <ASCII空目录> --report --journal` 可进 CI。
2. **加 mesh_check（自由边/负体积/翘曲）与收敛诊断**（学 calculix-mcp-rs）；把 tie/nodes 检查放进流程早期。
   例如 BEFORE 求解：统计 tie 的 no-tied 节点，>0 停止；看 *.sta/*.cvg。
3. **保存 journal + report**（get_history journal.source）进仓库/工作流记录 → 可复现/可回溯（已在 tools 下存 1 份）。
4. **后处理用 PrePoMax API（不再靠读 frd 手工）**：get_extremes 验数、set_result_field 生成云图、screenshot 保存、
   View 设置要检查 `undeformed_model`（默认 WireframeBody 会有怪线框）。
5. **统一口径**：评定时同时报 IP 与 nodal；不要引用 Tie 界面处的 Mises 峰（伪影）。
6. 可选：ccx2paraview、MultiSolver。

## 8. 坑清单（补充）
- 中文路径：Gmsh（--script 的 -w）需 ASCII；PowerShell Get-Content -Raw 读 UTF-8 会毁中文。
- `pmx.results.open` 用绝对路径；打开后 `view.current`='results'。
- `Result.field_outputs` 空 → `steps.first().increments.last().fields`。
- `undeformed_model` 默认可能是 `WireframeBody` → 变形放大时错位（“线框怪”）。
- 我们的 4mm 结果中 Mises 最大值 214 MPa = Tie 界面伪影，不是真实应力。
- cua 窗口句柄/列表问题（WINDOW_CHANGED、stale list）→ 尽量用 MCP API。
- mcp 截图存临时 `...\AppData\Local\Temp\PrePoMax\viewport_*.png`。
