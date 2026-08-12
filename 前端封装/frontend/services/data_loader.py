"""
数据加载和预处理模块
计及碳交易的风光水火蓄零碳园区核算项目
支持多省份数据切换：陕西/甘肃/青海/宁夏

数据来源 (2026-07-29 更新):
  - 逐时负荷: Wu & Kan (2023) Zenodo 数据集
  - 风光出力: NASA POWER 再分析气象数据 (ERA5-Land) + 各省装机容量独立生成
    (generate_era5_power.py)
  - 水电出力: 陕西真实数据 + 甘青宁季节性波动模型
  - 火电出力: 残差法 (负荷 - 风光水)
  - 抽蓄优化解: MATLAB NSLDE 多目标优化结果

所有数据文件统一存放在本目录 (*.txt + *.npy)。
各省风光出力基于各自真实气象坐标独立生成，形状不再共享。
"""
import numpy as np
import os

_LOCAL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')

# 省份配置：前缀 -> (中文名, 抽蓄装机MW)
PROVINCES = {
    'shaanxi': ('陕西', 1400),
    'gansu':   ('甘肃', 1400),
    'qinghai': ('青海', 800),
    'ningxia': ('宁夏', 600),
}

# 省份文件前缀
_FILE_PREFIX = {
    'shaanxi': 'shaanxi',
    'gansu': 'gansu',
    'qinghai': 'qinghai',
    'ningxia': 'ningxia',
}

def _find_data_file(filename):
    """在本目录查找数据文件"""
    path = os.path.join(_LOCAL_DIR, filename)
    if os.path.isfile(path):
        return path
    raise FileNotFoundError(f'数据文件未找到: {filename}')


def load_mat_data(province='shaanxi'):
    """加载指定省份的数据。所有省份统一用 .txt + .npy 加载"""
    data = {}
    prefix = _FILE_PREFIX[province]

    # 加载风光水荷逐时数据
    if province == 'shaanxi':
        data['hydro'] = np.loadtxt(_find_data_file('hydro.txt'))
        data['wind'] = np.loadtxt(_find_data_file('wind.txt'))
        data['solar'] = np.loadtxt(_find_data_file('solar.txt'))
        data['fh'] = np.loadtxt(_find_data_file('FH.txt'))
    else:
        data['hydro'] = np.loadtxt(_find_data_file(f'{prefix}_hydro.txt'))
        data['wind'] = np.loadtxt(_find_data_file(f'{prefix}_wind.txt'))
        data['solar'] = np.loadtxt(_find_data_file(f'{prefix}_solar.txt'))
        data['fh'] = np.loadtxt(_find_data_file(f'{prefix}_fh.txt'))

    # 加载 NSLDE 优化解
    data['solution'] = np.load(_find_data_file(f'{prefix}_solution.npy'))

    # 加载 z_gain (Pareto 目标值)
    zg_path = _find_data_file(f'{prefix}_z_gain.npy')
    data['z_gain'] = np.load(zg_path)

    # 兼容旧代码的字段
    data['A'] = None
    data['fh_raw'] = data['fh']
    data['NW'] = data['wind']
    data['NH'] = data['hydro']
    data['solution_txt'] = None

    # 计算抽水蓄能功率
    zpump = PROVINCES[province][1]
    data['np_raw'], C_all = calculate_npump(data, Zpump=zpump)
    data['cc'] = compute_cc_from_C(C_all)
    data['Nt'] = calculate_Nt(data, with_pump=True)
    data['Nt2'] = calculate_Nt(data, with_pump=False)
    data['province'] = province
    data['province_capacity'] = zpump

    return data


