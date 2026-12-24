# -*- coding: utf-8 -*-
"""方案B: 把 Master surface 从“接触环面”扩大为 Solid_part-1 的全部边界面。
解析 *Element (C3D20/C3D15, 折行) → 边界面(出现1次) → 按 label 建 elset BIGM_S* →
把 (elset, Slabel) 追加进两条 Tie 的 *Surface ...Master 定义。
用法: python enlarge_master.py in.inp out.inp
"""
import sys, re
from collections import defaultdict

src, dst = sys.argv[1], sys.argv[2]
L = open(src, encoding='utf-8', errors='ignore').read().splitlines()

elems = {}; blocks = []; cur = None; pend = None; ty = ''
for l in L:
    s = l.strip()
    if s.upper().startswith('*ELEMENT'):
        ty = re.search(r'type\s*=\s*([^,\s]+)', s, re.I).group(1).upper()
        cur = re.search(r'elset\s*=\s*([^,\s]+)', s, re.I).group(1)
        pend = None; continue
    if s.startswith('*'):
        cur = None; pend = None; continue
    if cur and s:
        toks = [int(x) for x in s.split(',') if x.strip()]
        pend = toks if pend is None else pend + toks
        need = 21 if ty == 'C3D20' else 16
        if len(pend) >= need:
            elems[pend[0]] = (ty, pend[1:need]); pend = None

part1 = [e for e, (t, nd) in elems.items() if e in set(
    x for x in elems if x in set())]  # placeholder replaced below
# membership by re-scan of element blocks
part1 = set()
cur = None; pend = None; ty = ''
for l in L:
    s = l.strip()
    if s.upper().startswith('*ELEMENT'):
        ty = re.search(r'type\s*=\s*([^,\s]+)', s, re.I).group(1).upper()
        cur = re.search(r'elset\s*=\s*([^,\s]+)', s, re.I).group(1); pend = None; continue
    if s.startswith('*'): cur = None; pend = None; continue
    if cur and s:
        toks = [int(x) for x in s.split(',') if x.strip()]
        pend = toks if pend is None else pend + toks
        need = 21 if ty == 'C3D20' else 16
        if len(pend) >= need:
            if cur == 'Solid_part-1': part1.add(pend[0])
            pend = None
print('part1 elements', len(part1))

F20 = {1: [0, 1, 2, 3], 2: [4, 7, 6, 5], 3: [0, 4, 5, 1],
       4: [1, 5, 6, 2], 5: [2, 6, 7, 3], 6: [3, 7, 4, 0]}
F15 = {1: [0, 1, 2], 2: [3, 4, 5], 3: [0, 1, 4, 3],
       4: [1, 2, 5, 4], 5: [2, 0, 3, 5]}
fc = defaultdict(int); owner = {}
for eid in part1:
    ty, nd = elems[eid]
    F = F20 if ty == 'C3D20' else F15
    for lab, idx in F.items():
        k = tuple(sorted(nd[i] for i in idx))
        fc[k] += 1; owner.setdefault(k, (eid, lab))
bnd = [owner[k] for k, v in fc.items() if v == 1]
print('boundary faces of part1:', len(bnd), 'singles', sum(1 for v in fc.values() if v == 1))
by = defaultdict(list)
for e, lab in bnd: by[lab].append(e)
print({k: len(v) for k, v in by.items()})

add = []
for lab, es in sorted(by.items()):
    nm = 'BIGM_S%d' % lab
    add.append('*Elset, Elset=%s' % nm)
    for q in range(0, len(es), 16):
        add.append(' ' + ', '.join(str(x) for x in es[q:q + 16]))

# insert elsets before the first *Surface occurrence (surface block area)
si = next(i for i, l in enumerate(L) if l.startswith('*Surface'))
L = L[:si] + add + L[si:]

# append entries to every Master surface block
out = []; inside_master = False; napp = 0
i = 0
while i < len(L):
    l = L[i]; out.append(l)
    if l.startswith('*Surface'):
        inside_master = ('Master' in l)
        if inside_master: extra = None
    elif l.startswith('*'):
        inside_master = False
    elif inside_master and l.strip():
        pass
    # detect end of block: next line starts '*' -> we append before that
    if inside_master and i + 1 < len(L) and L[i + 1].startswith('*'):
        for lab in sorted(by):
            out.append('BIGM_S%d, S%d' % (lab, lab)); napp += 1
        inside_master = False
    i += 1
print('appended entries', napp)
open(dst, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print('written', dst)
