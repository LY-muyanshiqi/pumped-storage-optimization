# 碳资产估值 + 企业ESG + 决策建议升级 — 设计规格

**日期**: 2026-07-19
**状态**: 待审核
**原则**: 仅增量，不改动现有页面和功能

---

## 一、碳资产估值指标卡片

### 1.1 概述

在全局 KPI 条和 CCER 碳交易核算页顶部增加"碳资产估值"指标，将碳减排量按市场碳价折算为经济收益，让操作者直观看到减排的经济价值。

### 1.2 公式

```
预估碳收益（万元）= 碳减排量（万吨）× 碳价（元/吨）÷ 10
```

等价于：碳减排量(万t) × 碳价(元/t) / 10 → 万元

### 1.3 碳价取值

- 默认值：`config.CCER_PARAMS['ccer_price_base']` = 90 元/吨（全国碳市场 CEA 基准价）
- 侧边栏覆盖：新增滑块 `carbon_price`，范围 30-200，步长 5，默认 90
- `st.session_state['carbon_price']` 全局生效，CCER 页面也可读取

### 1.4 展示位置

| 位置 | 说明 |
|------|------|
| 全局 KPI 条 | 第5个指标卡片，样式金色调 `#ffcc00`，位于现有4个卡片之后 |
| CCER 碳交易核算页 | "核算结果总览"区域增加第6个指标卡片 |

### 1.5 实现

- `app.py`：`kpi_col5` 追加全局卡片
- `charts.py`：无需修改，复用 `create_metric_card()` 传金色 color
- `ccer_page.py`：`c6` 列追加碳资产估值卡片
- `config.py`：无需修改，复用已有 `ccer_price_base`

### 1.6 计算链路

```
derived['carbon']['carbon_change']  (万吨, 已由 data_loader.calculate_carbon_reduction 算出)
    × st.session_state.get('carbon_price', config.CCER_PARAMS['ccer_price_base'])
    / 10
    → 预估碳收益（万元）
```

备选：在 CCER 页面使用园区场景的 `r['step3_reduction']['annual_wan']`（万tCO2）替代全局碳减排量。

---

## 二、"荷测"企业 ESG 报告模块

### 2.1 概述

新增 `enterprise_esg.py` 模块 + 新增导航分组"🏭 荷测企业"，面向入驻园区企业的 ESG 报告生成工具。核心逻辑：取企业用电曲线 → 计算碳排放（有/无抽蓄对比）→ 生成 ESG 报告（含 CBAM 合规评估）。

### 2.2 新增文件

| 文件 | 说明 |
|------|------|
| `前端封装/frontend/enterprise_esg.py` | ESG 模块全部逻辑（计算 + 渲染） |

### 2.3 修改文件

| 文件 | 修改内容 |
|------|------|
| `app.py` | 添加 `import enterprise_esg`；`PAGE_GROUPS` 新增分组；页面路由添加两个新页面；全局 KPI 条增加第5个卡片；侧边栏增加碳价滑块 |
| `config.py` | `PAGE_GROUPS` 新增 `"🏭 荷测企业": ["🏭 企业ESG报告", "📋 CBAM合规评估"]` |

### 2.4 页面结构

页面1：**🏭 企业ESG报告**（主页面）
- 企业配置面板（侧边栏）
  - 企业名称输入框
  - 行业类型下拉：煤化工 / 钢铁 / 水泥 / 电解铝 / 其他
  - 用电规模滑块（0.01-0.1，默认0.05，表示占园区负荷的比例）
  - 用电曲线来源：模拟数据 / CSV上传（预留，灰色不可用，悬浮提示"即将支持"）
- 企业碳排放概览（4个指标卡片）
  - 年用电量（万kWh）
  - 碳排放基线（无抽蓄，tCO2）
  - 碳减排量（有抽蓄优化后，tCO2）
  - 碳减排率（%）
- 碳排放对比图（无抽蓄 vs 有抽蓄，月度柱状图）
- 碳足迹热力图（月度 × 小时，365×24）
- ESG 综合评分雷达图
- "📥 导出ESG报告 (HTML)" 按钮

页面2：**📋 CBAM合规评估**
- CBAM 政策背景说明（欧盟法规 2023/956 (CBAM) 原文要点摘要）
- CBAM 间接排放计算
  - 公式：间接排放 = 用电量 × 电网排放因子
  - 中方电网排放因子：引用生态环境部最新值 0.5703 tCO2/MWh（2024年度）
  - 对照表：有/无抽蓄优化
- 合规性评估结论
  - 定性：使用本系统后碳排放降低 XX%，有助于满足 CBAM 申报要求
  - 定量：CBAM 证书成本节省估算
- CBAM 政策解读附注（定性论述段落）

### 2.5 企业碳排放计算逻辑

