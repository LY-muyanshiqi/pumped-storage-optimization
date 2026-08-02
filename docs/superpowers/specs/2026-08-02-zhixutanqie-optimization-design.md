# 智蓄探碳项目深度优化 — 技术设计文档

**日期**：2026-08-02 · **版本**：v1.0 · **状态**：待审阅

---

## 1. 优化范围总览

| 模块 | 当前问题 | 优化目标 |
|------|---------|---------|
| 前端架构 | app.py 2392行单文件，17个页面函数堆砌 | 拆分为 pages/ + components/ + services/ |
| 页面去重 | "系统总览"与"综合分析报告"内容高度重叠 | 合并为 1 个页面，保留 17 个独立页面 |
| v2_features | visualization.py (840行) + analysis.py (689行) 独立模块 | 拆入 pages/ 对应页面 |
| 碳排放模型 | 前端固定系数法 ≠ MATLAB 三段式模型 | 复用 compute_z_gain.py 的三段式实现，对齐 MATLAB |
| 数据路径 | 前端目录有 .txt/.npy 副本（与算法目录重复） | 前端 data/ 子目录集中存放，算法目录保持不动 |
| 甘青宁负荷零值 | 甘肃 2677/8760 零值小时（7天全零），青海 4208/8760（21天全零） | 从 Wu & Kan (2023) 原始数据集重新提取 |
| 陕西水电恒值 | 全年 1600MW 无变化 | 加季节性波动模型 |
| 报告模块 | report.py 57行 | 保留不变 |

**不动的内容**：
- `全年抽蓄减碳效益优化计算/` 下所有 MATLAB 数据（.mat, .txt, .npy）
- NSLDE 算法核心代码（.m 文件）
- ccer_page.py、enterprise_esg.py（已有独立模块，仅路径适配）
- test_data_loader.py（暂不修改）
- config.py、styles.py、charts.py（仅路径适配）

---

## 2. 前端架构

### 2.1 目标结构

```
前端封装/frontend/
├── app.py                    ← ~250行，路由 + 初始化 + 会话状态
├── pages/                    ← 页面渲染函数（每个文件一个 render()）
│   ├── __init__.py
│   ├── home.py                    ← show_home_page() 原样迁移
│   ├── overview.py                ← 系统总览 + 综合分析报告 合并
│   ├── renewable.py               ← 新能源分析
│   ├── pumped_storage.py          ← 抽水蓄能调度
│   ├── thermal_carbon.py          ← 火电调峰与碳减排
│   ├── pareto.py                  ← Pareto前沿分析
│   ├── province_compare.py        ← 四省对比
│   ├── typical_day.py             ← 典型日调度对比
│   ├── benchmark.py               ← 算法Benchmark
│   ├── visualization.py           ← 高级可视化（从v2_features移入）
│   ├── analysis.py                ← 高级分析（从v2_features移入）
│   ├── ab_compare.py              ← A/B参数对比
│   ├── params.py                  ← 参数调整
│   ├── formulas.py                ← 计算公式详解
│   ├── data_browser.py            ← 原始数据浏览
│   ├── methodology.py             ← 数据来源与方法论
│   └── data_traceability.py       ← 数据溯源与验证
├── components/                ← 可复用UI组件
│   ├── __init__.py
│   ├── metric_card.py
│   ├── chart_wrapper.py
│   └── province_selector.py
├── services/                  ← 业务逻辑层
│   ├── __init__.py
│   ├── carbon_model.py             ← 三段式碳排放模型（对齐MATLAB）
│   └── data_loader.py              ← 数据加载（路径改为 data/）
├── data/                      ← 数据文件（从算法目录复制，gitignore）
├── static/images/             ← 静态图片
├── config.py, styles.py, charts.py, report.py  ← 保持不变
├── ccer_page.py, enterprise_esg.py              ← 保持不变（路径适配）
└── requirements.txt
```

### 2.2 页面迁移映射

