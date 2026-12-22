# -*- coding: utf-8 -*-
"""ccx_workflow.py — CalculiX 一键流程（静力/屈曲/接触 通用）

用法:
  python ccx_workflow.py <JOB.inp> [--no-run] [--derive] [--shot DS,E]...

步骤:
  1. 运行 ccx_i4_static.exe -i <JOB>   （--no-run 跳过）
  2. 解析 .dat: 积分点应力主应力统计 / 屈曲特征值 (MODE NO BUCKLING FACTOR)
  3. 解析 .frd: 数据集清单、DISP→Umax、CONTACT→CPRESS/COPEN
  4. --derive: 从 .frd 的 STRESS 块生成 MPRI (最大主应力) / VONM 数据集 → <JOB>_mp.frd
  5. --shot DS,E: 调 tools\\cgx_shot.ps1 用 cgx 批处理出云图 (<JOB>_ds<DS>e<E>.png)

只依赖 numpy（不需要 matplotlib）。
"""
import argparse
import os
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CCX = os.environ.get('CCX_EXE') or os.path.join(HERE, 'ccx', 'calculix_2.24_4win', 'ccx_i4_static.exe')
SHOT_PS1 = os.path.join(HERE, 'cgx_shot.ps1')


# ---------------- .dat ----------------
def parse_dat_stress(path):
    rows = []
    with open(path, encoding='utf-8', errors='ignore') as f:
        for L in f:
            t = L.split()
            if len(t) == 8:
                try:
                    rows.append([float(x) for x in t[2:]])
                except ValueError:
                    pass
    if not rows:
        return None
    S = np.asarray(rows)
    T = np.zeros((len(S), 3, 3))
    T[:, 0, 0], T[:, 1, 1], T[:, 2, 2] = S[:, 0], S[:, 1], S[:, 2]
    T[:, 0, 1] = T[:, 1, 0] = S[:, 3]
    T[:, 0, 2] = T[:, 2, 0] = S[:, 4]
    T[:, 1, 2] = T[:, 2, 1] = S[:, 5]
    ev = np.linalg.eigvalsh(T)
    mx, mn = ev[:, 2], ev[:, 0]
    return dict(n_ip=len(S), max=float(mx.max()), p999=float(np.percentile(mx, 99.9)),
                p01min=float(np.percentile(mn, 0.1)), min=float(mn.min()))


def parse_dat_eigen(path):
    """ccx 屈曲 .dat 的 MODE NO / BUCKLING FACTOR 表"""
    out = []
    with open(path, encoding='utf-8', errors='ignore') as f:
        lines = f.readlines()
    i = 0
    while i < len(lines):
        if 'MODE NO' in lines[i] and ('BUCKLING' in lines[i] or (i + 1 < len(lines) and 'BUCKLING' in lines[i + 1])):
            j = i + 2
            while j < len(lines):
                t = lines[j].split()
                if len(t) >= 2:
                    try:
                        out.append((int(t[0]), float(t[1])))
                        j += 1
                        continue
                    except ValueError:
                        pass
                if out:
                    break
                j += 1
            i = j
        else:
            i += 1
    return out


# ---------------- .frd ----------------
def frd_datasets(lines):
    ds = []
    for i, L in enumerate(lines):
        if L.startswith(' -4'):
            name = L[4:16].strip()
            try:
                ncomp = int(L[16:22])
            except ValueError:
                ncomp = 0
            ds.append(dict(idx=len(ds) + 1, name=name, ncomp=ncomp, line=i))
    return ds


def frd_block_values(lines, ds_entry):
    """读一个 dataset 块的所有行 [nid, v1..vn] 以及 -5 分量名"""
    i = ds_entry['line'] + 1
    names = []
    while i < len(lines) and lines[i].startswith(' -5'):
        names.append(lines[i][4:16].strip())
        i += 1
    ids, vals = [], []
    while i < len(lines) and lines[i].startswith(' -1'):
        L = lines[i]
        ids.append(int(L[3:13]))
        nv = (len(L) - 13) // 12      # DISP 的 ALL 分量由 cgx 计算，不写在文件里
        vals.append([float(L[13 + j * 12:25 + j * 12]) for j in range(nv)])
        i += 1
    return names, np.asarray(ids), np.asarray(vals)


