# Validation notes (CalculiX 2.24 vs Abaqus 2022)

All models are C3D10 quadratic tetrahedra. ccx runs used `ccx_i4_static.exe` (2.24
Windows package). Values are in MPa unless noted.

## 1. Static — agreement to ~0.01 %

**AXNCFRP** (tube end under axial tension, 79,785 C3D10, 133,342 nodes, no tie)

| quantity | Abaqus | CalculiX |
|---|---|---|
| max principal stress | 132.3 | 132.25 |
| p99.9 principal stress | 124.0 | 124.00 |
| Umax | 0.4623 mm | 0.46266 mm |

**BUCK_MCER** (14,705 C3D10, 25,128 nodes, 1 MPa external pressure, ENDFIX encastre)

| quantity | Abaqus | CalculiX |
|---|---|---|
| max principal max | 350.290 | 350.272 |
| p99.9 | 259.360 | 259.367 |
| min principal p0.1 | −301.480 | −301.464 |
| Umax | 3.25656 mm | 3.25656 mm |

Same model refined with tetgen (88,170 C3D10, 150,934 nodes): max / p99.9 / p0.1min
Abaqus 378.266 / 275.900 / −316.057, ccx 378.252 / 275.886 / −316.082.

## 2. Buckling — difference explained by pressure load stiffness

BUCK_MCER buckling factors:

| | coarse (14,705) | refined (88,170) |
|---|---|---|
| Abaqus mode 1 | 93.845 | 94.641 |
| ccx mode 1 | 73.585 | 73.671 |

Both converge with refinement; the gap stays at ≈22 % for mode 1 (5–8 % for modes 2–4).

**Cause**: with the pressure replaced by statically equivalent nodal forces
(`pressure2cload.py`) in *both* solvers:

| load applied as | Abaqus | CalculiX |
|---|---|---|
| `*DSLOAD P` | 93.845 | 73.585 |
| equivalent `*CLOAD` | 73.830 | 73.629 |

Abaqus `*BUCKLE` includes load stiffness (follower-pressure) terms, CalculiX does not.

**Maintainer feedback on issue #78 (corrects an earlier claim here).** The maintainer
confirmed on ccx 2.23/2.24 that `*BUCKLE` uses only the stress stiffness and that ccx has
no input to add load stiffness. But ccx is **not** generally conservative: for a closed
ring under external pressure ccx gives 4 EI/R³ (load direction kept) while the correct
pressure value is 3 EI/R³ — ccx is a third too high. For a panel clamped at one end and
free at the other the factor of neither program should be trusted (load stiffness at a
free loaded edge is non-symmetric; Abaqus keeps only the symmetric part and warns); a
thin quarter arch held like that has no in-plane buckling load at all and simply bends
under pressure from the start. So the 73.6 vs 93.8 comparison above should **not** be
read as a safety margin. A meaningful ccx check of pressure buckling is a slightly
imperfect model loaded past the factor in an NLGEOM `*STATIC` step — there ccx's
pressure does follow the surface (on a ring this gives 2.99 EI/R³).

