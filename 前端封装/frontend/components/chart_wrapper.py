import streamlit as st
import traceback

def safe_plotly_chart(fig, chart_name="图表", **kwargs):
    try:
        st.plotly_chart(fig, **kwargs)
    except Exception as e:
        st.warning(f"⚠️ **{chart_name}** 渲染失败: {str(e)[:120]}")
        with st.expander("查看详细错误"):
            st.code(traceback.format_exc())
