import numpy as np

# 读取当前水电（全1600MW）
hydro_path = '../前端封装/frontend/data/hydro.txt'
hydro = np.loadtxt(hydro_path)

days_in_month = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
seasonal_factors = []
day_idx = 0
for m, dim in enumerate(days_in_month):
    if m in [5, 6, 7, 8]:       # 夏季丰水期 6-9月
        factor = 1.15
    elif m in [11, 0, 1]:        # 冬季枯水期 12-2月
        factor = 0.85
    else:                         # 过渡期
        factor = 1.0
    for d in range(dim):
        seasonal_factors.append(factor + np.random.uniform(-0.03, 0.03))

seasonal_factors = np.array(seasonal_factors)

new_hydro = np.zeros((365, 24))
for d in range(365):
    hour_factor = 1.0 + 0.05 * np.sin(np.pi * (np.arange(24) - 6) / 12)
    new_hydro[d, :] = 1600 * seasonal_factors[d] * hour_factor

np.savetxt(hydro_path, new_hydro, fmt='%.1f')
print(f'Shaanxi hydro updated: min={new_hydro.min():.0f} max={new_hydro.max():.0f} mean={new_hydro.mean():.0f}')
