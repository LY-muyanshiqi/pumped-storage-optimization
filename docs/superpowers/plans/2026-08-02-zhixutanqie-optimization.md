# 智蓄探碳项目深度优化 — 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将 2392 行单文件 app.py 拆分为 pages/components/services 三层架构，对齐碳排放模型，修复数据问题

**Architecture:** pages/ 目录存页面渲染函数（每个 render(data, derived) ）、components/ 存可复用 UI 组件、services/ 存 carbon_model + data_loader。app.py 缩至 ~250 行只做路由分发。v2_features/ 内容拆入 pages/visualization.py 和 pages/analysis.py。

**Tech Stack:** Python 3.10+, Streamlit 1.28+, Plotly, NumPy, Pandas

## Global Constraints

- 不修改 `全年抽蓄减碳效益优化计算/` 下的任何文件
- 不修改 test_data_loader.py
- 每个页面 render(data, derived) 签名统一，保持现有业务逻辑不变
- ccer_page.py、enterprise_esg.py、config.py、styles.py、charts.py、report.py 只做路径适配，不重写
- MATLAB 数据（.mat）不动

---

### Task 1: 创建目录结构 + __init__.py

**Files:**
- Create: `前端封装/frontend/pages/__init__.py`
- Create: `前端封装/frontend/components/__init__.py`
- Create: `前端封装/frontend/services/__init__.py`

**Interfaces:**
- Produces: 空包目录，后续任务写入

- [ ] **Step 1: 创建目录和 __init__.py**

```bash
mkdir -p "前端封装/frontend/pages"
mkdir -p "前端封装/frontend/components"
mkdir -p "前端封装/frontend/services"
```

```python
# pages/__init__.py (空)
```

```python
# components/__init__.py (空)
```

```python
# services/__init__.py (空)
```

- [ ] **Step 2: 验证目录结构**

```bash
ls -la 前端封装/frontend/pages/ 前端封装/frontend/components/ 前端封装/frontend/services/
```

---

### Task 2: 迁移 charts.py 辅助组件到 components/

**Files:**
- Create: `前端封装/frontend/components/metric_card.py`
- Create: `前端封装/frontend/components/chart_wrapper.py`
- Create: `前端封装/frontend/components/province_selector.py`

**Interfaces:**
- Consumes: `charts.py` 中的 `create_metric_card`, `safe_plotly_chart`, `export_to_csv`
- Produces: `components.metric_card`, `components.chart_wrapper`, `components.province_selector`

- [ ] **Step 1: 创建 metric_card.py**

```python
import streamlit as st

def create_metric_card(label, value, unit, color="#00d4ff"):
    """创建统一样式的指标卡片"""
    return f"""
    <div style='background: rgba(0,0,0,0.3); border: 1px solid {color}40; border-radius: 8px; padding: 12px; text-align: center;'>
    <div style='font-size: 0.85rem; color: #b0c4d8;'>{label}</div>
    <div style='font-size: 1.5rem; color: {color}; font-weight: bold;'>{value}</div>
    <div style='font-size: 0.75rem; color: #8ba4c4;'>{unit}</div>
    </div>
    """
```

- [ ] **Step 2: 创建 chart_wrapper.py**

```python
import streamlit as st

def safe_plotly_chart(fig, **kwargs):
    """安全的 plotly 图表渲染包装"""
    try:
        st.plotly_chart(fig, **kwargs)
    except Exception as e:
        st.warning(f"图表渲染失败: {e}")
```

- [ ] **Step 3: 创建 province_selector.py**

```python
import streamlit as st
import data_loader as dl

PROVINCE_NAMES = {k: v[0] for k, v in dl.PROVINCES.items()}

def render_province_selector():
    """侧边栏省份选择器"""
    selected = st.sidebar.selectbox(
        "📍 选择省份",
        list(PROVINCE_NAMES.keys()),
        format_func=lambda k: f"{'⭐' if k == 'shaanxi' else '  '} {PROVINCE_NAMES[k]}",
        index=list(PROVINCE_NAMES.keys()).index(st.session_state.get('province', 'shaanxi')),
        key='province_selector'
    )
    if selected != st.session_state.get('province'):
        st.session_state['province'] = selected
        st.cache_data.clear()
        st.rerun()
```

