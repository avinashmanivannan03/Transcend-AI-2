import streamlit as st
from ui.project_hub import render_project_hub
from ui.metadata_studio import render_metadata_studio
from ui.translation_workshop import render_translation_workshop
from ui.results_panel import render_results_panel
from ui.history_view import render_history_view
from ui.one_go_translator.main import render_one_go_translator

# Page config
st.set_page_config(
    page_title="Neural Translation Studio",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if "current_step" not in st.session_state:
    st.session_state.current_step = "project_select"
if "project" not in st.session_state:
    st.session_state.project = None
if "translation_mode" not in st.session_state:
    st.session_state.translation_mode = "basic"
if "intensity" not in st.session_state:
    st.session_state.intensity = 3
if "framework" not in st.session_state:
    st.session_state.framework = "State Machine (LangGraph)"
if "one_go_debug" not in st.session_state:
    st.session_state.one_go_debug = False

# Main rendering
if st.session_state.current_step == "project_select":
    render_project_hub()
elif st.session_state.current_step == "history_view":
    render_history_view(st.session_state.project)
elif st.session_state.current_step == "metadata_setup":
    render_metadata_studio(st.session_state.project)
elif st.session_state.current_step == "translate":
    if st.session_state.translation_mode == "one_go":
        render_one_go_translator(st.session_state.project)
    else:
        render_translation_workshop(st.session_state.project)
elif st.session_state.current_step == "results":
    render_results_panel(st.session_state.project)

# Debug panel
if st.sidebar.checkbox("Debug Mode"):
    st.sidebar.subheader("Session State")
    st.sidebar.json(st.session_state)