import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import data_loader as dl
import config
import charts


def render(data, derived):
    """A/B参数对比页面"""
    st.title("\U0001f52c A/B 参数对比分析")
    st.markdown("选择两组参数方案，对比分析各项指标的差异")

    province_names = {k: v[0] for k, v in dl.PROVINCES.items()}
    ab_prov = st.selectbox(
        "\U0001f4cd 选择省份",
        list(province_names.keys()),
        format_func=lambda k: province_names[k],
        index=list(province_names.keys()).index(data.get('province', 'shaanxi')),
        key='ab_province'
    )

    if ab_prov != data.get('province'):
        with st.spinner(f"正在加载{province_names[ab_prov]}数据..."):
            data = dl.load_all_data(ab_prov)

    preset_names = list(config.PRESETS.keys())[1:]

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("### \U0001f535 方案A")
        preset_a = st.selectbox("选择预设方案A", preset_names, key='ab_preset_a')
    with col_b:
        st.markdown("### \U0001f7e0 方案B")
        preset_b = st.selectbox("选择预设方案B", preset_names[1:], key='ab_preset_b')

    if st.button("\U0001f50d 开始对比分析", width='stretch'):
        params_a = config.PRESETS[preset_a]
        params_b = config.PRESETS[preset_b]

        with st.spinner("正在计算方案A..."):
            r_a = dl.recalculate_with_parameters(data, {
                'Zpump': params_a['zpump'], 'h': params_a['h_val'],
                'efficiency': params_a['efficiency_val'], 'min_power_ratio': params_a['min_power'],
                'carbon_factor': params_a['carbon_factor'],
                'coal_consumption_high': params_a['coal_high'],
                'coal_consumption_mid': params_a['coal_mid'],
                'coal_consumption_low': params_a['coal_low'],
            })
        with st.spinner("正在计算方案B..."):
            r_b = dl.recalculate_with_parameters(data, {
                'Zpump': params_b['zpump'], 'h': params_b['h_val'],
                'efficiency': params_b['efficiency_val'], 'min_power_ratio': params_b['min_power'],
                'carbon_factor': params_b['carbon_factor'],
                'coal_consumption_high': params_b['coal_high'],
                'coal_consumption_mid': params_b['coal_mid'],
                'coal_consumption_low': params_b['coal_low'],
            })

        st.markdown("---")
        st.subheader("\U0001f4ca 关键指标对比")
        kpi_col1, kpi_col2, kpi_col3, kpi_col4 = st.columns(4)
        for col, label, key_a, key_b, unit, fmt in [
            (kpi_col1, "碳减排量", 'carbon_change', None, '万吨', '.2f'),
            (kpi_col2, "发电小时数", 'generating_hours', None, 'h', ''),
            (kpi_col3, "抽水小时数", 'pumping_hours', None, 'h', ''),
            (kpi_col4, "抽发效率", 'efficiency', None, '%', '.2f'),
        ]:
            with col:
                va = r_a['carbon_result'][key_a] if key_a in r_a['carbon_result'] else r_a['ps_stats'][key_a]
                vb = r_b['carbon_result'][key_a] if key_a in r_b['carbon_result'] else r_b['ps_stats'][key_a]
                delta = va - vb
                color_a = "#00d4ff" if delta >= 0 else "#ff6b6b"
                color_b = "#ff9800"
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-label">{label}</div>
                    <div style="display: flex; justify-content: space-between;">
                        <div><span style="color:{color_a};">A: {va:{fmt}}{unit}</span></div>
                        <div><span style="color:{color_b};">B: {vb:{fmt}}{unit}</span></div>
                    </div>
                    <div style="font-size:0.85rem; color:#8ba4c4;">Δ = {delta:{fmt}}{unit}</div>
                </div>
                """, unsafe_allow_html=True)

        st.markdown("---")
        st.subheader("\U0001f4c8 火电功率曲线对比 (前30天)")
        hours = np.arange(30 * 24)
        Nt_a = r_a['Nt'].flatten()[:720]
        Nt_b = r_b['Nt'].flatten()[:720]

        fig = go.Figure()
        fig.add_trace(go.Scatter(x=hours, y=Nt_a, name=f'方案A: {preset_a}',
                                 line=dict(color='#00d4ff', width=1.5)))
        fig.add_trace(go.Scatter(x=hours, y=Nt_b, name=f'方案B: {preset_b}',
                                 line=dict(color='#ff9800', width=1.5, dash='dash')))
        fig.update_layout(height=400, **charts.CHART_LAYOUT,
                          xaxis_title='小时', yaxis_title='功率(MW)')
        charts.safe_plotly_chart(fig, width='stretch')

        st.markdown("---")
        st.subheader("\U0001f4cb 详细指标对比表")
        compare_rows = []
        for label, key, unit, src in [
            ("碳减排量", "carbon_change", "万吨", "carbon"),
            ("火电变化量", "power_change", "亿kWh", "carbon"),
            ("发电小时数", "generating_hours", "h", "ps"),
            ("抽水小时数", "pumping_hours", "h", "ps"),
            ("停机小时数", "idle_hours", "h", "ps"),
            ("总发电量", "total_generation", "MWh", "ps"),
            ("总抽水电量", "total_pumping", "MWh", "ps"),
            ("平均发电功率", "avg_generation_power", "MW", "ps"),
            ("平均抽水功率", "avg_pumping_power", "MW", "ps"),
            ("综合效率", "efficiency", "%", "ps"),
        ]:
            src_a = r_a['carbon_result'] if src == 'carbon' else r_a['ps_stats']
            src_b = r_b['carbon_result'] if src == 'carbon' else r_b['ps_stats']
            va = src_a[key]
            vb = src_b[key]
            d = va - vb
            pct = f"{(d/vb*100):+.1f}%" if vb != 0 else "--"
            compare_rows.append([label, f"{va:.2f}{unit}", f"{vb:.2f}{unit}", f"{d:+.2f}{unit}", pct])

        df_compare = pd.DataFrame(compare_rows,
                                   columns=['指标', f'A: {preset_a}', f'B: {preset_b}', '绝对差值', '相对变化'])
        st.dataframe(df_compare, width='stretch', hide_index=True)
