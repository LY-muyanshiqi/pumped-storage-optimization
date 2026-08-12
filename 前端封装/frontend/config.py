"""
集中配置模块 — 参数预设、默认值、页面定义
火电深度调峰+抽水蓄能减碳效益优化系统
"""

# ---- 参数预设方案 ----
PRESETS = {
    "\U0001f3f7️ 自定义（手动调整）": None,
    "\U0001f4cb 默认方案": {
        'zpump': 1400, 'h_val': 4, 'efficiency_val': 0.75, 'min_power': 0.2,
        'carbon_factor': 0.5, 'coal_high': 300, 'coal_mid': 330, 'coal_low': 370,
    },
    "\U0001f33f 高消纳方案": {
        'zpump': 2000, 'h_val': 5, 'efficiency_val': 0.85, 'min_power': 0.15,
        'carbon_factor': 0.4, 'coal_high': 290, 'coal_mid': 320, 'coal_low': 360,
    },
    "\U0001f30d 深度低碳方案": {
        'zpump': 1600, 'h_val': 4, 'efficiency_val': 0.8, 'min_power': 0.15,
        'carbon_factor': 0.35, 'coal_high': 285, 'coal_mid': 315, 'coal_low': 355,
    },
    "⚡ 灵活调峰方案": {
        'zpump': 2500, 'h_val': 3, 'efficiency_val': 0.7, 'min_power': 0.25,
        'carbon_factor': 0.55, 'coal_high': 300, 'coal_mid': 330, 'coal_low': 380,
    },
}

# ---- 默认参数 ----
DEFAULT_PARAMS = {
    'zpump': 1400, 'h_val': 4, 'efficiency_val': 0.75, 'min_power': 0.2,
    'carbon_factor': 0.5, 'coal_high': 300, 'coal_mid': 330, 'coal_low': 370,
    'custom_params': None, 'recalculated_result': None, 'view_mode': '全年总览',
    '_last_preset': '\U0001f3f7️ 自定义（手动调整）',
    'preset_select': '\U0001f3f7️ 自定义（手动调整）',
}

LLM_ENABLED = False  # 默认关闭LLM决策建议，使用规则引擎

# ---- CCER碳交易参数 ----
CCER_PARAMS = {
    # 榆林能源化工园区默认参数 (准东参数已迁移至 CCER_PARAMS_ZHUNDONG)
    'park_thermal_capacity': 20000,      # 火电装机 MW (榆林约2000万kW, 由新能源>50%反推)
    'park_wind_capacity': 1000,          # 风电装机 MW (榆林新能源2011万中风电约占半)
    'park_pv_capacity': 1000,            # 光伏装机 MW
    'park_avg_load': 10250,              # 园区平均负荷 MW (取国网榆林2025年夏最大负荷1025万kW)
    'park_peak_valley_ratio': 0.30,      # 峰谷差率 (从陕西FH.txt逐时数据计算)
    'park_ps_capacity': 1400,            # 抽蓄装机 MW (镇安, 2024.12投产)
    'wind_annual_hours': 2200,           # 风电年利用小时
    'pv_annual_hours': 1200,             # 光伏年利用小时
    'process_emission_ratio': 0.30,      # 煤化工过程排放占比 (榆林煤化工集群, 基于产能结构推算)

    # 碳排放强度 tCO2/MWh
    'carbon_intensity_rated': 0.80,
    'carbon_intensity_deep': 0.92,
    'carbon_intensity_oil': 1.05,
    'intensity_weight_rated': 0.50,      # 额定工况时间占比
    'intensity_weight_deep': 0.30,       # 深度不助燃占比
    'intensity_weight_oil': 0.20,        # 深度助燃占比

    # CCER
    'ccer_price_low': 30,
    'ccer_price_base': 90,               # 2026.7.16全国碳市场收盘价90.13元/t
    'ccer_price_high': 200,
    'ccer_discount_rate': 0.05,          # NPV折现率
    'ccer_project_life': 10,             # 项目寿命 年
    'ccer_dev_cost_low': 30,             # CCER开发成本 万元/年
    'ccer_dev_cost_high': 50,

    # 经济
    'avg_electricity_price': 0.32,       # 陕西大工业代理购电 元/kWh (2026.4月323.2元/MWh)

    # 新能源
    'renewable_volatility': 0.40,        # 新能源出力波动率 (从陕西逐时数据标定)
    'curtailment_rate_no_ps': 0.12,      # 无抽蓄弃电率 (陕西2024.11实测弃光12%)
    'ps_curtailment_absorption': 0.875,  # 抽蓄消纳弃电比例

    # 社会效益折算系数
    'tree_co2_absorption': 0.018,        # 单棵树年固碳 tCO2
    'household_annual_co2': 2.5,         # 户均年碳排放 tCO2
    'coal_to_co2': 2.78,                 # 吨标煤->tCO2

    # 分时电价 (陕发改价格[2025]1034号, 2025.8.1起执行)
    'tou_peak_premium': 1.70,            # 高峰上浮70%
    'tou_valley_discount': 0.30,         # 低谷下浮70%
    'tou_peak_valley_ratio': 5.67,       # 峰谷价比
    'tou_valley_hours': [0,1,2,3,4,5,11,12,13],  # 低谷时段
    'tou_peak_hours': [16,17,18,19,20,21,22],      # 高峰时段
}

