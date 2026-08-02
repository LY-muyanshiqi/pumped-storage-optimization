"""
为甘青宁三省计算 Pareto 解集 (z_gain)
复现 evaluate_objective.m 的目标函数计算

注意：甘青宁的 _solution.npy 来自简化生成过程，
新能源占比极高（甘肃 345%、青海 844%、宁夏 94%），
C[24]=0.5 约束可能不严格满足，但 solution 仍可用于实际调度计算。
"""
import numpy as np
import os

DATA_DIR = os.path.dirname(os.path.abspath(__file__))

# 物理常数（与 MATLAB evaluate_objective.m 完全一致）
OF = 0.99
Cc = 0.7
Mco2 = 44
Mc = 12
e_100, e_50, e_40, e_30 = 0.953, 0.934, 0.92, 0.904
g_100, g_50, g_40, g_30 = 0.458, 0.442, 0.424, 0.401
Cq = 0.9183
a_coeff = 0.02
ps, us, Ms = 0.01, 0.95, 32
as_coeff, ys = 0.0148, 0.00392


def evaluate_objective(x, Nh, Nw, Np_val, L, Zpump, h):
    """
    复现 MATLAB evaluate_objective.m
    返回 [f1, f2] = [火电调峰容量, 碳排放量]
    违反 C[24]=0.5 约束时返回 inf
    """
    V = Zpump * h
    N = Nh + Nw + Np_val

    C = np.zeros(25)
    C[0] = 0.5
    C[1:24] = x
    C[24] = 0.5

    Npump = np.zeros(24)
    for i in range(24):
        if C[i + 1] <= C[i]:
            np_power = (C[i] - C[i + 1]) * V
            if np_power < Zpump * 0.2:
                np_power = 0
                C[i + 1] = C[i]
            if np_power > Zpump:
                np_power = Zpump
                C[i + 1] = C[i] - np_power / V
        else:
            np_power = (C[i] - C[i + 1]) * V / 0.75
            if np_power > -Zpump * 0.2:
                np_power = 0
                C[i + 1] = C[i]
            if np_power < -Zpump:
                np_power = -Zpump
                C[i + 1] = C[i] - np_power * 0.75 / V
        Npump[i] = np_power

    # 约束检查
    if abs(C[24] - 0.5) > 1e-8:
        return np.array([np.inf, np.inf])

    Nn = N + Npump
    Nt = L - Nn

    Zt_f = (np.max(Nt) - np.min(Nt)) / 0.7
    if Zt_f > np.max(Nt):
        Nt_b = 0.0
    else:
        Nt_b = np.max(Nt) - Zt_f

    TH = Nt - Nt_b
    THmax = Zt_f
    h_coal = 300
    Emi_b = h_coal * OF * Cc * Mco2 / Mc * Nt_b

    EMI = np.zeros(24)
    for i in range(24):
        th_val = max(TH[i], THmax * 0.3)

        if th_val < THmax * 0.4:
            H = 370
            ratio = (th_val - THmax * 0.3) / (THmax * 0.4 - THmax * 0.3)
            e_i = e_30 + ratio * (e_40 - e_30)
            g_i = g_30 + ratio * (g_40 - g_30)
            Ce1 = H * OF * Cc * Mco2 / Mc
            Ce2 = H * (1 - e_i / e_100) * Cq + H * (1 - g_i / g_100) * Cq + a_coeff * H * Cq
            Ce3 = H * ps * us * Mco2 / Ms + H * as_coeff * Cq + H * ys * Cq
        elif th_val < THmax * 0.5:
            H = 330
            ratio = (th_val - THmax * 0.4) / (THmax * 0.5 - THmax * 0.4)
            e_i = e_40 + ratio * (e_50 - e_40)
            g_i = g_40 + ratio * (g_50 - g_40)
            Ce1 = H * OF * Cc * Mco2 / Mc
            Ce2 = H * (1 - e_i / e_100) * Cq + H * (1 - g_i / g_100) * Cq + a_coeff * H * Cq
            Ce3 = 0
        else:
            H = 300
            Ce1 = H * OF * Cc * Mco2 / Mc
            Ce2 = 0
            Ce3 = 0

        Ce = Ce1 + Ce2 + Ce3
        EMI[i] = Ce * th_val + Emi_b

    f1 = Zt_f
    f2 = np.sum(EMI)
    return np.array([f1, f2])


def compute_z_gain(province, Zpump, h=4):
    """为指定省份计算 z_gain (365, 2)，约束违规日设为 inf"""
    solution = np.load(os.path.join(DATA_DIR, f'{province}_solution.npy'))
    NH = np.loadtxt(os.path.join(DATA_DIR, f'{province}_hydro.txt'))
    NW = np.loadtxt(os.path.join(DATA_DIR, f'{province}_wind.txt'))
    NP = np.loadtxt(os.path.join(DATA_DIR, f'{province}_solar.txt'))
    FH = np.loadtxt(os.path.join(DATA_DIR, f'{province}_fh.txt'))

    N_days = solution.shape[0]
    z_gain = np.zeros((N_days, 2))
    constraint_fails = 0

    for d in range(N_days):
        z_gain[d, :] = evaluate_objective(
            solution[d, :23], NH[d, :], NW[d, :], NP[d, :], FH[d, :], Zpump, h
        )
        if np.isinf(z_gain[d, 0]):
            constraint_fails += 1

    valid = ~np.isinf(z_gain[:, 0])
    print(f'  Valid days: {valid.sum()}/{N_days}, constraint fails: {constraint_fails}')
    if valid.sum() > 0:
        print(f'  f1 range: [{z_gain[valid, 0].min():.1f}, {z_gain[valid, 0].max():.1f}]')
        print(f'  f2 range: [{z_gain[valid, 1].min():.1f}, {z_gain[valid, 1].max():.1f}]')

    return z_gain


if __name__ == '__main__':
    provinces = [
        ('gansu', 1400),
        ('qinghai', 800),
        ('ningxia', 600),
    ]

    for prov, zpump in provinces:
        print(f'\n===== Computing z_gain for {prov} (Zpump={zpump}MW) =====')
        z_gain = compute_z_gain(prov, zpump)
        np.save(os.path.join(DATA_DIR, f'{prov}_z_gain.npy'), z_gain)
        print(f'Saved: {prov}_z_gain.npy, shape={z_gain.shape}')

    print('\n===== All done! =====')
