"""
MATLAB 输出后处理：将 run_multi_province.m 生成的 .txt 文件转换为 .npy
运行时机：MATLAB run_multi_province.m 完成后
"""
import numpy as np
import os

DATA_DIR = os.path.dirname(os.path.abspath(__file__))

for prov in ['gansu', 'qinghai', 'ningxia']:
    sol_txt = os.path.join(DATA_DIR, f'{prov}_solution.txt')
    zg_txt = os.path.join(DATA_DIR, f'{prov}_z_gain.txt')

    if os.path.exists(sol_txt):
        sol = np.loadtxt(sol_txt)
        np.save(os.path.join(DATA_DIR, f'{prov}_solution.npy'), sol)
        print(f'{prov}: solution {sol.shape} -> {prov}_solution.npy')
    else:
        print(f'{prov}: {prov}_solution.txt NOT FOUND - run MATLAB first!')

    if os.path.exists(zg_txt):
        zg = np.loadtxt(zg_txt)
        np.save(os.path.join(DATA_DIR, f'{prov}_z_gain.npy'), zg)
        print(f'{prov}: z_gain {zg.shape} -> {prov}_z_gain.npy')
        valid = ~np.isinf(zg[:, 0])
        print(f'  Valid days: {valid.sum()}/{zg.shape[0]}')
        if valid.sum() > 0:
            print(f'  f1 range: [{zg[valid, 0].min():.1f}, {zg[valid, 0].max():.1f}]')
            print(f'  f2 range: [{zg[valid, 1].min():.1f}, {zg[valid, 1].max():.1f}]')
    else:
        print(f'{prov}: {prov}_z_gain.txt NOT FOUND - run MATLAB first!')

print('\nDone! Now run the frontend app.py to verify.')
