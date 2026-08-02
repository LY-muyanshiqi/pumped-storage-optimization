import streamlit as st
import numpy as np
import data_loader as dl
import charts
from pages.visualization import create_sankey_diagram


def render(data, derived):
    st.title("🏭 抽水蓄能调度")

    day_index = st.slider("选择日期", 0, 364, 0)

    st.subheader("🔄 能量流向桑基图")
    st.markdown("""
    <div style='background: rgba(0, 212, 255, 0.1); border: 1px solid rgba(0, 212, 255, 0.3); border-radius: 8px; padding: 12px; margin: 10px 0; font-size: 0.9rem; color: #b0c4d8;'>
    <strong>📖 图表说明：</strong>桑基图展示电力系统中各能源的<strong>能量流动路径和比例关系</strong>。
    左侧为各类电源（风电、光伏、水电、抽蓄、火电），右侧为负荷端（电网负荷）。
    <strong>线条宽度</strong>代表能量大小，越宽表示该通道输送的能量越多。
    可以直观看出抽水蓄能如何在不同时段调节能量流向——抽水时吸收多余电能，
    发电时补充电网缺口，从而实现电力系统的调峰填谷。
    </div>
    """, unsafe_allow_html=True)
    fig_sankey = create_sankey_diagram(data, day_index)
    charts.safe_plotly_chart(fig_sankey, width='stretch')

    st.subheader("📋 调度策略统计")
    try:
        ps_schedule = dl.calculate_pumped_storage_schedule(data['np_raw'])

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("⚡ 发电小时", f"{ps_schedule['generating_hours']}小时")
        with col2:
            st.metric("💧 抽水小时", f"{ps_schedule['pumping_hours']}小时")
        with col3:
            st.metric("⏸️ 停机小时", f"{ps_schedule['idle_hours']}小时")
        with col4:
            st.metric("🔄 综合效率", f"{ps_schedule['efficiency']:.2f}%")
    except Exception:
        st.info("调度统计数据不可用")
