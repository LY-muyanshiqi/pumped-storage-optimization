"""
企业 ESG 报告模块 — "荷测"企业碳足迹评估
面向入驻园区企业的 ESG 报告生成，含 CBAM 合规评估
"""
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import config
import charts
import datetime


# 行业默认参数
INDUSTRY_DEFAULTS = {
    '煤化工': {'process_ratio': 0.30, 'description': '煤化工企业，含过程排放'},
    '钢铁': {'process_ratio': 0.15, 'description': '钢铁冶炼企业，电弧炉/转炉'},
    '水泥': {'process_ratio': 0.50, 'description': '水泥生产企业，熟料煅烧过程排放'},
    '电解铝': {'process_ratio': 0.05, 'description': '电解铝企业，以用电间接排放为主'},
    '其他': {'process_ratio': 0.10, 'description': '一般制造业企业'},
}

GRID_EMISSION_FACTOR = 0.5703  # tCO2/MWh, 生态环境部2024年度电网排放因子


def compute_enterprise_carbon(data, derived, load_ratio, industry_type):
    """Calculate enterprise carbon baseline + optimized emissions"""
    enterprise_load = data['fh'] * load_ratio

    annual_elec_mwh = enterprise_load.sum()
    annual_elec_yi_kwh = annual_elec_mwh / 10000

    baseline_emission_ton = annual_elec_mwh * GRID_EMISSION_FACTOR

    total_thermal_mwh = data['fh'].sum()
    annual_carbon_change_wan = derived['carbon']['carbon_change']
    annual_carbon_change_ton = annual_carbon_change_wan * 10000

    thermal_gen_gwh = total_thermal_mwh / 1000
    avg_intensity = (config.CCER_PARAMS['intensity_weight_rated'] * config.CCER_PARAMS['carbon_intensity_rated'] +
                     config.CCER_PARAMS['intensity_weight_deep'] * config.CCER_PARAMS['carbon_intensity_deep'] +
                     config.CCER_PARAMS['intensity_weight_oil'] * config.CCER_PARAMS['carbon_intensity_oil'])
    total_park_carbon_ton = thermal_gen_gwh * 1000 * avg_intensity

    reduction_ratio = annual_carbon_change_ton / total_park_carbon_ton if total_park_carbon_ton > 0 else 0
    enterprise_reduction_ton = baseline_emission_ton * reduction_ratio
    optimized_emission_ton = baseline_emission_ton - enterprise_reduction_ton

    days_in_month = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    months_labels = ['1月','2月','3月','4月','5月','6月','7月','8月','9月','10月','11月','12月']

    monthly_baseline = []
    monthly_optimized = []
    day_idx = 0
    for dim in days_in_month:
        month_load = enterprise_load[day_idx:day_idx+dim].sum()
        month_base = month_load * GRID_EMISSION_FACTOR
        monthly_baseline.append(month_base)
        monthly_optimized.append(month_base * (1 - reduction_ratio))
        day_idx += dim

    return {
        'annual_elec_yi_kwh': annual_elec_yi_kwh,
        'annual_elec_mwh': annual_elec_mwh,
        'baseline_emission_ton': baseline_emission_ton,
        'optimized_emission_ton': optimized_emission_ton,
        'reduction_ton': enterprise_reduction_ton,
        'reduction_ratio': reduction_ratio * 100,
        'reduction_ratio_absolute': reduction_ratio,
        'enterprise_load': enterprise_load,
        'monthly_baseline': monthly_baseline,
        'monthly_optimized': monthly_optimized,
        'months_labels': months_labels,
        'days_in_month': days_in_month,
        'total_park_carbon_ton': total_park_carbon_ton,
        'annual_carbon_change_ton': annual_carbon_change_ton,
    }


