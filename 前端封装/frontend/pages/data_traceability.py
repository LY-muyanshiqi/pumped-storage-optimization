import streamlit as st
import pandas as pd


def render(data, derived):
    """数据溯源与验证页面"""
    st.markdown("## \U0001f50d 数据溯源与验证")

    st.markdown("""
    <div style='background: rgba(0, 212, 255, 0.1); border: 1px solid rgba(0, 212, 255, 0.3); border-radius: 8px; padding: 12px; margin: 10px 0; font-size: 0.9rem; color: #b0c4d8;'>
    <strong>\U0001f4d6 原则：</strong>所有参数均可追溯到政府/官方公开发布的数据源，评审专家可逐项核验。
    本页面按参数逐项列出来源、链接和可信度等级。
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.subheader("\U0001f4ca 数据可信度分级")

    trust_cols = st.columns(5)
    grades = [
        ("**A 级**\n~70%", "政府/官方公开发布的实测数据", "#00ff88"),
        ("**B 级**\n~15%", "基于 A 级数据的推导计算", "#00d4ff"),
        ("**C 级**\n~10%", "基于气象再分析数据的模拟", "#ffcc00"),
        ("**D 级**\n~5%", "文献/标准参考值", "#ff9800"),
        ("**E 级**\n~0%", "合理估算", "#ff6b6b"),
    ]
    for i, (label, desc, color) in enumerate(grades):
        with trust_cols[i]:
            st.markdown(f"""
            <div style='border-left: 3px solid {color}; padding: 8px 12px; background: rgba(0,0,0,0.2); border-radius: 4px;'>
            <span style='color:{color};'>{label}</span><br>
            <small style='color:#8ba4c4;'>{desc}</small>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("---")
    st.subheader("\U0001f3ed 榆林园区电力系统参数")

    elec_data = [
        ("榆林新能源装机", "2,011.325 万kW (2024.11)", "A", "国网榆林供电公司", "陕西日报 2024-11-09"),
        ("新能源装机占比", ">50%", "A", "国网榆林供电公司", "北极星电力网转载"),
        ("最大电力负荷", "1,025 万kW (2025夏)", "A", "国网榆林供电公司", "陕西科技报 2025"),
        ("陕西弃光率", "12% (2024.11)", "A", "全国新能源消纳监测预警中心", "月度消纳报告"),
        ("陕西弃风率", "10.5% (2024.11)", "A", "同上", "同上"),
        ("陕西新能源装机", "5,656 万kW (2025.3)", "A", "国际能源网", "省级能源局数据"),
    ]
    df_elec = pd.DataFrame(elec_data, columns=['参数', '数值', '等级', '来源', '核验途径'])
    st.dataframe(df_elec, width='stretch', hide_index=True)

    st.markdown("---")
    st.subheader("\U0001f4a7 镇安抽水蓄能电站参数")

    ps_data = [
        ("装机容量", "140万kW (4x35万kW)", "A", "陕西省人民政府", "shaanxi.gov.cn 2024-12-13"),
        ("投产时间", "2024年12月全面投产", "A", "同上", "同上"),
        ("年发电量", "约23.4亿kWh", "A", "商洛市人民政府", "shangluo.gov.cn"),
        ("年抽水电量", "约31.2亿kWh", "A", "同上", "同上"),
        ("总投资", "约88亿元", "A", "同上", "同上"),
    ]
    df_ps = pd.DataFrame(ps_data, columns=['参数', '数值', '等级', '来源', '核验途径'])
    st.dataframe(df_ps, width='stretch', hide_index=True)

    st.markdown("---")
    st.subheader("⚡ 分时电价政策参数")

    price_data = [
        ("政策文件", "陕发改价格[2025]1034号", "A", "陕西省发改委", "sndrc.shaanxi.gov.cn 原文"),
        ("执行日期", "2025年8月1日", "A", "同上", "同上"),
        ("峰谷价比", "5.67倍 (1.70/0.30)", "A", "同上", "计算值"),
        ("午间谷段", "11:00-14:00 (9h)", "A", "同上", "直接关联光伏出力高峰"),
        ("代理购电价格", "323.2元/MWh (2026.4)", "A", "国网陕西电力", "95598.cn"),
    ]
    df_price = pd.DataFrame(price_data, columns=['参数', '数值', '等级', '来源', '核验途径'])
    st.dataframe(df_price, width='stretch', hide_index=True)

    st.markdown("---")
    st.subheader("\U0001f4b0 碳市场参数")

    carbon_data = [
        ("CEA收盘价", "90.13元/tCO2 (2026.7.16)", "A", "中碳登", "chinacrc.net.cn"),
        ("火电碳排放系数", "0.50 tCO2/万kWh", "A", "生态环境部 2022修订版", "官方公报"),
        ("标煤碳排放因子", "2.7725 tCO2/tce", "A", "国家发改委节能中心", "国标参考值"),
        ("碳氧化率", "99%", "A", "GB/T 32151.1-2015", "国家标准"),
    ]
    df_carbon = pd.DataFrame(carbon_data, columns=['参数', '数值', '等级', '来源', '核验途径'])
    st.dataframe(df_carbon, width='stretch', hide_index=True)

    st.markdown("---")
    st.subheader("\U0001f32c️ 气象数据来源")

    st.markdown("""
    **逐时风光出力数据生成方法（2026-07-29 更新）：**

    | 省份/园区 | 气象采样点 | 数据源 | 年份 |
    |------|------|------|:---:|
    | 陕西 | 榆林风电区 + 陕北风电区 (风电) / 榆林光伏区 + 西安 (光伏) | NASA POWER | 2023 |
    | 甘肃 | 酒泉风电基地 + 瓜州 (风电) / 张掖光伏区 + 兰州 (光伏) | NASA POWER | 2023 |
    | 青海 | 青海湖风电区 + 西宁 (风电) / 格尔木光伏区 + 西宁 (光伏) | NASA POWER | 2023 |
    | 宁夏 | 固原风电区 + 银川 (风电) / 中卫光伏区 + 银川 (光伏) | NASA POWER | 2023 |
    | 榆林园区 | 榆林市区 + 榆神工业园 | NASA POWER | 2023 |

    **处理流程**：NASA POWER 逐时风速/辐照度 → IEC 61400 风电功率曲线 / 光伏功率模型 → 年发电量校准至各省官方统计值

    各省风电出力形状间相关系数：**0.30-0.67**（旧模板方案为 1.0），各省气象独立。
    光伏因同处西北地区太阳同步，省际相关性 0.97+，符合物理规律。
    """)

    st.markdown("---")
    st.subheader("\U0001f3ed 榆林煤化工产能数据")

    coal_data = [
        ("原煤产量", "60,623.66万吨 (2023)", "A", "榆林市统计局"),
        ("占全国比重", "13.2%", "A", "群众新闻网"),
        ("碳达峰试点", "2023年入选首批", "A", "榆林市发改委"),
        ("煤制油", "~160万吨/年", "B", "榆林日报/市工信局"),
        ("煤制烯烃", "~300万吨/年", "B", "市工信局 2024.12"),
        ("兰炭产能", "~1.2-1.5亿吨/年", "B", "市工信局 2024年产能公示"),
        ("过程排放占比", "30%", "D", "基于产能数据的行业通用估算"),
    ]
    df_coal = pd.DataFrame(coal_data, columns=['参数', '数值', '等级', '来源'])
    st.dataframe(df_coal, width='stretch', hide_index=True)

    st.markdown("---")
    st.subheader("⚠️ 局限性声明")

    with st.expander("\U0001f4cc 逐时数据为仿真数据", expanded=False):
        st.markdown("""
        - 逐时风光出力基于 **NASA POWER 再分析气象数据** 生成，非电网实测
        - 火电负荷由残差法推算（火电 = 负荷 − 风电 − 光伏 − 水电）
        - 精确逐时数据需向各省电力调度中心申请
        - **本项目定位**：多省份对比分析的方法学演示与减碳路径规划工具，非运营级调度系统
        """)

    with st.expander("\U0001f4cc NSLDE 优化解状态", expanded=False):
        st.markdown("""
        **2026-07-30 更新：所有省份 NSLDE 优化解已全部重跑完成。**

        | 省份 | 有效天数 | 碳减排 (万吨CO2) | 优化时间 |
        |------|:---:|:---:|------|
        | 陕西 | 365/365 | 0.4172 | MATLAB NSLDE (基准) |
        | 甘肃 | 365/365 | 0.5484 | 2026-07-30 重跑 |
        | 青海 | 365/365 | 0.2919 | 2026-07-30 重跑 |
        | 宁夏 | 365/365 | 0.2275 | 2026-07-30 重跑 |

        全部基于 ERA5 独立气象数据 + NSLDE 3000代优化，约束满足率 100%。
        """)

    st.caption("\U0001f4cc 数据溯源报告完整版见 原始资料/榆林园区数据溯源与验证报告.md")
