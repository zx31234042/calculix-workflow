# -*- coding: utf-8 -*-
"""把 4 mm deck 实际加载面 (质心, 法向) 搬到 compound 网格:
对 COMP3_D.inp 的每个边界 (element,label) 面做最近邻匹配, 匹配上的保留 DLOAD.
输出 COMP3_G.inp.
"""
import re
import numpy as np
from collections import defaultdict

F20 = {1: [0, 1, 2, 3], 2: [4, 7, 6, 5], 3: [0, 4, 5, 1],
       4: [1, 5, 6, 2], 5: [2, 6, 7, 3], 6: [3, 7, 4, 0]}
F15 = {1: [0, 1, 2], 2: [3, 4, 5], 3: [0, 1, 4, 3],
       4: [1, 2, 5, 4], 5: [2, 0, 3, 5]}


def load(p):
    L = open(p, encoding='utf-8', errors='ignore').read().splitlines()
    i = next(k for k, l in enumerate(L) if l.strip().upper().startswith('*NODE') and 'FILE' not in l.upper()) + 1
    P = {}
    while i < len(L) and not L[i].strip().startswith('*'):
        a = L[i].split(',')
        if len(a) >= 4: P[int(a[0])] = np.array([float(a[1]), float(a[2]), float(a[3])])
        i += 1
    els = {}; cur = None; pend = None; ty = ''
    for l in L:
        s = l.strip()
        if s.upper().startswith('*ELEMENT'):
            ty = re.search(r'type\s*=\s*([^,\s]+)', s, re.I).group(1).upper()
            cur = re.search(r'elset\s*=\s*([^,\s]+)', s, re.I).group(1); pend = None; continue
        if s.startswith('*'): cur = None; continue
        if cur and s:
            toks = [int(x) for x in s.split(',') if x.strip()]; pend = toks if pend is None else pend + toks
            need = 21 if ty == 'C3D20' else 16
            if len(pend) >= need: els[pend[0]] = (ty, pend[1:need]); pend = None
    sets = defaultdict(list); cur = None
    for l in L:
        s = l.strip()
        if s.upper().startswith('*ELSET'):
            cur = s.split('=')[1].split(',')[0].strip(); sets[cur] = []
        elif s.startswith('*'): cur = None
        elif cur and s: sets[cur] += [int(x) for x in s.split(',') if x.strip().isdigit()]
    return L, P, els, sets


def cfn(els, P, e, lab):
    ty, nd = els[e]
    idx = (F20 if ty == 'C3D20' else F15)[lab]
    Q = np.array([P[nd[i]] for i in idx])
    c = Q.mean(axis=0)
    if len(Q) == 4: n = np.cross(Q[2] - Q[0], Q[3] - Q[1])
    else: n = np.cross(Q[1] - Q[0], Q[2] - Q[0])
    nn = np.linalg.norm(n)
    return c, (n / nn if nn > 0 else n)


# ---- reference: loaded faces of the 4 mm deck ----
L4, P4, els4, sets4 = load(r'D:\work\20261021 磁学耐压壳体\tools\ccx\run_prepomax_sym3\SHELLSYM5c.inp')
dl4 = []; ind = False
for l in L4:
    s = l.strip()
    if s.upper().startswith('*DLOAD'): ind = True; continue
    if ind and s.startswith('*'): ind = False
    if ind and s: dl4.append(s)
C4 = []; N4 = []
for line in dl4:
    a = [x.strip() for x in line.split(',')]; nm = a[0]; lab = int(a[1][1:])
    for e in sets4[nm]:
        c, n = cfn(els4, P4, e, lab); C4.append(c); N4.append(n)
C4 = np.array(C4); N4 = np.array(N4)
print('4mm loaded faces', len(C4))

# ---- compound: boundary faces ----
Lc, Pc, elsc, setsc = load(r'D:\work\20261021 磁学耐压壳体\tools\ccx\run_compound\COMP3_D.inp')
fc = defaultdict(int); own = {}
for e, (ty, nd) in elsc.items():
    for lab, idx in (F20 if ty == 'C3D20' else F15).items():
        k = tuple(sorted(nd[i] for i in idx)); fc[k] += 1; own.setdefault(k, (e, lab))
bnd = [own[k] for k, v in fc.items() if v == 1]
print('compound boundary', len(bnd))

match = set()
for nm, ids in setsc.items():
    if not nm.startswith('PCMP'): continue
    lab = int(nm.rsplit('_S', 1)[1])
    isshell = nm.startswith('PCMP6')
    for e in ids:
        c, n = cfn(elsc, Pc, e, lab)
        r = np.hypot(c[1], c[2])
        if (not isshell) or (46 < r < 48):
            match.add((e, lab))
print('geo matched boundary faces', len(match), '/', len(bnd))

# ---- filter DLOAD elsets & lines in COMP_D ----
out = []; i = 0; kept = 0; removed_lines = []
keptnames = set()
while i < len(Lc):
    s = Lc[i].strip()
    if s.upper().startswith('*ELSET') and 'ELSET=PCMP' in s.upper():
        nm = s.split('=')[1].split(',')[0].strip()
        lab = int(nm.rsplit('_S', 1)[1])
        j = i + 1; ids = []
        while j < len(Lc) and not Lc[j].strip().startswith('*'):
            ids += [int(x) for x in Lc[j].split(',') if x.strip()]; j += 1
        keep = [x for x in ids if (x, lab) in match]
        if keep:
            keptnames.add(nm)
            out.append(s)
            for q in range(0, len(keep), 16):
                out.append(' ' + ', '.join(str(x) for x in keep[q:q + 16]))
        i = j; continue
    out.append(Lc[i]); i += 1

# filter dload lines
new = []; ind = False; ndrop = 0
for l in out:
    s = l.strip()
    if s.upper().startswith('*DLOAD'): ind = True; new.append(l); continue
    if ind and s.startswith('*'): ind = False
    if ind and s:
        nm = s.split(',')[0].strip()
        if nm in keptnames: new.append(l)
        else: ndrop += 1
        continue
    new.append(l)
print('kept elsets', len(keptnames), 'dropped dload lines', ndrop)
open(r'D:\work\20261021 磁学耐压壳体\tools\ccx\run_compound\COMP3_G.inp', 'w', encoding='utf-8').write('\n'.join(new) + '\n')
print('written COMP3_G.inp')