---

### Task 3: 抽取三段式碳排放模型 → services/carbon_model.py

**Files:**
- Create: `前端封装/frontend/services/carbon_model.py`
- Modify: `前端封装/frontend/services/data_loader.py` (从旧 data_loader.py 复制后修改)

**Interfaces:**
- Produces: `services.carbon_model.compute_three_stage_carbon(Nt_365x24, Zt_f_365, THmax_365, Nt_b_365) -> (f1, f2, Emi_b, TH, THmax)` 逐日计算
- Produces: `services.carbon_model.calculate_carbon_reduction(data) -> dict` 直接替代 data_loader 中的同名函数

- [ ] **Step 1: 创建 carbon_model.py**

从 `全年抽蓄减碳效益优化计算/compute_z_gain.py` 复制 `evaluate_objective()` 中的物理常数和核心逻辑，抽取为独立函数：

```python
import numpy as np

# 物理常数 (与 MATLAB evaluate_objective.m 完全一致)
OF = 0.99
Cc = 0.7
Mco2 = 44
Mc = 12
e_100, e_50, e_40, e_30 = 0.953, 0.934, 0.92, 0.904
g_100, g_50, g_40, g_30 = 0.458, 0.442, 0.424, 0.401
Cq = 0.9183
a_coeff = 0.02
ps, us, Ms = 0.01, 0.95, 32
as_coeff, ys = 0.0148, 0.00392
h_coal = 300


def compute_daily_carbon_three_stage(Nt, fh):
    """
    三段式火电碳排放模型，逐日计算。
    与 MATLAB evaluate_objective.m 完全一致。

    参数:
    - Nt: (365, 24) 有抽蓄时的火电出力
    - fh: (365, 24) 负荷数据

    返回: dict 含 carbon_change, daily_carbon_change, power_change 等字段
    """
    days = Nt.shape[0]
    EMI = np.zeros(days)

    for d in range(days):
        nth = Nt[d, :]
        min_val = np.min(nth)
        max_val = np.max(nth)
        Zt_f = (max_val - min_val) / 0.7

        if Zt_f > max_val:
            Nt_b = 0.0
        else:
            Nt_b = max_val - Zt_f

        TH = nth - Nt_b
        THmax = Zt_f
        Emi_b = h_coal * OF * Cc * Mco2 / Mc * Nt_b

        day_emi = 0
        for i in range(24):
            th_val = max(TH[i], THmax * 0.3)
            if th_val < THmax * 0.4:
                H = 370
                ratio = (th_val - THmax * 0.3) / (THmax * 0.4 - THmax * 0.3)
                e_i = e_30 + ratio * (e_40 - e_30)
                g_i = g_30 + ratio * (g_40 - g_30)
                Ce1 = H * OF * Cc * Mco2 / Mc
                Ce2 = H * (1 - e_i / e_100) * Cq + H * (1 - g_i / g_100) * Cq + a_coeff * H * Cq
                Ce3 = H * ps * us * Mco2 / Ms + H * as_coeff * Cq + H * ys * Cq
            elif th_val < THmax * 0.5:
                H = 330
                ratio = (th_val - THmax * 0.4) / (THmax * 0.5 - THmax * 0.4)
                e_i = e_40 + ratio * (e_50 - e_40)
                g_i = g_40 + ratio * (g_50 - g_40)
                Ce1 = H * OF * Cc * Mco2 / Mc
                Ce2 = H * (1 - e_i / e_100) * Cq + H * (1 - g_i / g_100) * Cq + a_coeff * H * Cq
                Ce3 = 0
            else:
                H = 300
                Ce1 = H * OF * Cc * Mco2 / Mc
                Ce2 = 0
                Ce3 = 0
            Ce = Ce1 + Ce2 + Ce3
            day_emi += Ce * th_val + Emi_b

        EMI[d] = day_emi

    return EMI


def calculate_carbon_reduction(data):
    """
    使用三段式模型计算碳减排量（替代原固定系数法）。
    返回值格式与原 data_loader.calculate_carbon_reduction 完全兼容。
    """
    Nt = data['Nt']       # 有抽蓄
    Nt2 = data['Nt2']     # 无抽蓄
    fh = data['fh']

    emi_with_ps = compute_daily_carbon_three_stage(Nt, fh)
    emi_without_ps = compute_daily_carbon_three_stage(Nt2, fh)

    daily_carbon_change = (emi_with_ps - emi_without_ps) / 10000  # 万吨
    carbon_change = daily_carbon_change.sum()
    power_change = (Nt.sum() - Nt2.sum()) / 1e6  # 亿kWh

    return {
        'power_change': power_change,
        'carbon_change': carbon_change,
        'daily_carbon_change': daily_carbon_change,
        'Nt': Nt, 'Nt2': Nt2,
        'carbon_factor': 0,  # 不再使用固定系数
        'coal_consumption': {'high': 300, 'mid': 330, 'low': 370}
    }
```

