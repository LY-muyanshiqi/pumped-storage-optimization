"""
榆林园区逐时新能源出力 v3
直接使用 NASA POWER 榆林坐标气象数据 + 榆林实际装机容量
2026-07-29
"""
import numpy as np
import requests
import time
import os

LOCAL_DIR = os.path.dirname(os.path.abspath(__file__))

# ═══════════════════════════════════════════════
# 榆林园区参数
# ═══════════════════════════════════════════════
WIND_CAP  = 1000   # MW (国网榆林)
SOLAR_CAP = 1000   # MW (国网榆林)
HYDRO_CAP = 50     # MW (榆林基本无水)
LOAD_MAX  = 10250  # MW (2025夏)
LOAD_AVG  = 8200   # MW

# 目标年发电量 (亿kWh)
WIND_GEN  = 22.0   # 2200h x 1000MW
SOLAR_GEN = 17.0   # 1700h x 1000MW

# ═══════════════════════════════════════════════
# NASA POWER API
# ═══════════════════════════════════════════════
def fetch_power(lat, lon, params, year=2023):
    url = 'https://power.larc.nasa.gov/api/temporal/hourly/point'
    p = {
        'parameters': params,
        'community': 'RE',
        'longitude': lon, 'latitude': lat,
        'start': f'{year}0101', 'end': f'{year}1231',
        'format': 'JSON',
    }
    r = requests.get(url, params=p, timeout=120)
    data = r.json()
    return data['properties']['parameter']


def to_365x24(hourly):
    arr = np.zeros(365 * 24)
    for k, v in hourly.items():
        m, d, h = int(k[4:6]), int(k[6:8]), int(k[8:10])
        days_before = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
        doy = days_before[m - 1] + d - 1
        arr[doy * 24 + h] = v
    return arr.reshape(365, 24)


def to_power_curve(ws, cap, cut_in=3, rated=12, cut_out=25):
    """风速 -> 风电出力"""
    p = np.zeros_like(ws)
    mid = (ws >= cut_in) & (ws < rated)
    full = (ws >= rated) & (ws <= cut_out)
    p[mid] = cap * ((ws[mid] - cut_in) / (rated - cut_in)) ** 2.5
    p[full] = cap
    return np.clip(p, 0, cap)


def to_solar_power(ghi, cap):
    """GHI -> 光伏出力"""
    p = cap * (ghi / 1000.0)
    p[ghi < 10] = 0
    return np.clip(p, 0, cap)


# ═══════════════════════════════════════════════
# 获取榆林气象数据 (2个采样点)
# ═══════════════════════════════════════════════
print("Fetching Yulin weather data...")
points = [
    (38.29, 109.73, 'Yulin-City'),
    (38.50, 109.50, 'Yushen-Park'),
]

all_ws = []
all_ghi = []

for lat, lon, label in points:
    print(f'  {label} ({lat}, {lon})...', end=' ')
    raw = fetch_power(lat, lon, 'WS50M,ALLSKY_SFC_SW_DWN')
    ws = to_365x24(raw['WS50M'])
    ghi = to_365x24(raw['ALLSKY_SFC_SW_DWN'])
    all_ws.append(ws)
    all_ghi.append(ghi)
    print('OK')
    time.sleep(0.3)

ws_avg  = np.mean(all_ws, axis=0)
ghi_avg = np.mean(all_ghi, axis=0)

# ═══════════════════════════════════════════════
# 计算出力
# ═══════════════════════════════════════════════
wind_raw  = to_power_curve(ws_avg, WIND_CAP)
solar_raw = to_solar_power(ghi_avg, SOLAR_CAP)

# 校准到目标年发电量
wind_cur  = wind_raw.sum() / 10000
solar_cur = solar_raw.sum() / 10000
print(f'\n校准前: 风电={wind_cur:.1f}亿kWh, 光伏={solar_cur:.1f}亿kWh')

if wind_cur > 0:
    wind_raw = wind_raw * (WIND_GEN / wind_cur)
    wind_raw = np.clip(wind_raw, 0, WIND_CAP)
if solar_cur > 0:
    solar_raw = solar_raw * (SOLAR_GEN / solar_cur)
    solar_raw = np.clip(solar_raw, 0, SOLAR_CAP)

wind_gen  = wind_raw.sum() / 10000
solar_gen = solar_raw.sum() / 10000
print(f'校准后: 风电={wind_gen:.1f}亿kWh ({wind_gen*100/WIND_CAP:.0f}h), '
      f'光伏={solar_gen:.1f}亿kWh ({solar_gen*100/SOLAR_CAP:.0f}h)')
print(f'风电 max={wind_raw.max():.0f}MW, 光伏 max={solar_raw.max():.0f}MW')

# 水电: 微小的常值
hydro_raw = np.ones((365, 24)) * HYDRO_CAP * 0.5
# FH 负荷: 从陕西数据缩放
DATA_DIR = os.path.join(os.path.dirname(LOCAL_DIR), '全年抽蓄减碳效益优化计算')
fh_shape = np.loadtxt(os.path.join(DATA_DIR, 'FH.txt'))
fh = fh_shape * (LOAD_AVG / fh_shape.mean())

# ═══════════════════════════════════════════════
# 保存
# ═══════════════════════════════════════════════
out_dir = os.path.join(LOCAL_DIR, 'yulin_nslde_data')
os.makedirs(out_dir, exist_ok=True)
np.savetxt(os.path.join(out_dir, 'yulin_wind.txt'),  wind_raw,  fmt='%.2f')
np.savetxt(os.path.join(out_dir, 'yulin_solar.txt'), solar_raw, fmt='%.2f')
np.savetxt(os.path.join(out_dir, 'yulin_hydro.txt'), hydro_raw, fmt='%.2f')
np.savetxt(os.path.join(out_dir, 'yulin_FH.txt'),    fh,        fmt='%.2f')
print(f'\nSaved to {out_dir}')
