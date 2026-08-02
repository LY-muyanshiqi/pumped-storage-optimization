# 源网荷储协同下抽水蓄能智能控碳零碳效益核算系统

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-red.svg)](https://streamlit.io/)
[![MATLAB](https://img.shields.io/badge/MATLAB-R2024b-orange.svg)](https://www.mathworks.com/)

**"智蓄探碳"团队 · 首届全国大学生零碳科技创新大赛 · 开放赛道第2类**

> 核心发现：高比例新能源渗透下，火电被迫深度调峰导致效率损失性碳排放——**"调峰碳锁定"**。抽水蓄能削峰填谷是解开这把锁的钥匙。

---

## 项目概述

构建覆盖陕西、甘肃、青海、宁夏四省份的抽水蓄能减碳效益智能核算系统，提出 **NSLDE 算法**（Lévy飞行 + 差分进化 + 混沌初始化的改进 NSGA-II），通过 **NASA POWER 再分析气象数据** 独立生成各省 8760 小时逐时风光出力，以 **榆林能源化工园区 + 镇安抽水蓄能电站（1400MW）** 为真实落地场景，嵌入 CCER 碳交易与分时电价套利模型，形成"技术减碳 → 碳市场变现"的全链条闭环。

## 项目结构

```
├── 全年抽蓄减碳效益优化计算/   ← MATLAB NSLDE 算法核心
│   ├── nslde.m                   NSLDE 多目标优化 (Lévy飞行+混沌初始化)
│   ├── main.m                    单省优化入口
│   ├── run_multi_province.m      四省并行优化
│   ├── generate_era5_power.py    NASA POWER 气象数据生成逐时出力
│   └── *.txt                     365×24 逐时数据 (风光水荷)
│
├── 前端封装/frontend/            ← Streamlit 交互平台
│   ├── app.py                    18+ 功能页面
│   ├── config.py                 集中配置 + CCER 参数
│   ├── data_loader.py            多省份数据加载
│   ├── ccer_page.py              CCER 碳交易核算
│   ├── enterprise_esg.py         企业 ESG + CBAM
│   └── v2_features/              高级可视化 + 分析
│
├── 榆林园区数据/                 ← 榆林园区 NSLDE 优化
├── 参赛材料/                     ← 申报书、系统说明书、用户手册
├── 论文/                         ← 研究报告 + 修改意见 + 参考文献
├── 配图/                         ← SVG/PNG 图表 (系统架构/碳排放模型/Benchmark/CCER)
└── 原始资料/                     ← 过程性文档、竞赛通知、园区数据溯源报告
```

## 快速开始

### 1. 启动前端平台

```bash
cd 前端封装/frontend
pip install -r requirements.txt
streamlit run app.py
```

浏览器打开 http://localhost:8501

### 2. 重新生成气象数据（可选）

```bash
cd 全年抽蓄减碳效益优化计算
python generate_era5_power.py
```

### 3. 运行 NSLDE 优化（需要 MATLAB）

```matlab
cd('全年抽蓄减碳效益优化计算')
run_multi_province
```

### 4. 运行测试

```bash
cd 前端封装/frontend
python -m pytest test_data_loader.py -v
```

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Streamlit + Plotly + Pandas |
| 算法 | MATLAB NSLDE + pymoo (NSGA-II/NSGA-III/MOEA/D) |
| 数据处理 | NumPy + SciPy |
| 碳排放模型 | 火电三段式分工况模型 (负荷率 ≥50% / 40-50% / <40%) |
| 气象数据 | NASA POWER API (ERA5-Land 再分析, 各省独立坐标) |
| 碳交易 | CCER 方法学 + 三级碳价情景 + NPV 分析 |
| 数据来源 | Wu & Kan (2023) Zenodo + 各省发改委/电力公司年报 |

## 核心功能

- **多目标优化**：最小化火电调峰深度 + 最小化系统碳排放
- **NSLDE 算法**：Lévy飞行 + 混沌初始化 + 差分进化，宁夏有效天数 0→365
- **四省独立对比**：各省基于自有气象坐标独立生成，风电相关性 0.30-0.67
- **三算法 Benchmark**：NSLDE vs NSGA-III vs MOEA/D (IGD/Spacing/Hypervolume)
- **园区级落地**：榆林化工园区 + 镇安抽蓄 1400MW + 分时电价套利 6.38 亿元/年
- **CCER 碳交易**：三级碳价 × NPV 分析 × 碳价敏感性
- **高级可视化**：桑基图、3D 水库、Pareto 前沿、碳减排热力图

## 关键技术参数

| 参数 | 默认值 |
|------|--------|
| 抽蓄装机容量 | 1,400 MW |
| 蓄能时长 | 4 h |
| 抽发效率 | 75% |
| NSLDE 种群/代数 | 100 / 3,000 |
| 碳排放系数 | 0.50 tCO₂/万kWh |
| 碳价 (基准) | 90 元/tCO₂ |
| 数据粒度 | 365天 × 24小时 = 8,760点 |
| 覆盖省份 | 陕西 / 甘肃 / 青海 / 宁夏 |

## 数据溯源

所有参数均可追溯到政府/官方公开发布的数据源。核心参数 A+B 级公开数据占比约 85%。

- 逐时负荷：Wu & Kan (2023) Zenodo 学术公开数据集
- 逐时风光：NASA POWER 再分析气象数据 + 各省实际装机容量独立生成
- 装机/发电量：各省发改委、电力公司 2023 年官方统计年报
- 碳市场：全国碳排放权交易市场 CEA 实时行情
- 分时电价：陕发改价格[2025]1034 号 (陕西省发改委原文)

详见 `数据来源说明.pdf` 和前端 `🔍 数据溯源与验证` 页面。

## 许可证

MIT License

---

*更新日期：2026-07-29*
