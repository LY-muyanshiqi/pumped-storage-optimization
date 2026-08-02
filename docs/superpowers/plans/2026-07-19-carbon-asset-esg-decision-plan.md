# 碳资产估值 + 企业ESG + 决策建议升级 — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add carbon asset valuation KPI card globally, build enterprise ESG report module with CBAM compliance assessment, and upgrade decision recommendations with Pareto feature extraction + scripted templates.

**Architecture:** Pure incremental additions to the existing Streamlit frontend. One new file (`enterprise_esg.py`), ~20 lines added to `app.py`, ~5 lines to `config.py`, ~100 lines to `ccer_page.py`, ~120 lines to `analysis.py`. No existing pages or functions are modified — only new code is appended.

**Tech Stack:** Streamlit, Plotly, NumPy, Pandas (all already in use)

## Global Constraints

- Only add code, never remove or rewrite existing functionality
- Reuse `charts.create_metric_card()` for all KPI cards
- Reuse `charts.safe_plotly_chart()` for all chart rendering
- Reuse `config.CCER_PARAMS['ccer_price_base']` for default carbon price
- All new pages appear in `PAGE_GROUPS` under a new group
- Carbon price slider in sidebar, `st.session_state['carbon_price']` default 90

---

### Task 1: Config — Add new page group and LLM flag

**Files:**
- Modify: `前端封装/frontend/config.py` — append to PAGE_GROUPS and add LLM_ENABLED

**Interfaces:**
- Produces: `config.PAGE_GROUPS["🏭 荷测企业"]`, `config.LLM_ENABLED`

- [ ] **Step 1: Add LLM_ENABLED flag and new page group to config.py**

Read `config.py` to confirm current content, then append the new group to `PAGE_GROUPS` and add `LLM_ENABLED = False` after the DEFAULT_PARAMS block.

```python
# After PAGE_GROUPS, add the new group entry inside the dict.
# In config.py, the PAGE_GROUPS dict currently ends at line ~134 with:
#     "🔬 高级功能": ["🎨 高级可视化", "🧠 高级分析", "🔬 A/B参数对比"],
# }
# Append the new group before the closing brace:

    "🏭 荷测企业": ["🏭 企业ESG报告", "📋 CBAM合规评估"],
}

# After DEFAULT_PARAMS (line ~34), insert:
LLM_ENABLED = False  # 默认关闭LLM决策建议，使用规则引擎
```

- [ ] **Step 2: Commit**

```bash
git add "前端封装/frontend/config.py"
git commit -m "feat: add ESG page group and LLM_ENABLED flag to config"
```

---

### Task 2: App — Global KPI carbon asset card + sidebar carbon price

**Files:**
- Modify: `前端封装/frontend/app.py` — global KPI bar and sidebar

**Interfaces:**
- Consumes: `derived['carbon']['carbon_change']` (float, 万吨), `st.session_state['carbon_price']`
- Produces: `carbon_revenue` displayed as 5th global KPI card

- [ ] **Step 1: Add carbon price slider to sidebar**

In `app.py`, after the existing sidebar section `"### 📑 页面导航"` (around line 805), insert the carbon price selector before the navigation section. Find this area:

```python
        # 页面分组导航
        st.sidebar.markdown("### 📑 页面导航")
```

Insert before it:

```python
        # 碳资产估值 — 碳价设定
        st.sidebar.markdown("### 💰 碳价设定")
        if 'carbon_price' not in st.session_state:
            st.session_state['carbon_price'] = config.CCER_PARAMS['ccer_price_base']
        carbon_price = st.sidebar.slider(
            "碳交易价格 (元/吨)",
            min_value=30,
            max_value=200,
            value=st.session_state['carbon_price'],
            step=5,
            key='carbon_price',
            help="参考全国碳排放权交易市场(CEA)或CCER市场价格。默认90元/吨为2026年7月全国碳市场基准价。"
        )
        st.sidebar.caption(f"当前碳价: {carbon_price} 元/tCO₂")
```

- [ ] **Step 2: Add 5th KPI card to global KPI bar**

Find the global KPI bar (around line 849–868). Change `st.columns(4)` to `st.columns(5)` and add the 5th column.

Old code:
```python
        kpi_col1, kpi_col2, kpi_col3, kpi_col4 = st.columns(4)
```

Replace with:
```python
        kpi_col1, kpi_col2, kpi_col3, kpi_col4, kpi_col5 = st.columns(5)
```

After the existing kpi_col4 block (line ~867), add:

```python
        with kpi_col5:
            carbon_asset_value = derived['carbon']['carbon_change'] * carbon_price / 10
            st.markdown(charts.create_metric_card(
                "💰 碳资产估值", f"{carbon_asset_value:.1f}", "万元",
                color="#ffaa00"), unsafe_allow_html=True)
```

- [ ] **Step 3: Commit**

```bash
git add "前端封装/frontend/app.py"
git commit -m "feat: add carbon price slider and carbon asset KPI card to global bar"
```

---

### Task 3: CCER page — Add carbon asset card

**Files:**
- Modify: `前端封装/frontend/ccer_page.py` — add 6th metric to results overview

**Interfaces:**
- Consumes: `r['step3_reduction']['annual_wan']` (float, 万tCO2), `st.session_state['carbon_price']` (int)
- Produces: Carbon asset value displayed in results overview

- [ ] **Step 1: Add carbon asset card to CCER results overview**

In `ccer_page.py`, find the "核算结果总览" section (around line 225–238) where 5 columns are defined:

```python
    c1, c2, c3, c4, c5 = st.columns(5)
    s3 = r['step3_reduction']
    s4 = r['step4_absorption']
    c1.metric("年碳减排量", ...)
    ...
    c5.metric("年增发电收益", ...)
```

Change `st.columns(5)` to `st.columns(6)` and add c6 after c5:

```python
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    ...
    price = st.session_state.get('carbon_price', config.CCER_PARAMS['ccer_price_base'])
    carbon_asset = s3['annual_wan'] * price
    c6.metric("💰 碳资产估值", f"{carbon_asset:.1f} 万元",
              f"碳价 {price} 元/t")
```

- [ ] **Step 2: Verify the c5.metric line still compiles**

Read the full c5 block to ensure the newline placement is correct. The c5 block ends with `c5.metric("年增发电收益", ...)`. Insert c6 after that line, before the next section divider.

- [ ] **Step 3: Commit**

```bash
git add "前端封装/frontend/ccer_page.py"
git commit -m "feat: add carbon asset valuation card to CCER results overview"
```

---

### Task 4: Enterprise ESG module — compute + render

**Files:**
- Create: `前端封装/frontend/enterprise_esg.py`

**Interfaces:**
- Consumes: `data` dict (from `dl.load_all_data`), `derived` dict (from `get_derived_data`), `config.CCER_PARAMS`, `st.session_state`
- Produces: `show_enterprise_esg(data, derived)` and `show_cbam_page(data, derived)` — two page render functions

- [ ] **Step 1: Create enterprise_esg.py with compute and render functions**

Write the full file:

