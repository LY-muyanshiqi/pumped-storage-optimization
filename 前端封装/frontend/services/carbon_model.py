import numpy as np

# 物理常数 (与 MATLAB evaluate_objective.m 完全一致)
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
h_coal = 300


def compute_daily_carbon_three_stage(Nt, fh):
    """
    三段式火电碳排放模型，逐日计算。
    与 MATLAB evaluate_objective.m 完全一致。

    参数:
    - Nt: (365, 24) 火电出力 (有/无抽蓄时分别传入)
    - fh: (365, 24) 负荷数据

    返回: (365,) 逐日碳排放量
    """
    days = Nt.shape[0]
    EMI = np.zeros(days)

    for d in range(days):
        nth = Nt[d, :]
        min_val = np.min(nth)
        max_val = np.max(nth)
        Zt_f = (max_val - min_val) / 0.7

        if Zt_f > max_val:
            Nt_b = 0.0
        else:
            Nt_b = max_val - Zt_f

        TH = nth - Nt_b
        THmax = Zt_f
        Emi_b = h_coal * OF * Cc * Mco2 / Mc * Nt_b

        day_emi = 0
        for i in range(24):
            th_val = THmax * 0.3 if TH[i] < THmax * 0.3 else TH[i]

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
            day_emi += Ce * th_val + Emi_b

        EMI[d] = day_emi

    return EMI


def calculate_carbon_reduction(data):
    """
    使用三段式模型计算碳减排量（替代原固定系数法）。
    返回值格式与原 data_loader.calculate_carbon_reduction 完全兼容。

    参数:
    - data: dict 含 'Nt', 'Nt2', 'fh' 三个 (365,24) 数组

    返回: dict
    """
    Nt = data['Nt']
    Nt2 = data['Nt2']
    fh = data['fh']

    emi_with_ps = compute_daily_carbon_three_stage(Nt, fh)
    emi_without_ps = compute_daily_carbon_three_stage(Nt2, fh)

    daily_carbon_change = (emi_with_ps - emi_without_ps) / 10000
    carbon_change = daily_carbon_change.sum()
    power_change = (Nt.sum() - Nt2.sum()) / 1e6

    return {
        'power_change': power_change,
        'carbon_change': carbon_change,
        'daily_carbon_change': daily_carbon_change,
        'Nt': Nt, 'Nt2': Nt2,
        'carbon_factor': 0,
        'coal_consumption': {'high': 300, 'mid': 330, 'low': 370}
    }
