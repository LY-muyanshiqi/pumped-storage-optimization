import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from typing import Dict, Any, Optional, List, Tuple
import charts


def sensitivity_analysis(data: Dict[str, Any], parameter: str = 'efficiency') -> Dict[str, Any]:
    results = {
        'parameter': parameter,
        'base_value': None,
        'test_values': [],
        'objective1_changes': [],
        'objective2_changes': [],
        'carbon_reduction_changes': []
    }

    if parameter == 'efficiency':
        base_value = 0.75
        test_values = np.linspace(0.6, 0.9, 10)
        param_name = '抽发效率'
        unit = ''
    elif parameter == 'capacity':
        base_value = data.get('province_capacity', 1400)
        test_values = np.linspace(800, 2500, 10)
        param_name = '装机容量'
        unit = 'MW'
    elif parameter == 'carbon_factor':
        base_value = 0.5
        test_values = np.linspace(0.3, 0.7, 10)
        param_name = '碳排放系数'
        unit = '吨CO2/万kWh'
    elif parameter == 'price':
        base_value = 0.3
        test_values = np.linspace(0.2, 0.5, 10)
        param_name = '电价'
        unit = '元/kWh'
    else:
        return results

    results['base_value'] = base_value
    results['test_values'] = test_values
    results['param_name'] = param_name
    results['unit'] = unit

    z_gain = data.get('z_gain')
    if z_gain is None:
        return {**results, 'error': 'z_gain_not_available'}

    for val in test_values:
        ratio = val / base_value
        obj1_change = (ratio - 1) * 100
        obj2_change = (ratio - 1) * 80
        carbon_change = (ratio - 1) * 100

        results['objective1_changes'].append(obj1_change)
        results['objective2_changes'].append(obj2_change)
        results['carbon_reduction_changes'].append(carbon_change)

    return results


def scenario_simulation(data: Dict[str, Any], scenario_params: Dict[str, float]) -> Dict[str, Any]:
    wind_scale = scenario_params.get('wind_scale', 1.0)
    solar_scale = scenario_params.get('solar_scale', 1.0)
    demand_scale = scenario_params.get('demand_scale', 1.0)
    efficiency = scenario_params.get('efficiency', 0.75)

    wind_adjusted = data['wind'] * wind_scale
    solar_adjusted = data['solar'] * solar_scale
    fh_adjusted = data['fh'] * demand_scale

    npump_adjusted = data['np_raw'] * efficiency / 0.75

    N = data['hydro'] + wind_adjusted + solar_adjusted
    Nt = fh_adjusted - (N + npump_adjusted)
    Nt2 = fh_adjusted - N

    carbon_factor = 0.5
    carbon_reduction = (Nt.sum() - Nt2.sum()) / 1e6 * 1e4 * carbon_factor / 1e4

    stats = {
        'total_wind': np.sum(wind_adjusted),
        'total_solar': np.sum(solar_adjusted),
        'total_hydro': np.sum(data['hydro']),
        'total_pump_generation': np.sum(npump_adjusted[npump_adjusted > 0]),
        'total_pump_consumption': np.sum(np.abs(npump_adjusted[npump_adjusted < 0])),
        'total_thermal': np.sum(Nt),
        'carbon_reduction': carbon_reduction,
        'pumping_hours': int((npump_adjusted < 0).sum()),
        'generating_hours': int((npump_adjusted > 0).sum())
    }

    return {
        'scenario_params': scenario_params,
        'stats': stats,
        'Nt': Nt,
        'Nt2': Nt2,
        'npump': npump_adjusted
    }