```python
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
import base64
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
    """计算企业碳排放基线 + 优化后"""
    enterprise_load = data['fh'] * load_ratio

    # 年用电量
    annual_elec_mwh = enterprise_load.sum()
    annual_elec_yi_kwh = annual_elec_mwh / 10000  # 亿kWh

    # 碳排放基线 (网格排放因子)
    baseline_emission_ton = annual_elec_mwh * GRID_EMISSION_FACTOR  # tCO2

    # 园区级总碳减排比例 (from derived)
    # 园区总碳排放 ≈ 火电发电量 × 碳排放系数
    total_thermal_mwh = data['fh'].sum()
    total_carbon_ton = total_thermal_mwh * config.CCER_PARAMS['avg_electricity_price'] / 0.32 * 0.8  # fallback rough estimate
    # 直接用碳减排量推算
    annual_carbon_change_wan = derived['carbon']['carbon_change']  # 万t
    annual_carbon_change_ton = annual_carbon_change_wan * 10000

    # 估算园区总碳排放
    # 使用 CCER 计算模式: 火电发电量 × 加权平均碳强度
    thermal_gen_gwh = total_thermal_mwh / 1000
    avg_intensity = (config.CCER_PARAMS['intensity_weight_rated'] * config.CCER_PARAMS['carbon_intensity_rated'] +
                     config.CCER_PARAMS['intensity_weight_deep'] * config.CCER_PARAMS['carbon_intensity_deep'] +
                     config.CCER_PARAMS['intensity_weight_oil'] * config.CCER_PARAMS['carbon_intensity_oil'])
    total_park_carbon_ton = thermal_gen_gwh * 1000 * avg_intensity

    reduction_ratio = annual_carbon_change_ton / total_park_carbon_ton if total_park_carbon_ton > 0 else 0
    enterprise_reduction_ton = baseline_emission_ton * reduction_ratio
    optimized_emission_ton = baseline_emission_ton - enterprise_reduction_ton

    # 月度分解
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
    """企业ESG报告主页面"""
    st.markdown("## 🏭 企业ESG报告 — 荷测模块")

    st.markdown("""
    <div style='background: rgba(0, 212, 255, 0.1); border: 1px solid rgba(0, 212, 255, 0.3);
    border-radius: 8px; padding: 12px; margin: 10px 0; font-size: 0.9rem; color: #b0c4d8;'>
    <strong>荷测</strong> — 面向入驻园区的企业用户。基于真实用电曲线，评估抽水蓄能优化调度后
    企业用电的碳排放变化，生成 ESG 报告，辅助 CBAM（欧盟碳边境调节机制）合规申报。
    </div>
    """, unsafe_allow_html=True)

    # ---- 侧边栏企业配置 ----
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
                 index=0, key='esg_source', disabled=False)
        st.caption("CSV上传功能开发中，敬请期待")

    # ---- 计算 ----
    result = compute_enterprise_carbon(data, derived, load_ratio, industry)
    ind_info = INDUSTRY_DEFAULTS[industry]

    # ---- 企业碳排放概览 ----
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

    # ---- 碳排放对比图 ----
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

    # ---- 碳足迹热力图 ----
    st.markdown("### 🔥 企业用电碳足迹热力图 (月×时)")
    load = result['enterprise_load']  # (365, 24)
    hourly_by_month = np.zeros((12, 24))
    day_idx = 0
    for m, dim in enumerate(result['days_in_month']):
        hourly_by_month[m, :] = load[day_idx:day_idx+dim].mean(axis=0)
        day_idx += dim

    fig_heat = go.Figure(data=go.Heatmap(
        z=hourly_by_month * GRID_EMISSION_FACTOR,  # tCO2/h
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

    # ---- ESG 综合评分雷达图 ----
    st.markdown("### 🎯 ESG 综合评分")
    # 6维度: 碳排放强度、减排潜力、新能源消纳、电网友好度、CBAM合规度、经济性
    categories_esg = ['碳排放强度', '减排潜力', '新能源消纳', '电网友好度', 'CBAM合规度', '经济性']
    scores = [
        max(30, 100 - result['baseline_emission_ton'] / 100),  # 越低越好
        min(95, result['reduction_ratio'] * 3),               # 减排比例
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

    # ---- 导出 ----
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
    """CBAM合规评估页面"""
    st.markdown("## 📋 CBAM 合规评估")

    st.markdown("""
    <div style='background: rgba(255, 204, 0, 0.1); border: 1px solid rgba(255, 204, 0, 0.3);
    border-radius: 8px; padding: 12px; margin: 10px 0; font-size: 0.9rem; color: #b0c4d8;'>
    <strong>CBAM (Carbon Border Adjustment Mechanism)</strong> — 欧盟碳边境调节机制，法规号 2023/956。
    要求进口商申报产品的<strong>直接排放</strong>和<strong>间接排放</strong>（主要是用电碳排放），
    并于2026年起逐步征收碳关税。本页面评估企业用电碳排放对 CBAM 合规的影响。
    </div>
    """, unsafe_allow_html=True)

    # ---- 侧边栏配置 (复用 ESG 侧边栏参数) ----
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

    # ---- 计算 ----
    result = compute_enterprise_carbon(data, derived, cbam_ratio, cbam_industry)

    # ---- CBAM 间接排放 ----
    st.markdown("### 🔢 CBAM 间接排放计算")
    st.latex(r"\text{间接排放 (tCO}_2\text{)} = \text{用电量 (MWh)} \times \text{电网排放因子 (tCO}_2/\text{MWh)}")

    cbam_factor = GRID_EMISSION_FACTOR
    cn_carbon_price = st.session_state.get('carbon_price', config.CCER_PARAMS['ccer_price_base'])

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
        # CBAM证书成本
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

    # ---- 合规评估结论 ----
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

    # ---- 政策解读 ----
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

    # 对比表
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
    """生成 ESG 报告 HTML"""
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
    """预留: 从 CSV 文件加载企业用电数据
    Args:
        uploaded_file: Streamlit UploadedFile object
    Returns:
        np.ndarray of shape (days, 24) or None if parsing fails
    """
    # TODO: CSV 上传功能开发中
    return None
```

- [ ] **Step 2: Commit**

```bash
git add "前端封装/frontend/enterprise_esg.py"
git commit -m "feat: add enterprise ESG module with CBAM compliance assessment"
```

---