```python
# 伪代码
load_ratio = st.session_state.get('enterprise_ratio', 0.05)
enterprise_load = data['fh'] * load_ratio  # (365, 24) 企业用电曲线 MW

# 碳排放基线（无抽蓄场景）
N_baseline = data['hydro'] + data['wind'] + data['solar']  # 新能源
# 企业用电由电网供给，电网排放因子折算
baseline_emission = enterprise_load.sum() * grid_emission_factor / 10000  # 万tCO2

# 优化后（有抽蓄，按碳减排比例外推）
reduction_ratio = derived['carbon']['carbon_change'] / baseline_total_emission
optimized_emission = baseline_emission * (1 - reduction_ratio)
```

### 2.6 ESG 报告 HTML 导出

复用 `report.py` 的模式，生成独立 HTML 文件，包含：
- 企业信息抬头
- 碳排放指标表
- 月度趋势图（静态 PNG base64 嵌入）
- CBAM 合规评估章节
- 生成时间戳

### 2.7 CSV 上传预留接口

- UI：在侧边栏"用电曲线来源"处放一个灰色 disabled 的上传按钮 + tooltip
- 代码：`enterprise_esg.py` 中预留 `load_enterprise_csv(uploaded_file) -> np.ndarray` 函数桩

---

## 三、决策建议升级（规则引擎 + 话术模板）

### 3.1 概述

增强 `v2_features/analysis.py` 的 `generate_decision_recommendations()` 函数，从"简单 if-else"升级为"Pareto特征值提取 + 话术模板填充"，并预留 LLM 接入点。

### 3.2 新增/修改

| 文件 | 修改内容 |
|------|------|
| `v2_features/analysis.py` | 新增 Pareto 特征提取函数；增强 `generate_decision_recommendations()` |
| `config.py` | 新增 `LLM_ENABLED = False` 开关 |

### 3.3 Pareto 特征值提取器

```python
def extract_pareto_features(z_gain: np.ndarray) -> dict:
    """
    从 Pareto 解集 (N, 2) 中提取特征值：
    - knee_point: 拐点（曲率最大处，经济-减排最优平衡）
    - utopia_point: 理想点（两目标各自取最优）
    - nadir_point: 最劣点
    - mean_point: 均值点
    - best_f1: 目标1最优（最小火电调峰）
    - best_f2: 目标2最优（最小碳排放）
    - compromise: 距理想点最近（TOPSIS）
    """
```

### 3.4 话术模板库

预设按场景分类的专业文案模板，关键词用 `{}` 占位：

| 场景 | 触发条件 | 话术方向 |
|------|------|------|
| 拐点推荐 | knee_point 存在 | "当前 Pareto 前沿拐点位于碳减排 **{knee_carbon}** 万t处...建议经济-减排最优平衡点" |
| 清洁优先 | best_f2 偏离当前 | "若追求最大化减碳，建议将运行点向目标2最优解靠拢..." |
| 经济优先 | best_f1 偏离当前 | "若侧重降低火电调峰成本，建议参考目标1最优解..." |
| 峰谷套利 | 分时电价配置 | "基于陕发改价格[2025]1034号峰谷价差{ratio}倍，抽蓄午间抽水+晚峰发电..." |
| 碳价策略 | 碳价变动 | "当前碳价{price}元/t，{direction}趋势下建议{suggestion}..." （需从 config 获取碳价） |

每句话术中插入从数据中提取的具体数值。

### 3.5 LLM 接入点

- `config.py`：`LLM_ENABLED = False`（默认关闭）
- `analysis.py`：`generate_llm_recommendation(features, templates) -> list` 函数桩
- `app.py` 中 `show_analysis()` 不感知变化，仅在 analysis 模块内部判断 `LLM_ENABLED` 走不同分支

### 3.6 现有建议不变

保留现有的4条建议逻辑（利用率/消纳/碳减排/峰谷差），在此基础上新增 Pareto 特征值相关建议，总建议数从4条扩展到7-8条。

---

## 四、变更清单汇总

| 文件 | 操作 | 说明 |
|------|------|------|
| `app.py` | 修改 | 全局KPI增加第5卡片；侧边栏增加碳价滑块；PAGE_GROUPS增加"荷测企业"分组；路由增加2个页面 |
| `config.py` | 修改 | PAGE_GROUPS 新增分组；LLM_ENABLED 开关 |
| `charts.py` | 不改 | 复用 create_metric_card |
| `data_loader.py` | 不改 | 复用现有计算 |
| `ccer_page.py` | 修改 | "核算结果总览"增加碳资产估值卡片 |
| `v2_features/analysis.py` | 修改 | 新增 Pareto 特征提取；增强决策建议；LLM 桩 |
| `enterprise_esg.py` | **新建** | ESG 模块全部逻辑 |