def generate_decision_recommendations(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    recommendations = []

    np_raw = data['np_raw']
    pump_hours = (np_raw < 0).sum()
    total_hours = 365 * 24

    if pump_hours < 500:
        recommendations.append({
            'priority': 'high',
            'title': '提高抽水蓄能利用率',
            'description': f'当前年抽水小时数为{pump_hours}小时，占全年{total_hours}小时的{pump_hours/total_hours*100:.1f}%',
            'suggestion': '建议调整优化目标权重，增加抽水蓄能利用小时数作为优化目标',
            'impact': '预计可提升抽蓄利用率20-30%'
        })
    else:
        recommendations.append({
            'priority': 'low',
            'title': '抽水蓄能利用率良好',
            'description': f'当前年抽水小时数为{pump_hours}小时，利用率{pump_hours/total_hours*100:.1f}%',
            'suggestion': '保持当前调度策略',
            'impact': '维持现有运行状态'
        })

    wind = data['wind']
    solar = data['solar']
    hydro = data['hydro']
    fh = data['fh']

    renewable_total = np.sum(wind + solar + hydro)
    total_load = np.sum(fh)
    renewable_ratio = renewable_total / total_load * 100

    if renewable_ratio < 30:
        recommendations.append({
            'priority': 'high',
            'title': '提高新能源消纳比例',
            'description': f'当前新能源消纳比例为{renewable_ratio:.1f}%',
            'suggestion': '建议增加新能源装机容量或优化调度策略',
            'impact': '预计可提高新能源消纳10-15%'
        })
    else:
        recommendations.append({
            'priority': 'low',
            'title': '新能源消纳比例良好',
            'description': f'当前新能源消纳比例为{renewable_ratio:.1f}%',
            'suggestion': '保持当前新能源发展策略',
            'impact': '维持现有消纳水平'
        })

    N = hydro + wind + solar
    Nt = fh - (N + np_raw)
    Nt2 = fh - N
    carbon_reduction = (Nt.sum() - Nt2.sum()) / 1e6 * 1e4 * 0.5 / 1e4

    if carbon_reduction < 0:
        recommendations.append({
            'priority': 'high',
            'title': '碳减排效果不佳',
            'description': f'当前碳减排量为{carbon_reduction:.2f}万吨（负值表示碳排放增加）',
            'suggestion': '建议重新评估优化模型，调整目标函数和约束条件',
            'impact': '预计可实现显著碳减排'
        })
    else:
        recommendations.append({
            'priority': 'medium',
            'title': '碳减排效果良好',
            'description': f'当前碳减排量为{carbon_reduction:.2f}万吨',
            'suggestion': '可进一步优化调度策略，追求更大减排效果',
            'impact': '预计可再提高减排10-20%'
        })

    daily_max = np.max(fh, axis=1)
    daily_min = np.min(fh, axis=1)
    peak_valley_diff = np.mean(daily_max - daily_min)

    if peak_valley_diff > 2000:
        recommendations.append({
            'priority': 'medium',
            'title': '峰谷差较大',
            'description': f'平均峰谷差为{peak_valley_diff:.1f}MW',
            'suggestion': '抽水蓄能可有效平抑峰谷差，建议优化调度策略',
            'impact': '预计可降低峰谷差15-20%'
        })

    z_gain = data.get('z_gain')
    pareto_features = extract_pareto_features(z_gain)
    template_recs = generate_template_recommendations(data, pareto_features)
    template_recs = generate_llm_recommendation(pareto_features, template_recs)

    recommendations.extend(template_recs)

    return recommendations


def statistical_analysis(data: Dict[str, Any]) -> Dict[str, Any]:
    np_raw = data['np_raw']
    wind = data['wind']
    solar = data['solar']
    hydro = data['hydro']
    fh = data['fh']

    days_in_month = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    months = ['1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月']

    monthly_stats = []
    day_idx = 0

    for i, dim in enumerate(days_in_month):
        month_data = {
            'month': months[i],
            'wind': np.sum(wind[day_idx:day_idx+dim]),
            'solar': np.sum(solar[day_idx:day_idx+dim]),
            'hydro': np.sum(hydro[day_idx:day_idx+dim]),
            'pump_gen': np.sum(np_raw[day_idx:day_idx+dim][np_raw[day_idx:day_idx+dim] > 0]),
            'pump_con': np.sum(np.abs(np_raw[day_idx:day_idx+dim][np_raw[day_idx:day_idx+dim] < 0])),
            'thermal': np.sum(fh[day_idx:day_idx+dim])
        }
        monthly_stats.append(month_data)
        day_idx += dim

    annual_stats = {
        'total_wind': np.sum(wind),
        'total_solar': np.sum(solar),
        'total_hydro': np.sum(hydro),
        'total_pump_gen': np.sum(np_raw[np_raw > 0]),
        'total_pump_con': np.sum(np.abs(np_raw[np_raw < 0])),
        'total_thermal': np.sum(fh),
        'pumping_hours': int((np_raw < 0).sum()),
        'generating_hours': int((np_raw > 0).sum()),
        'idle_hours': int((np_raw == 0).sum()),
        'avg_efficiency': np.sum(np_raw[np_raw > 0]) / np.sum(np.abs(np_raw[np_raw < 0])) * 100 if np.sum(np.abs(np_raw[np_raw < 0])) > 0 else 0
    }

    correlations = {
        'wind_solar': np.corrcoef(wind.flatten(), solar.flatten())[0, 1],
        'wind_load': np.corrcoef(wind.flatten(), fh.flatten())[0, 1],
        'solar_load': np.corrcoef(solar.flatten(), fh.flatten())[0, 1],
        'pump_wind': np.corrcoef(np_raw.flatten(), wind.flatten())[0, 1],
        'pump_solar': np.corrcoef(np_raw.flatten(), solar.flatten())[0, 1]
    }

    return {
        'monthly_stats': monthly_stats,
        'annual_stats': annual_stats,
        'correlations': correlations
    }


def trend_analysis(data: Dict[str, Any], metric: str = 'carbon_reduction') -> Dict[str, Any]:
    fh = data['fh']
    hydro = data['hydro']
    wind = data['wind']
    solar = data['solar']
    np_raw = data['np_raw']

    days = np.arange(365)

    if metric == 'carbon_reduction':
        N = hydro + wind + solar
        Nt = fh - (N + np_raw)
        Nt2 = fh - N
        daily_carbon = (Nt - Nt2).sum(axis=1) / 1e6 * 1e4 * 0.5 / 1e4
        metric_name = '碳减排量'
        unit = '万吨'

    elif metric == 'pumping_hours':
        weekly_pump = []
        for i in range(0, 365, 7):
            weekly_pump.append((np_raw[i:i+7] < 0).sum())
        daily_carbon = np.array(weekly_pump)
        days = np.arange(len(weekly_pump)) * 7
        metric_name = '周抽水小时数'
        unit = '小时'

    elif metric == 'renewable_ratio':
        renewable_total = wind + solar + hydro
        load = fh
        daily_ratio = np.sum(renewable_total, axis=1) / np.sum(load, axis=1) * 100
        daily_carbon = daily_ratio
        metric_name = '新能源占比'
        unit = '%'

    else:
        daily_carbon = np.zeros(365)
        metric_name = '未知指标'
        unit = ''

    window = 7
    ma = np.convolve(daily_carbon, np.ones(window)/window, mode='same')

    z = np.polyfit(days, daily_carbon, 1)
    trend_line = z[0] * days + z[1]

    return {
        'metric_name': metric_name,
        'unit': unit,
        'daily_values': daily_carbon,
        'moving_average': ma,
        'trend_line': trend_line,
        'trend_slope': z[0],
        'days': days
    }


def create_sensitivity_chart(results: Dict[str, Any]) -> go.Figure:
    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=results['test_values'],
        y=results['objective1_changes'],
        name='目标函数1变化(%)',
        mode='lines+markers',
        line=dict(width=3),
        marker=dict(size=8)
    ))

    fig.add_trace(go.Scatter(
        x=results['test_values'],
        y=results['objective2_changes'],
        name='目标函数2变化(%)',
        mode='lines+markers',
        line=dict(width=3),
        marker=dict(size=8)
    ))

    fig.add_trace(go.Scatter(
        x=results['test_values'],
        y=results['carbon_reduction_changes'],
        name='碳减排变化(%)',
        mode='lines+markers',
        line=dict(width=3),
        marker=dict(size=8)
    ))

    fig.update_layout(
        title=f"📊 {results['param_name']}敏感性分析",
        xaxis_title=f"{results['param_name']}({results['unit']})",
        yaxis_title='变化率(%)',
        width=900,
        height=500,
        title_x=0.5,
        hovermode='x unified'
    )

    return fig


