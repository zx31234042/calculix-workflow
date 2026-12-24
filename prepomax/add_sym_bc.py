# -*- coding: utf-8 -*-
"""把 PrePoMax 导出的 inp 里那条误加在内孔上的 Displacement_Rotation-1 删掉，
改按节点坐标添加 1/4 对称面的对称边界：
   y == 0 的节点 -> *Nset SYM_Y -> U2 = 0
   z == 0 的节点 -> *Nset SYM_Z -> U3 = 0
用法: python add_sym_bc.py in.inp out.inp
"""
import sys

src, dst = sys.argv[1], sys.argv[2]
lines = open(src, encoding='utf-8', errors='ignore').read().splitlines()

# ---- 节点坐标 ----
i = next(k for k, L in enumerate(lines)
         if L.strip().upper().startswith('*NODE')
         and 'FILE' not in L.upper() and 'PRINT' not in L.upper())
P = {}
j = i + 1
while j < len(lines) and not lines[j].strip().startswith('*'):
    t = lines[j].split(',')
    if len(t) >= 4:
        try:
            P[int(t[0])] = (float(t[1]), float(t[2]), float(t[3]))
        except ValueError:
            pass
    j += 1
print('nodes:', len(P))

tol = 1e-6
sym_y = sorted(n for n, (x, yy, zz) in P.items() if abs(yy) < tol)
sym_z = sorted(n for n, (x, yy, zz) in P.items() if abs(zz) < tol)
print('SYM_Y (y==0):', len(sym_y), ' SYM_Z (z==0):', len(sym_z))

# ---- 删除 Displacement_Rotation-1 的 BC 块 ----
if any('Name: Displacement_Rotation-1' in L for L in lines):
    k = next(k for k, L in enumerate(lines) if 'Name: Displacement_Rotation-1' in L)
    b = next(t for t in range(k + 1, len(lines)) if lines[t].strip().upper().startswith('*BOUNDARY'))
    e = b + 1
    while e < len(lines) and lines[e].strip() and not lines[e].strip().startswith('*'):
        e += 1
    lines = lines[:k] + ['*Boundary', 'SYM_Y, 2, 2', 'SYM_Z, 3, 3'] + lines[e:]
else:
    idx = next(i for i, l in enumerate(lines) if 'Internal_Selection-1_Fixed-1,' in l)
    lines = lines[:idx + 1] + ['SYM_Y, 2, 2', 'SYM_Z, 3, 3'] + lines[idx + 1:]
    print('no wrong BC found - inserted SYM lines after the Fixed-1 boundary line')

# ---- 插入 NSET 定义（放到 *Step 之前）----
s = next(k2 for k2, L in enumerate(lines) if L.strip().upper().startswith('*STEP'))
blk = []
for nm, ids in (('SYM_Y', sym_y), ('SYM_Z', sym_z)):
    blk.append('*Nset, Nset=%s' % nm)
    for q in range(0, len(ids), 16):
        blk.append(' ' + ', '.join(str(x) for x in ids[q:q + 16]))
lines = lines[:s] + blk + lines[s:]

open(dst, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
print('written', dst)