def frd_summary(path):
    with open(path, encoding='utf-8', errors='ignore') as f:
        lines = f.read().splitlines()
    dss = frd_datasets(lines)
    res = dict(datasets=[(d['idx'], d['name'], d['ncomp']) for d in dss])
    # 第一个 DISP → Umax
    for d in dss:
        if d['name'] == 'DISP':
            _, ids, v = frd_block_values(lines, d)
            res['umax'] = float(np.linalg.norm(v[:, :3], axis=1).max())
            break
    for d in dss:
        if d['name'] == 'CONTACT':
            names, ids, v = frd_block_values(lines, d)
            res['contact_names'] = names
            for k, nm in enumerate(names):
                res['contact_' + nm] = (float(v[:, k].min()), float(v[:, k].max()))
            break
    return res


def derive_frd(path, out):
    """从 .frd 的第一个 STRESS 块造 MPRI / VONM 两个标量数据集，追加到文件末尾的 9999 前"""
    with open(path, encoding='utf-8', errors='ignore') as f:
        lines = f.read().splitlines()
    dss = frd_datasets(lines)
    sd = [d for d in dss if d['name'] == 'STRESS']
    if not sd:
        print('  [derive] 没有 STRESS 数据，跳过')
        return None
    names, ids, S = frd_block_values(lines, sd[0])
    T = np.zeros((len(S), 3, 3))
    T[:, 0, 0], T[:, 1, 1], T[:, 2, 2] = S[:, 0], S[:, 1], S[:, 2]
    T[:, 0, 1] = T[:, 1, 0] = S[:, 3]
    T[:, 0, 2] = T[:, 2, 0] = S[:, 4]
    T[:, 1, 2] = T[:, 2, 1] = S[:, 5]
    mx = np.linalg.eigvalsh(T)[:, 2]
    vm = np.sqrt(0.5 * ((S[:, 0] - S[:, 1]) ** 2 + (S[:, 1] - S[:, 2]) ** 2 + (S[:, 2] - S[:, 0]) ** 2)
                 + 3 * (S[:, 3] ** 2 + S[:, 4] ** 2 + S[:, 5] ** 2))
    base = max(d['idx'] for d in dss)
    blk = []
    for k, (nm, v) in enumerate((('MPRI', mx), ('VONM', vm))):
        blk.append('    1PSTEP%26d%12d%12d          ' % (base + k + 1, 1, 1))
        blk.append('  100CL  101 1.000000000     %6d                     0    1           1' % len(ids))
        blk.append(' -4  %-12s1    1' % nm)
        blk.append(' -5  %-12s1    4    1    1' % nm)
        for nid, vv in zip(ids, v):
            blk.append(' -1%10d%12.5E' % (nid, vv))
        blk.append(' -3')
    pos = len(lines) - 1
    while pos >= 0 and lines[pos].strip() != '9999':
        pos -= 1
    if pos < 0:
        pos = len(lines)
    outl = lines[:pos] + blk + lines[pos:]
    with open(out, 'w', encoding='utf-8') as f:
        f.write('\n'.join(outl) + '\n')
    print('  [derive] %s → %s (MPRI max %.2f, VONM max %.2f)' % (os.path.basename(path), os.path.basename(out), mx.max(), vm.max()))
    return out


# ---------------- cgx ----------------
def cgx_shot(frd, ds, ent, out):
    cmds = 'ds %d e %d' % (ds, ent) + '\nview elem on'
    cmd = ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', SHOT_PS1,
           '-Frd', frd, '-Commands', cmds, '-Out', out]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='ignore')
    print('  [shot] ' + ((r.stdout or '').strip() or (r.stderr or '').strip()[-300:]))