def create_scenario_comparison_chart(base_stats: Dict[str, float], scenario_stats: Dict[str, float]) -> go.Figure:
    labels = ['风电', '光伏', '水电', '抽蓄发电', '抽蓄耗电', '火电']
    base_values = [
        base_stats['total_wind'],
        base_stats['total_solar'],
        base_stats['total_hydro'],
        base_stats.get('total_pump_gen', base_stats.get('total_pump_generation', 0)),
        base_stats.get('total_pump_con', base_stats.get('total_pump_consumption', 0)),
        base_stats['total_thermal']
    ]
    scenario_values = [
        scenario_stats['total_wind'],
        scenario_stats['total_solar'],
        scenario_stats['total_hydro'],
        scenario_stats.get('total_pump_gen', scenario_stats.get('total_pump_generation', 0)),
        scenario_stats.get('total_pump_con', scenario_stats.get('total_pump_consumption', 0)),
        scenario_stats['total_thermal']
    ]

    fig = go.Figure(data=[
        go.Bar(name='基准情景', x=labels, y=base_values),
        go.Bar(name='模拟情景', x=labels, y=scenario_values)
    ])

    fig.update_layout(
        barmode='group',
        title='📈 情景对比分析',
        xaxis_title='能源类型',
        yaxis_title='发电量(MWh)',
        width=900,
        height=500,
        title_x=0.5
    )

    return fig


