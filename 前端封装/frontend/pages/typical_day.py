import streamlit as st
import numpy as np
import plotly.graph_objects as go
import data_loader as dl
import charts


def render(data, derived):
    st.markdown("## 📅 典型日调度对比")

    prov_name = dl.PROVINCES[data['province']][0]
    season_days = {
        '🌸 春季 (第 80 天 · 春分)': 79,
        '☀️ 夏季 (第 172 天 · 夏至)': 171,
        '🍂 秋季 (第 266 天 · 秋分)': 265,
        '❄️ 冬季 (第 356 天 · 冬至)': 355,
    }
    tabs = st.tabs(list(season_days.keys()))

    for idx, (label, day) in enumerate(season_days.items()):
        with tabs[idx]:
            d = day
            hours = np.arange(24)

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric("当日风电量", f"{data['wind'][d].sum():.0f} MWh")
            with c2:
                st.metric("当日光伏量", f"{data['solar'][d].sum():.0f} MWh")
            with c3:
                pump_energy = abs(data['np_raw'][d][data['np_raw'][d] < 0].sum())
                gen_energy = data['np_raw'][d][data['np_raw'][d] > 0].sum()
                st.metric("抽蓄发电/抽水", f"{gen_energy:.0f} / {pump_energy:.0f} MWh")
            with c4:
                st.metric("峰值负荷", f"{data['fh'][d].max():.0f} MW")

            fig = go.Figure()

            fig.add_trace(go.Scatter(x=hours, y=data['fh'][d], mode='lines',
                                     name='负荷', line=dict(color='#e0e6ed', width=2), fill='tozeroy',
                                     fillcolor='rgba(224, 230, 237, 0.05)'))

            renewable = data['wind'][d] + data['solar'][d] + data['hydro'][d]
            fig.add_trace(go.Scatter(x=hours, y=renewable, mode='lines',
                                     name='新能源 (风光水)', line=dict(color='#00ff88', width=1.5),
                                     stackgroup='one', fillcolor='rgba(0, 255, 136, 0.2)'))

            nt_day = data['Nt'][d].copy()
            neg_h = (nt_day < 0).sum()
            nt_day = np.maximum(nt_day, 0)
            fig.add_trace(go.Scatter(x=hours, y=nt_day, mode='lines',
                                     name='火电出力', line=dict(color='#ff6b6b', width=1.5),
                                     stackgroup='one', fillcolor='rgba(255, 107, 107, 0.2)'))

            np_d = data['np_raw'][d]
            gen_mask = np_d > 0
            pump_mask = np_d < 0
            fig.add_trace(go.Bar(x=hours[gen_mask], y=np_d[gen_mask],
                                 name='抽蓄发电', marker_color='rgba(0, 212, 255, 0.7)'))
            fig.add_trace(go.Bar(x=hours[pump_mask], y=np_d[pump_mask],
                                 name='抽蓄抽水', marker_color='rgba(255, 152, 0, 0.7)'))

            fig.update_layout(
                height=400, barmode='relative',
                title=f'{prov_name} — {label.strip("🌸☀️🍂❄️ ")} 24h 调度曲线',
                **charts.CHART_LAYOUT,
                xaxis=dict(title='小时', tickmode='linear', dtick=3),
                yaxis=dict(title='功率 (MW)'),
                hovermode='x unified',
            )
            charts.safe_plotly_chart(fig, width='stretch')
            if neg_h > 0:
                st.caption(f"⚠️ 该日有 {neg_h}h 火电出力为负（新能源过盈，火电已全关），图中已 clamp 至 0。")

            day_start = d * 24
            cc_day = data['cc'][day_start:day_start + 25]
            fig_cc = go.Figure()
            fig_cc.add_trace(go.Scatter(x=np.arange(25), y=cc_day, mode='lines+markers',
                                        name='水库水位', line=dict(color='#00d4ff', width=2),
                                        marker=dict(size=6)))
            fig_cc.add_hline(y=0.5, line_dash='dash', line_color='rgba(255,255,255,0.3)',
                             annotation_text='初始/恢复水位')
            fig_cc.update_layout(
                height=300, title='抽蓄水库水位变化 (25点)',
                **charts.CHART_LAYOUT,
                xaxis=dict(title='时刻 (0-24h)', tickmode='linear', dtick=3),
                yaxis=dict(title='库容状态 (归一化)', range=[0, 1]),
            )
            charts.safe_plotly_chart(fig_cc, width='stretch')
