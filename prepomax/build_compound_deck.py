# -*- coding: utf-8 -*-
"""把 PrePoMax 导出的 compound 共节点网格 COMP.inp 拼成可算的 ccx deck:
 - 材料/截面: 筒体(bbox 最长) = Al2O3_ceramic, 其余两个 = TC4
 - 对称边界: y==0 -> U2=0, z==0 -> U3=0; x==max 端面全固定
 - 压力: 所有子体的全部边界面 15.23 MPa (compound 无 Tie, 界面已共节点)
 - EL PRINT: 每子体积分点应力
用法: python build_compound_deck.py COMP.inp OUT.inp
"""
import sys, re
from collections import defaultdict

src, dst = sys.argv[1], sys.argv[2]
L = open(src, encoding='utf-8', errors='ignore').read().splitlines()

# ---- nodes ----
i = next(k for k, l in enumerate(L) if l.strip().upper().startswith('*NODE') and 'FILE' not in l.upper()) + 1
P = {}
while i < len(L) and not L[i].strip().startswith('*'):
    a = L[i].split(',')
    if len(a) >= 4:
        P[int(a[0])] = (float(a[1]), float(a[2]), float(a[3]))
    i += 1

# ---- elements ----
els = {}; part = {}; cur = None; pend = None
for l in L:
    s = l.strip()
    if s.upper().startswith('*ELEMENT'):
        ty = re.search(r'type\s*=\s*([^,\s]+)', s, re.I).group(1).upper()
        cur = re.search(r'elset\s*=\s*([^,\s]+)', s, re.I).group(1); pend = None; continue
    if s.startswith('*'): cur = None; continue
    if cur and s:
        toks = [int(x) for x in s.split(',') if x.strip()]
        pend = toks if pend is None else pend + toks
        need = 21 if ty == 'C3D20' else 16
        if len(pend) >= need:
            els[pend[0]] = (ty, pend[1:need]); part[pend[0]] = cur; pend = None

parts = defaultdict(set)
for e in els: parts[part[e]].add(e)

def bbox(es):
    nd = set(q for e in es for q in els[e][1]); Q = [P[q] for q in nd]
    xs = [q[0] for q in Q]; rs = [(q[1]**2 + q[2]**2)**0.5 for q in Q]
    return min(xs), max(xs), min(rs), max(rs)

info = {p: bbox(v) for p, v in parts.items()}
for p, b in info.items():
    print(p, len(parts[p]), 'x %.0f..%.0f r %.1f..%.1f' % b)
# 筒体 = x 跨度最大
shell = max(parts, key=lambda p: info[p][1] - info[p][0])
caps = [p for p in parts if p != shell]
print('shell:', shell, 'caps:', caps)

# ---- boundary faces ----
F20 = {1: [0, 1, 2, 3], 2: [4, 7, 6, 5], 3: [0, 4, 5, 1],
       4: [1, 5, 6, 2], 5: [2, 6, 7, 3], 6: [3, 7, 4, 0]}
F15 = {1: [0, 1, 2], 2: [3, 4, 5], 3: [0, 1, 4, 3],
       4: [1, 2, 5, 4], 5: [2, 0, 3, 5]}
fc = defaultdict(int); owner = {}
for eid, (ty, nd) in els.items():
    F = F20 if ty == 'C3D20' else F15
    for lab, idx in F.items():
        k = tuple(sorted(nd[i] for i in idx))
        fc[k] += 1; owner.setdefault(k, (eid, lab))
bnd = [owner[k] for k, v in fc.items() if v == 1]
print('boundary faces:', len(bnd))
by = defaultdict(list)
for e, lab in bnd:
    by[part[e]].append((lab, e))

# ---- build blocks ----
out = list(L)
out.append('')
out.append('** ---- appended by build_compound_deck.py ----')
out.append('*Material, Name=Al2O3_ceramic')
out.append('*Elastic')
out.append('370000., 0.22')
out.append('*Material, Name=TC4')
out.append('*Elastic')
out.append('113800., 0.342')
out.append('*Solid section, Elset=%s, Material=Al2O3_ceramic' % shell)
for c in caps:
    out.append('*Solid section, Elset=%s, Material=TC4' % c)

# symmetry node sets
ys = sorted(n for n, (x, y, z) in P.items() if abs(y) < 1e-6)
zs = sorted(n for n, (x, y, z) in P.items() if abs(z) < 1e-6)
xmax = max(q[0] for q in P.values())
fx = sorted(n for n, (x, y, z) in P.items() if abs(x - xmax) < 1e-6)
print('SYM_Y', len(ys), 'SYM_Z', len(zs), 'FIX_X', len(fx), 'xmax', xmax)

def nset(nm, ids):
    r = ['*Nset, Nset=%s' % nm]
    for q in range(0, len(ids), 16):
        r.append(' ' + ', '.join(str(x) for x in ids[q:q + 16]))
    return r

out += nset('SYM_Y', ys) + nset('SYM_Z', zs) + nset('FIX_X', fx)

# pressure elsets
dload = []
for p in parts:
    grp = defaultdict(list)
    for lab, e in by[p]:
        grp[lab].append(e)
    nmk = p.split('-')[-1]
    for lab, es in grp.items():
        nm = 'PCMP%s_S%d' % (nmk, lab)
        r = ['*Elset, Elset=%s' % nm]
        for q in range(0, len(es), 16):
            r.append(' ' + ', '.join(str(x) for x in es[q:q + 16]))
        out += r
        dload.append('%s, P%d, 15.23' % (nm, lab))
print('dload lines:', len(dload))

out += ['*Step', '*Static', '*Boundary', 'SYM_Y, 2, 2', 'SYM_Z, 3, 3', 'FIX_X, 1, 6, 0',
        '*Dload'] + dload
for p in parts:
    out += ['*EL PRINT, ELSET=%s' % p, 'S']
out += ['*Node file', 'U', '*El file', 'S, E', '*End step']

open(dst, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print('written', dst)