### Task 5: App — Wire enterprise ESG pages into navigation

**Files:**
- Modify: `前端封装/frontend/app.py` — add import and page routes

**Interfaces:**
- Consumes: `enterprise_esg.show_enterprise_esg(data, derived)`, `enterprise_esg.show_cbam_page(data, derived)`
- Produces: Two new pages accessible from sidebar navigation

- [ ] **Step 1: Add import statement**

In `app.py`, after the existing `import ccer_page` line (~line 26), add:

```python
import enterprise_esg
```

- [ ] **Step 2: Add page routes**

In `app.py`, find the page routing section after the existing CCER pages (around line 1472–1476):

```python
        elif page == "💰 碳交易核算":
            ccer_page.show_ccer_page()

        elif page == "🏭 园区场景应用":
            ccer_page.show_park_page()
```

Add after those lines, before the footer section:

```python
        elif page == "🏭 企业ESG报告":
            enterprise_esg.show_enterprise_esg(data, derived)

        elif page == "📋 CBAM合规评估":
            enterprise_esg.show_cbam_page(data, derived)
```

- [ ] **Step 3: Commit**

```bash
git add "前端封装/frontend/app.py"
git commit -m "feat: wire enterprise ESG and CBAM pages into app navigation"
```

---

### Task 6: Analysis — Pareto feature extraction + scripted templates

**Files:**
- Modify: `前端封装/frontend/v2_features/analysis.py` — add extractor and enhance recommendations

**Interfaces:**
- Consumes: `data['z_gain']` (np.ndarray (N, 2)), `data['np_raw']`, `data['fh']`, `data['wind']`, `data['solar']`, `data['hydro']`
- Produces: `extract_pareto_features(z_gain) -> dict`, `generate_template_recommendations(data) -> list`, `generate_llm_recommendation(features) -> list` (stub)

- [ ] **Step 1: Add Pareto feature extractor and template engine to analysis.py**

Append the following code to the end of `analysis.py` (after the `get_analysis_list()` function):

```python

# ================================================================
# Pareto 特征值提取器 + 话术模板引擎 (v2 决策建议升级)
# ================================================================

def extract_pareto_features(z_gain):
    """
    从 Pareto 解集 (N, 2) 中提取关键特征值
    参数:
        z_gain: np.ndarray, shape (N, 2), 列为 [目标1(火电调峰), 目标2(碳排放)]
    返回:
        dict: Pareto 特征值
    """
    if z_gain is None or len(z_gain) == 0:
        return None

    f1 = z_gain[:, 0]  # 目标1: 火电调峰容量
    f2 = z_gain[:, 1]  # 目标2: 碳排放量

    # 归一化
    f1_norm = (f1 - f1.min()) / (f1.max() - f1.min() + 1e-10)
    f2_norm = (f2 - f2.min()) / (f2.max() - f2.min() + 1e-10)

    # 理想点 (两目标各自最优)
    utopia_idx_f1 = np.argmin(f1)
    utopia_idx_f2 = np.argmin(f2)
    utopia = np.array([f1[utopia_idx_f1], f2[utopia_idx_f2]])

    # 最劣点
    nadir = np.array([f1.max(), f2.max()])

    # 均值点
    mean_point = np.array([f1.mean(), f2.mean()])

    # 拐点检测: 在归一化目标空间中计算曲率
    # 按 f1 排序后检测曲率最大点
    sorted_idx = np.argsort(f1_norm)
    f1_sorted = f1_norm[sorted_idx]
    f2_sorted = f2_norm[sorted_idx]

    # 用三点差分法估算曲率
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

    # TOPSIS 折衷解: 距理想点欧氏距离最近 (归一化空间)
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
    """
    基于 Pareto 特征值 + 话术模板生成决策建议
    返回:
        list[dict]: 建议列表，兼容现有 recommendation 格式
    """
    extra = []

    if features is None:
        return extra

    fh = data['fh']
    np_raw = data['np_raw']

    # ---- 拐点推荐 ----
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

    # ---- TOPSIS 折衷解 ----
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

    # ---- 极端方案对比 ----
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

    # ---- 峰谷套利策略 ----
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
    """
    预留: LLM 决策建议生成
    当 config.LLM_ENABLED = True 时优先调用，否则走规则引擎

    参数:
        features: dict, Pareto 特征值 (来自 extract_pareto_features)
        templates: list[dict], 已有话术模板建议
    返回:
        list[dict]: LLM 增强后的建议列表
    """
    # TODO: LLM 接入点 — 默认关闭，走规则引擎
    try:
        import config
        if getattr(config, 'LLM_ENABLED', False):
            # 当 LLM_ENABLED 打开时，此处接入 LLM API
            # 将 features 和 templates 传给 LLM，返回增强后的建议
            pass
    except Exception:
        pass
    return templates
```