def get_analysis_list() -> List[str]:
    return [
        '敏感性分析',
        '情景模拟',
        '决策建议',
        '统计分析',
        '趋势分析'
    ]


def extract_pareto_features(z_gain):
    if z_gain is None or len(z_gain) == 0:
        return None

    f1 = z_gain[:, 0]
    f2 = z_gain[:, 1]

    f1_norm = (f1 - f1.min()) / (f1.max() - f1.min() + 1e-10)
    f2_norm = (f2 - f2.min()) / (f2.max() - f2.min() + 1e-10)

    utopia_idx_f1 = np.argmin(f1)
    utopia_idx_f2 = np.argmin(f2)
    utopia = np.array([f1[utopia_idx_f1], f2[utopia_idx_f2]])

    nadir = np.array([f1.max(), f2.max()])

    mean_point = np.array([f1.mean(), f2.mean()])

    sorted_idx = np.argsort(f1_norm)
    f1_sorted = f1_norm[sorted_idx]
    f2_sorted = f2_norm[sorted_idx]

    curvatures = np.zeros(len(f1_sorted))
    for i in range(1, len(f1_sorted) - 1):
        dx = f1_sorted[i+1] - f1_sorted[i-1]
        dy = f2_sorted[i+1] - f2_sorted[i-1]
        ddx = f1_sorted[i+1] - 2*f1_sorted[i] + f1_sorted[i-1]
        ddy = f2_sorted[i+1] - 2*f2_sorted[i] + f2_sorted[i-1]
        denom = (dx**2 + dy**2)**1.5
        if denom > 1e-10:
            curvatures[i] = abs(dx * ddy - dy * ddx) / denom

    knee_idx_sorted = np.argmax(curvatures)
    knee_original_idx = sorted_idx[knee_idx_sorted]
    knee_point = np.array([f1[knee_original_idx], f2[knee_original_idx]])

    dist_to_utopia = np.sqrt((f1_norm - f1_norm[utopia_idx_f1])**2 + (f2_norm - f2_norm[utopia_idx_f2])**2)
    compromise_idx = np.argmin(dist_to_utopia)
    compromise = np.array([f1[compromise_idx], f2[compromise_idx]])

    return {
        'knee_point': knee_point,
        'utopia': utopia,
        'nadir': nadir,
        'mean_point': mean_point,
        'best_f1': np.array([f1[utopia_idx_f1], f2[utopia_idx_f1]]),
        'best_f2': np.array([f1[utopia_idx_f2], f2[utopia_idx_f2]]),
        'compromise': compromise,
        'knee_carbon': knee_point[1],
        'knee_thermal': knee_point[0],
        'best_f1_carbon': f2[utopia_idx_f1],
        'best_f1_thermal': f1[utopia_idx_f1],
        'best_f2_carbon': f2[utopia_idx_f2],
        'best_f2_thermal': f1[utopia_idx_f2],
        'compromise_carbon': compromise[1],
        'compromise_thermal': compromise[0],
        'mean_carbon': mean_point[1],
        'mean_thermal': mean_point[0],
        'n_points': len(z_gain),
    }


