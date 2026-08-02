import streamlit as st
import numpy as np
import plotly.graph_objects as go
import data_loader as dl
import charts


def render(data, derived):
    Zpump = st.session_state.get('Zpump', 1400)
    h = st.session_state.get('h', 8)
    efficiency = st.session_state.get('efficiency', 0.78)
    min_power_ratio = st.session_state.get('min_power_ratio', 0.3)
    carbon_factor = st.session_state.get('carbon_factor', 0.5)
    coal_high = st.session_state.get('coal_consumption_high', 320)
    coal_mid = st.session_state.get('coal_consumption_mid', 350)
    coal_low = st.session_state.get('coal_consumption_low', 420)
    apply_params = st.session_state.get('apply_params', False)

    st.title("⚙️ 参数调整")
    st.markdown("### 实时调整参数，即时查看计算结果")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.markdown(f"<div style='color: #8ba4c4;'>抽蓄额定功率</div>", unsafe_allow_html=True)
        st.markdown(f"<div style='font-size: 1.5rem; color: #00d4ff;'>{Zpump} MW</div>", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
    with col2:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.markdown(f"<div style='color: #8ba4c4;'>蓄能时长</div>", unsafe_allow_html=True)
        st.markdown(f"<div style='font-size: 1.5rem; color: #00d4ff;'>{h} h</div>", unsafe_allow_html=True)
        st.markdown(f"<div style='color: #8ba4c4; font-size: 0.8rem;'>容量: {Zpump * h} MWh</div>", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
    with col3:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.markdown(f"<div style='color: #8ba4c4;'>抽水效率</div>", unsafe_allow_html=True)
        st.markdown(f"<div style='font-size: 1.5rem; color: #00ff88;'>{efficiency * 100:.0f}%</div>", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
    with col4:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.markdown(f"<div style='color: #8ba4c4;'>碳排放系数</div>", unsafe_allow_html=True)
        st.markdown(f"<div style='font-size: 1.5rem; color: #ffcc00;'>{carbon_factor}</div>", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("---")

    if apply_params:
        with st.spinner("\U0001f504 正在重新计算..."):
            params = {
                'Zpump': Zpump,
                'h': h,
                'efficiency': efficiency,
                'min_power_ratio': min_power_ratio,
                'carbon_factor': carbon_factor,
                'coal_consumption_high': coal_high,
                'coal_consumption_mid': coal_mid,
                'coal_consumption_low': coal_low
            }
            result = dl.recalculate_with_parameters(data, params)

            st.success("✅ 计算完成！")

            st.subheader("\U0001f4ca 计算结果对比")

            col1, col2, col3 = st.columns(3)
            with col1:
                st.markdown('<div class="metric-card">', unsafe_allow_html=True)
                st.markdown(f"<div style='color: #8ba4c4;'>碳减排量</div>", unsafe_allow_html=True)
                st.markdown(f"<div style='font-size: 1.5rem; color: #00ff88;'>{result['carbon_result']['carbon_change']:.2f} 万吨</div>", unsafe_allow_html=True)
                st.markdown('</div>', unsafe_allow_html=True)
            with col2:
                st.markdown('<div class="metric-card">', unsafe_allow_html=True)
                st.markdown(f"<div style='color: #8ba4c4;'>发电小时数</div>", unsafe_allow_html=True)
                st.markdown(f"<div style='font-size: 1.5rem; color: #00d4ff;'>{result['ps_stats']['generating_hours']} 小时</div>", unsafe_allow_html=True)
                st.markdown('</div>', unsafe_allow_html=True)
            with col3:
                st.markdown('<div class="metric-card">', unsafe_allow_html=True)
                st.markdown(f"<div style='color: #8ba4c4;'>抽发效率</div>", unsafe_allow_html=True)
                st.markdown(f"<div style='font-size: 1.5rem; color: #ffcc00;'>{result['ps_stats']['efficiency']:.2f}%</div>", unsafe_allow_html=True)
                st.markdown('</div>', unsafe_allow_html=True)

            st.subheader("\U0001f4c8 抽水蓄能功率曲线")
            sample_day = 100
            hours = np.arange(24)
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=hours,
                y=result['np_raw'][sample_day],
                name=f'参数调整后 (第{sample_day+1}天)',
                marker_color=np.where(result['np_raw'][sample_day] >= 0, 'rgba(0, 255, 128, 0.8)', 'rgba(255, 100, 100, 0.8)')
            ))
            fig.update_layout(
                title=f'抽水蓄能功率曲线 (第{sample_day+1}天)',
                xaxis_title='时段',
                yaxis_title='功率(MW)',
                height=400,
                template='plotly_dark',
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)'
            )
            charts.safe_plotly_chart(fig, width='stretch')

            st.session_state['custom_params'] = params
            st.session_state['recalculated_result'] = result

    else:
        st.info("\U0001f4a1 调整左侧参数后，点击「应用参数并重新计算」按钮查看结果")

        st.subheader("\U0001f4ca 默认参数结果")
        try:
            carbon_result = dl.calculate_carbon_reduction(data)
            ps_stats = dl.calculate_pumped_storage_schedule(data['np_raw'])

            col1, col2, col3 = st.columns(3)
            with col1:
                st.markdown('<div class="metric-card">', unsafe_allow_html=True)
                st.markdown(f"<div style='color: #8ba4c4;'>碳减排量</div>", unsafe_allow_html=True)
                st.markdown(f"<div style='font-size: 1.5rem; color: #00ff88;'>{carbon_result['carbon_change']:.2f} 万吨</div>", unsafe_allow_html=True)
                st.markdown('</div>', unsafe_allow_html=True)
            with col2:
                st.markdown('<div class="metric-card">', unsafe_allow_html=True)
                st.markdown(f"<div style='color: #8ba4c4;'>发电小时数</div>", unsafe_allow_html=True)
                st.markdown(f"<div style='font-size: 1.5rem; color: #00d4ff;'>{ps_stats['generating_hours']} 小时</div>", unsafe_allow_html=True)
                st.markdown('</div>', unsafe_allow_html=True)
            with col3:
                st.markdown('<div class="metric-card">', unsafe_allow_html=True)
                st.markdown(f"<div style='color: #8ba4c4;'>抽发效率</div>", unsafe_allow_html=True)
                st.markdown(f"<div style='font-size: 1.5rem; color: #ffcc00;'>{ps_stats['efficiency']:.2f}%</div>", unsafe_allow_html=True)
                st.markdown('</div>', unsafe_allow_html=True)
        except Exception as e:
            st.warning(f"加载默认结果失败: {e}")
