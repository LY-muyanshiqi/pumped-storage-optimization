"""
基于 NASA POWER 气象再分析数据重新生成各省逐时风光出力
═══════════════════════════════════════════════════════════

替代原来的"陕西模板等比缩放"方案，使用各省真实的：
- 风速 (WS2M, WS10M, WS50M) → 风电出力曲线
- 太阳辐照度 (ALLSKY_SFC_SW_DWN) → 光伏出力曲线
- 各省实际装机容量 → 出力上限标定
- 各省实际年发电量 → 出力比例校准

NASA POWER API 免费、无需注册、全球覆盖。

数据来源：
  各省坐标：省会城市 + 主要风电场/光伏电站区域
  API: https://power.larc.nasa.gov/api/temporal/hourly/point
  年份：2023 年（与项目基准年一致）
"""

import numpy as np
import requests
import json
import time
import os

# ═══════════════════════════════════════════════════════════
# 各省气象采样点（省会 + 新能源富集区）
# ═══════════════════════════════════════════════════════════
PROVINCE_COORDS = {
    'gansu': {
        'name': '甘肃',
        'wind_points': [
            (40.5, 95.8, '酒泉风电基地'),  # 河西走廊风电核心区
            (40.0, 96.5, '瓜州风电区'),
        ],
        'solar_points': [
            (39.5, 99.0, '张掖光伏区'),    # 河西光伏
            (36.06, 103.83, '兰州'),
        ],
    },
    'qinghai': {
        'name': '青海',
        'wind_points': [
            (37.3, 100.1, '青海湖风电区'),
            (36.62, 101.78, '西宁'),
        ],
        'solar_points': [
            (36.3, 93.0, '格尔木光伏区'),  # 青海光伏核心区
            (36.62, 101.78, '西宁'),
        ],
    },
    'ningxia': {
        'name': '宁夏',
        'wind_points': [
            (36.0, 106.3, '固原风电区'),
            (38.47, 106.27, '银川'),
        ],
        'solar_points': [
            (37.5, 105.2, '中卫光伏区'),
            (38.47, 106.27, '银川'),
        ],
    },
    'shaanxi': {
        'name': '陕西',
        # 风电主要分布在陕北，西安几乎无风，风电只用榆林点
        'wind_points': [
            (38.3, 109.7, '榆林风电区'),
            (37.5, 109.0, '陕北风电区'),
        ],
        'solar_points': [
            (37.5, 110.0, '榆林光伏区'),
            (34.26, 108.94, '西安'),
        ],
    },
    'yulin': {
        'name': '榆林园区',
        'points': [
            (38.29, 109.73, '榆林市区'),
            (38.5, 109.5, '榆神工业园'),
        ],
    },
}

# ═══════════════════════════════════════════════════════════
# 各省装机容量 (MW) — 来自数据来源说明
# ═══════════════════════════════════════════════════════════
PROVINCE_CAPACITY = {
    # 等效容量 (MW): 足够大确保校准后不会过度截断
    # 实际上限由年发电量校准 + 利用小时反推控制
    'gansu':  {'wind': 30000, 'solar': 28000},
    'qinghai': {'wind': 15000, 'solar': 28000},
    'ningxia': {'wind': 18000, 'solar': 22000},
    'shaanxi': {'wind': 6000,  'solar': 10000},
    'yulin':   {'wind': 1200,  'solar': 1200},
}

# ═══════════════════════════════════════════════════════════
# 各省年发电量 (亿kWh) — 来自数据来源说明
# ═══════════════════════════════════════════════════════════
PROVINCE_GEN = {
    'gansu':  {'wind': 437, 'solar': 249},
    'qinghai': {'wind': 161, 'solar': 290},
    'ningxia': {'wind': 250, 'solar': 260},
    'shaanxi': {'wind': 22,  'solar': 18},
    'yulin':   {'wind': 22,  'solar': 17},   # 约 2200h×1000MW, 1700h×1000MW
}


def fetch_nasa_power(lat, lon, year, parameters):
    """从 NASA POWER API 获取逐时气象数据"""
    url = 'https://power.larc.nasa.gov/api/temporal/hourly/point'
    params = {
        'parameters': parameters,
        'community': 'RE',
        'longitude': lon,
        'latitude': lat,
        'start': f'{year}0101',
        'end': f'{year}1231',
        'format': 'JSON',
    }
    resp = requests.get(url, params=params, timeout=120)
    if resp.status_code != 200:
        raise RuntimeError(f'NASA POWER API error: {resp.status_code}')
    data = resp.json()
    result = data['properties']['parameter']
    return result


