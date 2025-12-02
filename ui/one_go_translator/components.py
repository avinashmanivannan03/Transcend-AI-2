import streamlit as st
import time
import json
from typing import Dict

def render_header(project=None):
    st.title("🚀 Translate with One Go")
    st.markdown("""
    **Fully autonomous hybrid translation** with dynamic agent collaboration.
    Combines LangGraph workflows with CrewAI agents for human-like translations.
    """)
    
    if project:
        st.subheader(f"Project: {project.get('name', 'Untitled')}")
    else:
        st.subheader("Quick Session")

def render_input_panel(translator, project=None):
    st.markdown("### ✍️ Source Content")
    
    # Language selection
    col1, col2 = st.columns(2)
    with col1:
        source_lang = st.selectbox(
            "From Language:",
            ["Auto", "English", "Hindi", "Tamil", "Russian", "French"],
            key="one_go_source_lang"
        )
    with col2:
        target_lang = st.selectbox(
            "To Language:",
            ["Tamil", "Hindi", "English", "Russian", "French"],
            key="one_go_target_lang"
        )
    
    # Text input
    source_text = st.text_area(
        "Enter text to translate:",
        height=250,
        placeholder="Type or paste content here...",
        key="one_go_source_text"
    )
    
    # Metadata display if available
    if project and project.get("metadata"):
        with st.expander("⚙️ Project Settings"):
            st.json(project["metadata"])
    
    # Translation button
    if st.button("✨ Translate with One Go", disabled=not source_text):
        metadata = project.get("metadata", {}) if project else {}
        metadata.update({
            "source_lang": source_lang,
            "target_lang": target_lang
        })
        
        start_translation(
            translator,
            source_text,
            source_lang,
            target_lang,
            metadata
        )
        st.rerun()
    
    # Debug toggle
    st.checkbox("Debug Mode", key="debug_mode")

def render_progress(translator):
    st.markdown("### 🚀 Translation in Progress")
    
    steps = [
        "🔍 Analyzing intent and context",
        "🌍 Checking third-party sources",
        "📚 Consulting translation memory",
        "🤖 Initial translation draft",
        "🧠 Agent discussions and refinements",
        "✏️ Post-editing",
        "✅ Final quality check"
    ]
    
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    for i, step in enumerate(steps):
        progress_bar.progress((i + 1) / len(steps))
        status_text.markdown(f"**{step}**...")
        time.sleep(0.5)
    
    # Check if translation is complete
    if st.session_state.get("translation_result"):
        st.session_state.translation_state = "results"
        st.rerun()
    else:
        status_text.markdown("⏳ Finalizing translation...")

def render_results(translator, project=None):
    result = st.session_state.get("translation_result")
    if not result:
        st.error("No translation results found")
        st.session_state.translation_state = "input"
        st.rerun()
        return
    
    st.markdown("### 📝 Translation Results")
    
    # Main translation
    st.text_area(
        "Translated Text:",
        value=result.get("translation", "No translation generated"),
        height=300,
        key="one_go_result_text"
    )
    
    # Evaluation metrics
    st.markdown("### 📊 Quality Evaluation")
    if result.get("evaluation"):
        eval_data = result["evaluation"]
        
        cols = st.columns(4)
        cols[0].metric("Fluency", f"{eval_data.get('fluency', 0)*100:.1f}%")
        cols[1].metric("Accuracy", f"{eval_data.get('llm_analysis', {}).get('accuracy', 0)}/10")
        cols[2].metric("Cultural Fit", f"{eval_data.get('llm_analysis', {}).get('cultural_appropriateness', 0)}/10")
        cols[3].metric("Tone Match", f"{eval_data.get('llm_analysis', {}).get('tone_preservation', 0)}/10")
        
        with st.expander("Detailed Metrics"):
            st.json(eval_data)
    else:
        st.warning("No evaluation metrics available")
    
    # Workflow trace
    st.markdown("### 🔍 Workflow Trace")
    if result.get("artifacts"):
        artifacts = result["artifacts"]
        
        st.markdown(f"**Agents Used:** {', '.join(artifacts.get('agents_used', []))}")
        
        if artifacts.get("lookup_results"):
            with st.expander("Third-party Lookups"):
                for source, data in artifacts["lookup_results"].items():
                    st.markdown(f"**{source.capitalize()}**")
                    st.json(data, expanded=False)
        
        if artifacts.get("post_edit_changes"):
            with st.expander("Post-Editing Changes"):
                for change in artifacts["post_edit_changes"]:
                    st.markdown(f"- {change}")
    
    # Navigation buttons
    st.markdown("---")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔄 Translate Again"):
            st.session_state.translation_state = "input"
            st.rerun()
    with col2:
        if project:
            if st.button("← Back to Project"):
                st.session_state.current_step = "project_select"
                st.rerun()
        else:
            if st.button("← Back to Main Menu"):
                st.session_state.current_step = "project_select"
                st.rerun()

def render_agent_debug():
    st.sidebar.markdown("### 🐞 Agent Debug Panel")
    
    if st.session_state.get("translation_result"):
        result = st.session_state.translation_result
        
        st.sidebar.markdown("#### Translation Result")
        st.sidebar.json({
            "success": result.get("success"),
            "processing_time": result.get("processing_time"),
            "artifacts_keys": list(result.get("artifacts", {}).keys())
        }, expanded=False)
        
        if result.get("artifacts"):
            artifact_select = st.sidebar.selectbox(
                "View Artifact",
                list(result["artifacts"].keys())
            )
            st.sidebar.json(result["artifacts"][artifact_select], expanded=False)
    
    if st.session_state.get("translation_metadata"):
        st.sidebar.markdown("#### Metadata")
        st.sidebar.json(st.session_state.translation_metadata, expanded=False)