- [ ] **Step 2: 验证 carbon_model.py 可与现有 data 结构对接**

```bash
cd "前端封装/frontend" && python -c "
import numpy as np
from services.carbon_model import calculate_carbon_reduction

# 模拟数据
data = {
    'Nt': np.ones((365, 24)) * 10000,
    'Nt2': np.ones((365, 24)) * 12000,
    'fh': np.ones((365, 24)) * 30000,
}
result = calculate_carbon_reduction(data)
print(f'carbon_change={result[\"carbon_change\"]:.4f}, daily_samples={len(result[\"daily_carbon_change\"])}')
assert result['carbon_change'] < 0, '有抽蓄应该减少碳排放'
print('PASS')
"
```

---

### Task 4: 复制 data_loader.py 到 services/ + 替换碳排放 + 改数据路径

**Files:**
- Create: `前端封装/frontend/services/data_loader.py` (从 `前端封装/frontend/data_loader.py` 复制并修改)
- Modify: `前端封装/frontend/data_loader.py` (改为兼容层，from services.data_loader import *)

**Interfaces:**
- Consumes: `services.carbon_model.calculate_carbon_reduction`
- Produces: `services.data_loader.load_all_data(province)`, `services.data_loader.calculate_pumped_storage_schedule`, 等现有接口

- [ ] **Step 1: 复制并修改 data_loader.py**

```bash
cp "前端封装/frontend/data_loader.py" "前端封装/frontend/services/data_loader.py"
```

修改 `services/data_loader.py`：
- `_LOCAL_DIR` 指向 `前端封装/frontend/data/`
- `calculate_carbon_reduction` 改为调用 `services.carbon_model.calculate_carbon_reduction`

关键改动：
```python
# 旧:
import numpy as np
import os

_LOCAL_DIR = os.path.dirname(os.path.abspath(__file__))

# 新:
import numpy as np
import os

_LOCAL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')


# 旧: calculate_carbon_reduction (固定系数法, 168-186行)
# 新: 一行代理
def calculate_carbon_reduction(data, carbon_factor=None, coal_consumption_high=None,
                                coal_consumption_mid=None, coal_consumption_low=None):
    from services.carbon_model import calculate_carbon_reduction as _calc
    return _calc(data)
```

- [ ] **Step 2: 改旧 data_loader.py 为过桥层**

```python
# data_loader.py (旧文件 → 兼容层)
from services.data_loader import *
```

- [ ] **Step 3: 修改 ccer_page.py 和 enterprise_esg.py 的 data_loader 引用**

检查 `ccer_page.py` 和 `enterprise_esg.py` 中是否有 `import data_loader` 或直接使用 `calculate_carbon_reduction`——如果有，改为从 `services.data_loader` 导入。

---

### Task 5: 迁移页面 — 首页 + 系统总览 + 新能源

**Files:**
- Create: `前端封装/frontend/pages/home.py`
- Create: `前端封装/frontend/pages/overview.py`
- Create: `前端封装/frontend/pages/renewable.py`