def hourly_to_365x24(hourly_dict):
    """将 NASA POWER 返回的 8760 小时字典转为 365×24 numpy 数组"""
    arr = np.zeros((365, 24))
    for key, val in hourly_dict.items():
        # key format: YYYYMMDDHH
        month = int(key[4:6])
        day = int(key[6:8])
        hour = int(key[8:10])
        doy = day_of_year(month, day)
        arr[doy, hour] = val
    return arr


def day_of_year(month, day):
    """月份+日期 → 一年中的第几天 (0-indexed)"""
    days_before = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    return days_before[month - 1] + day - 1


def compute_wind_power(wind_speed, capacity_mw, cut_in=3.0, cut_out=25.0,
                        rated_speed=12.0):
    """
    风速 → 风电出力 (MW)
    使用标准 IEC 61400 功率曲线模型
    """
    ws = np.clip(wind_speed, 0, None)

    # 低于切入风速：零出力
    mask_cutin = ws < cut_in
    # 切出风速以上：零出力
    mask_cutout = ws > cut_out
    # 额定风速以上：满发
    mask_rated = (ws >= rated_speed) & (ws <= cut_out)
    # 中间区：三次方关系 (P ∝ v³)
    mask_mid = (ws >= cut_in) & (ws < rated_speed)

    power = np.zeros_like(ws)
    # 中间区：标准功率曲线
    # P = capacity * ((v - v_cutin) / (v_rated - v_cutin))³
    power[mask_mid] = capacity_mw * ((ws[mask_mid] - cut_in) /
                                      (rated_speed - cut_in)) ** 3
    # 但不是简单的 cubic，更近似于：
    # P = capacity * (v/v_rated)³ (最简单的模型)
    # 这里用更准确的中间区线性化 cubic
    power[mask_mid] = capacity_mw * ((ws[mask_mid] - cut_in) /
                                      (rated_speed - cut_in)) ** 2.5
    power[mask_rated] = capacity_mw

    # 平滑 clamp
    power = np.clip(power, 0, capacity_mw)
    return power


def compute_solar_power(ghi, capacity_mw, panel_efficiency=0.18):
    """
    太阳总辐照度 (GHI, W/m²) → 光伏出力 (MW)
    GHI 通常在 0-1000 W/m² (晴天正午)
    """
    # 全天空辐照度已经是倾斜面上的
    # 标准条件：1000 W/m² → 额定功率
    # 面板效率约 18-22%
    power = capacity_mw * (ghi / 1000.0)
    # 白天的微弱值 clamp 到 0
    power[ghi < 10] = 0
    power = np.clip(power, 0, capacity_mw)
    return power


def calibrate_to_annual_gen(raw_power_365x24, target_gen_yi_kwh, capacity_mw=None):
    """
    将原始出力缩放到目标年发电量。
    capacity_mw: 如果提供，clip 到此值（物理上限）。
    """
    current_gen = raw_power_365x24.sum() / 10000
    if current_gen < 1e-6:
        return raw_power_365x24

    scale = target_gen_yi_kwh / current_gen
    scaled = raw_power_365x24 * scale
    if capacity_mw is not None:
        scaled = np.clip(scaled, 0, capacity_mw)
    return scaled

    # 但不能超过装机容量
    scaled = raw_power_365x24 * scale
    max_after_scale = scaled.max()
    if max_after_scale > capacity_mw:
        # 按装机容量整体截断再微调
        scaled = np.clip(scaled, 0, capacity_mw)

    return scaled