def show_enterprise_esg(data, derived):
    """Enterprise ESG report main page"""
    st.markdown("## 🏭 企业ESG报告 — 荷测模块")

    st.markdown("""
    <div style='background: rgba(0, 212, 255, 0.1); border: 1px solid rgba(0, 212, 255, 0.3);
    border-radius: 8px; padding: 12px; margin: 10px 0; font-size: 0.9rem; color: #b0c4d8;'>
    <strong>荷测</strong> — 面向入驻园区的企业用户。基于真实用电曲线，评估抽水蓄能优化调度后
    企业用电的碳排放变化，生成 ESG 报告，辅助 CBAM（欧盟碳边境调节机制）合规申报。
    </div>
    """, unsafe_allow_html=True)

    with st.sidebar:
        st.markdown("---")
        st.markdown("### 🏭 企业配置")

        enterprise_name = st.text_input("企业名称", value="示例企业", key='esg_name')
        industry = st.selectbox("行业类型", list(INDUSTRY_DEFAULTS.keys()), key='esg_industry')
        load_ratio = st.slider(
            "用电规模 (相对园区)",
            min_value=0.01, max_value=0.10, value=0.05, step=0.01,
            key='esg_ratio',
            help="企业年用电量占园区总负荷的比例"
        )
        st.caption(f"约 {load_ratio * 100:.0f}% 园区规模")

        st.markdown("**用电曲线来源**")
        st.radio("数据来源", ["模拟数据（基于园区负荷缩放）", "CSV上传（即将支持）"],
                 index=0, key='esg_source')
        st.caption("CSV上传功能开发中，敬请期待")

    result = compute_enterprise_carbon(data, derived, load_ratio, industry)

    st.markdown("### 📊 企业碳排放概览")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("年用电量", f"{result['annual_elec_yi_kwh']:.2f} 亿kWh",
                  f"≈{result['annual_elec_yi_kwh'] * 10000:.0f} 万kWh")
    with c2:
        st.metric("碳排放基线 (无抽蓄)", f"{result['baseline_emission_ton']:.1f} tCO₂",
                  f"≈{result['baseline_emission_ton']/10000:.2f} 万t")
    with c3:
        st.metric("碳减排量 (有抽蓄)", f"{result['reduction_ton']:.1f} tCO₂",
                  f"{result['reduction_ratio']:.3f}%")
    with c4:
        carb_price = st.session_state.get('carbon_price', config.CCER_PARAMS['ccer_price_base'])
        asset_value = result['reduction_ton'] * carb_price / 10000
        st.metric("碳资产估值", f"{asset_value:.2f} 万元",
                  f"碳价 {carb_price} 元/t")

    st.markdown("---")

    st.markdown("### 📈 月度碳排放对比 (无抽蓄 vs 有抽蓄)")
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=result['months_labels'],
        y=result['monthly_baseline'],
        name='基线 (无抽蓄)',
        marker_color='rgba(255, 100, 100, 0.7)',
    ))
    fig.add_trace(go.Bar(
        x=result['months_labels'],
        y=result['monthly_optimized'],
        name='优化后 (有抽蓄)',
        marker_color='rgba(0, 255, 128, 0.7)',
    ))
    fig.update_layout(
        title=f'{enterprise_name} — 月度碳排放对比',
        xaxis_title='月份', yaxis_title='碳排放 (tCO₂)',
        barmode='group', height=400,
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
    )
    charts.safe_plotly_chart(fig, width='stretch')

    st.markdown("### 🔥 企业用电碳足迹热力图 (月×时)")
    load = result['enterprise_load']
    hourly_by_month = np.zeros((12, 24))
    day_idx = 0
    for m, dim in enumerate(result['days_in_month']):
        hourly_by_month[m, :] = load[day_idx:day_idx+dim].mean(axis=0)
        day_idx += dim

    fig_heat = go.Figure(data=go.Heatmap(
        z=hourly_by_month * GRID_EMISSION_FACTOR,
        x=[f'{h}:00' for h in range(24)],
        y=result['months_labels'],
        colorscale='Viridis',
        colorbar=dict(title='tCO₂/h'),
    ))
    fig_heat.update_layout(
        title='月度×小时 用电碳排放强度',
        xaxis_title='时段', yaxis_title='月份',
        height=400,
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
    )
    charts.safe_plotly_chart(fig_heat, width='stretch')

    st.markdown("### 🎯 ESG 综合评分")
    categories_esg = ['碳排放强度', '减排潜力', '新能源消纳', '电网友好度', 'CBAM合规度', '经济性']
    scores = [
        max(30, 100 - result['baseline_emission_ton'] / 100),
        min(95, result['reduction_ratio'] * 3),
        min(90, 50 + result['reduction_ratio'] * 1.5),
        min(85, 40 + result['reduction_ratio'] * 2),
        min(90, 30 + result['reduction_ratio'] * 2.5),
        min(95, 50 + result['reduction_ton'] * carb_price / 100000),
    ]

    fig_radar = go.Figure(data=go.Scatterpolar(
        r=scores + [scores[0]],
        theta=categories_esg + [categories_esg[0]],
        fill='toself',
        name=enterprise_name,
        line=dict(color='rgba(0, 212, 255, 0.8)', width=2),
        fillcolor='rgba(0, 212, 255, 0.2)',
    ))
    fig_radar.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        title=f'{enterprise_name} — ESG 综合评分',
        height=500,
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
    )
    charts.safe_plotly_chart(fig_radar, width='stretch')

    st.markdown("---")
    if st.button("📥 导出ESG报告 (HTML)", key='esg_export'):
        html = _generate_esg_html(enterprise_name, industry, result, carb_price)
        st.download_button(
            label="⬇️ 下载报告",
            data=html,
            file_name=f"ESG报告_{enterprise_name}_{datetime.date.today()}.html",
            mime="text/html",
        )


