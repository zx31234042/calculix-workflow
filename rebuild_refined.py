# -*- coding: utf-8 -*-
"""从 tetgen 细化的线性四面体网格重建 C3D10 输入文件（Abaqus/CalculiX 通用扁平格式）"""
import sys
import numpy as np

wd = sys.argv[1]          # 含 mesh.1.node / mesh.1.ele 的目录
prefix = sys.argv[2]      # 输出前缀（如 REF）

lines = open(wd + '/mesh.1.node').read().splitlines()
n, _, _, _ = lines[0].split()
n = int(n)
P = {}
for L in lines[1:1 + n]:
    a = L.split()
    P[int(a[0])] = (float(a[1]), float(a[2]), float(a[3]))

tets = []
for L in open(wd + '/mesh.1.ele').read().splitlines()[1:]:
    a = L.split()
    if len(a) < 5:
        continue
    try:
        tets.append([int(x) for x in a[1:5]])
    except ValueError:
        continue
print('corners', n, 'tets', len(tets))

# 边 -> 中节点
edges = {}
def mid(a, b):
    key = (a, b) if a < b else (b, a)
    if key not in edges:
        edges[key] = n + len(edges) + 1
    return edges[key]

elems = []
for t in tets:
    a, b, c, d = t
    m12 = mid(a, b); m23 = mid(b, c); m31 = mid(c, a)
    m14 = mid(a, d); m24 = mid(b, d); m34 = mid(c, d)
    elems.append([a, b, c, d, m12, m23, m31, m14, m24, m34])

print('edges(midnodes)', len(edges), 'total nodes', n + len(edges))

# 中节点坐标
for (a, b), nid in edges.items():
    xa, ya, za = P[a]; xb, yb, zb = P[b]
    P[nid] = ((xa + xb) / 2, (ya + yb) / 2, (za + zb) / 2)

# 边界条件：x≈0
endfix = [i for i, (x, y, z) in P.items() if abs(x) < 1e-6]
print('ENDFIX nodes', len(endfix))

# 边界面
from collections import Counter
faces = {}
for ei, e in enumerate(elems):
    for k in range(4):
        pass
# C3D10 面 --> 角点索引（局部 0-based）
FC = {1: (0, 1, 2), 2: (0, 3, 1), 3: (1, 3, 2), 4: (2, 3, 0)}
fc = Counter()
for e in elems:
    for k, tri in FC.items():
        key = tuple(sorted(e[i] for i in tri))
        fc[key] += 1
boundary = [k for k, v in fc.items() if v == 1]
print('boundary faces', len(boundary))

# 外表面判据: 三个角点半径都约 64.9
sel = {}
for e_i, e in enumerate(elems):
    for k, tri in FC.items():
        key = tuple(sorted(e[i] for i in tri))
        if fc[key] == 1:
            r = np.mean([np.hypot(P[c][1], P[c][2]) for c in key])
            if abs(r - 64.9) < 0.8:
                sel.setdefault(k, []).append(e_i + 1)
print('pressure faces by label', {k: len(v) for k, v in sel.items()})

out = []
out.append('*HEADING')
out.append(' %s refined C3D10 mesh (tetgen Vmax=7.26)' % prefix)
out.append('*NODE')
for i in sorted(P):
    x, y, z = P[i]
    out.append(' %d, %.6f, %.6f, %.6f' % (i, x, y, z))
out.append('*ELEMENT, TYPE=C3D10, ELSET=EALL')
for i, e in enumerate(elems):
    out.append(' %d, %s' % (i + 1, ', '.join(str(x) for x in e)))
out.append('*NSET, NSET=ENDFIX')
for k in range(0, len(endfix), 16):
    out.append(' ' + ', '.join(str(x) for x in endfix[k:k + 16]))
for k, v in sel.items():
    out.append('*ELSET, ELSET=PS%d' % k)
    for j in range(0, len(v), 16):
        out.append(' ' + ', '.join(str(x) for x in v[j:j + 16]))
out.append('*SURFACE, TYPE=ELEMENT, NAME=SOUT')
for k in sel:
    out.append(' PS%d, S%d' % (k, k))
out.append('*MATERIAL, NAME=MAT')
out.append('*ELASTIC')
out.append(' 370000., 0.22')
out.append('*DENSITY')
out.append(' 3.9e-09,')
out.append('*SOLID SECTION, ELSET=EALL, MATERIAL=MAT')
out.append('*BOUNDARY')
out.append(' ENDFIX, 1, 6')

# ---------- 屈曲 ----------
b = out + ['*STEP, NAME=BUCK, NLGEOM=NO, PERTURBATION', '*BUCKLE', ' 4, , 16, 30',
           '*DSLOAD', ' SOUT, P, 1.', '*END STEP']
open('%s/%sB.inp' % (wd, prefix), 'w').write('\n'.join(b) + '\n')
# ---------- 静力 ----------
s = out + ['*STEP, NAME=STAT, NLGEOM=NO', '*STATIC', '*DSLOAD', ' SOUT, P, 1.',
           '*EL PRINT, ELSET=EALL', ' S', '*NODE FILE', ' U', '*END STEP']
open('%s/%sS.inp' % (wd, prefix), 'w').write('\n'.join(s) + '\n')
print('written', prefix + 'B.inp', prefix + 'S.inp')