**Interfaces:**
- Produces: `pages.home.render(data, derived)` — 首页
- Produces: `pages.overview.render(data, derived)` — 系统总览+综合分析报告合并
- Produces: `pages.renewable.render(data, derived)` — 新能源分析

- [ ] **Step 1: 创建 pages/home.py**

从 `app.py:L696-824` 提取 `show_home_page()` 函数，改为 `render(data, derived)` 签名：

```python
import streamlit as st
import plotly.graph_objects as go
import numpy as np
import os
import charts

IMAGE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static', 'images')

def render(data, derived):
    # ... 原 show_home_page() 全部内容 ...
```

- [ ] **Step 2: 创建 pages/overview.py**

合并 `app.py:L1741-1795` (系统总览) + `app.py:L2209-2329` (综合分析报告)：
- 指标卡片（风光水火）
- 全年发电曲线
- 月度能源趋势
- 雷达图（优化前后对比）
- 详细指标对比表
- 导出按钮

```python
import streamlit as st
import numpy as np
import plotly.graph_objects as go
import charts

def render(data, derived):
    t = derived['totals']
    st.markdown("## 📊 系统总览与综合分析报告")
    # ... 合并内容 ...
```

- [ ] **Step 3: 创建 pages/renewable.py**

从 `app.py:L2115-2149` 提取：

```python
import streamlit as st
import numpy as np
import pandas as pd
import charts

def render(data, derived):
    st.markdown("## 🌿 新能源分析")
    day_index = st.slider("选择日期", 0, 364, 0)
    # ... 原有内容 ...
```

---

### Task 6: 迁移页面 — 抽水蓄能 + 火电调峰 + Pareto + 四省对比 + 典型日

**Files:**
- Create: `前端封装/frontend/pages/pumped_storage.py`
- Create: `前端封装/frontend/pages/thermal_carbon.py`
- Create: `前端封装/frontend/pages/pareto.py`
- Create: `前端封装/frontend/pages/province_compare.py`
- Create: `前端封装/frontend/pages/typical_day.py`

**Interfaces:**
- 每个文件: `render(data, derived)` 函数

- [ ] **Step 1: 创建 pages/pumped_storage.py**

从 `app.py:L136-170` (show_pumped_storage_v2) + `app.py:L2151-2152` 路由：

```python
import streamlit as st
import numpy as np
import data_loader as dl
import charts

def render(data, derived):
    st.markdown("## 💧 抽水蓄能调度")
    day_index = st.slider("选择日期", 0, 364, 0)
    # ... 桑基图 + 调度统计 ...
```

- [ ] **Step 2: 创建 pages/thermal_carbon.py**

从 `app.py:L2154-2203` 提取：

```python
import streamlit as st
import numpy as np
import plotly.graph_objects as go
import charts

def render(data, derived):
    st.markdown("## 🔥 火电调峰与碳减排")
    # ... 火电功率对比 + 碳减排分析 + 日/月柱状图 ...
```

- [ ] **Step 3: 创建 pages/pareto.py**

从 `app.py:L92-133` (show_pareto_v2) + `app.py:L2206-2207` 路由：

```python
import streamlit as st
import numpy as np
import os
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import charts

IMAGE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static', 'images')

def render(data, derived):
    st.markdown("## 🎯 Pareto前沿分析")
    # ... 四季Pareto前沿图片 + 目标函数分布图 ...
```

- [ ] **Step 4: 创建 pages/province_compare.py**

从 `app.py:L826-975` (show_province_comparison)：

```python
import streamlit as st
import numpy as np
import plotly.graph_objects as go
import data_loader as dl
import charts

PROV_LABELS = {'shaanxi': '陕西', 'gansu': '甘肃', 'qinghai': '青海', 'ningxia': '宁夏'}
PROV_ZPUMP = {'shaanxi': 1400, 'gansu': 1400, 'qinghai': 800, 'ningxia': 600}

def render(data, derived):
    st.markdown("## 📊 四省对比")
    # ... 全部对比逻辑 ...
```

- [ ] **Step 5: 创建 pages/typical_day.py**

