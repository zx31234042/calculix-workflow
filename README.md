# calculix-workflow

A small, scriptable **Abaqus → CalculiX (ccx) → cgx** workflow for validating that an
existing Abaqus FE model can be solved and post-processed with open-source CalculiX.

It was built during a solver-replacement study (static, buckling and contact models
imported from Abaqus input decks) and contains the pieces that actually worked.

## What it does

| Step | How |
|---|---|
| Convert Abaqus input | `abq2ccx.py` — flattens `*Part/*Instance/*Assembly`, expands sets/surfaces, maps boundary conditions (`ENCASTRE`→1..6, `PINNED`, symmetry), materials, `*TIE`, `*BUCKLE` etc. |
| Load conversion | `trvec2cload.py` — `*DSLOAD ... TRVEC` traction on quadratic triangular faces → consistent `*CLOAD` (mid-side nodes get `t*A/3`). `pressure2cload.py` — uniform pressure → `*CLOAD` (used to test load-stiffness effects). |
| Run | `ccx_i4_static.exe -i JOB` (CalculiX 2.24 Windows package) |
| Parse `.dat` | principal-stress statistics at **integration points** (max, p99.9, p0.1, min), buckling `MODE NO / BUCKLING FACTOR` table |
| Parse `.frd` | dataset list, `DISP` → Umax, `CONTACT` → `COPEN`/`CPRESS`/`CSLIP`/`CSHEAR` min/max |
| `--derive` | computes nodal **MPRI** (max principal) and **VONM** (von Mises) and appends them as extra datasets to `*_mp.frd`, so cgx can contour them (cgx has no built-in invariants) |
| `--shot` | automated cgx PNG: `cgx -b cmds.fbd` + Win32 `PrintWindow` capture (`cgx_shot.ps1`); dataset may be given by name (`MPRI:1`, `CONTACT:4`) |
| Benchmarks | `plate_bench.py` (simply supported square plate, buckling), `ring_bench.py` (structured quarter-annulus shell), `rebuild_refined.py` (tetgen-refined C3D10), `plot_frd_contour.py` (optional matplotlib contour) |

## Quick start

Requirements: Windows, Python ≥3.9 with `numpy`, CalculiX 2.24 binaries
(`ccx_i4_static.exe`, `cgx_STATIC.exe`), PowerShell 5.1 for the screenshot helper.

```bat
set CCX_EXE=D:\path\to\calculix_2.24_4win\ccx_i4_static.exe
set CGX_EXE=D:\path\to\calculix_2.24_4win\cgx_STATIC.exe

python ccx_workflow.py run\AXNC.inp --from-abq ORIG.inp --derive --shot MPRI:1
```

or put the `ccx_i4_static.exe` / `cgx_STATIC.exe` under `ccx\calculix_2.24_4win\`
next to the scripts (the default lookup path).

```
python ccx_workflow.py JOB.inp [--from-abq ORIG.inp] [--no-run] [--derive]
                              [--shot DS,E ...]     DS can be a dataset name or index