def _run_script(script, src, dst):
    """调用 tools 下的转换脚本 (abq2ccx.py / trvec2cload.py)"""
    r = subprocess.run([sys.executable, os.path.join(HERE, script), src, dst],
                       capture_output=True, text=True, encoding='utf-8', errors='ignore')
    if r.returncode != 0:
        raise SystemExit('  [prepare] %s 失败:\n%s' % (script, (r.stderr or r.stdout)[-600:]))
    return r.stdout


def _has_trvec(text):
    lines = text.splitlines()
    for i, L in enumerate(lines):
        if L.strip().upper().startswith('*DSLOAD'):
            j = i + 1
            while j < len(lines) and not lines[j].strip().startswith('*'):
                if 'TRVEC' in lines[j].upper():
                    return True
                j += 1
    return False


def prepare_from_abq(orig, out_path, converter='auto'):
    """Abaqus 原始 .inp → ccx 可跑的 .inp

    converter:
      'abq2ccx' : 用 PyPI 的 abq2ccx 包 (python -m abq2ccx; 需 pip install abq2ccx)
      'local'   : 用本仓库的 abq2ccx.py (+ 需要时 trvec2cload.py)
      'auto'    : 装了 abq2ccx 包就用它, 否则退回 local
    之后若含 *CONTACT PAIR 会注入 *CONTACT FILE (见 ensure_contact_output)。
    """
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    import importlib.util
    use_ext = converter == 'abq2ccx' or (converter == 'auto' and importlib.util.find_spec('abq2ccx') is not None)
    if use_ext:
        r = subprocess.run([sys.executable, '-m', 'abq2ccx', orig, out_path],
                           capture_output=True, text=True, encoding='utf-8', errors='ignore')
        if r.returncode != 0:
            raise SystemExit('  [prepare] abq2ccx 失败:\n%s' % ((r.stderr or r.stdout or '')[-600:]))
        print('  [prepare] abq2ccx (PyPI) → %s' % os.path.basename(out_path))
        text = open(out_path, encoding='utf-8', errors='ignore').read()
        if _has_trvec(text):          # 一般不会：abq2ccx 已经把 TRVEC 转成 *CLOAD
            tmp = out_path + '.tmp'
            _run_script('trvec2cload.py', out_path, tmp)
            os.replace(tmp, out_path)
            print('  [prepare] TRVEC→CLOAD (fallback)')
        return
    raw = out_path[:-4] + '_raw.inp'
    _run_script('abq2ccx.py', orig, raw)
    text = open(raw, encoding='utf-8', errors='ignore').read()
    if _has_trvec(text):
        _run_script('trvec2cload.py', raw, out_path)
        print('  [prepare] abq2ccx(local) → %s ; TRVEC→CLOAD → %s' % (os.path.basename(raw), os.path.basename(out_path)))
    else:
        with open(out_path, 'w', encoding='utf-8') as f:
            f.write(text)
        print('  [prepare] abq2ccx(local) → %s' % os.path.basename(out_path))