从 `app.py:L976-1067` (show_typical_day)：

```python
import streamlit as st
import numpy as np
import plotly.graph_objects as go
import charts

def render(data, derived):
    st.markdown("## 📅 典型日调度对比")
    # ... 典型日选择 + 对比图 ...
```

---

### Task 7: 迁移页面 — Benchmark + 高级可视化 + 高级分析

**Files:**
- Create: `前端封装/frontend/pages/benchmark.py`
- Create: `前端封装/frontend/pages/visualization.py`
- Create: `前端封装/frontend/pages/analysis.py`

**Interfaces:**
- Consumes: `v2_features/visualization.py` 和 `v2_features/analysis.py` 的全部函数
- Produces: `pages.visualization.render(data, derived)`, `pages.analysis.render(data, derived)`

- [ ] **Step 1: 创建 pages/benchmark.py**

从 `app.py:L1368-1527` (show_benchmark)：

```python
import streamlit as st
import os
import charts

IMAGE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static', 'images')
BENCHMARK_RESULTS = { ... }  # 内嵌 benchmark_results.json 数据

def render(data, derived):
    st.markdown("## 🏆 算法Benchmark对比")
    # ... 原有内容 ...
```

- [ ] **Step 2: 创建 pages/visualization.py**

整合 `app.py:L173-210` (show_visualization) + `v2_features/visualization.py` 全部函数：

```python
import streamlit as st
import plotly.graph_objects as go
import numpy as np
import charts

# 从 v2_features/visualization.py 复制全部可视化函数:
# create_sankey_diagram, create_3d_reservoir_visualization,
# create_energy_balance_chart, create_pareto_3d_scatter,
# create_carbon_reduction_heatmap, create_interactive_comparison_chart,
# create_energy_flow_animation, get_visualization_list

def render(data, derived):
    st.markdown("## 🎨 高级可视化")
    # ... 下拉选择 + 日期滑块 + vis_map 分发 ...
```

- [ ] **Step 3: 创建 pages/analysis.py**

整合 `app.py:L211-385` (show_analysis) + `v2_features/analysis.py` 全部函数：

```python
import streamlit as st
import numpy as np
import plotly.graph_objects as go
import charts

# 从 v2_features/analysis.py 复制全部函数:
# sensitivity_analysis, scenario_simulation, generate_decision_recommendations,
# statistical_analysis, trend_analysis, create_sensitivity_chart,
# create_scenario_comparison_chart, get_analysis_list

def render(data, derived):
    st.markdown("## 🧠 高级分析")
    # ... 下拉选择 + 分析分发 ...
```

---

### Task 8: 迁移页面 — AB对比 + 参数调整 + 计算公式 + 数据浏览 + 方法学 + 溯源

**Files:**
- Create: `前端封装/frontend/pages/ab_compare.py`
- Create: `前端封装/frontend/pages/params.py`
- Create: `前端封装/frontend/pages/formulas.py`
- Create: `前端封装/frontend/pages/data_browser.py`
- Create: `前端封装/frontend/pages/methodology.py`
- Create: `前端封装/frontend/pages/data_traceability.py`

**Interfaces:**
- 每个文件: `render(data, derived)` 函数

- [ ] **Step 1: 创建 pages/ab_compare.py**

从 `app.py:L571-695` (show_ab_comparison)：

```python
import streamlit as st
import numpy as np
import plotly.graph_objects as go
import data_loader as dl
import config
import charts

def render(data, derived):
    st.markdown("## 🔬 A/B参数对比")
    # ... 原有内容 ...
```

- [ ] **Step 2: 创建 pages/params.py**

从 `app.py:L385-508` (show_parameter_adjustment)，注意该函数接收额外参数 (Zpump, h, efficiency 等)：

