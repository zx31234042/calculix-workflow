# -*- coding: utf-8 -*-
"""Abaqus Part/Instance/Assembly 输入 -> CalculiX 扁平模型

用法： python abq2ccx.py SNECER.inp SNECER_ccx.inp
"""
import sys
import re


def parse_kw(line):
    body = line[1:]
    parts = [x.strip() for x in body.split(',')]
    kw = parts[0].strip().upper()
    opts = {}
    for x in parts[1:]:
        if '=' in x:
            k, v = x.split('=', 1)
            opts[k.strip().lower()] = v.strip()
        elif x:
            opts[x.strip().lower()] = True
    return kw, opts


def read_block(lines, i):
    """读取关键字后的数据行，返回 (data, 新下标)"""
    data = []
    n = len(lines)
    while i < n:
        s = lines[i].strip()
        if s.startswith('*'):
            break
        if s and not s.startswith('**'):
            data.append(s)
        i += 1
    return data, i


def parse_sets(data, generate, is_int=True):
    ids = []
    names = []
    if generate:
        for d in data:
            f = [int(x) for x in d.replace(',', ' ').split()]
            if len(f) >= 2:
                st, en = f[0], f[1]
                inc = f[2] if len(f) > 2 else 1
                ids.extend(range(st, en + 1, inc))
        return ids, names
    for d in data:
        for x in d.replace(',', ' ').split():
            x = x.strip()
            if not x:
                continue
            try:
                ids.append(int(x))
            except ValueError:
                names.append(x)
    return ids, names