```

- `--from-abq ORIG.inp` : `abq2ccx` → `<stem>_raw.inp`; if `*DSLOAD … TRVEC` then
  `trvec2cload` → `<stem>.inp`; if `*CONTACT PAIR` then `*CONTACT FILE / CDIS, CSTRESS`
  is inserted before `*END STEP` (also done automatically for any input that needs it).
- `--derive` : creates `<stem>_mp.frd`; following `--shot` uses that file.
- Writes `<stem>_summary.txt` with the parsed numbers.

## Notes and known limitations

- **Buckling / pressure load stiffness** (confirmed by the abq2ccx maintainer, issue #78).
  CalculiX `*BUCKLE` uses only the stress stiffness and has no input that adds the load
  stiffness of follower loads; Abaqus `*BUCKLE` adds it. On our quarter-arch model the
  first factor was 73.6 MPa in ccx vs 93.8 MPa in Abaqus, and replacing the pressure by
  statically equivalent nodal forces in **both** solvers gave ≈73.6–73.8 MPa, which
  isolates the cause.
  **Do not conclude that ccx is conservative — the sign depends on the model.** For a
  closed ring under external pressure ccx gives 4 EI/R³ (load direction kept) while the
  correct pressure value is 3 EI/R³: ccx is a third too *high*. Also, for a panel
  clamped at one end and free at the other neither program's factor should be trusted
  (load stiffness at a free loaded edge is non-symmetric; Abaqus keeps only the
  symmetric part and warns). A thin quarter arch held like that has no in-plane buckling
  load at all — under pressure it bends steadily from the start. A meaningful ccx check
  of pressure buckling is a slightly imperfect model loaded past the factor in an
  NLGEOM `*STATIC` step (there ccx's pressure follows the surface; on the ring this
  gives 2.99 EI/R³).
- **`*BUCKLE` data line: ccx reads it differently from Abaqus.** abq2ccx used to pass
  Abaqus' number-of-vectors and iterations fields through; ccx reads other things in
  these fields and some values give wrong factors or factors of 0 with exit 0 (the
  maintainer will stop passing them on and write a tighter accuracy for ccx's own
  solver instead). Reproduced on our ring benchmark (Windows ccx 2.24): `4, , 24, 120`
  leaves mode 1 unchanged (277.387) but changes modes 3/4 (390.95 / 414.72 vs
  415.86 / 445.91 with `4, , 16, 30`). An earlier "exit 0, no output" observation
  could **not** be reproduced — the same deck now prints all four factors; this is
  reported in issue #78.
- **`*TIE`** from the Abaqus model did not survive conversion: node-to-surface
  tolerances of 1 mm introduced non-positive Jacobians, and small tolerances tied only a
  fraction of nodes. The workaround tried was `*CONTACT PAIR` (surface to surface).
- cgx's own `hcpy` produced blank (legend-only) screenshots in this environment and
  `hcpy png` additionally needs ImageMagick; `cgx_shot.ps1` therefore captures the
  cgx window with Win32 `PrintWindow(..., PW_RENDERFULLCONTENT)`.
- `plot_frd_contour.py` needs matplotlib (optional). Note that `.frd` values are
  extrapolated/averaged nodal values; report-level percentile statistics must use the
  integration-point values from `.dat`.
- `cgx_shot.ps1` must be run with `-ExecutionPolicy Bypass`; keep it saved as UTF-8 **with BOM**.

## Validation summary

See [VALIDATION.md](VALIDATION.md) for the numbers (static agreement ~0.01 %;
buckling difference explained by load stiffness, with the conservativeness correction
from issue #78; plate/ring benchmarks).

## Related projects (and credits)

Thanks to the following projects — they do parts of this job far better than the
small scripts here, and they are what this repo recommends for real use:

- **[sandervdbroek/abq2ccx](https://github.com/sandervdbroek/abq2ccx)** — a much more
  complete Abaqus → CalculiX converter (single file, dependency-free, PyPI `abq2ccx`,
  validated against NAFEMS benchmarks and a 1022-deck corpus, handles mesh generation,
  assemblies, constraints, `*TIE`, traction→nodal loads, …).
  `--from-abq` now uses it by default when installed (`pip install abq2ccx`,
  `--converter abq2ccx|local|auto`); the repo's `abq2ccx.py` stays as a minimal local
  fallback.  Test on the AXNCFRP deck (133 342 nodes / 79 785 C3D10): converted with
  abq2ccx 1.8.1 (0 warnings) → ccx exit 0, Umax 0.46233 mm (local converter 0.46266,
  Abaqus 0.4623).
- **[calculix/ccx2paraview](https://github.com/calculix/ccx2paraview)** — `.frd` → vtk/vtu
  with von Mises **and principal stress** fields for ParaView (`S_Mises`, `S_Principal`,
  `E_*`, `U`, `RF` verified). `pip install ccx2paraview vtk` then
  `python -m ccx2paraview JOB.frd vtu`. Recommended for contour plots (cgx has no
  stress invariants, hence the MPRI/VONM dataset trick in this repo).
- **[PrePoMax/PrePoMax](https://github.com/PrePoMax/PrePoMax)** — GUI pre/post processor
  for CalculiX.
- **[calculix/CalculiX-Examples](https://github.com/calculix/CalculiX-Examples)** — cgx/ccx
  examples (useful reference for cgx scripting).
- **[Dhondtguido/CalculiX](https://github.com/Dhondtguido/CalculiX)** — the solver source.

`ccx_workflow.py --from-abq` 默认用 PyPI 的 `abq2ccx`（装了的话）；`abq2ccx.py` /
`trvec2cload.py` 作为本地后备保留。云图建议用 `ccx2paraview` 输出 vtu 后用 ParaView 看。

## License

MIT — see [LICENSE](LICENSE).
