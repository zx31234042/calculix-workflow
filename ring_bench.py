# -*- coding: utf-8 -*-
"""规则结构化网格：1/4 圆环壳（r 39–65，θ 0–90°，长 344），x=0 固支，外表面 1 MPa。
和 BUCK_MCER 同几何同边界，但网格是规则（六面体→Kuhn→C3D10），以检验 22% 差异是否网格质量造成。
"""
import sys
import itertools
import numpy as np

outdir = sys.argv[1]

nr, nt, nx = 6, 18, 20
R0, R1 = 39.0, 65.0
L = 344.0
E, nu = 370000.0, 0.22

# ---- 节点 ----
idx = {}
P = []
for i in range(nr + 1):
    r = R0 + (R1 - R0) * i / nr
    for j in range(nt + 1):
        th = np.pi / 2 * j / nt
        for k in range(nx + 1):
            x = L * k / nx
            idx[(i, j, k)] = len(P) + 1
            P.append((x, r * np.cos(th), r * np.sin(th)))

tets = []
for i in range(nr):
    for j in range(nt):
        for k in range(nx):
            base = [i, j, k]
            for pm in itertools.permutations((0, 1, 2)):
                cur = base[:]
                v = [idx[tuple(cur)]]
                for a in pm:
                    cur[a] += 1
                    v.append(idx[tuple(cur)])
                pa, pc, pd, pe = [np.array(P[q - 1]) for q in v]
                if np.dot(np.cross(pc - pa, pd - pa), pe - pa) < 0:
                    v = [v[0], v[1], v[3], v[2]]
                tets.append(v)

edges = {}
def mid(a, c):
    key = (a, c) if a < c else (c, a)
    if key not in edges:
        edges[key] = len(P) + len(edges) + 1
    return edges[key]

el10 = []
for v in tets:
    a, c, d, e = v
    el10.append([a, c, d, e, mid(a, c), mid(c, d), mid(d, a),
                 mid(a, e), mid(c, e), mid(d, e)])
for (a, c), nid in edges.items():
    pa, pc = P[a - 1], P[c - 1]
    P.append(((pa[0] + pc[0]) / 2, (pa[1] + pc[1]) / 2, (pa[2] + pc[2]) / 2))

print('nodes', len(P), 'C3D10', len(el10))

def rad(n):
    x, y, z = P[n - 1]
    return np.hypot(y, z)

endfix = [n for n in range(1, len(P) + 1) if abs(P[n - 1][0]) < 1e-9]
print('ENDFIX', len(endfix))

from collections import Counter
FC = {1: (0, 1, 2), 2: (0, 3, 1), 3: (1, 3, 2), 4: (2, 3, 0)}
cnt = Counter()
for e in el10:
    for fl, tri in FC.items():
        cnt[tuple(sorted(e[q] for q in tri))] += 1

sel = {}
for ei, e in enumerate(el10):
    for fl, tri in FC.items():
        key = tuple(sorted(e[q] for q in tri))
        if cnt[key] == 1 and all(abs(rad(q) - R1) < 0.05 for q in key):
            sel.setdefault(fl, []).append(ei + 1)
print('pressure faces', {k: len(v) for k, v in sel.items()})

out = ['*HEADING', ' structured quarter-annulus shell benchmark (C3D10)']
out.append('*NODE')
for i, (x, y, z) in enumerate(P):
    out.append(' %d, %.6f, %.6f, %.6f' % (i + 1, x, y, z))
out.append('*ELEMENT, TYPE=C3D10, ELSET=EALL')
for i, e in enumerate(el10):
    out.append(' %d, %s' % (i + 1, ', '.join(str(x) for x in e)))
out.append('*NSET, NSET=ENDFIX')
for k in range(0, len(endfix), 16):
    out.append(' ' + ', '.join(str(x) for x in endfix[k:k + 16]))
for fl, v in sel.items():
    out.append('*ELSET, ELSET=PS%d' % fl)
    for k in range(0, len(v), 16):
        out.append(' ' + ', '.join(str(x) for x in v[k:k + 16]))
out.append('*SURFACE, TYPE=ELEMENT, NAME=SOUT')
for fl in sel:
    out.append(' PS%d, S%d' % (fl, fl))
out += ['*MATERIAL, NAME=MAT', '*ELASTIC', ' %.1f, %.4f' % (E, nu),
        '*SOLID SECTION, ELSET=EALL, MATERIAL=MAT',
        '*BOUNDARY', ' ENDFIX, 1, 6']

b = out + ['*STEP, NAME=BUCK, NLGEOM=NO, PERTURBATION', '*BUCKLE', ' 4, , 16, 30',
           '*DSLOAD', ' SOUT, P, 1.', '*END STEP']
open(outdir + '/RINGB.inp', 'w').write('\n'.join(b) + '\n')
s = out + ['*STEP, NAME=STAT, NLGEOM=NO', '*STATIC', '*DSLOAD', ' SOUT, P, 1.',
           '*EL PRINT, ELSET=EALL', ' S', '*END STEP']
open(outdir + '/RINGS.inp', 'w').write('\n'.join(s) + '\n')
print('written RINGB.inp / RINGS.inp')
