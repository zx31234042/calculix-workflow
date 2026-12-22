# -*- coding: utf-8 -*-
"""把 CalculiX 的压力 *DSLOAD <surf>, P, p 转换为等效节点力 *CLOAD。
用于判定屈曲差异是否来自压力载荷刚度（follower/载荷刚度）。

C3D10 的 6 节点三角形面在均匀压力下的一致节点载荷：
  角节点 0；三个边中节点各得 p*A/3（方向为面内法向，指向面内）。
"""
import sys
import numpy as np

FI = {'S1': [0, 1, 2, 4, 5, 6], 'S2': [0, 3, 1, 7, 8, 4],
      'S3': [1, 3, 2, 8, 9, 5], 'S4': [2, 3, 0, 9, 7, 6]}


def main():
    src, dst = sys.argv[1], sys.argv[2]
    lines = open(src, encoding='utf-8', errors='ignore').read().splitlines()

    nodes = {}
    elems = {}
    sets = {}
    surfs = {}
    kw = ''
    ds_idx = []
    for i, L in enumerate(lines):
        s = L.strip()
        if s.startswith('*'):
            u = s.upper()
            if u.startswith('*NODE') and 'FILE' not in u and 'PRINT' not in u:
                kw = 'NODE'
            elif u.startswith('*ELEMENT'):
                kw = 'ELEM'
            elif u.startswith('*ELSET'):
                nm = s.split('=')[1].split(',')[0].strip().upper()
                kw = 'SET:' + nm
                sets[nm] = []
            elif u.startswith('*SURFACE'):
                nm = s.split('NAME=')[1].split(',')[0].strip().upper()
                kw = 'SURF:' + nm
                surfs[nm] = []
            elif u.startswith('*DSLOAD'):
                kw = 'DS'
            else:
                kw = ''
            continue
        if not s:
            continue
        if kw == 'NODE':
            f = s.split(',')
            nodes[int(f[0])] = (float(f[1]), float(f[2]), float(f[3]))
        elif kw == 'ELEM':
            f = s.split(',')
            elems[int(f[0])] = [int(x) for x in f[1:]]
        elif kw.startswith('SET:'):
            sets[kw[4:]] += [int(x) for x in s.split(',') if x.strip()]
        elif kw.startswith('SURF:'):
            surfs[kw[5:]].append(tuple(x.strip().upper() for x in s.split(',', 1)))
        elif kw == 'DS':
            f = [x.strip() for x in s.split(',')]
            if len(f) >= 3 and f[1].upper() == 'P':
                ds_idx.append((i, f[0].upper(), float(f[2])))

    F = {}
    for idx, sn, p in ds_idx:
        for (es, fl) in surfs[sn]:
            for e in sets.get(es, []):
                c = elems[e]
                fi = FI[fl]
                n1 = np.array(nodes[c[fi[0]]]); n2 = np.array(nodes[c[fi[1]]]); n3 = np.array(nodes[c[fi[2]]])
                v = np.cross(n2 - n1, n3 - n1)
                A = 0.5 * np.linalg.norm(v)
                nhat = v / (2 * A)
                # 压力指向面内（与随体法向相反）
                fv = p * A / 3.0 * nhat
                for m in fi[3:6]:
                    F.setdefault(c[m], np.zeros(3))
                    F[c[m]] += fv

    tot = sum(F.values())
    print('CLOAD 节点 %d，合力 (%s)  N' % (len(F), ', '.join('%.2e' % x for x in tot)))

    # 删除 *DSLOAD 及其 P 数据行；插入 *CLOAD
    remove = set(i for i, _, _ in ds_idx)
    for i, _, _ in ds_idx:
        j = i - 1
        while j >= 0 and not lines[j].strip().upper().startswith('*DSLOAD'):
            j -= 1
        if j >= 0:
            remove.add(j)

    out = []
    for i, L in enumerate(lines):
        if i in remove:
            continue
        out.append(L)
        if L.strip().upper().startswith('*BUCKLE') or L.strip().upper().startswith('*STATIC'):
            pass

    block = ['*CLOAD']
    for nd in sorted(F):
        for k in range(3):
            if abs(F[nd][k]) > 1e-12:
                block.append(' %d, %d, %.6e' % (nd, k + 1, F[nd][k]))

    ins = None
    for i, L in enumerate(out):
        u = L.strip().upper()
        if u.startswith('*STATIC'):
            ins = i + 1
        if u.startswith('*BUCKLE'):
            ins = i + 2
    out[ins:ins] = block
    open(dst, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    print('written', dst)


if __name__ == '__main__':
    main()