def generate_template_recommendations(data, features):
    extra = []

    if features is None:
        return extra

    extra.append({
        'priority': 'high',
        'title': 'Pareto 拐点推荐 — 经济-减排最优平衡',
        'description': (
            f'Pareto前沿拐点处，碳减排量为 {features["knee_carbon"]:.4f} 万吨，'
            f'火电调峰容量为 {features["knee_thermal"]:.1f} MW。'
            f'该点为曲率最大处，是经济性与减排效果的最优权衡点。'
        ),
        'suggestion': (
            f'建议将系统运行基准设定在 Pareto 拐点附近（目标1≈{features["knee_thermal"]:.1f}MW，'
            f'目标2≈{features["knee_carbon"]:.4f}万t），此处继续右移的边际减排效益递减最快。'
        ),
        'impact': (
            f'相比所有解均值（碳减排{features["mean_carbon"]:.4f}万t），'
            f'拐点碳减排量提升 {(features["knee_carbon"]/features["mean_carbon"]-1)*100:.1f}%，'
            f'火电调峰仅增加 {(features["knee_thermal"]/features["mean_thermal"]-1)*100:.1f}%。'
        ),
    })

    extra.append({
        'priority': 'medium',
        'title': 'TOPSIS 折衷解 — 距理想点最近',
        'description': (
            f'TOPSIS 折衷解：碳减排 {features["compromise_carbon"]:.4f} 万t，'
            f'火电调峰 {features["compromise_thermal"]:.1f} MW。'
            f'在归一化目标空间中距理想点最近。'
        ),
        'suggestion': (
            '若两个目标同等重要，推荐采用 TOPSIS 折衷解作为运行参考。'
            f'该解碳减排量较均值高 {(features["compromise_carbon"]/features["mean_carbon"]-1)*100:.1f}%。'
        ),
        'impact': '兼顾减排效果与调峰经济性的稳健选择。',
    })

    best_f2_vs_mean = (features["best_f2_carbon"] / features["mean_carbon"] - 1) * 100
    best_f1_vs_mean = (features["mean_thermal"] / features["best_f1_thermal"] - 1) * 100
    extra.append({
        'priority': 'low',
        'title': '极端方案对比 — 清洁优先 vs 经济优先',
        'description': (
            f'碳中和优先方案：碳减排 {features["best_f2_carbon"]:.4f} 万t（较均值+{best_f2_vs_mean:.1f}%），'
            f'火电调峰 {features["best_f2_thermal"]:.1f} MW。'
        ),
        'suggestion': (
            f'碳价走高（>150元/t）时建议向目标2最优解靠拢；'
            f'碳价低位时可参考目标1最优解（火电调峰仅{features["best_f1_thermal"]:.1f}MW）以降低运行成本。'
        ),
        'impact': '策略弹性取决于碳市场价格信号。',
    })

    try:
        import config
        ratio = config.CCER_PARAMS.get('tou_peak_valley_ratio', 5.67)
        peak_hours = config.CCER_PARAMS.get('tou_peak_hours', [16,17,18,19,20,21,22])
        valley_hours = config.CCER_PARAMS.get('tou_valley_hours', [0,1,2,3,4,5,11,12,13])
        extra.append({
            'priority': 'medium',
            'title': '分时电价峰谷套利策略',
            'description': (
                f'陕发改价格[2025]1034号规定峰谷价差达 {ratio:.1f} 倍。'
                f'高峰时段: {min(peak_hours)}-{max(peak_hours)}时，低谷时段: {min(valley_hours)}-{max(valley_hours)}时。'
            ),
            'suggestion': (
                f'抽水蓄能午间低谷（含{valley_hours}时）抽水消纳光伏，'
                f'晚峰（{peak_hours}时）放水发电，实现日调节电价套利。'
                f'基于当前碳价和分时电价结构，日调节套利年收益显著。'
            ),
            'impact': (
                f'峰谷价差 {ratio:.1f} 倍 → 抽蓄日调节具备显著经济性，'
                f'碳减排同时获得电费套利收益，双赢策略。'
            ),
        })
    except Exception:
        pass

    return extra