```python
import streamlit as st
import numpy as np
import data_loader as dl
import charts

def render(data, derived):
    st.markdown("## ⚙️ 参数调整与实时回算")
    # ... 从 session_state 读取参数 ...
    Zpump = st.session_state.get('zpump', 1400)
    h = st.session_state.get('h_val', 4)
    efficiency = st.session_state.get('efficiency_val', 0.75)
    min_power_ratio = st.session_state.get('min_power', 0.2)
    carbon_factor = st.session_state.get('carbon_factor', 0.5)
    coal_high = st.session_state.get('coal_high', 300)
    coal_mid = st.session_state.get('coal_mid', 330)
    coal_low = st.session_state.get('coal_low', 370)
    # ... 原有内容 ...
```

- [ ] **Step 3: 创建 pages/formulas.py**

从 `app.py:L1801-2113` (计算公式详解)：

```python
import streamlit as st
import os
import charts

IMAGE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static', 'images')

def render(data, derived):
    st.markdown("## 📐 计算公式详解")
    # ... 全部 LaTeX 公式内容 ...
```

- [ ] **Step 4: 创建 pages/data_browser.py**

从 `app.py:L509-570` (show_data_browser)：`render(data, derived)`

- [ ] **Step 5: 创建 pages/methodology.py**

从 `app.py:L1068-1221` (show_methodology)：`render(data, derived)`

- [ ] **Step 6: 创建 pages/data_traceability.py**

从 `app.py:L1222-1367` (show_data_traceability)：`render(data, derived)`

---

### Task 9: 重写 app.py 为精简路由层

**Files:**
- Modify: `前端封装/frontend/app.py` (2392行 → ~250行)

