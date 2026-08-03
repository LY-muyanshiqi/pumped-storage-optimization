import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os
import json
import charts


IMAGE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static', 'images')


def render(data, derived):
    st.markdown("## 🏆 多目标优化算法 Benchmark 对比")
    st.markdown("""
    <div style='background: rgba(0, 212, 255, 0.1); border: 1px solid rgba(0, 212, 255, 0.3); border-radius: 8px; padding: 12px; margin: 10px 0; font-size: 0.9rem; color: #b0c4d8;'>
    <strong>📖 说明：</strong>在四省份夏季典型日数据上，使用统一参数（种群100、代数200、种子42），
    横向对比 <strong>改进 NSGA-II / NSGA-III / MOEA/D</strong> 三种主流多目标进化算法的 Pareto 前沿质量。<br>
    ⚡ <strong>本项目最终选用 NSLDE</strong> = 改进 NSGA-II + DE/rand/1 差分进化 + Lévy 飞行扰动，在宁夏验证中有效天数从 <strong>0→365</strong>，远超标准 NSGA-II 的 200 代版本。<br>
    以下对比展示了算法选型阶段的 baseline 对比结果（详细关系见 <strong>📋 数据来源与方法论 → 算法演进关系</strong>）。<br>
    评价指标：IGD（反世代距离）、Spacing（分布均匀性）、Hypervolume（解集覆盖度）。
    </div>
    """, unsafe_allow_html=True)

    benchmark_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))),
        '全年抽蓄减碳效益优化计算', 'benchmark_results.json'
    )
    with open(benchmark_path, 'r', encoding='utf-8') as f:
        bm = json.load(f)

    meta = bm['metadata']
    results = bm['results']

    province_keys = list(results.keys())
    province_labels = {'shaanxi': '陕西', 'gansu': '甘肃', 'qinghai': '青海', 'ningxia': '宁夏'}
    selected_prov = st.selectbox(
        "选择省份", ['全部'] + province_keys,
        format_func=lambda x: '四省份综合' if x == '全部' else province_labels.get(x, x)
    )

    provinces_to_show = province_keys if selected_prov == '全部' else [selected_prov]
    alg_names = ['NSGA-II (改进)', 'NSGA-III', 'MOEA/D']

    col1, col2, col3 = st.columns(3)
    with col1:
        st.info("**IGD (反世代距离)**\n\n越小越好。衡量解集与真实 Pareto 前沿的接近程度。")
    with col2:
        st.success("**Spacing (分布均匀性)**\n\n越小越好。衡量解集在 Pareto 前沿上的散布均匀度。")
    with col3:
        st.warning("**Hypervolume (解集覆盖度)**\n\n越大越好。衡量解集所支配的目标空间体积。")

    algo_colors = {
        'NSGA-II (改进)': '#00d4ff',
        'NSGA-III': '#ff9800',
        'MOEA/D': '#ff6b9d',
    }

    fig = make_subplots(
        rows=1, cols=3,
        subplot_titles=('IGD ↓ (反世代距离)', 'Spacing ↓ (分布均匀性)', 'Hypervolume ↑ (解集覆盖度)'),
    )

    for prov in provinces_to_show:
        label = province_labels.get(prov, prov)
        for alg in alg_names:
            r = results[prov][alg]
            fig.add_trace(go.Bar(
                x=[label], y=[r['IGD']], name=alg,
                marker_color=algo_colors[alg],
                legendgroup=alg, showlegend=(prov == provinces_to_show[0]),
            ), row=1, col=1)
            fig.add_trace(go.Bar(
                x=[label], y=[r['Spacing']], name=alg,
                marker_color=algo_colors[alg],
                legendgroup=alg, showlegend=False,
            ), row=1, col=2)
            fig.add_trace(go.Bar(
                x=[label], y=[r['Hypervolume']], name=alg,
                marker_color=algo_colors[alg],
                legendgroup=alg, showlegend=False,
            ), row=1, col=3)

    fig.update_layout(
        height=450, barmode='group',
        **charts.CHART_LAYOUT,
        title=dict(text=f'三算法 Benchmark 对比 ({province_labels.get(selected_prov, "四省份综合")})', x=0.5),
    )
    charts.safe_plotly_chart(fig, width='stretch')

    st.markdown("---")
    st.subheader("📋 综合排名")

    weights = meta['ranking_weights']
    st.caption(f"加权公式: 综合得分 = IGD × {weights['IGD']} + Spacing × {weights['Spacing']} + (1 - Hypervolume) × {weights['Hypervolume']}（越小越好）")

    rank_data = []
    for prov in provinces_to_show:
        all_igd = [results[prov][a]['IGD'] for a in alg_names]
        all_sp = [results[prov][a]['Spacing'] for a in alg_names]
        all_hv = [results[prov][a]['Hypervolume'] for a in alg_names]

        igd_min, igd_max = min(all_igd), max(all_igd)
        sp_min, sp_max = min(all_sp), max(all_sp)
        hv_min, hv_max = min(all_hv), max(all_hv)

        for alg in alg_names:
            r = results[prov][alg]
            igd_norm = (r['IGD'] - igd_min) / (igd_max - igd_min + 1e-10)
            sp_norm = (r['Spacing'] - sp_min) / (sp_max - sp_min + 1e-10)
            hv_norm = (hv_max - r['Hypervolume']) / (hv_max - hv_min + 1e-10)

            score = (igd_norm * weights['IGD'] +
                     sp_norm * weights['Spacing'] +
                     hv_norm * weights['Hypervolume'])

            rank_data.append({
                '省份': province_labels.get(prov, prov),
                '算法': alg,
                'IGD': f"{r['IGD']:.5f}",
                'Spacing': f"{r['Spacing']:.5f}",
                'Hypervolume': f"{r['Hypervolume']:.4f}",
                '综合得分': round(score, 4),
            })

    df_rank = pd.DataFrame(rank_data)
    df_rank['排名'] = df_rank.groupby('省份')['综合得分'].rank(method='dense').astype(int)

    def highlight_best(row):
        if row['排名'] == 1:
            return ['background-color: rgba(0, 212, 255, 0.15); color: #00d4ff; font-weight: bold'] * len(row)
        return [''] * len(row)

    df_rank = df_rank.sort_values(['省份', '综合得分'])
    st.dataframe(
        df_rank.style.apply(highlight_best, axis=1),
        width='stretch', hide_index=True,
    )

    best_overall = {}
    for prov in provinces_to_show:
        best = sorted([(a, rank_data[i]['综合得分'])
                       for i, a in enumerate(alg_names)
                       if rank_data[i]['省份'] == province_labels.get(prov, prov)],
                       key=lambda x: x[1])
        best_overall[prov] = best[0][0] if best else 'N/A'

    if selected_prov == '全部':
        count_best = sum(1 for v in best_overall.values() if v == 'NSGA-II (改进)')
        st.success(
            f"✅ **结论：改进 NSGA-II 在 {count_best}/4 个省份中综合排名第一**，"
            f"验证了 Lévy 飞行扰动 + 混沌初始化机制在多目标进化算法中的性能优势。"
        )
    else:
        prov_label = province_labels.get(selected_prov, selected_prov)
        b_name = best_overall.get(selected_prov, 'N/A')
        st.success(f"✅ **结论：{prov_label}最优算法为 {b_name}**。")

    st.caption(f"实验参数: 种群 {meta['population_size']} · 代数 {meta['generations']} · 种子 {meta['random_seed']} · {meta['date']}")