| 原位置 (app.py 函数/路由) | 新位置 | 行数估算 |
|---|---|---|
| `show_home_page()` | `pages/home.py` | ~130 |
| 系统总览 (L1741-1795) + 综合分析报告 (L2209-2329) | `pages/overview.py` | ~250 |
| 新能源分析 (L2115-2149) | `pages/renewable.py` | ~50 |
| `show_pumped_storage_v2()` | `pages/pumped_storage.py` | ~45 |
| 火电调峰与碳减排 (L2154-2203) | `pages/thermal_carbon.py` | ~60 |
| `show_pareto_v2()` | `pages/pareto.py` | ~55 |
| `show_province_comparison()` | `pages/province_compare.py` | ~150 |
| `show_typical_day()` | `pages/typical_day.py` | ~100 |
| `show_benchmark()` | `pages/benchmark.py` | ~160 |
| `show_visualization()` | `pages/visualization.py` | ~60 + v2_features/visualization.py 内容 |
| `show_analysis()` | `pages/analysis.py` | ~180 + v2_features/analysis.py 内容 |
| `show_ab_comparison()` | `pages/ab_compare.py` | ~125 |
| `show_parameter_adjustment()` | `pages/params.py` | ~125 |
| 计算公式详解 (L1801-2113) | `pages/formulas.py` | ~315 |
| `show_data_browser()` | `pages/data_browser.py` | ~60 |
| `show_methodology()` | `pages/methodology.py` | ~155 |
| `show_data_traceability()` | `pages/data_traceability.py` | ~145 |

### 2.3 页面导航（合并后 17 页）

```
🏠 项目首页                          → pages/home.py
📊 系统总览与综合分析报告              → pages/overview.py          (合并)
🌿 新能源分析                         → pages/renewable.py
💧 抽水蓄能调度                       → pages/pumped_storage.py
🔥 火电调峰与碳减排                    → pages/thermal_carbon.py
🎯 Pareto前沿分析                     → pages/pareto.py
📊 四省对比                          → pages/province_compare.py
📅 典型日调度对比                     → pages/typical_day.py
🏆 算法Benchmark                     → pages/benchmark.py
🎨 高级可视化                         → pages/visualization.py
🧠 高级分析                          → pages/analysis.py
🔬 A/B参数对比                       → pages/ab_compare.py
⚙️ 参数调整                          → pages/params.py
📐 计算公式详解                       → pages/formulas.py
🗃️ 原始数据浏览                       → pages/data_browser.py
📋 数据来源与方法论                    → pages/methodology.py
🔍 数据溯源与验证                     → pages/data_traceability.py
```

CCER 碳交易核算、园区场景应用、企业ESG报告、CBAM合规评估（ccer_page + enterprise_esg）保持独立模块，路由不变。

### 2.4 app.py 简化后的结构

```python
# 1. 全局初始化（侧边栏、省份选择、数据加载、会话状态）
# 2. 页面路由字典 PAGE_ROUTES = {"🏠 项目首页": home.render, ...}
# 3. 关键指标条 + 页面分发: PAGE_ROUTES[page](data, derived)
# 4. 尾部页脚
```

### 2.5 重复功能去重

| 重复项 | 处理方式 |
|--------|---------|
| 系统总览 vs 综合分析报告 | 合并为 overview.py，保留：指标卡片 + 月度趋势图 + 雷达图 + 优化前后对比表 |
| 新能源分析中嵌入的 `create_energy_balance_chart` | 保留在 renewable.py 中（当日能量平衡是新能源分析子功能） |
| 高级可视化中的桑基图/能量平衡图 | 保留在 visualization.py，不做跨页面去重（用户主动选择不同功能） |
| 抽水蓄能调度中的桑基图 | 保留（调度页面需要能量流向可视化） |

---

## 3. 碳排放模型对齐

### 3.1 现状差异

