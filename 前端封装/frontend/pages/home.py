import streamlit as st
import plotly.graph_objects as go
import numpy as np
import os
import charts

IMAGE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static', 'images')


def render(data, derived):
    st.markdown("""
    <h1 class='main-title'>⚡ 源网荷储协同下抽水蓄能智能减碳效益核算系统</h1>
    <p class='sub-title'>基于 NSLDE 多目标进化算法 | 四省 8760 小时全时序 | CCER 碳交易闭环</p>
    """, unsafe_allow_html=True)

    st.markdown("---")

    st.markdown("### 🔑 核心发现：调峰碳锁定 (Peak-shaving Carbon Lock-in)")

    col_a, col_b = st.columns([3, 2])
    with col_a:
        st.markdown("""
        <div style='background: rgba(255, 107, 107, 0.1); border: 1px solid rgba(255, 107, 107, 0.3); border-radius: 8px; padding: 16px; margin: 10px 0;'>
        <strong>🔥 问题</strong><br>
        高比例新能源渗透下，火电机组被迫深度调峰。负荷率从 50% 压到 30% 时，<strong>度电煤耗从 300g 升至 370g (+23%)</strong>，
        单位电量碳排放反而更高——"为了消纳新能源，火电被迫在最低效的工况下烧煤"。
        <br><br>
        <strong>💡 解法</strong><br>
        抽水蓄能削峰填谷 → 火电稳定在高效区间 (50%-85% 负荷率) → 解开"调峰碳锁定"。
        </div>
        """, unsafe_allow_html=True)
    with col_b:
        st.markdown("""
        <div style='background: rgba(0, 212, 255, 0.1); border: 1px solid rgba(0, 212, 255, 0.3); border-radius: 8px; padding: 12px;'>
        <strong>🏭 火电三段式碳排放模型</strong><br>
        <table style='width:100%; color:#e0e6ed; font-size:0.85rem; margin-top:8px;'>
        <tr><td>负荷率 > 50%</td><td>300 g/kWh</td><td>常规调峰</td></tr>
        <tr><td>30% ~ 50%</td><td style='color:#ff9800;'>330 g/kWh</td><td>不投油深调</td></tr>
        <tr><td>< 30%</td><td style='color:#ff6b6b;'>370 g/kWh</td><td>投油深调</td></tr>
        </table>
        </div>
        """, unsafe_allow_html=True)

    load_rates = ['< 30%\n(投油深调)', '30%-50%\n(不投油深调)', '> 50%\n(常规调峰)']
    coal_rates = [370, 330, 300]
    colors = ['#ff6b6b', '#ff9800', '#00ff88']
    fig_coal = go.Figure()
    fig_coal.add_trace(go.Bar(x=load_rates, y=coal_rates, marker_color=colors,
                              text=[f'{c} g/kWh' for c in coal_rates], textposition='outside'))
    fig_coal.update_layout(
        height=350, title='火电机组煤耗随负荷率变化',
        yaxis=dict(title='煤耗 (g/kWh)', range=[0, 420]),
        **charts.CHART_LAYOUT,
    )
    charts.safe_plotly_chart(fig_coal, width='stretch')
    st.caption("数据来源：火电机组分段效率碳排放模型 (GB/T 32151.1-2015, 火电灵活性改造研究)")

    st.markdown("### 🔄 抽水蓄能如何解开'调峰碳锁定'？")
    c1, c2, c3 = st.columns([2, 1, 2])
    with c1:
        st.markdown("""
        <div style='background: rgba(255, 107, 107, 0.08); border: 1px solid rgba(255, 107, 107, 0.3); border-radius: 8px; padding: 16px; text-align: center;'>
        <h4 style='color:#ff6b6b;'>❌ 无抽蓄：碳锁定状态</h4>
        <hr style='border-color: rgba(255,255,255,0.1);'>
        <p>🌬️☀️ 风光大发 → 火电被迫压低 → <span style='color:#ff6b6b;'><b>负荷率 < 30%</b></span></p>
        <p>🔥 煤耗 <span style='color:#ff6b6b;'><b>300 → 370 g/kWh</b></span></p>
        <p>🏭 碳排放强度 <span style='color:#ff6b6b;'><b>+23%</b></span></p>
        <p style='font-size:0.8rem; color:#b0c4d8;'>弃风弃光 + 火电低效 = 碳锁定</p>
        </div>
        """, unsafe_allow_html=True)
    with c2:
        st.markdown("<div style='text-align:center; font-size:2rem; padding-top:40px;'>→<br>→<br>→</div>", unsafe_allow_html=True)
    with c3:
        st.markdown("""
        <div style='background: rgba(0, 255, 136, 0.08); border: 1px solid rgba(0, 255, 136, 0.3); border-radius: 8px; padding: 16px; text-align: center;'>
        <h4 style='color:#00ff88;'>✅ 有抽蓄：碳解锁状态</h4>
        <hr style='border-color: rgba(255,255,255,0.1);'>
        <p>💧 抽蓄吸收弃电 → 火电稳定运行 → <span style='color:#00ff88;'><b>负荷率 50-85%</b></span></p>
        <p>🔥 煤耗维持 <span style='color:#00ff88;'><b>300 g/kWh</b></span></p>
        <p>🏭 碳排放强度 <span style='color:#00ff88;'><b>正常</b></span></p>
        <p style='font-size:0.8rem; color:#b0c4d8;'>消纳增量 + 火电高效 = 碳解锁</p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    st.markdown("### 🗺️ 技术路线")
    layers = [
        ("📊 数据层", "四省 8760h 逐时负荷 · 风光水出力 · Zenodo 公开数据集 + 各省统计年报", "#00d4ff"),
        ("🧬 算法层", "NSLDE (Lévy飞行+混沌初始化) · NSGA-III · MOEA/D · pymoo 框架 Benchmark", "#ff9800"),
        ("💰 应用层", "火电分段碳排放模型 · CCER 碳交易核算 · NPV/IRR 经济评价", "#00ff88"),
        ("🖥️ 展示层", "Streamlit 交互平台 · 18+ 功能页面 · 四省切换 · 参数实时调节", "#ff6b9d"),
    ]
    for icon_label, desc, color in layers:
        st.markdown(f"""
        <div style='border-left: 4px solid {color}; padding: 8px 16px; margin: 8px 0; background: rgba(0,0,0,0.2); border-radius: 0 8px 8px 0;'>
        <strong style='color:{color};'>{icon_label}</strong> {desc}
        </div>
        """, unsafe_allow_html=True)

    st.markdown("#### 🧬 NSLDE 算法核心原理")
    st.image(os.path.join(IMAGE_DIR, "nslde_algorithm.svg"),
             caption="NSLDE 多目标进化算法核心原理图 — 混沌初始化 → 非支配排序 → 差分进化 → Lévy 飞行扰动 → 精英选择",
             use_column_width=True)

    st.markdown("---")

    st.markdown("### 💡 创新点")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.success("**算法创新**\n\nNSLDE：Lévy飞行 + 混沌初始化 + 增强选择，突破标准 NSGA-II 局部收敛瓶颈\n\n*4 省 3 算法 Benchmark 验证*")
    with c2:
        st.info("**模型创新**\n\n碳排放强度随调峰深度分三阶段变化，非固定系数\n\n*深度调峰工况捕获精度提升 23%*")
    with c3:
        st.warning("**全链条闭环**\n\n技术减碳 → CCER 方法学 → 碳交易 → 园区场景\n\n*准东/榆林双园区验证*")

    st.markdown("---")
    st.markdown("### 🏆 已有成果")
    ach1, ach2, ach3, ach4 = st.columns(4)
    with ach1:
        st.metric("节能减排大赛", "国赛三等奖", "2026")
    with ach2:
        st.metric("软件著作权", "已提交", "V1.0")
    with ach3:
        st.metric("开源代码", "GitHub", "13+13 源文件")
    with ach4:
        st.metric("CI/CD", "17 测试", "自动运行")

    st.caption("📌 当前省份数据通过左侧导航栏切换 · 四省 (陕甘青宁) 独立优化方案均已预计算")