def main():
    src, dst = sys.argv[1], sys.argv[2]
    lines = [l.rstrip('\n').rstrip('\r') for l in open(src, encoding='utf-8', errors='ignore')]

    parts = {}
    asm = {'instances': [], 'nsets': {}, 'elsets': {}, 'surfaces': {},
           'ties': [], 'boundaries': [], 'dsloads': []}
    part = None
    in_asm = False

    i, n = 0, len(lines)
    while i < n:
        L = lines[i].strip()
        i += 1
        if not L or L.startswith('**'):
            continue
        if not L.startswith('*'):
            continue
        kw, opts = parse_kw(L)
        data, i = read_block(lines, i)

        if kw == 'PART':
            part = opts.get('name')
            parts[part] = {'nodes': [], 'elems': [], 'nsets': {}, 'elsets': {}, 'sections': []}
        elif kw == 'END PART':
            part = None
        elif kw == 'ASSEMBLY':
            in_asm = True
        elif kw == 'END ASSEMBLY':
            in_asm = False
        elif kw == 'INSTANCE':
            asm['instances'].append((opts.get('name'), opts.get('part')))
        elif kw == 'NODE' and part is not None:
            for d in data:
                f = [x.strip() for x in d.split(',')]
                if len(f) >= 4:
                    parts[part]['nodes'].append((int(f[0]), float(f[1]), float(f[2]), float(f[3])))
        elif kw == 'ELEMENT' and part is not None:
            et = (opts.get('type') or '').upper()
            for d in data:
                f = [x.strip() for x in d.split(',') if x.strip()]
                if len(f) >= 2:
                    parts[part]['elems'].append((int(f[0]), et, [int(x) for x in f[1:]]))
        elif kw in ('NSET', 'ELSET'):
            name = opts.get('nset') or opts.get('elset')
            inst = opts.get('instance')
            ids, refnames = parse_sets(data, 'generate' in opts)
            if refnames:
                src = (asm['nsets'] if in_asm else (parts[part]['nsets'] if part else {})) if kw == 'NSET' else (asm['elsets'] if in_asm else (parts[part]['elsets'] if part else {}))
                for nm in refnames:
                    if nm in src:
                        v = src[nm]
                        ids.extend(v[1] if isinstance(v, tuple) else v)
            tgt = 'nsets' if kw == 'NSET' else 'elsets'
            if in_asm:
                asm[tgt][name] = (inst, ids)
            elif part is not None:
                parts[part][tgt][name] = ids
        elif kw == 'SOLID SECTION' and part is not None:
            parts[part]['sections'].append((opts.get('elset'), opts.get('material')))
        elif kw == 'SURFACE' and in_asm:
            asm['surfaces'][opts.get('name')] = [
                tuple(x.strip() for x in d.split(',', 1)) for d in data]
        elif kw == 'TIE' and in_asm:
            asm['ties'].append((opts.get('name'), data[0] if data else '', opts))
        elif kw == 'BOUNDARY':
            asm['boundaries'].extend(data)
        elif kw == 'DSLOAD':
            asm['dsloads'].extend(data)
        elif kw == 'BUCKLE':
            asm['buckle'] = data

    # 材料定义（扫描原文件）
    mats_def = {}
    cur_mat = None
    i = 0
    while i < n:
        s = lines[i].strip()
        m = re.match(r'^\*MATERIAL\s*,.*name\s*=\s*([^,]+)', s, re.I)
        if m:
            cur_mat = m.group(1).strip()
            mats_def[cur_mat] = {}
            i += 1
            continue
        if cur_mat and re.match(r'^\*ELASTIC', s, re.I):
            data, i = read_block(lines, i + 1)
            mats_def[cur_mat]['ELASTIC'] = data
            continue
        if cur_mat and re.match(r'^\*DENSITY', s, re.I):
            data, i = read_block(lines, i + 1)
            mats_def[cur_mat]['DENSITY'] = data
            continue
        if cur_mat and s.upper().startswith('*STEP'):
            cur_mat = None
        i += 1

    # ---- 计算偏移 ----
    off_n, off_e = {}, {}
    acc_n = acc_e = 0
    for (iname, pname) in asm['instances']:
        p = parts[pname]
        off_n[iname] = acc_n
        off_e[iname] = acc_e
        acc_n += max([x[0] for x in p['nodes']], default=0)
        acc_e += max([x[0] for x in p['elems']], default=0)

    w = open(dst, 'w', encoding='utf-8')
    w.write('*HEADING\n SNECER -> CalculiX (flattened)\n')
    w.write('*NODE\n')
    for (iname, pname) in asm['instances']:
        on, p = off_n[iname], parts[pname]
        for (nid, x, y, z) in p['nodes']:
            w.write(' %d, %.6f, %.6f, %.6f\n' % (nid + on, x, y, z))

    for (iname, pname) in asm['instances']:
        oe, p = off_e[iname], parts[pname]
        on = off_n[iname]
        w.write('*ELEMENT, TYPE=C3D10, ELSET=E_%s\n' % iname)
        for (eid, et, conn) in p['elems']:
            w.write(' %d, %s\n' % (eid + oe, ', '.join(str(c + on) for c in conn)))

    # 零件级集合
    for (iname, pname) in asm['instances']:
        p = parts[pname]
        on, oe = off_n[iname], off_e[iname]
        for sname, ids in p['elsets'].items():
            w.write('*ELSET, ELSET=%s__%s\n' % (iname, sname))
            for k in range(0, len(ids), 16):
                w.write(' ' + ', '.join(str(x + oe) for x in ids[k:k + 16]) + '\n')
        for sname, ids in p['nsets'].items():
            w.write('*NSET, NSET=%s__%s\n' % (iname, sname))
            for k in range(0, len(ids), 16):
                w.write(' ' + ', '.join(str(x + on) for x in ids[k:k + 16]) + '\n')

    # 装配级集合
    for name, (inst, ids) in asm['nsets'].items():
        if inst is None:
            continue
        w.write('*NSET, NSET=%s\n' % name)
        ids2 = [x + off_n[inst] for x in ids]
        for k in range(0, len(ids2), 16):
            w.write(' ' + ', '.join(str(x) for x in ids2[k:k + 16]) + '\n')
    for name, (inst, ids) in asm['elsets'].items():
        if inst is None:
            continue
        w.write('*ELSET, ELSET=%s\n' % name)
        ids2 = [x + off_e[inst] for x in ids]
        for k in range(0, len(ids2), 16):
            w.write(' ' + ', '.join(str(x) for x in ids2[k:k + 16]) + '\n')

    # 材料
    mats = []
    for (iname, pname) in asm['instances']:
        for (elset, mat) in parts[pname]['sections']:
            if mat and mat not in mats:
                mats.append(mat)
    for mat in mats:
        w.write('*MATERIAL, NAME=%s\n' % mat)
        d = mats_def.get(mat, {})
        for key in ('ELASTIC', 'DENSITY'):
            if key in d:
                w.write('*%s\n' % key)
                for v in d[key]:
                    w.write(' ' + v + '\n')

    # 截面
    for (iname, pname) in asm['instances']:
        for (elset, mat) in parts[pname]['sections']:
            w.write('*SOLID SECTION, ELSET=%s__%s, MATERIAL=%s\n' % (iname, elset, mat))

    # 表面
    for sname, entries in asm['surfaces'].items():
        w.write('*SURFACE, TYPE=ELEMENT, NAME=%s\n' % sname)
        for (elset, face) in entries:
            w.write(' %s, %s\n' % (elset, face))

    # Tie
    for item in asm['ties']:
        name, data = item[0], item[1]
        pair = [x.strip() for x in data.split(',')]
        extra = ''
        if len(item) > 2:
            tolv = item[2].get('position tolerance')
            if tolv:
                extra = ', POSITION TOLERANCE=%s' % tolv
        w.write('*TIE, NAME=%s%s\n' % (name, extra))
        w.write(' %s, %s\n' % (pair[0], pair[1] if len(pair) > 1 else ''))

    # 边界
    if asm['boundaries']:
        w.write('*BOUNDARY\n')
        sym = {'XSYMM': '1', 'YSYMM': '2', 'ZSYMM': '3',
               'XASYMM': '1', 'YASYMM': '2', 'ZASYMM': '3'}
        for d in asm['boundaries']:
            f = [x.strip() for x in d.split(',')]
            if len(f) >= 2 and f[1].upper() in sym:
                d2 = '%s, %s' % (f[0], sym[f[1].upper()])
            elif len(f) >= 2 and f[1].upper() == 'ENCASTRE':
                d2 = '%s, 1, 6' % f[0]
            elif len(f) >= 2 and f[1].upper() == 'PINNED':
                d2 = '%s, 1, 3' % f[0]
            else:
                d2 = d
            w.write(' ' + d2 + '\n')

    # 分析步
    w.write('*STEP\n')
    if asm.get('buckle'):
        w.write('*BUCKLE\n')
        for dl in asm['buckle']:
            w.write(' ' + dl + '\n')
    else:
        w.write('*STATIC\n')
    if asm['dsloads']:
        w.write('*DSLOAD\n')
        for d in asm['dsloads']:
            w.write(' ' + d + '\n')
    for (iname, pname) in asm['instances']:
        w.write('*EL PRINT, ELSET=E_%s\n S\n' % iname)
    w.write('*NODE FILE\n U\n*EL FILE\n S\n*END STEP\n')
    w.close()
    print('written', dst, '| 节点', acc_n, '单元', acc_e)
    print('实例', asm['instances'])
    print('Tie', asm['ties'])
    print('BC', len(asm['boundaries']), 'DSLOAD', len(asm['dsloads']))


if __name__ == '__main__':
    main()