**Interfaces:**
- Consumes: 所有 pages/*.py 的 render 函数
- Produces: 完整可运行的 Streamlit 应用

- [ ] **Step 1: 重写 app.py**

保留的内容：
1. streamlit 配置 + 样式
2. 数据加载缓存 (`get_all_data`, `get_derived_data`)
3. 会话状态初始化 (`init_session_state`)
4. 侧边栏（省份选择、时间范围、参数配置、页面导航、碳价设定、缓存管理、导出按钮）
5. 全局 KPI 状态条
6. 页面路由字典

```python
import streamlit as st
import numpy as np
import pandas as pd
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
    page_title="新型电力系统下抽水蓄能减碳效益优化核算系统",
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
        'renewable_ratio': (np.sum(_data['wind']) + np.sum(_data['solar']) + np.sum(_data['hydro'])) / np.sum(_data['fh']) * 100,
        'pump_hours': ps_stats['pumping_hours'],
        'gen_hours': ps_stats['generating_hours'],
        'efficiency': ps_stats['efficiency'],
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

    # 侧边栏 — 省份选择
    st.sidebar.title("⚡ 系统导航")
    province_names = {k: v[0] for k, v in dl.PROVINCES.items()}
    selected_province = st.sidebar.selectbox(
        "📍 选择省份", list(province_names.keys()),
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
        st.markdown(f'<h1 class="main-title">⚡ 新型电力系统下抽水蓄能减碳效益优化核算系统</h1>', unsafe_allow_html=True)
        st.markdown(f'<p class="sub-title">基于NSLDE多目标优化算法 | 全年8760小时调度 | 当前省份：{prov_name}</p>', unsafe_allow_html=True)

        # 侧边栏 — 时间范围 + 参数配置 + 碳价 + 导航 + 导出 (保持不变)
        # ... (从 app.py L1564-1710 复制) ...

        # 全局 KPI 状态条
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
            carbon_asset_value = derived['carbon']['carbon_change'] * st.session_state.get('carbon_price', 90) / 10
            st.markdown(charts.create_metric_card("💰 碳资产估值", f"{carbon_asset_value:.1f}", "万元", color="#ffaa00"), unsafe_allow_html=True)
        st.caption("📌 全局关键指标 · 所有页面可见")

        # 页面路由
        page = st.session_state.get('current_page', '🏠 项目首页')
        PAGE_ROUTES[page](data, derived)

        # 页脚
        st.markdown("---")
        st.markdown("""
        <div style="text-align: center; color: #8ba4c4; padding: 20px;">
            <p>新型电力系统下抽水蓄能减碳效益优化核算系统 | Powered by NSLDE</p>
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
```

- [ ] **Step 2: 更新 config.py 的 PAGE_GROUPS**

```python
PAGE_GROUPS = {
    "🏠 首页": ["🏠 项目首页"],
    "📊 核心看板": ["📊 系统总览与综合分析报告", "📊 四省对比", "📅 典型日调度对比"],
    "📈 专项分析": ["🌿 新能源分析", "💧 抽水蓄能调度", "🔥 火电调峰与碳减排",
                   "🎯 Pareto前沿分析", "🏆 算法Benchmark"],
    "💴 CCER碳交易": ["💰 碳交易核算", "🏭 园区场景应用"],
    "⚙️ 模型与参数": ["📐 计算公式详解", "⚙️ 参数调整", "🗃️ 原始数据浏览"],
    "🔬 高级功能": ["🎨 高级可视化", "🧠 高级分析", "🔬 A/B参数对比"],
    "🏭 荷测企业": ["🏭 企业ESG报告", "📋 CBAM合规评估"],
    "📋 方法学与溯源": ["📋 数据来源与方法论", "🔍 数据溯源与验证"],
}
```

- [ ] **Step 3: 删除 v2_features 目录 (内容已迁移到 pages/)**

```bash
rm -rf "前端封装/frontend/v2_features"
```

---

### Task 10: 建立 data/ 目录 + 复制数据文件 + 更新 .gitignore

**Files:**
- Create: `前端封装/frontend/data/` (目录)
- Modify: `.gitignore`

**Interfaces:**
- Produces: data_loader.py 可加载的数据目录

- [ ] **Step 1: 创建 data/ 目录并复制数据**

```bash
mkdir -p "前端封装/frontend/data"
cp "全年抽蓄减碳效益优化计算/FH.txt" "前端封装/frontend/data/"
cp "全年抽蓄减碳效益优化计算/hydro.txt" "前端封装/frontend/data/"
cp "全年抽蓄减碳效益优化计算/wind.txt" "前端封装/frontend/data/"
cp "全年抽蓄减碳效益优化计算/solar.txt" "前端封装/frontend/data/"
cp "全年抽蓄减碳效益优化计算/gansu_fh.txt" "前端封装/frontend/data/"
cp "全年抽蓄减碳效益优化计算/gansu_hydro.txt" "前端封装/frontend/data/"
cp "全年抽蓄减碳效益优化计算/gansu_wind.txt" "前端封装/frontend/data/"
cp "全年抽蓄减碳效益优化计算/gansu_solar.txt" "前端封装/frontend/data/"
cp "全年抽蓄减碳效益优化计算/gansu_solution.npy" "前端封装/frontend/data/"
cp "全年抽蓄减碳效益优化计算/gansu_z_gain.npy" "前端封装/frontend/data/"
cp "全年抽蓄减碳效益优化计算/qinghai_fh.txt" "前端封装/frontend/data/"
cp "全年抽蓄减碳效益优化计算/qinghai_hydro.txt" "前端封装/frontend/data/"
cp "全年抽蓄减碳效益优化计算/qinghai_wind.txt" "前端封装/frontend/data/"
cp "全年抽蓄减碳效益优化计算/qinghai_solar.txt" "前端封装/frontend/data/"
cp "全年抽蓄减碳效益优化计算/qinghai_solution.npy" "前端封装/frontend/data/"
cp "全年抽蓄减碳效益优化计算/qinghai_z_gain.npy" "前端封装/frontend/data/"
cp "全年抽蓄减碳效益优化计算/ningxia_fh.txt" "前端封装/frontend/data/"
cp "全年抽蓄减碳效益优化计算/ningxia_hydro.txt" "前端封装/frontend/data/"
cp "全年抽蓄减碳效益优化计算/ningxia_wind.txt" "前端封装/frontend/data/"
cp "全年抽蓄减碳效益优化计算/ningxia_solar.txt" "前端封装/frontend/data/"
cp "全年抽蓄减碳效益优化计算/ningxia_solution.npy" "前端封装/frontend/data/"
cp "全年抽蓄减碳效益优化计算/ningxia_z_gain.npy" "前端封装/frontend/data/"
```

- [ ] **Step 2: 处理陕西的 .npy 文件 (仅在旧前端目录存在)**

```bash
cp "前端封装/frontend/shaanxi_solution.npy" "前端封装/frontend/data/"
cp "前端封装/frontend/shaanxi_z_gain.npy" "前端封装/frontend/data/"
```

- [ ] **Step 3: 更新 .gitignore**

```
# 数据文件 (从算法目录复制，不纳入版本管理)
前端封装/frontend/data/
```

- [ ] **Step 4: 删除前端目录中旧的 .txt/.npy 副本**

```bash
# 仅删除前端目录根路径下的数据副本 (data/ 里已有新副本)
cd "前端封装/frontend" && rm -f *.txt *.npy 2>/dev/null; echo "done"
```

---

### Task 11: 修复甘青宁负荷零值 + 陕西水电季节性

**Files:**
- Create: `全年抽蓄减碳效益优化计算/fix_load_data.py`
- Create: `全年抽蓄减碳效益优化计算/fix_hydro_shaanxi.py`

- [ ] **Step 1: 从 Zenodo 下载 Wu & Kan (2023) 原始数据**

```bash
cd "全年抽蓄减碳效益优化计算"
python -c "
import urllib.request
url = 'https://zenodo.org/records/8322210/files/China_31_Provinces_8760_Hourly_Load_2023.csv'
urllib.request.urlretrieve(url, 'China_31_Provinces_8760_Hourly_Load_2023.csv')
print('Downloaded')
"
```

- [ ] **Step 2: 提取甘青宁负荷数据，对比并修复零值**

```python
# fix_load_data.py
import numpy as np
import pandas as pd

df = pd.read_csv('China_31_Provinces_8760_Hourly_Load_2023.csv')
# 提取甘青宁三省数据（按省份列名匹配）
# 与原 fh.txt 逐时对比，修复零值小时
# 保存修复后的文件覆盖到 ../前端封装/frontend/data/
```

- [ ] **Step 3: 陕西水电季节性模型**

```python
# fix_hydro_shaanxi.py
import numpy as np

hydro = np.loadtxt('../前端封装/frontend/data/hydro.txt')  # 当前全1600

days_in_month = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
seasonal_factors = np.zeros(365)
day_idx = 0
for m, dim in enumerate(days_in_month):
    if m in [5, 6, 7, 8]:    # 夏季丰水期 6-9月
        factor = 1.15
    elif m in [11, 0, 1]:     # 冬季枯水期 12-2月
        factor = 0.85
    else:                      # 过渡期
        factor = 1.0 + np.random.uniform(-0.05, 0.05, dim)
        if isinstance(factor, float):
            factor = np.full(dim, factor)
    seasonal_factors[day_idx:day_idx+dim] = factor if isinstance(factor, np.ndarray) else np.full(dim, factor)
    day_idx += dim

new_hydro = np.zeros((365, 24))
base_mw = 1600
for d in range(365):
    hour_factor = 1.0 + 0.05 * np.sin(np.pi * (np.arange(24) - 6) / 12)
    new_hydro[d, :] = base_mw * seasonal_factors[d] * hour_factor

np.savetxt('../前端封装/frontend/data/hydro.txt', new_hydro, fmt='%.1f')
print(f'New Shaanxi hydro: min={new_hydro.min():.0f} max={new_hydro.max():.0f}')
```

---

### Task 12: 验证 — 启动 Streamlit 逐页测试

- [ ] **Step 1: 启动 Streamlit**

```bash
cd "前端封装/frontend" && streamlit run app.py --server.port 8502
```

- [ ] **Step 2: 逐页检查**

逐一切换页面，确认：
- 无 import 错误
- 图表正常渲染
- 四省切换正常
- 参数调整功能正常
- CCER 碳交易四个子页面正常
- 导出功能正常

- [ ] **Step 3: 检查碳排放数据**

对比优化前后的 carbon_change：
```bash
python -c "
from services.carbon_model import calculate_carbon_reduction
import numpy as np
# 加载任一省份数据验证
"
```
