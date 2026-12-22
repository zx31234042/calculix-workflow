# -*- coding: utf-8 -*-
"""从 CalculiX 的 .frd 读取节点应力，计算最大主应力并出云图（matplotlib）。
用法: python plot_frd_contour.py <job.frd> <out.png>
"""
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

frd, out = sys.argv[1], sys.argv[2]
lines = open(frd, encoding='utf-8', errors='ignore').read().splitlines()

# ---- 节点坐标 ----
i0 = next(i for i, L in enumerate(lines) if L.startswith(' -1'))
N = {}
i = i0
while i < len(lines) and lines[i].startswith(' -1'):
    L = lines[i]
    N[int(L[3:13])] = (float(L[13:25]), float(L[25:37]), float(L[37:49]))
    i += 1
print('nodes', len(N))

# ---- STRESS 块 ----
k = next(i for i, L in enumerate(lines) if L.startswith(' -4') and 'STRESS' in L)
assert '-5  SXX' in lines[k + 1] and '-5  SZX' in lines[k + 6]
rec = {}
i = k + 7
while i < len(lines) and lines[i].startswith(' -1'):
    L = lines[i]
    nid = int(L[3:13])
    v = [float(L[13 + j * 12:13 + (j + 1) * 12]) for j in range(6)]
    rec[nid] = v
    i += 1
print('stress nodes', len(rec))

ids = np.array(sorted(rec))
S = np.array([rec[k2] for k2 in ids])
T = np.zeros((len(S), 3, 3))
T[:, 0, 0] = S[:, 0]; T[:, 1, 1] = S[:, 1]; T[:, 2, 2] = S[:, 2]
T[:, 0, 1] = T[:, 1, 0] = S[:, 3]
T[:, 0, 2] = T[:, 2, 0] = S[:, 4]
T[:, 1, 2] = T[:, 2, 1] = S[:, 5]
ev = np.linalg.eigvalsh(T)
mx = ev[:, 2]
print('max principal: max %.2f  p99.9 %.2f  min %.2f' % (mx.max(), np.percentile(mx, 99.9), mx.min()))

P = np.array([N[n] for n in ids])
x = P[:, 0]; r = np.hypot(P[:, 1], P[:, 2])

fig, ax = plt.subplots(figsize=(12, 3.2))
sc = ax.scatter(x, r, c=mx, s=1.5, cmap='turbo', vmin=mx.min(), vmax=mx.max())
cb = fig.colorbar(sc, ax=ax, pad=0.01)
cb.set_label('maximum principal stress / MPa')
ax.set_xlabel('x / mm')
ax.set_ylabel('r / mm')
ax.set_title('AXNCFRP (node-cabin end axial tension), CalculiX 2.24: max principal stress  (max %.2f, p99.9 %.2f MPa)' % (mx.max(), np.percentile(mx, 99.9)))
ax.set_aspect('equal')
fig.tight_layout()
fig.savefig(out, dpi=150)
print('saved', out)

# 统计导出
with open(out.replace('.png', '_stats.txt'), 'w', encoding='utf-8') as f:
    f.write('n_nodes %d\nmax %.3f\np99.9 %.3f\nmin %.3f\n' % (len(mx), mx.max(), np.percentile(mx, 99.9), mx.min()))
