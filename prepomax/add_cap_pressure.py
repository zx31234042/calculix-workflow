# -*- coding: utf-8 -*-
"""给端盖（Solid_part-2 / Solid_part-3）的暴露外表面补上 15.23 MPa 压力 DLOAD。

思路：对每个单元生成 C3D20 / C3D15 的 6/5 个面（按 Abaqus 的 face numbering），
用角节点做键统计每个面出现的次数；出现 1 次 = 边界面。
排除 Tie surface 里列出的 (element, face label)（那是筒体与端盖的界面）。
剩下的按 label 分组为 elset，写成 *Dload 的 Pn 行。
用法: python add_cap_pressure.py in.inp out.inp
"""
import sys, re
from collections import defaultdict

src, dst = sys.argv[1], sys.argv[2]
L = open(src, encoding='utf-8', errors='ignore').read().splitlines()
N = len(L)

# ---------- elements ----------
elems = {}
blocks = []
cur = None
pend = None
for l in L:
    s = l.strip()
    if s.upper().startswith('*ELEMENT'):
        m = re.search(r'elset\s*=\s*([^,\s]+)', s, re.I)
        ty = re.search(r'type\s*=\s*([^,\s]+)', s, re.I).group(1).upper()
        b = [m.group(1) if m else None, ty, []]
        blocks.append(b); cur = b; pend = None
    elif s.startswith('*'):
        cur = None; pend = None
    elif cur is not None and s:
        toks = [int(x) for x in s.split(',') if x.strip()]
        pend = toks if pend is None else pend + toks
        need = 21 if cur[1] == 'C3D20' else 16   # id + nodes (C3D20 lines are wrapped)
        if len(pend) >= need:
            elems[pend[0]] = (cur[1], pend[1:need]); cur[2].append(pend[0]); pend = None

print('elements parsed:', len(elems), 'blocks:', [(b[0], b[1], len(b[2])) for b in blocks][:6])

F20 = {1: [0, 1, 2, 3], 2: [4, 7, 6, 5], 3: [0, 4, 5, 1],
       4: [1, 5, 6, 2], 5: [2, 6, 7, 3], 6: [3, 7, 4, 0]}
F15 = {1: [0, 1, 2], 2: [3, 4, 5], 3: [0, 1, 4, 3],
       4: [1, 2, 5, 4], 5: [2, 0, 3, 5]}

fc = defaultdict(int); owner = {}
for eid, (ty, nd) in elems.items():
    F = F20 if ty == 'C3D20' else F15
    for lab, idx in F.items():
        key = tuple(sorted(nd[i] for i in idx))
        fc[key] += 1
        owner.setdefault(key, (eid, lab))
boundary = {k for k, v in fc.items() if v == 1}
print('boundary faces:', len(boundary))

# ---------- elsets (for tie surfaces) ----------
elsets = defaultdict(list)
cur = None
for l in L:
    s = l.strip()
    if s.upper().startswith('*ELSET'):
        nm = s.split('=')[1].split(',')[0].strip()
        cur = nm; elsets[nm] = []
    elif s.startswith('*'):
        cur = None
    elif cur is not None and s:
        for x in s.split(','):
            if x.strip().lstrip('-').isdigit():
                elsets[cur].append(int(x))

# ---------- tie faces from *Surface definitions ----------
tie = set()
i = 0
while i < N:
    s = L[i].strip()
    if s.upper().startswith('*SURFACE'):
        mm = re.search(r'name\s*=\s*([^,\s]+)', s, re.I)
        nm = mm.group(1) if mm else ''
        j = i + 1; ent = []
        while j < N and not L[j].strip().startswith('*'):
            if L[j].strip():
                a = [q.strip() for q in L[j].split(',')]
                ent.append((a[0], a[1].upper() if len(a) > 1 else ''))
            j += 1
        if 'to_Solid_part' in nm:          # Tie surfaces
            for es, lab in ent:
                labnum = int(lab[1:]) if lab.startswith('S') and lab[1:].isdigit() else None
                for e in elsets.get(es, []):
                    tie.add((e, labnum))
        i = j
    else:
        i += 1
print('tie (elem,label) pairs:', len(tie))

parts = ['Solid_part-2', 'Solid_part-3']
for pn in parts:
    pe = set(e for b in blocks if b[0] == pn for e in b[2])
    exp = []
    inter = 0
    for k in boundary:
        e, lab = owner[k]
        if e not in pe: continue
        if (e, lab) in tie: inter += 1; continue
        exp.append((e, lab))
    print(pn, 'elements', len(pe), 'exposed faces', len(exp), 'tie faces skipped', inter)
    by = defaultdict(list)
    for e, lab in exp: by[lab].append(e)
    print('   by label:', {k: len(v) for k, v in by.items()})

# ---------- write output: add ELSETs and DLOAD lines ----------
add = []
for pn in parts:
    pe = set(e for b in blocks if b[0] == pn for e in b[2])
    by = defaultdict(list)
    for k in boundary:
        e, lab = owner[k]
        if e in pe and (e, lab) not in tie:
            by[lab].append(e)
    for lab, es in by.items():
        nm = 'CAPP%d_S%d' % (int(pn[-1]), lab)
        add.append('*Elset, Elset=%s' % nm)
        for q in range(0, len(es), 16):
            add.append(' ' + ', '.join(str(x) for x in es[q:q + 16]))

out = list(L)
# insert ELSETs before *Step
sidx = next(i for i, l in enumerate(out) if l.strip().upper().startswith('*STEP'))
out = out[:sidx] + add + out[sidx:]

# append dload lines at end of the first *Dload block after the Step
d = next(i for i, l in enumerate(out) if l.strip().upper().startswith('*DLOAD'))
j = d + 1
while j < len(out) and not out[j].strip().startswith('*'):
    j += 1
dload_lines = []
for pn in parts:
    for lab in sorted(set(lab for k in boundary for e, lab in [owner[k]] if e in set(e2 for b in blocks if b[0] == pn for e2 in b[2]) and (e, lab) not in tie)):
        dload_lines.append('CAPP%d_S%d, P%d, 15.23' % (int(pn[-1]), lab, lab))
out[j:j] = dload_lines
print('added dload lines:', len(dload_lines))
print('\n'.join(dload_lines))

open(dst, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print('written', dst)
