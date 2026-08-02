import streamlit as st
import numpy as np
import pandas as pd
import sys
import os

from pages.visualization import create_energy_balance_chart

import charts


def render(data, derived):
    st.markdown("## 🌿 新能源分析")

    selected_days = st.session_state.get('selected_days', None)

    day_index = st.slider("选择日期", 0, 364, 0)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(charts.create_metric_card("🌬️ 当日风电", f"{data['wind'][day_index].sum():.1f}", "MWh"), unsafe_allow_html=True)
    with col2:
        st.markdown(charts.create_metric_card("☀️ 当日光伏", f"{data['solar'][day_index].sum():.1f}", "MWh"), unsafe_allow_html=True)
    with col3:
        st.markdown(charts.create_metric_card("💧 当日水电", f"{data['hydro'][day_index].sum():.1f}", "MWh"), unsafe_allow_html=True)

    fig = charts.plot_renewable_power(data, selected_days)
    charts.safe_plotly_chart(fig, width='stretch')

    st.markdown("---")
    day_type = st.selectbox("选择典型日类型", ["all", "weekday", "weekend", "spring", "summer", "autumn", "winter"])
    fig2 = charts.plot_hourly_pattern(data, day_type)
    charts.safe_plotly_chart(fig2, width='stretch')

    st.markdown("---")
    st.subheader("⚡ 当日能量平衡")
    fig3 = create_energy_balance_chart(data, day_index)
    charts.safe_plotly_chart(fig3, width='stretch')

    if st.button("📥 导出新能源数据"):
        day_data = pd.DataFrame({
            '时间': np.arange(24),
            '风电(MW)': data['wind'][day_index],
            '光伏(MW)': data['solar'][day_index],
            '水电(MW)': data['hydro'][day_index]
        })
        st.markdown(charts.export_to_csv(day_data, f"新能源数据_第{day_index+1}天.csv"), unsafe_allow_html=True)