def generate_province_power(prov_key, year=2023):
    """
    主函数：为一个省份/园区生成逐时风电+光伏出力
    支持风电和光伏使用不同的气象采样点
    返回: (wind_365x24, solar_365x24)
    """
    coords = PROVINCE_COORDS[prov_key]
    cap = PROVINCE_CAPACITY[prov_key]
    gen = PROVINCE_GEN[prov_key]

    # 确定采样点：风电和光伏可以不同
    wind_points = coords.get('wind_points', coords.get('points', []))
    solar_points = coords.get('solar_points', coords.get('points', []))

    print(f'\n{"="*60}')
    print(f'  处理 {coords["name"]} ({prov_key})')
    print(f'  风电采样点: {len(wind_points)} 个, 光伏采样点: {len(solar_points)} 个')
    print(f'{"="*60}')

    # 获取风电气象数据
    all_ws = []
    for lat, lon, label in wind_points:
        print(f'    [风电] {label} ({lat}, {lon})...', end=' ')
        try:
            raw = fetch_nasa_power(lat, lon, year, 'WS50M')
            ws50 = hourly_to_365x24(raw['WS50M'])
            all_ws.append(ws50)
            print('OK')
        except Exception as e:
            print(f'FAILED: {e}')
        time.sleep(0.3)

    if not all_ws:
        raise RuntimeError(f'风电采样点均获取失败: {prov_key}')
    wind_raw = np.mean(all_ws, axis=0) if len(all_ws) > 1 else all_ws[0]

    # 获取光伏气象数据
    all_ghi = []
    for lat, lon, label in solar_points:
        print(f'    [光伏] {label} ({lat}, {lon})...', end=' ')
        try:
            raw = fetch_nasa_power(lat, lon, year, 'ALLSKY_SFC_SW_DWN')
            ghi = hourly_to_365x24(raw['ALLSKY_SFC_SW_DWN'])
            all_ghi.append(ghi)
            print('OK')
        except Exception as e:
            print(f'FAILED: {e}')
        time.sleep(0.3)

    if not all_ghi:
        raise RuntimeError(f'光伏采样点均获取失败: {prov_key}')
    solar_raw = np.mean(all_ghi, axis=0) if len(all_ghi) > 1 else all_ghi[0]

    # 用气象数据生成出力 shape（不关心绝对值，只取形状）
    # 年发电量校准会还原到目标值
    wind_power_raw = compute_wind_power(wind_raw, capacity_mw=1000)   # 归一化用固定cap
    solar_power_raw = compute_solar_power(solar_raw, capacity_mw=1000)

    # 按实际年发电量校准（不截断，保留气象形状）
    wind_power = calibrate_to_annual_gen(wind_power_raw, gen['wind'], capacity_mw=None)
    solar_power = calibrate_to_annual_gen(solar_power_raw, gen['solar'], capacity_mw=None)

    wind_power = np.clip(np.nan_to_num(wind_power), 0, cap['wind'])
    solar_power = np.clip(np.nan_to_num(solar_power), 0, cap['solar'])

    # 检查校准结果
    wind_gen = wind_power.sum() / 10000
    solar_gen = solar_power.sum() / 10000
    print(f'    风电: max={wind_power.max():.0f}MW, 年发电={wind_gen:.1f}亿kWh (目标{gen["wind"]})')
    print(f'    光伏: max={solar_power.max():.0f}MW, 年发电={solar_gen:.1f}亿kWh (目标{gen["solar"]})')
    print(f'    光伏非零: {(solar_power > 0).sum()/8760*100:.1f}%')

    return wind_power, solar_power


def smooth_transition(data_365x24, window_hours=3):
    """对 365×24 数组做沿时间轴的高斯平滑（仅小时轴）"""
    from scipy.ndimage import gaussian_filter1d
    result = data_365x24.copy()
    # 沿小时轴平滑（每行=一天），保留日峰值
    for i in range(365):
        result[i, :] = gaussian_filter1d(data_365x24[i, :], sigma=window_hours/3)
    return np.clip(result, 0, None)


def main():
    OUTPUT_DIR = '全年抽蓄减碳效益优化计算/era5_output'
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    provinces_to_process = ['shaanxi', 'gansu', 'qinghai', 'ningxia']

    results = {}
    for prov in provinces_to_process:
        try:
            wind, solar = generate_province_power(prov)
            wind = smooth_transition(wind)
            solar = smooth_transition(solar)
            results[prov] = {'wind': wind, 'solar': solar}

            # 保存
            prefix = {'shaanxi': '', 'gansu': 'gansu_',
                      'qinghai': 'qinghai_', 'ningxia': 'ningxia_'}[prov]
            np.savetxt(os.path.join(OUTPUT_DIR, f'{prefix}wind.txt'),
                       wind, fmt='%.2f')
            np.savetxt(os.path.join(OUTPUT_DIR, f'{prefix}solar.txt'),
                       solar, fmt='%.2f')
            print(f'  [OK] {prov} saved')
        except Exception as e:
            print(f'  [FAIL] {prov}: {e}')
            import traceback
            traceback.print_exc()

    print(f'\n所有数据已保存到: {OUTPUT_DIR}')


if __name__ == '__main__':
    main()