**`*BUCKLE` data line.** The maintainer also confirmed that abq2ccx used to pass
Abaqus' number-of-vectors/iterations through, while ccx reads other things in those
fields; some values give wrong factors or factors of 0 with exit 0 (a later abq2ccx
stops passing them on and writes a tighter accuracy for ccx's own solver). Reproduced
on our structured ring benchmark (Windows ccx 2.24): `4, , 24, 120` leaves mode 1 at
277.387 but gives modes 2–4 = 379.526 / 390.951 / 414.718 versus 379.535 / 415.862 /
445.911 for `4, , 16, 30`. The earlier "exit 0, no output" observation did **not**
reproduce — the same deck now prints all four factors (saved stdout in
`tools/ccx/run_ring/RING_24120.stdout.txt`); reported in issue #78.

Checks done: mesh quality of the original mesh is good (mean-ratio median 0.877,
aspect ratio median 1.5, max 7); static solution is identical on the same mesh.

## 3. Benchmarks

**Simply supported square plate** (200×200×5 mm, E=370 000, ν=0.22, 57,600 C3D10,
uniaxial compression, w=0 on all edge nodes): ccx 941.12, Abaqus 944.03 (0.3 %).
Kirchhoff thin-plate reference σcr = 4π²D/(b²t) = 799.5 MPa; both FE values are ~18 %
higher because the discrete edge support is rotationally stiffer than ideal simple
support. The two solvers agree on the same model.

**Structured quarter-annulus shell** (r 39–65, θ 0–90°, L 344 mm, 12,960 C3D10,
encastre x=0, 1 MPa outside): ccx 277.39, Abaqus 423.57 — but Abaqus also returned
negative eigenvalues; the reconstructed geometry/BC was not fully equivalent to the
original model, so this comparison is inconclusive.

## 4. Contact (open point)

A contact (`*CONTACT PAIR`, surface-to-surface, linear pressure–overclosure 1e5)
variant of an assembly with two tie interfaces ran cleanly and produced
`CONTACT` datasets (CPRESS max 41.3 MPa, COPEN min −4.1e−4 mm), but its stresses were
about an order of magnitude lower than the reference values from the report
(ceramic p0.1 −26.4 vs −251.2 MPa, Umax 0.0085 vs 0.073 mm). The cause was not
identified (suspected model-version mismatch of the reference numbers); **the contact
model is not validated**.

## 5. Interoperability checks (external tools)

* **abq2ccx 1.8.1** (PyPI) on the AXNCFRP deck: 133 342 nodes / 79 785 C3D10 converted
  with 0 warnings, 7 notes (TRVEC→*CLOAD, OUTPUT→NODE FILE/EL PRINT mappings). ccx run
  exit 0, Umax 0.46233 mm vs 0.46266 mm with the repo's local converter (Abaqus 0.4623).
  The abq2ccx output requests give frd datasets DISP, STRESS, TOSTRAIN, FORC, ERROR
  (no integration-point `*EL PRINT S`, so the percentile statistics in §1 need the
  output requests of the local conversion).
* **ccx2paraview** on that frd → `AXNC.vtu` (37.7 MB) with point fields
  `S_Mises`, `S_Principal` (4 comp), `E_Mises`, `E_Principal`, `U`, `RF`, `ERROR`
  (vtk 9.3.1 required; vtk 9.7.3 gave a DLL load error in this environment).

## 6. PrePoMax path — SNMCER magnetic-field sensor (2026-12-24)

A 1/4 model of the magnetic-field sensor (SNMCER: x −10…354, r 39…65; ceramic shell
+ two TC4 end caps; 15.23 MPa; see `prepomax/PREPOMAX_WORKFLOW.md`) was built in
PrePoMax v3.0.0 and solved with ccx via the exported deck. Reference: report Table 24.

**4 mm mesh** (13,976 C3D20/C3D15, 61,565 nodes), nodal statistics:
Umax 0.05031 mm (ref 0.0486); shell p99.9 22.75 MPa (22.3); shell p0.1 −202.4 MPa
(−185.0); shell max 38.94 (53.1); cap max 53.58 / 61.37 (81.10).
Integration-point statistics: shell p0.1 −151.6, p99.9 14.49, max 23.45; caps 56.31 /
62.70 MPa.

Caveats:

* The 4 mm Tie has 1,244 "no tied MPC" nodes (partial connection) → softer interface.
  Its max Mises (214.24 MPa, node 9, r=40, x≈317) lies on the Tie interface and is an
  interface artefact. The 3 mm conforming compound model (shared nodes, no Tie) gives
  nodal Mises max 98.37 MPa at x=16.8, r=47.2 — do not quote 214 MPa as a real stress.
* The 3 mm compound model gives Umax 0.04198 mm and IP p0.1 −115.3 MPa — uniformly
  lower than the 4 mm tie model. The 4 mm numbers are the accepted comparison.
* PrePoMax Results API verified: `DISP.get_extremes('ALL')` → 0.05030631 mm at node
  14274; `STRESS.get_extremes('MISES')` → 214.2424 MPa at node 9 — same as our own
  frd parsing. Fields are on `steps.first().increments.last().fields` (the Result-obj
  `field_outputs` is empty). Set `pmx.view.undeformed_model = None` before a
  screenshot (its default `WireframeBody` overlay looks like a stray wireframe at a
  400× deformation scale).