def show_cbam_page(data, derived):
    """CBAM compliance assessment page"""
    st.markdown("## 📋 CBAM 合规评估")

    st.markdown("""
    <div style='background: rgba(255, 204, 0, 0.1); border: 1px solid rgba(255, 204, 0, 0.3);
    border-radius: 8px; padding: 12px; margin: 10px 0; font-size: 0.9rem; color: #b0c4d8;'>
    <strong>CBAM (Carbon Border Adjustment Mechanism)</strong> — 欧盟碳边境调节机制，法规号 2023/956。
    要求进口商申报产品的<strong>直接排放</strong>和<strong>间接排放</strong>（主要是用电碳排放），
    并于2026年起逐步征收碳关税。本页面评估企业用电碳排放对 CBAM 合规的影响。
    </div>
    """, unsafe_allow_html=True)

    with st.sidebar:
        st.markdown("---")
        st.markdown("### 📋 CBAM 参数")
        cbam_ratio = st.slider(
            "企业用电规模", 0.01, 0.10, 0.05, 0.01,
            key='cbam_ratio',
            help="与 ESG 页面独立设置"
        )
        cbam_industry = st.selectbox(
            "行业类型", list(INDUSTRY_DEFAULTS.keys()),
            key='cbam_industry'
        )
        eu_carbon_price = st.number_input(
            "EU-ETS 碳价 (€/tCO₂)",
            min_value=50, max_value=150, value=80, step=5,
            key='eu_ets_price',
            help="欧盟碳市场基准价，用于估算 CBAM 证书成本"
        )

    result = compute_enterprise_carbon(data, derived, cbam_ratio, cbam_industry)

    st.markdown("### 🔢 CBAM 间接排放计算")
    st.latex(r"\text{间接排放 (tCO}_2\text{)} = \text{用电量 (MWh)} \times \text{电网排放因子 (tCO}_2/\text{MWh)}")

    cbam_factor = GRID_EMISSION_FACTOR

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown(f"""
        | 参数 | 数值 |
        |------|------|
        | 企业年用电量 | **{result['annual_elec_yi_kwh']:.2f} 亿kWh** |
        | 中国电网排放因子 | **{cbam_factor} tCO₂/MWh** |
        | 间接排放 (无抽蓄) | **{result['baseline_emission_ton']:.1f} tCO₂/年** |
        | 间接排放 (有抽蓄) | **{result['optimized_emission_ton']:.1f} tCO₂/年** |
        """)
    with col_b:
        eur_to_cny = 7.8
        cbam_cost_baseline = result['baseline_emission_ton'] * eu_carbon_price * eur_to_cny / 10000
        cbam_cost_optimized = result['optimized_emission_ton'] * eu_carbon_price * eur_to_cny / 10000
        cbam_saving = cbam_cost_baseline - cbam_cost_optimized
        st.markdown(f"""
        | 参数 | 数值 |
        |------|------|
        | EU-ETS 碳价 | **{eu_carbon_price} €/tCO₂** |
        | CBAM证书成本(无抽蓄) | **{cbam_cost_baseline:.1f} 万元/年** |
        | CBAM证书成本(有抽蓄) | **{cbam_cost_optimized:.1f} 万元/年** |
        | **年节省成本** | **{cbam_saving:.1f} 万元/年** |
        """)

    st.markdown("---")
    st.markdown("### 📋 CBAM 合规评估结论")

    reduction_pct = result['reduction_ratio']
    if reduction_pct > 1.0:
        verdict_color = 'rgba(0, 255, 128, 0.15)'
        verdict_icon = '✅'
        verdict_text = '显著改善'
    elif reduction_pct > 0.1:
        verdict_color = 'rgba(255, 204, 0, 0.15)'
        verdict_icon = '⚠️'
        verdict_text = '有一定改善'
    else:
        verdict_color = 'rgba(255, 100, 100, 0.15)'
        verdict_icon = '❌'
        verdict_text = '改善有限'

    st.markdown(f"""
    <div style='background: {verdict_color}; border: 1px solid rgba(0, 212, 255, 0.3);
    border-radius: 12px; padding: 20px; margin: 10px 0;'>
    <h3>{verdict_icon} 评估结论：{verdict_text}</h3>
    <p><strong>定性评估：</strong>通过抽水蓄能优化调度，该企业用电的间接碳排放降低
    <strong>{reduction_pct:.3f}%</strong>，年节省 CBAM 证书成本约 <strong>{cbam_saving:.1f} 万元</strong>。
    有助于满足欧盟 CBAM 法规对进口产品间接排放的申报要求。</p>
    <p><strong>定量估算：</strong>按 EU-ETS {eu_carbon_price}€/tCO₂ 碳价计，企业每年可减少
    {eu_carbon_price} × {result['reduction_ton']:.1f} × 7.8 = <strong>{cbam_saving:.1f} 万元</strong> CBAM 成本。</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### 📖 CBAM 政策解读")

    st.markdown(f"""
    **欧盟碳边境调节机制 (CBAM)** 于2023年5月17日正式生效（法规 (EU) 2023/956），
    2023年10月1日起进入过渡期，**2026年1月1日起**进入征收期。

    #### 对中国出口企业的影响

    1. **覆盖范围**：钢铁、铝、水泥、化肥、电力和氢 → 逐步扩展至所有 EU-ETS 覆盖行业
    2. **间接排放纳入**：CBAM 明确要求申报**用电导致的间接碳排放**（Annex IV, Section 2）
    3. **中国电网排放因子**：当前中国电网排放因子 ({cbam_factor} tCO₂/MWh) 高于欧盟平均水平 (~0.25 tCO₂/MWh)，
       意味着同样用电量下，中国企业需购买更多 CBAM 证书
    4. **抽水蓄能的价值**：通过消纳新能源、降低火电出力，抽水蓄能可有效降低园区企业的用电碳排放，
       从而**直接减少 CBAM 证书支出**

    #### 本系统的 CBAM 合规价值

    - 基于真实用电曲线 + 电网排放因子的**间接排放量化计算**
    - 有/无抽水蓄能情景对比，量化**碳减排效益**
    - 自动换算 CBAM 证书成本节省，为企业**合规申报和成本预估**提供数据支撑
    - 支持月度/年度**碳足迹追踪**，满足 CBAM 按季度申报要求
    """)

    st.markdown("#### 有/无抽蓄优化 — CBAM 影响对比")
    st.markdown(f"""
    | 维度 | 无抽水蓄能 | 有抽水蓄能 | 改善 |
    |------|:---:|:---:|:---:|
    | 年用电量 (亿kWh) | {result['annual_elec_yi_kwh']:.2f} | {result['annual_elec_yi_kwh']:.2f} | — |
    | 间接排放 (tCO₂) | {result['baseline_emission_ton']:.1f} | {result['optimized_emission_ton']:.1f} | **-{result['reduction_ton']:.1f}** |
    | 碳排放强度 (tCO₂/MWh) | {cbam_factor:.4f} | {cbam_factor * (1 - result['reduction_ratio_absolute']):.4f} | **-{reduction_pct:.3f}%** |
    | CBAM证书成本 (万元/年) | {cbam_cost_baseline:.1f} | {cbam_cost_optimized:.1f} | **-{cbam_saving:.1f}** |
    """)


def _generate_esg_html(name, industry, result, carb_price):
    """Generate ESG report HTML"""
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    rows = ""
    for label, val, unit in [
        ("年用电量", f"{result['annual_elec_yi_kwh']:.2f}", "亿kWh"),
        ("碳排放基线 (无抽蓄)", f"{result['baseline_emission_ton']:.1f}", "tCO₂"),
        ("碳减排量 (有抽蓄)", f"{result['reduction_ton']:.1f}", "tCO₂"),
        ("碳减排率", f"{result['reduction_ratio']:.3f}", "%"),
        ("碳资产估值", f"{result['reduction_ton'] * carb_price / 10000:.2f}", "万元"),
        ("CBAM间接排放(无抽蓄)", f"{result['baseline_emission_ton']:.1f}", "tCO₂"),
        ("CBAM间接排放(有抽蓄)", f"{result['optimized_emission_ton']:.1f}", "tCO₂"),
    ]:
        rows += f"<tr><td>{label}</td><td>{val} {unit}</td></tr>"

    return f"""<!DOCTYPE html>
<html lang="zh">
<head><meta charset="UTF-8"><title>ESG报告 — {name}</title>
<style>
body {{ font-family: 'Microsoft YaHei', sans-serif; background: #0a1628; color: #e0e6ed; max-width: 800px; margin: auto; padding: 40px 20px; }}
h1 {{ color: #00d4ff; border-bottom: 2px solid rgba(0,212,255,0.3); padding-bottom: 12px; }}
h3 {{ color: #00d4ff; margin-top: 24px; }}
table {{ width: 100%; border-collapse: collapse; margin: 16px 0; }}
td, th {{ padding: 10px 16px; border: 1px solid rgba(255,255,255,0.1); text-align: left; }}
th {{ background: rgba(0,212,255,0.15); }}
.section {{ background: rgba(0,212,255,0.05); border: 1px solid rgba(0,212,255,0.2); border-radius: 8px; padding: 16px; margin: 16px 0; }}
.footer {{ color: #8ba4c4; font-size: 0.8rem; margin-top: 40px; text-align: center; }}
</style></head>
<body>
<h1>🏭 企业 ESG 报告 — {name}</h1>
<p>行业类型: {industry} | 生成时间: {now}</p>
<h3>碳排放指标</h3>
<table>{rows}</table>
<div class="section">
<h3>CBAM 合规评估</h3>
<p>本报告基于企业用电曲线和电网排放因子 ({GRID_EMISSION_FACTOR} tCO₂/MWh) 计算间接排放。
通过抽水蓄能优化调度，企业间接排放降低 <strong>{result['reduction_ratio']:.3f}%</strong>，
有助于满足欧盟 CBAM 法规 (EU) 2023/956 对进口产品碳排放的申报要求。</p>
</div>
<div class="section">
<h3>数据来源</h3>
<p>用电数据: 园区负荷比例缩放 ({name}, 规模系数: {result['annual_elec_yi_kwh']:.2f}亿kWh)<br>
电网排放因子: 中国生态环境部 2024年度值 ({GRID_EMISSION_FACTOR} tCO₂/MWh)<br>
碳价参考: 全国碳排放权交易市场 ({carb_price} 元/tCO₂)</p>
</div>
<div class="footer">新型电力系统下抽水蓄能减碳效益优化核算系统 | Powered by NSLDE</div>
</body></html>"""


def load_enterprise_csv(uploaded_file):
    """Reserved: Load enterprise electricity data from CSV
    Args:
        uploaded_file: Streamlit UploadedFile object
    Returns:
        np.ndarray of shape (days, 24) or None if parsing fails
    """
    return None
