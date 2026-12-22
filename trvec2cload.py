# -*- coding: utf-8 -*-
"""把 CalculiX 不支持的 *DSLOAD TRVEC 表面牵引转换为 *CLOAD 等效节点力。

对二次三角形面（T6，C3D10 的面）在均匀牵引下的一致节点载荷：
  角节点 0；三个边中节点各得 t*A/3（A 为面面积）。
用法： python trvec2cload.py in.inp out.inp
"""
import sys
import math

FACE = {'S1': [0, 1, 2, 4, 5, 6], 'S2': [0, 3, 1, 7, 8, 4],
        'S3': [1, 3, 2, 8, 9, 5], 'S4': [2, 3, 0, 9, 7, 6]}


def tri_area(p, q, r):
    ax, ay, az = q[0] - p[0], q[1] - p[1], q[2] - p[2]
    bx, by, bz = r[0] - p[0], r[1] - p[1], r[2] - p[2]
    cx = ay * bz - az * by
    cy = az * bx - ax * bz
    cz = ax * by - ay * bx
    return 0.5 * math.sqrt(cx * cx + cy * cy + cz * cz)


def main():
    src, dst = sys.argv[1], sys.argv[2]
    lines = open(src, encoding='utf-8', errors='ignore').read().splitlines()

    nodes = {}
    elems = {}
    sets = {}
    surfaces = {}
    dsloads = []      # (index, line)
    i, n = 0, len(lines)
    kw = ''
    while i < n:
        s = lines[i].strip()
        if s.upper().startswith('*'):
            up = s.upper()
            if up.startswith('*NODE') and not up.startswith('*NODE '):
                kw = 'NODE'
            elif up.startswith('*ELEMENT'):
                kw = 'ELEM'
            elif up.startswith('*ELSET') or up.startswith('*NSET'):
                name = s.split('=')[1].split(',')[0].strip()
                kw = 'SET:' + name.upper()
                sets[name.upper()] = []
            elif up.startswith('*SURFACE'):
                name = s.split('NAME=')[1].split(',')[0].strip()
                kw = 'SURF:' + name.upper()
                surfaces[name.upper()] = []
            elif up.startswith('*DSLOAD'):
                kw = 'DSLOAD'
            else:
                kw = ''
            i += 1
            continue

        if kw == 'NODE':
            f = [x.strip() for x in s.split(',')]
            nodes[int(f[0])] = (float(f[1]), float(f[2]), float(f[3]))
        elif kw == 'ELEM':
            f = [x.strip() for x in s.split(',')]
            elems[int(f[0])] = [int(x) for x in f[1:]]
        elif kw.startswith('SET:'):
            sets[kw[4:]] += [int(x) for x in s.split(',') if x.strip()]
        elif kw.startswith('SURF:'):
            a, b = [x.strip() for x in s.split(',', 1)]
            surfaces[kw[5:]].append((a.upper(), b.upper()))
        elif kw == 'DSLOAD':
            dsloads.append(i)
        i += 1

    # 只处理 TRVEC 行
    loads = {}
    keep_ds = []
    new_lines = []
    trvec_indexes = set()
    for idx in dsloads:
        f = [x.strip() for x in lines[idx].split(',')]
        if len(f) >= 6 and f[1].upper() == 'TRVEC':
            trvec_indexes.add(idx)
            surf = f[0].upper()
            mag = float(f[2]); nx, ny, nz = float(f[3]), float(f[4]), float(f[5])
            tv = (mag * nx, mag * ny, mag * nz)
            for (es, fl) in surfaces[surf]:
                for e in sets.get(es, []):
                    conn = elems[e]
                    fn = [conn[j] for j in FACE[fl]]
                    # fn = [n1,n2,n3,m12,m23,m31]
                    p = nodes[fn[0]]; q = nodes[fn[1]]; r = nodes[fn[2]]
                    A = tri_area(p, q, r)
                    each = A / 3.0
                    for nd in fn[3:6]:
                        fv = loads.setdefault(nd, [0.0, 0.0, 0.0])
                        fv[0] += tv[0] * each
                        fv[1] += tv[1] * each
                        fv[2] += tv[2] * each

    if not trvec_indexes:
        print('没有 TRVEC 载荷')
        sys.exit(0)

    # 写输出：去掉原有 *DSLOAD 及其数据行，在 *STEP 内替换为 *CLOAD
    out = []
    i = 0
    NL = len(lines)
    while i < NL:
        L = lines[i]
        if L.strip().upper().startswith('*DSLOAD'):
            j = i + 1
            dat = []
            while j < NL and not lines[j].strip().startswith('*'):
                if lines[j].strip():
                    dat.append(j)
                j += 1
            kept = [lines[k] for k in dat if k not in trvec_indexes]
            if kept:
                out.append(L)
                out.extend(kept)
            i = j
            continue
        if i in trvec_indexes:
            i += 1
            continue
        out.append(L)
        i += 1
    # 更简单：在 *DSTEP 之前插入 CLOAD：直接追加在 *STATIC 之后（保持步骤内）
    # 找到 *STATIC 所在行号
    ins = None
    for i, L in enumerate(out):
        if L.strip().upper().startswith('*STATIC'):
            ins = i + 1
        if L.strip().upper().startswith('*BUCKLE'):
            ins = i + 2      # 跳过 *BUCKLE 的数据行
    block = ['*CLOAD']
    tot = [0.0, 0.0, 0.0]
    for nd in sorted(loads):
        fv = loads[nd]
        for k in range(3):
            if abs(fv[k]) > 1e-9:
                block.append(' %d, %d, %.6e' % (nd, k + 1, fv[k]))
                tot[k] += fv[k]
    out[ins:ins] = block
    open(dst, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    print('CLOAD 节点数', len(loads), '总力(Fx,Fy,Fz)=', ['%.1f' % x for x in tot])


if __name__ == '__main__':
    main()



