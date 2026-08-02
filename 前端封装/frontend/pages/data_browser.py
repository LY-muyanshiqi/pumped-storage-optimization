import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import charts


def render(data, derived):
    """原始数据浏览页"""
    st.title("\U0001f5c3️ 原始数据浏览")

    datasets = {
        "风电 (wind)": data['wind'],
        "光伏 (solar)": data['solar'],
        "水电 (hydro)": data['hydro'],
        "火电负荷 (fh)": data['fh'],
        "抽水蓄能功率 (np_raw)": data['np_raw'],
        "有抽蓄火电 (Nt)": data.get('Nt', np.zeros_like(data['fh'])),
        "无抽蓄火电 (Nt2)": data.get('Nt2', np.zeros_like(data['fh'])),
    }

    col1, col2, col3 = st.columns(3)
    with col1:
        ds_name = st.selectbox("选择数据集", list(datasets.keys()))
    with col2:
        ds_matrix = datasets[ds_name]
        max_day = ds_matrix.shape[0] - 1
        day_range = st.slider("选择日期范围", 0, max_day, (0, min(6, max_day)))
    with col3:
        st.markdown("---")
        show_stats = st.checkbox("显示统计", value=True)

    day_data = ds_matrix[day_range[0]:day_range[1]+1, :]
    hours = list(range(ds_matrix.shape[1]))

    df = pd.DataFrame(
        day_data,
        index=[f"第{i+1}天" for i in range(day_range[0], day_range[1]+1)],
        columns=[f"{h}:00" for h in hours]
    )

    st.subheader(f"\U0001f4cb {ds_name} — 第{day_range[0]+1}~{day_range[1]+1}天")
    st.dataframe(df, width='stretch')

    if show_stats:
        st.subheader("\U0001f4ca 统计信息")
        col_s1, col_s2, col_s3, col_s4 = st.columns(4)
        with col_s1:
            st.metric("最小值", f"{day_data.min():.2f}")
        with col_s2:
            st.metric("最大值", f"{day_data.max():.2f}")
        with col_s3:
            st.metric("均值", f"{day_data.mean():.2f}")
        with col_s4:
            st.metric("标准差", f"{day_data.std():.2f}")

        st.subheader("\U0001f4c8 数据分布")
        fig = go.Figure(data=[go.Histogram(x=day_data.flatten(), nbinsx=30,
                       marker_color='rgba(0, 212, 255, 0.7)')])
        fig.update_layout(height=300, template='plotly_dark',
                          paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                          xaxis_title='值', yaxis_title='频次')
        charts.safe_plotly_chart(fig, width='stretch')

    csv = df.to_csv(encoding='utf-8-sig')
    st.download_button("\U0001f4e5 下载当前视图CSV", csv, f"{ds_name}_{day_range[0]+1}_{day_range[1]+1}.csv", "text/csv")