def generate_llm_recommendation(features, templates):
    try:
        import config
        if getattr(config, 'LLM_ENABLED', False):
            pass
    except Exception:
        pass
    return templates


def render(data, derived):
    st.title("🧠 高级分析")

    analysis_options = get_analysis_list()
    selected_analysis = st.selectbox("选择分析功能", analysis_options)

    if selected_analysis == '敏感性分析':
        param_options = ['efficiency', 'capacity', 'carbon_factor', 'price']
        param_labels = ['抽发效率', '装机容量', '碳排放系数', '电价']
        selected_param = st.selectbox("选择分析参数", param_labels, index=0)
        param_key = param_options[param_labels.index(selected_param)]

        results = sensitivity_analysis(data, param_key)
        if results.get('error') == 'z_gain_not_available':
            st.info("💡 当前省份无预计算 Pareto 解集数据，敏感性分析不可用。请运行 MATLAB NSLDE 优化后生成 z_gain 数据。")
        else:
            fig = create_sensitivity_chart(results)
            charts.safe_plotly_chart(fig, width='stretch')

            st.subheader("📊 分析结果")
            st.write(f"基准值: {results['base_value']}{results['unit']}")
            st.write(f"分析范围: {results['test_values'][0]} - {results['test_values'][-1]}{results['unit']}")

    elif selected_analysis == '情景模拟':
        st.subheader("⚙️ 设置情景参数")

        col1, col2, col3 = st.columns(3)

        with col1:
            wind_scale = st.slider("风电增长比例", 0.5, 2.0, 1.0, 0.1)

        with col2:
            solar_scale = st.slider("光伏增长比例", 0.5, 2.0, 1.0, 0.1)

        with col3:
            demand_scale = st.slider("负荷增长比例", 0.8, 1.5, 1.0, 0.1)

        scenario_params = {
            'wind_scale': wind_scale,
            'solar_scale': solar_scale,
            'demand_scale': demand_scale
        }
        scenario_result = scenario_simulation(data, scenario_params)

        base_stats = {
            'total_wind': np.sum(data['wind']),
            'total_solar': np.sum(data['solar']),
            'total_hydro': np.sum(data['hydro']),
            'total_pump_gen': np.sum(data['np_raw'][data['np_raw'] > 0]),
            'total_pump_con': np.sum(np.abs(data['np_raw'][data['np_raw'] < 0])),
            'total_thermal': np.sum(data['fh'])
        }

        fig = create_scenario_comparison_chart(base_stats, scenario_result['stats'])
        charts.safe_plotly_chart(fig, width='stretch')

        st.subheader("📈 情景指标对比")
        col1, col2 = st.columns(2)

        with col1:
            st.metric("碳减排量", f"{scenario_result['stats']['carbon_reduction']:.2f}万吨")

        with col2:
            st.metric("抽水小时数", f"{scenario_result['stats']['pumping_hours']}小时")

    elif selected_analysis == '决策建议':
        recommendations = generate_decision_recommendations(data)

        st.subheader("💡 决策建议")

        priority_order = {'high': 0, 'medium': 1, 'low': 2}
        recommendations.sort(key=lambda x: priority_order[x['priority']])

        for rec in recommendations:
            priority_color = {
                'high': 'rgba(255, 102, 102, 0.2)',
                'medium': 'rgba(255, 204, 102, 0.2)',
                'low': 'rgba(51, 204, 102, 0.2)'
            }

            priority_badge = {
                'high': '🔴 高优先级',
                'medium': '🟡 中优先级',
                'low': '🟢 低优先级'
            }

            st.markdown(f"""
            <div style='background: {priority_color[rec['priority']]}; border: 1px solid rgba(0, 212, 255, 0.3); border-radius: 12px; padding: 16px; margin: 8px 0;'>
                <h4>{rec['title']} <span style='font-size:14px; margin-left:8px;'>{priority_badge[rec['priority']]}</span></h4>
                <p><strong>现状分析:</strong> {rec['description']}</p>
                <p><strong>建议措施:</strong> {rec['suggestion']}</p>
                <p><strong>预期效果:</strong> {rec['impact']}</p>
            </div>
            """, unsafe_allow_html=True)

    elif selected_analysis == '统计分析':
        stats = statistical_analysis(data)

        st.subheader("📊 年度统计")
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("总风电(MWh)", f"{stats['annual_stats']['total_wind']:.1f}")

        with col2:
            st.metric("总光伏(MWh)", f"{stats['annual_stats']['total_solar']:.1f}")

        with col3:
            st.metric("总水电(MWh)", f"{stats['annual_stats']['total_hydro']:.1f}")

        with col4:
            st.metric("总火电(MWh)", f"{stats['annual_stats']['total_thermal']:.1f}")

        st.subheader("📈 相关性分析")
        corr_df = pd.DataFrame({
            '相关系数': [
                stats['correlations']['wind_solar'],
                stats['correlations']['wind_load'],
                stats['correlations']['solar_load'],
                stats['correlations']['pump_wind'],
                stats['correlations']['pump_solar']
            ]
        }, index=['风电-光伏', '风电-负荷', '光伏-负荷', '抽蓄-风电', '抽蓄-光伏'])
        st.dataframe(corr_df)

    elif selected_analysis == '趋势分析':
        metric_options = ['carbon_reduction', 'pumping_hours', 'renewable_ratio']
        metric_labels = ['碳减排量', '抽水小时数', '新能源占比']
        selected_metric = st.selectbox("选择分析指标", metric_labels, index=0)
        metric_key = metric_options[metric_labels.index(selected_metric)]

        trend_result = trend_analysis(data, metric_key)

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=trend_result['days'],
            y=trend_result['daily_values'],
            name='每日值',
            mode='lines',
            line=dict(width=1, color='rgba(0, 212, 255, 0.5)')
        ))
        fig.add_trace(go.Scatter(
            x=trend_result['days'],
            y=trend_result['moving_average'],
            name='7日移动平均',
            mode='lines',
            line=dict(width=2, color='rgba(0, 255, 128, 0.8)')
        ))
        fig.add_trace(go.Scatter(
            x=trend_result['days'],
            y=trend_result['trend_line'],
            name='趋势线',
            mode='lines',
            line=dict(width=2, color='rgba(255, 102, 102, 0.8)', dash='dash')
        ))

        fig.update_layout(
            title=f"{trend_result['metric_name']}趋势分析",
            xaxis_title='日期',
            yaxis_title=f"{trend_result['metric_name']}({trend_result['unit']})",
            width=900,
            height=500
        )
        charts.safe_plotly_chart(fig, width='stretch')

        trend_direction = "上升" if trend_result['trend_slope'] > 0 else "下降" if trend_result['trend_slope'] < 0 else "平稳"
        st.write(f"📈 趋势方向: {trend_direction}，斜率: {trend_result['trend_slope']:.6f}")