| 位置 | 计算方式 | 公式 |
|------|---------|------|
| `data_loader.py:calculate_carbon_reduction()` | 固定系数法 | `carbon = power_change * 0.5 / 10000` |
| `compute_z_gain.py:evaluate_objective()` | 三段式分工况 | 负荷率 ≥50%/40-50%/<40% 分三段，含 Ce1+Ce2+Ce3 |
| MATLAB `evaluate_objective.m` | 三段式分工况 | 同 compute_z_gain.py |

### 3.2 对齐方案

复用 `compute_z_gain.py` 中的 `evaluate_objective()` 逻辑，抽取为 `services/carbon_model.py`：

```python
# services/carbon_model.py
def compute_three_stage_carbon(Nt, Zt_f, THmax, Nt_b):
    """
    三段式火电碳排放模型，与 MATLAB evaluate_objective.m 完全一致
    返回: (f1=调峰容量, f2=碳排放量) 逐日计算
    """
```

`data_loader.py` 中的 `calculate_carbon_reduction()` 改为调用 `carbon_model.py`：

```python
def calculate_carbon_reduction(data):
    from services.carbon_model import compute_three_stage_carbon
    # 逐日调用三段式模型
    # 返回格式与现有兼容
```

**关键物理常数从 compute_z_gain.py 复制**（OF=0.99, Cc=0.7, 煤耗分档 300/330/370 g/kWh 等）。

---

## 4. 数据治理

### 4.1 数据文件迁移（前端 data/ 目录）

从 `全年抽蓄减碳效益优化计算/` 复制到 `前端封装/frontend/data/`：

```
data/
├── FH.txt              ← 复制自 全年.../FH.txt
├── hydro.txt           ← 复制自 全年.../hydro.txt
├── wind.txt            ← 复制自 全年.../wind.txt
├── solar.txt           ← 复制自 全年.../solar.txt
├── shaanxi_solution.npy
├── shaanxi_z_gain.npy
├── gansu_fh.txt        ← 复制自 全年.../gansu_fh.txt
├── ...（甘青宁全套 4×7 + 榆林 1×7 个文件）
```

- 删除前端目录中旧的 .txt/.npy 文件（它们是手动复制品）
- `data/` 加入 `.gitignore`
- `data_loader.py` 路径从 `_LOCAL_DIR` 改为 `_LOCAL_DIR/data`

### 4.2 甘青宁负荷零值修复

1. 从 Wu & Kan (2023) Zenodo (doi: 10.5281/zenodo.8322210) 重新下载原始 CSV
2. 提取甘青宁三省 8760 小时负荷数据，与原文件逐时对比
3. 若原始数据中零值为真实特性（如某些省份数据不完整），标注并记录
4. 修复后与 NSLDE solution 结果对比，判断是否需要重跑优化

### 4.3 陕西水电季节性模型

```python
def apply_seasonal_hydro(base_mw=1600):
    """
    添加季节性波动：
    - 夏季丰水期 (6-9月)：+15% → ~1840MW
    - 冬季枯水期 (12-2月)：-15% → ~1360MW
    - 过渡期 (3-5, 10-11月)：±5% 随机
    """
```

---

## 5. 实施顺序

| 阶段 | 内容 | 依赖 |
|------|------|------|
| **Phase 1** | 前端架构重构：拆文件，建立 pages/components/services 结构 | 无 |
| **Phase 2** | 碳排放模型对齐：carbon_model.py + data_loader.py 改造 | Phase 1 |
| **Phase 3** | 数据治理：建立 data/ 目录，删除旧副本，修复负荷零值，水电季节性 | Phase 2 |
| **Phase 4** | 功能验证：启动 Streamlit，逐页测试，对比优化前后数据一致性 | Phase 3 |

---

## 6. 风险与回退

- **MATLAB 原始数据安全**：只复制不移动，`全年抽蓄减碳效益优化计算/` 目录完全不动
- **碳排放数据变化**：三段式模型替换固定系数后，前端展示的碳减排数字会变化——需在变更日志中说明
- **功能回退**：重构过程每个 phase 可独立验证，出问题只回退当前 phase

---

*待用户审阅确认后进入实现阶段*
