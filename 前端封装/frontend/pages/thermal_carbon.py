import streamlit as st
import numpy as np
import plotly.graph_objects as go
import charts


def render(data, derived):
    selected_days = st.session_state.get('selected_days', None)

    st.markdown("## 🔥 火电调峰与碳减排")

    st.subheader("⚡ 火电功率对比")
    fig = charts.plot_thermal_power(data, selected_days)
    charts.safe_plotly_chart(fig, width='stretch')

    st.markdown("---")

    st.subheader("🌍 碳减排分析")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(charts.create_metric_card("🌱 年碳减排量", f"{derived['carbon']['carbon_change']:.2f}", "万吨",
                                               color="#00ff88"), unsafe_allow_html=True)
    with col2:
        st.markdown(charts.create_metric_card("📈 火电变化", f"{derived['carbon']['power_change']:.2f}", "亿kWh",
                                               color="#00d4ff"), unsafe_allow_html=True)

    st.subheader("📈 全年日碳减排分布（365天）")
    days_arr = np.arange(1, 366)
    colors_carbon = ['rgba(0, 255, 128, 0.8)' if v < 0 else 'rgba(255, 100, 100, 0.8)' for v in derived['carbon']['daily_carbon_change']]
    fig_carbon = go.Figure(data=[go.Bar(
        x=days_arr,
        y=derived['carbon']['daily_carbon_change'],
        marker_color=colors_carbon,
        name='日碳减排'
    )])
    fig_carbon.update_layout(
        title='全年日碳减排柱状图（绿色=减排，红色=增排）',
        xaxis_title='日期', yaxis_title='碳减排(万吨)',
        height=400, template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)'
    )
    charts.safe_plotly_chart(fig_carbon, width='stretch')

    st.subheader("📊 月度碳减排趋势")
    monthly_carbon = np.array_split(derived['carbon']['daily_carbon_change'], 12)
    monthly_avg = [np.mean(m) for m in monthly_carbon]
    fig_monthly = go.Figure(data=[go.Bar(
        x=['1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月'],
        y=monthly_avg,
        marker_color='rgba(0, 212, 255, 0.8)'
    )])
    fig_monthly.update_layout(
        title='月度碳减排量', xaxis_title='月份', yaxis_title='碳减排(万吨)',
        template='plotly_dark', paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)'
    )
