# 源网荷储协同下抽水蓄能智能控碳零碳效益核算系统

基于 NSLDE 多目标优化算法的火电深度调峰与抽水蓄能协同调度系统，用于评估和优化电力系统的碳减排效益。

**团队**：智蓄探碳 | **赛道**：开放赛道第2类 | **获奖**：首届全国大学生零碳科技创新大赛 全国三等奖（2026年7月）

[![Run Tests](https://github.com/LY-muyanshiqi/thermal-peak-shaving-pumped-storage/actions/workflows/test.yml/badge.svg)](https://github.com/LY-muyanshiqi/thermal-peak-shaving-pumped-storage/actions/workflows/test.yml)

## 核心发现：调峰碳锁定

高比例新能源渗透下，火电机组被迫深度调峰。负荷率从 50% 压到 30% 时，度电煤耗从 300g 升至 370g（+23%），单位电量碳排放反而更高。抽水蓄能削峰填谷，让火电稳定在高效区间（50%-85% 负荷率），解开"调峰碳锁定"。

## 项目结构

```
├── 全年抽蓄减碳效益优化计算/   # MATLAB NSLDE 算法核心
│   ├── nslde.m                 # NSLDE 多目标优化算法
│   ├── main.m / run_multi_province.m
│   ├── evaluate_objective.m    # 三段式碳排放目标函数
│   ├── compute_z_gain.py       # Python 后处理
│   └── benchmark_results.json  # 三算法横向对比
│
├── 前端封装/frontend/          # Streamlit 交互平台
│   ├── app.py                  # 应用主入口 (18+ 页面)
│   ├── config.py               # 集中配置 + CCER 参数
│   ├── ccer_page.py            # CCER 碳交易核算
│   ├── enterprise_esg.py       # 企业 ESG + CBAM
│   ├── v2_features/            # 高级可视化 + 分析
│   └── static/images/          # 图表资源
│
├── 榆林园区数据/               # 榆林园区 NSLDE 优化
├── 参赛材料/                   # 申报书、系统说明书、用户手册
├── 论文/                       # 研究报告 + 修改意见
└── 数据来源说明.md/pdf         # 完整数据溯源文档
```

## 主要功能

- **多目标优化**：最小化火电调峰深度 + 最小化系统碳排放
- **NSLDE 算法**：混沌初始化 + 差分进化 + Lévy 飞行扰动
- **四省对比**：陕甘青宁独立优化方案横向对比
- **园区场景**：榆林能源化工园区 + 镇安抽蓄落地验证
- **CCER 碳交易**：三级碳价情景 + NPV 分析 + 分时电价套利
- **三算法 Benchmark**：NSLDE vs NSGA-III vs MOEA/D
- **高级可视化**：桑基图、3D水库、Pareto前沿、碳减排热力图

## 快速开始

### 1. 运行 MATLAB 优化

```matlab
cd('全年抽蓄减碳效益优化计算')
main
```

### 2. 启动前端

```bash
cd 前端封装/frontend
pip install -r requirements.txt
streamlit run app.py
```

浏览器打开 http://localhost:8501

### 3. 运行测试

```bash
cd 前端封装/frontend
python -m pytest test_data_loader.py -v
```

## 技术参数

| 参数 | 默认值 |
|------|--------|
| 抽水蓄能装机容量 | 1,400 MW |
| 蓄能时长 | 4 h |
| 抽发效率 | 75% |
| Pareto 解数量 | 100 |
| 碳排放系数 | 0.5 吨CO₂/万kWh |
| 碳价 | 90 元/tCO₂ (2026.7) |
| 数据粒度 | 365天 × 24小时 = 8,760点 |
| 覆盖省份 | 陕西 / 甘肃 / 青海 / 宁夏 |

## 许可证

MIT License

## 更新日期

2026-07-29