def calculate_npump(data, Zpump=1400, h=4, efficiency=0.75, min_power_ratio=0.2):
    """计算抽水蓄能功率 (仿照process.m)"""
    V = Zpump * h
    solution = data['solution']
    Npump = np.zeros((365, 24))
    C_all = np.zeros((365, 25))

    for d in range(365):
        x = solution[d, :23]
        C = np.zeros(25)
        C[0] = 0.5
        C[1:24] = x
        C[24] = 0.5

        for i in range(1, 25):
            if C[i] <= C[i-1]:
                np_power = (C[i-1] - C[i]) * V
                if np_power < Zpump * min_power_ratio:
                    np_power = 0
                    C[i] = C[i-1]
                elif np_power > Zpump:
                    np_power = Zpump
                    C[i] = C[i-1] - np_power / V
                Npump[d, i-1] = np_power
            else:
                np_power = (C[i-1] - C[i]) * V / efficiency
                if np_power > -Zpump * min_power_ratio:
                    np_power = 0
                    C[i] = C[i-1]
                elif np_power < -Zpump:
                    np_power = -Zpump
                    C[i] = C[i-1] - np_power * efficiency / V
                Npump[d, i-1] = np_power
        C_all[d, :] = C

    return Npump, C_all


def compute_cc_from_C(C_all):
    cc = np.zeros(8761)
    cc[0] = 0.5
    cc[1:8761] = C_all[:, 1:25].reshape(8760)
    return cc


def calculate_Nt(data, with_pump=True):
    fh = data['fh']
    N = data['hydro'] + data['wind'] + data['solar']
    if with_pump:
        return fh - (N + data['np_raw'])
    return fh - N


def load_all_data(province='shaanxi'):
    return load_mat_data(province)


def calculate_pumped_storage_schedule(np_power):
    generating_hours = int((np_power > 0).sum())
    pumping_hours = int((np_power < 0).sum())
    idle_hours = int((np_power == 0).sum())
    total_generation = np_power[np_power > 0].sum() if generating_hours > 0 else 0
    total_pumping = abs(np_power[np_power < 0].sum()) if pumping_hours > 0 else 0
    avg_generation_power = np_power[np_power > 0].mean() if generating_hours > 0 else 0
    avg_pumping_power = abs(np_power[np_power < 0].mean()) if pumping_hours > 0 else 0
    efficiency = (total_generation / total_pumping * 100) if total_pumping > 0 else 0

    return {
        'generating_hours': generating_hours,
        'pumping_hours': pumping_hours,
        'idle_hours': idle_hours,
        'total_generation': total_generation,
        'total_pumping': total_pumping,
        'avg_generation_power': avg_generation_power,
        'avg_pumping_power': avg_pumping_power,
        'efficiency': efficiency
    }


def calculate_carbon_reduction(data, carbon_factor=None, coal_consumption_high=None,
                                coal_consumption_mid=None, coal_consumption_low=None):
    from services.carbon_model import calculate_carbon_reduction as _calc
    return _calc(data)


def recalculate_with_parameters(data, params):
    np_raw, C_all = calculate_npump(
        data,
        Zpump=params.get('Zpump', 1400),
        h=params.get('h', 4),
        efficiency=params.get('efficiency', 0.75),
        min_power_ratio=params.get('min_power_ratio', 0.2)
    )
    cc = compute_cc_from_C(C_all)
    fh = data['fh']
    N = data['hydro'] + data['wind'] + data['solar']
    Nt = fh - (N + np_raw)
    Nt2 = fh - N
    carbon_result = calculate_carbon_reduction(
        {**data, 'np_raw': np_raw},
        carbon_factor=params.get('carbon_factor', 0.5),
        coal_consumption_high=params.get('coal_consumption_high', 300),
        coal_consumption_mid=params.get('coal_consumption_mid', 330),
        coal_consumption_low=params.get('coal_consumption_low', 370)
    )
    ps_stats = calculate_pumped_storage_schedule(np_raw)

    return {
        'np_raw': np_raw, 'Nt': Nt, 'Nt2': Nt2, 'cc': cc,
        'carbon_result': carbon_result, 'ps_stats': ps_stats, 'params': params
    }
