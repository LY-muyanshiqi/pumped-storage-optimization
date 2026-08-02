import streamlit as st
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import data_loader as dl
import charts


def render(data, derived):
    st.markdown("## 📊 四省对比分析")
    st.markdown("""
    <div style='background: rgba(0, 212, 255, 0.1); border: 1px solid rgba(0, 212, 255, 0.3); border-radius: 8px; padding: 12px; margin: 10px 0; font-size: 0.9rem; color: #b0c4d8;'>
    <strong>📖 说明：</strong>同步加载四省份独立优化数据，横向对比不同资源禀赋下的抽水蓄能减碳效益差异。
    四省份均采用 NSLDE 全年 365 天统一优化（3000 代 / 100 个体 / 8 核并行）。
    </div>
    """, unsafe_allow_html=True)

    @st.cache_data(ttl=3600, show_spinner="正在加载四省份数据...")
    def _load_four_provinces():
        results = {}
        for prov in ['shaanxi', 'gansu', 'qinghai', 'ningxia']:
            d = dl.load_all_data(prov)
            carbon = dl.calculate_carbon_reduction(d)
            ps = dl.calculate_pumped_storage_schedule(d['np_raw'])
            totals = {
                'total_wind': np.sum(d['wind']) / 10000,
                'total_solar': np.sum(d['solar']) / 10000,
                'total_hydro': np.sum(d['hydro']) / 10000,
                'total_fh': np.sum(d['fh']) / 10000,
                'total_renewable': (np.sum(d['wind']) + np.sum(d['solar']) + np.sum(d['hydro'])) / 10000,
                'renewable_ratio': (np.sum(d['wind']) + np.sum(d['solar']) + np.sum(d['hydro'])) /
                                  (np.sum(d['wind']) + np.sum(d['solar']) + np.sum(d['hydro']) + np.sum(d['fh'])) * 100,
                'pump_hours': int((d['np_raw'] < 0).sum()),
                'gen_hours': int((d['np_raw'] > 0).sum()),
            }
            results[prov] = {'data': d, 'carbon': carbon, 'ps': ps, 'totals': totals}
        return results

    fp = _load_four_provinces()
    prov_labels = {'shaanxi': '陕西', 'gansu': '甘肃', 'qinghai': '青海', 'ningxia': '宁夏'}
    prov_order = ['shaanxi', 'gansu', 'qinghai', 'ningxia']
    prov_colors = {'shaanxi': '#00d4ff', 'gansu': '#ff9800', 'qinghai': '#00ff88', 'ningxia': '#ff6b9d'}

    st.subheader("📊 关键指标对比")
    kpi_cols = st.columns(6)
    kpis = [
        ("新能源渗透率", 'renewable_ratio', '%', '.1f'),
        ("碳减排量", 'carbon_change', '万吨', '.2f'),
        ("抽水小时", 'pump_hours', 'h', ''),
        ("发电小时", 'gen_hours', 'h', ''),
        ("抽发效率", 'efficiency', '%', '.2f'),
        ("火电年发电", 'total_fh', '亿kWh', '.2f'),
    ]
    for i, (label, key, unit, fmt) in enumerate(kpis):
        with kpi_cols[i]:
            for prov in prov_order:
                if key == 'renewable_ratio':
                    v = fp[prov]['totals']['renewable_ratio']
                elif key == 'carbon_change':
                    v = fp[prov]['carbon']['carbon_change']
                elif key == 'pump_hours':
                    v = fp[prov]['totals']['pump_hours']
                elif key == 'gen_hours':
                    v = fp[prov]['totals']['gen_hours']
                elif key == 'efficiency':
                    v = fp[prov]['ps']['efficiency']
                elif key == 'total_fh':
                    v = fp[prov]['totals']['total_fh']
                st.markdown(f"<span style='color:{prov_colors[prov]}; font-size:0.8rem;'>{prov_labels[prov]}: {v:{fmt}}{unit}</span>", unsafe_allow_html=True)
            st.caption(f"**{label}**")

    st.markdown("---")
    st.subheader("📈 四省对比图表")

    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=('新能源渗透率 (%)', '碳减排量 (万吨)', '抽发效率 (%)', '抽水小时数 (h)'),
    )
    x_labels = [prov_labels[p] for p in prov_order]
    metrics_bar = [
        ('renewable_ratio', 'totals', x_labels, 1, 1),
        ('carbon_change', 'carbon', x_labels, 1, 2),
        ('efficiency', 'ps', x_labels, 2, 1),
        ('pump_hours', 'totals', x_labels, 2, 2),
    ]

    for (key, src, x_lbls, r, c) in metrics_bar:
        vals = []
        for prov in prov_order:
            if src == 'totals':
                vals.append(fp[prov]['totals'][key])
            elif src == 'carbon':
                vals.append(fp[prov]['carbon'][key])
            elif src == 'ps':
                vals.append(fp[prov]['ps'][key])

        bar_colors = [prov_colors[p] for p in prov_order]
        fig.add_trace(go.Bar(x=x_lbls, y=vals, marker_color=bar_colors,
                             text=[f'{v:.1f}' for v in vals], textposition='outside',
                             showlegend=False), row=r, col=c)

    fig.update_layout(height=550, **charts.CHART_LAYOUT)
    charts.safe_plotly_chart(fig, width='stretch')

    st.markdown("---")
    st.subheader("📋 省份特征对比")
    st.markdown(f"""
    | 特征 | 陕西 | 甘肃 | 青海 | 宁夏 |
    |------|:---:|:---:|:---:|:---:|
    | 新能源装机占比 | ~30% | **61.3%** (全国第2) | **92.9%** (全国第1) | ~50% |
    | 风电年发电 (亿kWh) | {fp['shaanxi']['totals']['total_wind']:.0f} | {fp['gansu']['totals']['total_wind']:.0f} | {fp['qinghai']['totals']['total_wind']:.0f} | {fp['ningxia']['totals']['total_wind']:.0f} |
    | 光伏年发电 (亿kWh) | {fp['shaanxi']['totals']['total_solar']:.0f} | {fp['gansu']['totals']['total_solar']:.0f} | {fp['qinghai']['totals']['total_solar']:.0f} | {fp['ningxia']['totals']['total_solar']:.0f} |
    | 水电年发电 (亿kWh) | {fp['shaanxi']['totals']['total_hydro']:.0f} | {fp['gansu']['totals']['total_hydro']:.0f} | {fp['qinghai']['totals']['total_hydro']:.0f} | {fp['ningxia']['totals']['total_hydro']:.0f} |
    | 抽蓄装机 (MW) | 1400 | 1400 | 800 | 600 |
    | 特殊定位 | 基准省份 | 绿电外送 521 亿kWh | 太阳能为第一大电源 | 首个新型电力系统示范区 |
    """)

    best_re = max(prov_order, key=lambda p: fp[p]['totals']['renewable_ratio'])
    best_carbon = max(prov_order, key=lambda p: fp[p]['carbon']['carbon_change'])
    st.success(
        f"✅ **结论**：{prov_labels[best_re]}新能源渗透率最高 ({fp[best_re]['totals']['renewable_ratio']:.1f}%)，"
        f"{prov_labels[best_carbon]}抽蓄减碳效益最大 ({fp[best_carbon]['carbon']['carbon_change']:.2f} 万吨)。"
        f"渗透率越高的省份，净负荷波动越大，抽水蓄能的调节价值越突出。"
    )

    st.markdown("---")
    st.subheader("🎯 NSLDE Pareto 前沿对比 (四省)")
    st.caption("展示各省 NSLDE 优化目标的 f₁ (火电调峰容量) 和 f₂ (碳排放量) 范围分布")

    fig_pf = make_subplots(rows=1, cols=2,
                           subplot_titles=('目标 f₁: 火电调峰容量 (MW)', '目标 f₂: 碳排放量 (万tCO₂/日)'))

    for prov in prov_order:
        d = fp[prov]['data']
        zg = d.get('z_gain')
        if zg is not None and np.sum(~np.isinf(zg[:, 0])) > 0:
            valid = zg[~np.isinf(zg[:, 0])]
            fig_pf.add_trace(go.Box(
                y=valid[:, 0], name=prov_labels[prov],
                marker_color=prov_colors[prov], boxmean='sd',
            ), row=1, col=1)
            fig_pf.add_trace(go.Box(
                y=valid[:, 1] / 10000, name=prov_labels[prov],
                marker_color=prov_colors[prov], boxmean='sd',
            ), row=1, col=2)

    fig_pf.update_layout(height=450, **charts.CHART_LAYOUT, showlegend=False)
    charts.safe_plotly_chart(fig_pf, width='stretch')
    st.caption("箱线图展示各省 365 天 NSLDE 最优折中解的目标值分布（中位数 + 四分位距 + 均值 ± 标准差）")