def ensure_contact_output(path):
    """输入里有 *CONTACT PAIR 而没有 *CONTACT FILE 时，自动在 *END STEP 前注入接触输出请求"""
    text = open(path, encoding='utf-8', errors='ignore').read()
    up = text.upper()
    if '*CONTACT PAIR' in up and '*CONTACT FILE' not in up:
        lines = text.splitlines()
        k = max(i for i, L in enumerate(lines) if L.strip().upper().startswith('*END STEP'))
        lines[k:k] = ['*CONTACT FILE', 'CDIS, CSTRESS']
        with open(path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')
        return True
    return False


def _resolve_ds(frdfile, tok):
    """数据集编号或名字 → 编号 (e.g. '4' / 'MPRI' / 'CONTACT')"""
    try:
        return int(tok)
    except ValueError:
        with open(frdfile, encoding='utf-8', errors='ignore') as f:
            lines = f.read().splitlines()
        for d in frd_datasets(lines):
            if d['name'] == tok.upper():
                return d['idx']
        raise SystemExit('  数据集 %s 不存在; 现有: %s' % (tok, [d['name'] for d in frd_datasets(lines)]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('inp', help='ccx 输入 .inp（或配合 --from-abq 时的输出路径）')
    ap.add_argument('--from-abq', metavar='ORIG.inp', help='Abaqus 原始输入: 自动转换(abq2ccx+TRVEC+接触输出)后再跑')
    ap.add_argument('--converter', choices=('auto', 'abq2ccx', 'local'), default='auto',
                    help='--from-abq 用哪个转换器: abq2ccx = PyPI 包(推荐), local = 本仓库脚本, auto = 有则用 PyPI')
    ap.add_argument('--no-run', action='store_true')
    ap.add_argument('--derive', action='store_true')
    ap.add_argument('--shot', nargs='+', default=[], metavar='DS,E  (DS 可写数据集名，如 MPRI:1)')
    a = ap.parse_args()

    inp = os.path.abspath(a.inp)
    wd = os.path.dirname(inp)
    job = os.path.splitext(os.path.basename(inp))[0]
    dat = os.path.join(wd, job + '.dat')
    frd = os.path.join(wd, job + '.frd')

    print('== %s ==' % job)
    if a.from_abq:
        prepare_from_abq(os.path.abspath(a.from_abq), inp, a.converter)
    if os.path.exists(inp) and ensure_contact_output(inp):
        print('  [prepare] 注入 *CONTACT FILE (CDIS, CSTRESS)')

    if not a.no_run:
        t0 = time.time()
        r = subprocess.run([CCX, '-i', job], cwd=wd, capture_output=True, text=True,
                           encoding='utf-8', errors='ignore')
        out = r.stdout or ''
        print('  ccx exit=%d  %.0f s' % (r.returncode, time.time() - t0))
        nerr = sum(1 for x in out.splitlines() if '*ERROR' in x)
        if nerr:
            print('  ccx *ERROR 行数: %d' % nerr)
            print('\n'.join([x for x in out.splitlines() if '*ERROR' in x][:5]))
        if r.returncode != 0:
            sys.exit(r.returncode)

    rep = []
    if os.path.exists(dat):
        st = parse_dat_stress(dat)
        if st:
            rep.append('stress(IP): max %.2f  p99.9 %.2f  p0.1min %.2f  min %.2f  (n=%d)'
                       % (st['max'], st['p999'], st['p01min'], st['min'], st['n_ip']))
        ev = parse_dat_eigen(dat)
        if ev:
            rep.append('buckling factors: ' + ', '.join('%d:%.3f' % e for e in ev))
    if os.path.exists(frd):
        fs = frd_summary(frd)
        rep.append('datasets: ' + ', '.join('%d:%s(%d)' % d for d in fs['datasets']))
        if 'umax' in fs:
            rep.append('Umax %.5f mm' % fs['umax'])
        for k, v in fs.items():
            if k.startswith('contact_') and k != 'contact_names':
                rep.append('%s min %.4g max %.4g' % (k[8:], v[0], v[1]))
    for x in rep:
        print('  ' + x)

    shot_frd = frd
    if a.derive and os.path.exists(frd):
        shot_frd = derive_frd(frd, os.path.join(wd, job + '_mp.frd')) or frd

    for spec in a.shot:
        ds_tok, ent = spec.replace(',', ':').split(':')
        ds = _resolve_ds(shot_frd, ds_tok)
        cgx_shot(shot_frd, ds, int(ent), os.path.join(wd, '%s_ds%de%d.png' % (job, ds, int(ent))))

    with open(os.path.join(wd, job + '_summary.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(rep) + '\n')


if __name__ == '__main__':
    main()
