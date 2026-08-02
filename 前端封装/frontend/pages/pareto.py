import streamlit as st
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os
import charts
import config


IMAGE_DIR = os.path.join(os.path.dirname(__file__), '..', 'static', 'images')


def render(data, derived):
    st.title("📈 Pareto最优解集")

    st.subheader("🎯 Pareto最优前沿")
    st.markdown("""
    <div style='background: rgba(0, 212, 255, 0.1); border: 1px solid rgba(0, 212, 255, 0.3); border-radius: 8px; padding: 12px; margin: 10px 0; font-size: 0.9rem; color: #b0c4d8;'>
    <strong>📖 图表说明：</strong>以下Pareto最优解集图片来源于项目分析文档，展示不同季节典型日下抽水蓄能减碳优化模型的<strong>双目标Pareto前沿</strong>。
    每个子图分别对应火电调峰容量最小化和碳排放最小化两个目标的非支配解分布。
    </div>
    """, unsafe_allow_html=True)

    season_tabs = st.tabs(["🌸 春季 (图8)", "☀️ 夏季 (图9)", "🍂 秋季 (图10)", "❄️ 冬季 (图11)"])
    season_images = {
        0: [os.path.join(IMAGE_DIR, f) for f in ["pareto_112.png", "pareto_113.png", "pareto_114.png"]],
        1: [os.path.join(IMAGE_DIR, f) for f in ["pareto_115.png", "pareto_116.png", "pareto_117.png"]],
        2: [os.path.join(IMAGE_DIR, f) for f in ["pareto_118.png", "pareto_119.png", "pareto_120.png"]],
        3: [os.path.join(IMAGE_DIR, f) for f in ["pareto_121.png", "pareto_122.png", "pareto_123.png"]],
    }
    season_labels = ["春季", "夏季", "秋季", "冬季"]

    for idx, tab in enumerate(season_tabs):
        with tab:
            cols = st.columns(3)
            for i, img_path in enumerate(season_images[idx]):
                with cols[i]:
                    st.image(img_path, caption=f"{season_labels[idx]} Pareto前沿 - 子图{i+1}", use_column_width=True)

    st.markdown("---")

    st.subheader("📊 目标函数值分布")
    z_gain = data.get('z_gain')
    if z_gain is not None:
        fig2 = make_subplots(rows=1, cols=2, subplot_titles=('目标函数1', '目标函数2'))
        days = np.arange(1, len(z_gain) + 1)
        fig2.add_trace(go.Bar(x=days, y=z_gain[:, 0], name='目标1', marker_color='rgba(0, 212, 255, 0.8)'), row=1, col=1)
        fig2.add_trace(go.Bar(x=days, y=z_gain[:, 1], name='目标2', marker_color='rgba(0, 255, 128, 0.8)'), row=1, col=2)
        fig2.update_layout(height=400, **charts.CHART_LAYOUT)
        charts.safe_plotly_chart(fig2, width='stretch')
    else:
        st.info("💡 当前省份无预计算 Pareto 解集数据，目标函数分布图不可用。请运行 MATLAB NSLDE 优化后生成 z_gain 数据。")
