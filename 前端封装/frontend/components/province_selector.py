import streamlit as st
import data_loader as dl

PROVINCE_NAMES = {k: v[0] for k, v in dl.PROVINCES.items()}

def render_province_selector():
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
