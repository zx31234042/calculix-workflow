# -*- coding: utf-8 -*-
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
    els = {}; cur = None; pend = None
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
        elif cur and s:
            sets[cur] += [int(x) for x in s.split(',') if x.strip().isdigit()]
    return L, P, els, sets


def area(ty, nd, idx):
    Q = [nd[i] for i in idx]
    p = [P[q] for q in Q]
    if len(p) == 4:
        return 0.5 * np.linalg.norm(np.cross(p[2] - p[0], p[3] - p[1]))
    return 0.5 * np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0]))


# ---- 4 mm deck ----
p4 = r'D:\work\20261021 磁学耐压壳体\tools\ccx\run_prepomax_sym3\SHELLSYM5c.inp'
L, P, els, sets = load(p4)
dl = []; ind = False
for l in L:
    s = l.strip()
    if s.upper().startswith('*DLOAD'): ind = True; continue
    if ind and s.startswith('*'): ind = False
    if ind and s: dl.append(s)
A4 = 0.0; n4 = 0; radii = []
for line in dl:
    a = [x.strip() for x in line.split(',')]; nm = a[0]; lab = int(a[1][1:])
    for e in sets.get(nm, []):
        ty, nd = els[e]; idx = (F20 if ty == 'C3D20' else F15)[lab]
        A4 += area(ty, nd, idx); n4 += 1
        C = np.mean([P[nd[i]] for i in idx], axis=0); radii.append(np.hypot(C[1], C[2]))
print('4mm loaded faces', n4, 'area %.1f' % A4, 'r<45', sum(1 for r in radii if r < 45))

# ---- compound deck ----
pc = r'D:\work\20261021 磁学耐压壳体\tools\ccx\run_compound\COMP_D.inp'
L, P, els, sets = load(pc)
dl = []; ind = False
for l in L:
    s = l.strip()
    if s.upper().startswith('*DLOAD'): ind = True; continue
    if ind and s.startswith('*'): ind = False
    if ind and s: dl.append(s)
Ac = 0.0; nc = 0; radii = []
for line in dl:
    a = [x.strip() for x in line.split(',')]; nm = a[0]; lab = int(a[1][1:])
    for e in sets.get(nm, []):
        ty, nd = els[e]; idx = (F20 if ty == 'C3D20' else F15)[lab]
        Ac += area(ty, nd, idx); nc += 1
        C = np.mean([P[nd[i]] for i in idx], axis=0); radii.append(np.hypot(C[1], C[2]))
print('compound loaded faces', nc, 'area %.1f' % Ac, 'r<45', sum(1 for r in radii if r < 45))
print('ratio area comp/4mm %.3f' % (Ac / A4))