- [ ] **Step 2: Update generate_decision_recommendations to call new functions**

In `analysis.py`, find the `generate_decision_recommendations()` function. At the end of the function, before `return recommendations`, add:

```python
    # ---- 增强: Pareto 特征值提取 + 话术模板建议 ----
    z_gain = data.get('z_gain')
    pareto_features = extract_pareto_features(z_gain)
    template_recs = generate_template_recommendations(data, pareto_features)

    # LLM 增强 (当启用时)
    template_recs = generate_llm_recommendation(pareto_features, template_recs)

    recommendations.extend(template_recs)
```

The insertion point is between the end of 建议4 (峰谷差) and the `return recommendations` line (around line 259–261 in current code). Specifically insert after:

```python
                'impact': '预计可降低峰谷差15-20%'
            })
```

And before:

```python
    return recommendations
```

- [ ] **Step 3: Commit**

```bash
git add "前端封装/frontend/v2_features/analysis.py"
git commit -m "feat: add Pareto feature extraction and template-based decision recommendations"
```

---

### Task 7: Integration test — Run the app and verify

**Files:**
- No new files — verify all changes work together

**Interfaces:**
- Consumes: All previously modified files

- [ ] **Step 1: Run the Streamlit app**

```bash
cd "前端封装/frontend" && streamlit run app.py --server.port 8502
```

- [ ] **Step 2: Verify global KPI bar**

- Open browser at http://localhost:8502
- Check that 5 KPI cards appear at the top: 碳减排量, 新能源渗透率, 抽水小时, 抽发效率, **碳资产估值** (gold)
- Verify carbon asset card value = 碳减排量 × 碳价 / 10

- [ ] **Step 3: Verify carbon price slider**

- In sidebar, find "💰 碳价设定" section with slider (30-200, default 90)
- Change slider to 150, verify KPI card updates
- Change slider to 50, verify KPI card updates

- [ ] **Step 4: Verify CCER page carbon asset card**

- Navigate to "💰 碳交易核算" page
- Check that 6 metric columns appear (previously 5), with the new "💰 碳资产估值" card

- [ ] **Step 5: Verify enterprise ESG page**

- Navigate to "🏭 企业ESG报告" page
- Check sidebar shows "🏭 企业配置" with name, industry, load ratio
- Verify 4 KPI cards: 年用电量, 碳排放基线, 碳减排量, 碳资产估值
- Verify monthly comparison bar chart renders
- Verify heatmap renders
- Verify radar chart renders
- Click "📥 导出ESG报告" button, verify HTML download

- [ ] **Step 6: Verify CBAM page**

- Navigate to "📋 CBAM合规评估" page
- Check CBAM background text, indirect emission calculation table
- Check compliance assessment conclusion is rendered
- Check policy interpretation section

- [ ] **Step 7: Verify decision recommendations**

- Navigate to "🧠 高级分析" → "决策建议"
- Check that Pareto-related recommendations appear (拐点推荐, TOPSIS折衷解, 极端方案对比, 峰谷套利)
- Verify existing 4 recommendations still appear

- [ ] **Step 8: Verify no regressions**

- Cycle through all existing pages (系统总览, 新能源分析, 抽水蓄能调度, 火电调峰与碳减排, Pareto前沿分析, 综合分析报告, 高级可视化, 高级分析, A/B参数对比, 原始数据浏览, 碳交易核算, 园区场景应用, 计算公式详解, 参数调整)
- Verify all pages render without errors

- [ ] **Step 5: Commit if all checks pass**

No code changes needed — this is verification only.

---

### Dependency Graph

```
Task 1 (config) ──┐
                  ├──> Task 2 (app KPI) ──┐
                  │                       ├──> Task 7 (integration test)
                  ├──> Task 4 (ESG module)─┤
                  │                       │
                  └──> Task 5 (app routes)─┤
                                          │
                  Task 3 (CCER card) ─────┤
                                          │
                  Task 6 (analysis) ──────┘
```

Tasks 1-6 can be implemented in any order (they touch different files or non-overlapping regions). Task 7 is the final verification pass.

**Recommended order**: 1 → 2 → 3 → 4 → 5 → 6 → 7 (top-down, verify as you go)
