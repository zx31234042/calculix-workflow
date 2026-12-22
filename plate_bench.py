# -*- coding: utf-8 -*-
"""自建基准：四边简支方形薄板，单向均匀受压（经典屈曲解析解 σcr = 4π²D/(b²t)）
网格：结构化六面体网格按 Kuhn 三角剖分成四面体 → 再升级为 C3D10。
"""
import sys
import itertools
import numpy as np

outdir = sys.argv[1]
b = 200.0      # 板宽/长 (x,y ∈ [0,b])
t = 5.0        # 厚 (z ∈ [0,t])
E = 370000.0
nu = 0.22
nx = ny = int(sys.argv[2]) if len(sys.argv)>2 else 20
nz = int(sys.argv[3]) if len(sys.argv)>3 else 3

# ---------- 节点 ----------
idx = {}
P = []
for k in range(nz + 1):
    for j in range(ny + 1):
        for i in range(nx + 1):
            idx[(i, j, k)] = len(P) + 1
            P.append((b * i / nx, b * j / ny, t * k / nz))

# ---------- Kuhn 四面体剖分 ----------
tets = []
perms = list(itertools.permutations((0, 1, 2)))
for k in range(nz):
    for j in range(ny):
        for i in range(nx):
            base = [i, j, k]
            for pm in perms:
                cur = base[:]
                v = [idx[tuple(cur)]]
                for a in pm:
                    cur[a] += 1
                    v.append(idx[tuple(cur)])
                pa, pc, pd, pe = [np.array(P[k-1]) for k in v]
                vol = np.dot(np.cross(pc-pa, pd-pa), pe-pa)
                if vol < 0:
                    v = [v[0], v[1], v[3], v[2]]
                tets.append(v)

# ---------- 升级为 C3D10 ----------
edges = {}
def mid(a, c):
    key = (a, c) if a < c else (c, a)
    if key not in edges:
        edges[key] = len(P) + len(edges) + 1
    return edges[key]

el10 = []
for v in tets:
    a, c, d, e = v
    el10.append([a, c, d, e,
                 mid(a, c), mid(c, d), mid(d, a),
                 mid(a, e), mid(c, e), mid(d, e)])
for (a, c), nid in edges.items():
    pa, pc = P[a - 1], P[c - 1]
    P.append(((pa[0] + pc[0]) / 2, (pa[1] + pc[1]) / 2, (pa[2] + pc[2]) / 2))

# 坐标修正：中节点按端点平均（上面 P 已加）
print('nodes', len(P), 'C3D10', len(el10))

# ---------- 集合 ----------
def x_of(n): return P[n - 1][0]
def y_of(n): return P[n - 1][1]
def z_of(n): return P[n - 1][2]

edge_nodes = [n for n in range(1, len(P) + 1)
              if abs(x_of(n)) < 1e-9 or abs(x_of(n) - b) < 1e-9
              or abs(y_of(n)) < 1e-9 or abs(y_of(n) - b) < 1e-9]
x0_face = [n for n in range(1, len(P) + 1) if abs(x_of(n)) < 1e-9]
xb_face_elems = set()
# 面单元：x=b 面上的面 ← 找面三角元素（角点全在 x=b）
# 简化：直接把 x=b 面的所有边界面定义出来
# 用 *SURFACE 需要 element, face label。用无 *SURFACE 的 *DLOAD: <elset>, P 不可行 → 建 surface
face_nodes_xb = set(n for n in range(1, len(P) + 1) if abs(x_of(n) - b) < 1e-9)
# 识别与 x=b 面相接的单元
FC = {1: (0, 1, 2), 2: (0, 3, 1), 3: (1, 3, 2), 4: (2, 3, 0)}
sel = {}
for ei, e in enumerate(el10):
    for fl, tri in FC.items():
        if all(abs(x_of(e[i]) - b) < 1e-9 for i in tri):
            sel.setdefault(fl, []).append(ei + 1)

head = []
head.append('*HEADING')
head.append(' benchmark: simply supported square plate under uniaxial compression (C3D10)')
head.append('*NODE')
for i, (x, y, z) in enumerate(P):
    head.append(' %d, %.6f, %.6f, %.6f' % (i + 1, x, y, z))
head.append('*ELEMENT, TYPE=C3D10, ELSET=EALL')
for i, e in enumerate(el10):
    head.append(' %d, %s' % (i + 1, ', '.join(str(x) for x in e)))
head.append('*NSET, NSET=EDGE')
for k in range(0, len(edge_nodes), 16):
    head.append(' ' + ', '.join(str(x) for x in edge_nodes[k:k + 16]))
head.append('*NSET, NSET=XFACE0')
for k in range(0, len(x0_face), 16):
    head.append(' ' + ', '.join(str(x) for x in x0_face[k:k + 16]))
for fl, v in sel.items():
    head.append('*ELSET, ELSET=PX%d' % fl)
    for k in range(0, len(v), 16):
        head.append(' ' + ', '.join(str(x) for x in v[k:k + 16]))
head.append('*SURFACE, TYPE=ELEMENT, NAME=PXLOAD')
for fl in sel:
    head.append(' PX%d, S%d' % (fl, fl))
head.append('*MATERIAL, NAME=MAT')
head.append('*ELASTIC')
head.append(' %.1f, %.4f' % (E, nu))
head.append('*SOLID SECTION, ELSET=EALL, MATERIAL=MAT')
head.append('*BOUNDARY')
head.append(' EDGE, 3, 3')
head.append(' XFACE0, 1, 1')
head.append(' %d, 2, 2' % idx[(0, 0, 0)])

stepB = ['*STEP, NAME=BUCK, NLGEOM=NO, PERTURBATION', '*BUCKLE', ' 4, , 16, 30',
         '*DSLOAD', ' PXLOAD, P, 1.', '*END STEP']
open(outdir + '/PLATB.inp', 'w').write('\n'.join(head + stepB) + '\n')

stepS = ['*STEP, NAME=STAT, NLGEOM=NO', '*STATIC', '*DSLOAD', ' PXLOAD, P, 1.',
         '*EL PRINT, ELSET=EALL', ' S', '*NODE FILE', ' U', '*END STEP']
open(outdir + '/PLATS.inp', 'w').write('\n'.join(head + stepS) + '\n')
print('written PLATB.inp / PLATS.inp')

D = E * t ** 3 / (12 * (1 - nu ** 2))
sig_cr = 4 * np.pi ** 2 * D / (b ** 2 * t)
print('analytic sigma_cr = %.1f MPa' % sig_cr)
print('total load on x=b face (p=1): %.1f N  (area %.1f mm2)' % (b * t, b * t))



