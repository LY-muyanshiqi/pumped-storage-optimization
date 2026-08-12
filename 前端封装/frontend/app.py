import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import warnings
import os
import sys
import styles
import charts
import config
import report
import ccer_page
import enterprise_esg
import data_loader as dl

from pages import (
    home, overview, renewable, pumped_storage, thermal_carbon,
    pareto, province_compare, typical_day, benchmark,
    visualization, analysis, ab_compare, params,
    formulas, data_browser, methodology, data_traceability,
)

warnings.filterwarnings('ignore')

IMAGE_DIR = os.path.join(os.path.dirname(__file__), 'static', 'images')

st.set_page_config(
    page_title="计及碳交易的风光水火蓄零碳园区核算系统",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

styles.apply(st)


@st.cache_data(ttl=3600, show_spinner="正在加载数据...")
def get_all_data(province='shaanxi'):
    return dl.load_all_data(province)


def init_session_state():
    for k, v in config.DEFAULT_PARAMS.items():
        if k not in st.session_state:
            st.session_state[k] = v
    if 'province' not in st.session_state:
        st.session_state['province'] = 'shaanxi'
    if 'carbon_price' not in st.session_state:
        st.session_state['carbon_price'] = config.CCER_PARAMS['ccer_price_base']


@st.cache_data(ttl=3600, show_spinner=False)
def get_derived_data(_data):
    carbon_result = dl.calculate_carbon_reduction(_data)
    ps_stats = dl.calculate_pumped_storage_schedule(_data['np_raw'])
    totals = {
        'total_wind': np.sum(_data['wind']) / 10000,
        'total_solar': np.sum(_data['solar']) / 10000,
        'total_hydro': np.sum(_data['hydro']) / 10000,
        'total_fh': np.sum(_data['fh']) / 10000,
        'total_renewable': (np.sum(_data['wind']) + np.sum(_data['solar']) + np.sum(_data['hydro'])) / 10000,
        'renewable_ratio': (np.sum(_data['wind']) + np.sum(_data['solar']) + np.sum(_data['hydro'])) /
                          (np.sum(_data['wind']) + np.sum(_data['solar']) + np.sum(_data['hydro']) + np.sum(_data['fh'])) * 100,
        'pump_hours': int((_data['np_raw'] < 0).sum()),
        'gen_hours': int((_data['np_raw'] > 0).sum()),
    }
    return {'carbon': carbon_result, 'ps_stats': ps_stats, 'totals': totals}


PAGE_ROUTES = {
    "🏠 项目首页": home.render,
    "📊 系统总览与综合分析报告": overview.render,
    "🌿 新能源分析": renewable.render,
    "💧 抽水蓄能调度": pumped_storage.render,
    "🔥 火电调峰与碳减排": thermal_carbon.render,
    "🎯 Pareto前沿分析": pareto.render,
    "📊 四省对比": province_compare.render,
    "📅 典型日调度对比": typical_day.render,
    "🏆 算法Benchmark": benchmark.render,
    "🎨 高级可视化": visualization.render,
    "🧠 高级分析": analysis.render,
    "🔬 A/B参数对比": ab_compare.render,
    "⚙️ 参数调整": params.render,
    "📐 计算公式详解": formulas.render,
    "🗃️ 原始数据浏览": data_browser.render,
    "📋 数据来源与方法论": methodology.render,
    "🔍 数据溯源与验证": data_traceability.render,
}


def main():
    init_session_state()

    # ======== 侧边栏 ========
    st.sidebar.title("⚡ 系统导航")

    # 省份选择
    province_names = {k: v[0] for k, v in dl.PROVINCES.items()}
    selected_province = st.sidebar.selectbox(
        "📍 选择省份",
        list(province_names.keys()),
        format_func=lambda k: f"{'⭐' if k == 'shaanxi' else '  '} {province_names[k]}",
        index=list(province_names.keys()).index(st.session_state.get('province', 'shaanxi')),
        key='province_selector'
    )
    if selected_province != st.session_state.get('province'):
        st.session_state['province'] = selected_province
        st.cache_data.clear()
        st.rerun()

    try:
        province = st.session_state.get('province', 'shaanxi')
        data = get_all_data(province)
        derived = get_derived_data(data)

        prov_name = dl.PROVINCES[province][0]
        st.markdown(f'<h1 class="main-title">⚡ 计及碳交易的风光水火蓄零碳园区核算系统</h1>', unsafe_allow_html=True)
        st.markdown(f'<p class="sub-title">基于NSLDE多目标优化算法 | 全年8760小时调度 | 当前省份：{prov_name}</p>', unsafe_allow_html=True)

        # 时间范围选择
        st.sidebar.markdown("### 🕐 时间范围")
        view_mode = st.sidebar.selectbox("视图模式", ["全年总览", "按月查看", "按季节查看", "典型日分析"], key='view_mode')
        selected_days = None
        if view_mode == "按月查看":
            month = st.sidebar.selectbox("选择月份", list(range(1, 13)), format_func=lambda x: f"{x}月")
            days_per_month = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
            start_day = sum(days_per_month[:month-1]) + 1
            end_day = start_day + days_per_month[month-1] - 1
            selected_days = (start_day, end_day)
        elif view_mode == "按季节查看":
            season = st.sidebar.selectbox("选择季节", ["春季 (1-3月)", "夏季 (4-6月)", "秋季 (7-9月)", "冬季 (10-12月)"])
            season_days = {"春季 (1-3月)": (1, 90), "夏季 (4-6月)": (91, 181), "秋季 (7-9月)": (182, 273), "冬季 (10-12月)": (274, 365)}
            selected_days = season_days[season]
        elif view_mode == "典型日分析":
            selected_day = st.sidebar.slider("选择日期", 1, 365, 180)
            selected_days = (selected_day, selected_day)
        st.session_state['selected_days'] = selected_days

        # 参数配置
        st.sidebar.markdown("### ⚙️ 参数配置")
        with st.sidebar.expander("点击展开参数配置", expanded=False):
            preset = st.selectbox("📦 参数预设方案", list(config.PRESETS.keys()), key='preset_select')
            if preset != "🏷️ 自定义（手动调整）" and st.session_state.get('_last_preset') != preset:
                params = config.PRESETS.get(preset)
                if params:
                    for k, v in params.items():
                        st.session_state[k] = v
                st.session_state['_last_preset'] = preset
                st.rerun()
            if preset == "🏷️ 自定义（手动调整）":
                st.session_state['_last_preset'] = preset

            st.markdown("**💧 抽水蓄能参数**")
            st.slider("抽蓄额定功率 (MW)", 500, 3000, st.session_state.get('zpump', 1400), 100, key='zpump')
            st.slider("蓄能时长 (h)", 2, 8, st.session_state.get('h_val', 4), 1, key='h_val')
            st.slider("抽水效率", 0.6, 0.9, st.session_state.get('efficiency_val', 0.75), 0.05, key='efficiency_val')
            st.slider("最小出力比例", 0.1, 0.5, st.session_state.get('min_power', 0.2), 0.05, key='min_power')

            st.markdown("**🔥 火电机组参数**")
            st.slider("碳排放系数 (吨CO2/万kWh)", 0.3, 0.8, st.session_state.get('carbon_factor', 0.5), 0.05, key='carbon_factor', help="火电机组单位发电量的CO2排放量。")
            st.slider("常规调峰煤耗 (g/kWh)", 280, 320, st.session_state.get('coal_high', 300), 5, key='coal_high')
            st.slider("深度不助燃调峰煤耗 (g/kWh)", 310, 350, st.session_state.get('coal_mid', 330), 5, key='coal_mid')
            st.slider("深度助燃调峰煤耗 (g/kWh)", 350, 400, st.session_state.get('coal_low', 370), 5, key='coal_low')

            if st.button("✅ 应用参数并重新计算", key='apply_params'):
                pass  # 参数已在 session_state 中，后续页面自动使用
            if st.button("🔄 重置为默认参数", key='reset_params'):
                defaults = {**config.DEFAULT_PARAMS, 'custom_params': None, 'recalculated_result': None,
                            '_last_preset': '🏷️ 自定义（手动调整）'}
                for k, v in defaults.items():
                    st.session_state[k] = v
                st.rerun()

        # 碳价设定
        st.sidebar.markdown("### 💰 碳价设定")
        carbon_price = st.sidebar.slider("碳交易价格 (元/吨)", min_value=30, max_value=200,
                                          value=st.session_state['carbon_price'], step=5, key='carbon_price',
                                          help="参考全国碳排放权交易市场(CEA)或CCER市场价格。")
        st.sidebar.caption(f"当前碳价: {carbon_price} 元/tCO₂")

        # 页面导航
        st.sidebar.markdown("### 📑 页面导航")
        nav_options = []
        for group, pages in config.PAGE_GROUPS.items():
            nav_options.append(group)
            for p in pages:
                nav_options.append(f"   {p}")
        selected = st.sidebar.selectbox("选择展示页面", nav_options, label_visibility="collapsed")
        page = selected.strip()
        for group, pages in config.PAGE_GROUPS.items():
            if page == group:
                page = pages[0]
                break
        st.session_state['current_page'] = page

        st.sidebar.markdown("---")
        st.sidebar.caption("💡 点击左侧分组展开页面 | 图表可交互缩放 | 支持CSV及PNG导出")

        # 缓存管理
        with st.sidebar.expander("🗄️ 数据缓存管理", expanded=False):
            if st.button("🔄 清除数据缓存", width='stretch'):
                st.cache_data.clear()
                st.rerun()
            st.caption(f"缓存有效期: 1小时 | 当前省份: {prov_name}")

        # 导出报告
        report_html = report.generate_html_report(data, derived, params=st.session_state.get('custom_params'))
        st.sidebar.download_button(
            label="📥 导出综合报告 (HTML)", data=report_html,
            file_name="计及碳交易的风光水火蓄零碳园区核算系统_综合报告.html", mime="text/html", width='stretch'
        )

        # ======== 全局 KPI 状态条 ========
        kpi_col1, kpi_col2, kpi_col3, kpi_col4, kpi_col5 = st.columns(5)
        with kpi_col1:
            st.markdown(charts.create_metric_card("🌍 碳减排量", f"{derived['carbon']['carbon_change']:.2f}", "万吨", color="#00ff88"), unsafe_allow_html=True)
        with kpi_col2:
            st.markdown(charts.create_metric_card("🌿 新能源渗透率", f"{derived['totals']['renewable_ratio']:.1f}", "%", color="#00d4ff"), unsafe_allow_html=True)
        with kpi_col3:
            st.markdown(charts.create_metric_card("💧 抽水小时", f"{derived['totals']['pump_hours']}", "h", color="#ffcc00"), unsafe_allow_html=True)
        with kpi_col4:
            eff = derived['ps_stats']['efficiency']
            st.markdown(charts.create_metric_card("🔄 抽发效率", f"{eff:.2f}", "%", color="#ff6b9d"), unsafe_allow_html=True)
        with kpi_col5:
            carbon_asset_value = derived['carbon']['carbon_change'] * carbon_price / 10
            st.markdown(charts.create_metric_card("💰 碳资产估值", f"{carbon_asset_value:.1f}", "万元", color="#ffaa00"), unsafe_allow_html=True)
        st.caption("📌 全局关键指标 · 所有页面可见")

        # ======== 页面路由 ========
        if page in PAGE_ROUTES:
            PAGE_ROUTES[page](data, derived)
        elif page == "💰 碳交易核算":
            ccer_page.show_ccer_page()
        elif page == "🏭 园区场景应用":
            ccer_page.show_park_page()
        elif page == "🏭 企业ESG报告":
            enterprise_esg.show_enterprise_esg(data, derived)
        elif page == "📋 CBAM合规评估":
            enterprise_esg.show_cbam_page(data, derived)

        # ======== 页脚 ========
        st.markdown("---")
        st.markdown("""
        <div style="text-align: center; color: #8ba4c4; padding: 20px;">
            <p>计及碳交易的风光水火蓄零碳园区核算系统 | Powered by NSLDE</p>
            <p style="font-size: 0.8rem;">数据周期: 全年8760小时 | 更新日期: 2026-08-02</p>
        </div>
        """, unsafe_allow_html=True)

    except FileNotFoundError as e:
        st.error(f"数据文件未找到: {str(e)}")
        st.info("请确保数据文件位于正确的目录中。")
    except Exception as e:
        st.error(f"系统运行出错: {str(e)}")
        st.exception(e)


if __name__ == "__main__":
    main()
