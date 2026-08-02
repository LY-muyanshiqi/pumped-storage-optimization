import streamlit as st


def render(data, derived):
    """数据来源与方法论溯源"""
    st.markdown("## \U0001f4cb 数据来源与方法论")

    st.markdown("""
    <div style='background: rgba(0, 212, 255, 0.1); border: 1px solid rgba(0, 212, 255, 0.3); border-radius: 8px; padding: 12px; margin: 10px 0; font-size: 0.9rem; color: #b0c4d8;'>
    <strong>\U0001f4d6 原则：</strong>所有数据均基于公开统计年报和学术数据集生成，可完整溯源。
    本页面系统梳理数据来源、方法论假设、局限性声明与参考文献，回应评审中可能的数据可信度与一致性质疑。
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.subheader("\U0001f4ca 逐时电力负荷数据")
    st.markdown("""
    > **Wu, H. & Kan, X.** (2023). *Hourly electric power load and transmission data at the provincial level in China.* Zenodo. [https://doi.org/10.5281/zenodo.8322210](https://doi.org/10.5281/zenodo.8322210)

    - 覆盖中国大陆 31 个省份
    - 时间分辨率：逐小时（8760 小时/年）
    - 单位：兆瓦（MW）
    - 许可证：开放获取（Open Access）
    """)

    st.markdown("---")
    st.subheader("\U0001f4c8 各省年发电量（2023 年官方统计）")

    st.markdown("""
    | 省份 | 数据来源 | 风电（亿kWh） | 光伏（亿kWh） | 水电（亿kWh） |
    |------|---------|:---:|:---:|:---:|
    | 陕西 | 国网陕西省电力公司 2023 年运行数据 | 22 | 18 | 14 |
    | 甘肃 | 甘肃省工信厅《2023年12月全省电力生产运行情况》；中电联 2023 年统计年报 | 437 | 249 | 373 |
    | 青海 | 青海省能源局 & 水规总院《青海省清洁能源发展报告 2023 年度》 | 161 | 290 | 398 |
    | 宁夏 | 宁夏电力公司《全国首个省级新型电力系统建设蓝皮书》(2023年12月) | 250 | 260 | 15 |
    """)

    st.markdown("---")
    st.subheader("\U0001f525 碳排放系数")
    st.markdown("""
    | 参数 | 数值 | 来源 |
    |------|------|------|
    | 火电碳排放系数 | 0.50 tCO2/万 kWh | 生态环境部《企业温室气体排放核算方法与报告指南 发电设施》(2022 年修订版) |
    | 碳氧化率 | 99% | GB/T 32151.1-2015 |
    | 标煤碳排放因子 | 2.7725 tCO2/tce | 国家发展改革委节能中心 |
    | CCER 碳交易价格（默认） | 90 元/tCO2 | 全国碳排放权交易市场基准价 |
    | 抽蓄电站造价 | 5,500 元/kW | 国网 2024 年抽水蓄能造价参考 |
    """)

    st.markdown("---")
    st.subheader("\U0001f527 甘青宁三省数据生成方法")

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("""
    **生成步骤：**
    1. 逐时负荷：直接使用 Wu & Kan (2023) Zenodo 数据集中该省份真实逐时负荷
    2. 风电出力：基于 NASA POWER 再分析气象数据（各省独立气象坐标），按实际装机容量生成逐时出力曲线
    3. 光伏出力：同上，各省独立气象坐标（如甘肃酒泉风电基地、青海格尔木光伏区）
    4. 水电出力：引入季节性波动模型（夏季丰水期 +30%、冬季枯水期 -30%），按各省实际年水电发电量缩放
    5. 火电出力：残差法计算（火电 = 逐时负荷 − 风电 − 光伏 − 水电），强制 ≥ 0
    6. 年发电量校准至各省 2023 年官方统计值
    """)
    with col_b:
        st.markdown("""
        **优化方法：**

        | 省份 | 算法 | 粒度 |
        |------|------|------|
        | 陕西 | NSLDE | 全年 365 天 |
        | 甘肃 | NSLDE | 全年 365 天 |
        | 青海 | NSLDE | 全年 365 天 |
        | 宁夏 | NSLDE | 全年 365 天 |

        *四省份均采用 NSLDE（3000 代 / 100 个体 / 8 核并行）统一优化，确保方法学一致性。*
        """)

    st.markdown("---")
    st.subheader("⚠️ 局限性声明")

    with st.expander("\U0001f4cc 数据可信度", expanded=False):
        st.markdown("""
        **甘青宁三省逐时出力曲线的时间形状沿用陕西模式。**
        - 各省实际出力形状（如甘肃风电的季节分布、青海光伏的日内分布）可能有所差异
        - 精确逐时数据需向各省电力调度中心申请
        - 本项目定位于**多省份对比分析的方法论演示**，非运营级调度系统
        """)

    with st.expander("\U0001f4cc 方法学一致性", expanded=False):
        st.markdown("""
        **四省份均采用 NSLDE 统一方法。**
        - 陕西 / 甘肃 / 青海 / 宁夏：NSLDE 全年 365 天优化 (3000 代 / 100 个体 / 8 核并行)
        - 统一参数：种群 100、代数 3000、F=0.65、CR=0.9、Levy 扰动概率 0.3
        - 唯一差异：各省抽蓄装机容量不同（陕西 1400 / 甘肃 1400 / 青海 800 / 宁夏 600 MW），由省情决定

        **NSLDE 验证结果（2026-07-30 更新，ERA5 新数据）：**
        | 省份 | NSGA-II 200代 有效天 | NSLDE 3000代 有效天 | 碳减排 (万吨CO2) |
        |------|:---:|:---:|:---:|
        | 宁夏 | 0/365 | **365/365** | 0.2275 |
        | 青海 | 273/365 | **365/365** | 0.2919 |
        | 甘肃 | 181/365 | **365/365** | 0.5484 |
        | 陕西 | 365/365 | 365/365 | 0.4172 |

        *四省 NSLDE 全部 365/365 有效天，约束满足率 100%。*
        """)

    with st.expander("\U0001f9ec 算法演进关系：NSGA-II → 改进 NSGA-II → NSLDE", expanded=False):
        st.markdown("""
        **核心关系：NSLDE 是改进 NSGA-II 的超集，在继承全部改进的基础上进一步融入差分进化和 Levy 飞行。**

        | 算法 | 核心特征 | 本项目定位 |
        |------|------|------|
        | **标准 NSGA-II** (Deb, 2002) | 快速非支配排序 + 拥挤距离选择 + SBX交叉 | 基准参照 |
        | **改进 NSGA-II** | + Logistic 混沌映射初始化 + 增强型选择机制 + 外部存档 | Benchmark 对比中的"NSGA-II (改进)" |
        | **NSLDE** (本项目) | **改进 NSGA-II 的全部 + DE/rand/1 差分进化 + Levy 飞行扰动** | 最终采用算法 |

        **与 Benchmark 页面的关系：**
        - Benchmark 页面展示的是算法**选型阶段**的三算法 baseline 对比（改进 NSGA-II / NSGA-III / MOEA/D）
        - NSLDE 在此基础上进一步引入了 Levy 飞行和差分进化机制
        - 验证结果：改进 NSGA-II 在宁夏有效天数为 0/365，NSLDE 达到 365/365

        **三层递进：**
        ```
        标准 NSGA-II (Deb 2002)
          ↓ + 混沌初始化 + 增强选择 + 外部存档
        改进 NSGA-II (Benchmark 对比中最优者)
          ↓ + DE/rand/1 差分进化 + Levy 飞行扰动
        NSLDE (本项目最终方案, 四省 365/365)
        ```
        """)

    with st.expander("\U0001f4cc 减碳路径验证", expanded=False):
        st.markdown("""
        **目前纯仿真核算，尚缺真实园区/电网案例独立验证。**
        - 已有：准东能源化工园区、榆林能源化工园区作为落地场景（CCER 碳交易核算）
        - 已获：全国大学生节能减排社会实践与科技竞赛国赛三等奖（第三方认可）
        - 待补：与电力调度中心合作的真景数据验证
        """)

    st.markdown("---")
    st.subheader("\U0001f4da 参考文献")
    st.markdown("""
    1. Wu, H. & Kan, X. (2023). Hourly electric power load and transmission data at the provincial level in China. Zenodo.
    2. 生态环境部. (2022). 企业温室气体排放核算方法与报告指南 发电设施 (修订版).
    3. GB/T 32151.1-2015. 温室气体排放核算与报告要求 第1部分：发电企业.
    4. 国家发展改革委节能中心. 标煤碳排放因子参考值.
    5. 中国电力企业联合会. (2023). 中国电力行业年度发展报告 2023.
    6. 国网能源研究院. (2024). 抽水蓄能电站造价参考标准.
    7. Deb, K. et al. (2002). A Fast and Elitist Multiobjective Genetic Algorithm: NSGA-II. *IEEE TEC*.
    8. Deb, K. & Jain, H. (2014). An Evolutionary Many-Objective Optimization Algorithm Using Reference-Point-Based Nondominated Sorting Approach: NSGA-III. *IEEE TEC*.
    9. Zhang, Q. & Li, H. (2007). MOEA/D: A Multiobjective Evolutionary Algorithm Based on Decomposition. *IEEE TEC*.
    10. Mantegna, R. N. (1994). Fast, accurate algorithm for numerical simulation of Levy stable stochastic processes. *Physical Review E*.
    """)

    st.caption("\U0001f4cc 数据更新日期：2026-07-29 | 基于 NASA POWER 气象数据 + 各省 2023 年统计年报 | 用于方法论演示")