# 准东园区参数 (保留用于跨区可推广性验证)
CCER_PARAMS_ZHUNDONG = {
    'park_thermal_capacity': 7000,
    'park_wind_capacity': 2800,
    'park_pv_capacity': 4200,
    'park_avg_load': 5933,
    'park_peak_valley_ratio': 0.18,
    'park_ps_capacity': 1200,
    'wind_annual_hours': 2200,
    'pv_annual_hours': 1200,
    'process_emission_ratio': 0.35,
    'carbon_intensity_rated': 0.80,
    'carbon_intensity_deep': 0.92,
    'carbon_intensity_oil': 1.05,
    'intensity_weight_rated': 0.50,
    'intensity_weight_deep': 0.30,
    'intensity_weight_oil': 0.20,
    'ccer_price_low': 30,
    'ccer_price_base': 90,               # 2026.7.16全国碳市场收盘价90.13元/t
    'ccer_price_high': 200,
    'ccer_discount_rate': 0.05,
    'ccer_project_life': 10,
    'ccer_dev_cost_low': 30,
    'ccer_dev_cost_high': 50,
    'avg_electricity_price': 0.35,
    'renewable_volatility': 0.45,
    'curtailment_rate_no_ps': 0.125,
    'ps_curtailment_absorption': 0.875,
    'tree_co2_absorption': 0.018,
    'household_annual_co2': 2.5,
    'coal_to_co2': 2.78,
    'tou_peak_premium': 1.70,
    'tou_valley_discount': 0.30,
    'tou_peak_valley_ratio': 5.67,
    'tou_valley_hours': [0,1,2,3,4,5,11,12,13],
    'tou_peak_hours': [16,17,18,19,20,21,22],
}

# ---- 页面分组导航 ----
PAGE_GROUPS = {
    "\U0001f3e0 首页": ["\U0001f3e0 项目首页"],
    "\U0001f4ca 核心看板": ["\U0001f3e0 系统总览", "\U0001f4c8 综合分析报告"],
    "\U0001f4c8 专项分析": ["\U0001f33f 新能源分析", "\U0001f4a7 抽水蓄能调度",
                        "\U0001f525 火电调峰与碳减排", "\U0001f3af Pareto前沿分析",
                        "\U0001f3c6 算法Benchmark", "\U0001f4ca 四省对比",
                        "\U0001f4c5 典型日调度对比"],
    "\U0001f4b0 CCER碳交易": ["\U0001f4b0 碳交易核算", "\U0001f3ed 园区场景应用"],
    "⚙️ 模型与参数": ["\U0001f4d0 计算公式详解", "⚙️ 参数调整",
                         "\U0001f5c3️ 原始数据浏览"],
    "\U0001f52c 高级功能": ["\U0001f3a8 高级可视化", "\U0001f9e0 高级分析", "\U0001f52c A/B参数对比"],
    "\U0001f3ed 荷测企业": ["\U0001f3ed 企业ESG报告", "\U0001f4cb CBAM合规评估"],
    "\U0001f4cb 方法学与溯源": ["\U0001f4cb 数据来源与方法论", "\U0001f50d 数据溯源与验证"],
}
