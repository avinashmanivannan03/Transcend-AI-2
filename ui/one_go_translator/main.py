import streamlit as st
from core.hybrid_translator import BrainInspiredTranslator
import time
import json
from typing import Dict

class OneGoTranslatorUI:
    def __init__(self):
        self.translator = BrainInspiredTranslator()
        self._init_session_state()
    
    def _init_session_state(self):
        if 'translation_state' not in st.session_state:
            st.session_state.translation_state = 'input'
        if 'translation_result' not in st.session_state:
            st.session_state.translation_result = None
        if 'process_log' not in st.session_state:
            st.session_state.process_log = []
    
    def render(self, project=None):
        self._render_header(project)
        
        if st.session_state.translation_state == 'input':
            self._render_input(project)
        elif st.session_state.translation_state == 'processing':
            self._render_processing()
        elif st.session_state.translation_state == 'results':
            self._render_results(project)
        
        self._render_debug_panel()
    
    def _render_header(self, project):
        st.title("🧠 Brain-Inspired Translation")
        st.markdown("""
        **Human-like translation** combining:
        - Sentiment analysis
        - Monolingual processing  
        - Context-aware word choice
        - Translation memory
        """)
        
        if project:
            st.subheader(f"Project: {project.get('name', 'Untitled')}")
            if project.get('metadata'):
                with st.expander("Project Settings"):
                    st.json(project['metadata'])
    
    def _render_input(self, project):
        col1, col2 = st.columns(2)
        with col1:
            source_lang = st.selectbox(
                "From Language",
                ["English", "Hindi", "Tamil", "Russian", "French"],
                key='one_go_source'
            )
        with col2:
            target_lang = st.selectbox(
                "To Language", 
                ["Tamil", "Hindi", "English", "Russian", "French"],
                key='one_go_target'
            )
        
        text = st.text_area(
            "Text to Translate",
            height=200,
            placeholder="Enter text here...",
            key='one_go_text'
        )
        
        if st.button("🚀 Translate with Brain-Inspired Process", disabled=not text):
            self._start_translation(text, source_lang, target_lang, project)
    
    def _start_translation(self, text, source_lang, target_lang, project):
        st.session_state.translation_state = 'processing'
        st.session_state.source_text = text
        st.session_state.source_lang = source_lang 
        st.session_state.target_lang = target_lang
        st.session_state.project = project
        
        # Run translation in background
        import threading
        thread = threading.Thread(
            target=self._run_translation,
            args=(text, source_lang, target_lang, project)
        )
        thread.start()
    
    def _run_translation(self, text, source_lang, target_lang, project):
        metadata = project.get('metadata', {}) if project else {}
        result = self.translator.translate(text, source_lang, target_lang, metadata)
        
        st.session_state.translation_result = result
        st.session_state.process_log = result.get('process_log', [])
        st.session_state.translation_state = 'results'
        st.rerun()
    
    def _render_processing(self):
        st.markdown("### 🧠 Translation Process")
        
        steps = [
            "Analyzing source text sentiment",
            "Checking translation memory",
            "Performing core translation",
            "Optimizing word choices", 
            "Improving text coherence",
            "Finalizing translation"
        ]
        
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        for i, step in enumerate(steps):
            progress_bar.progress((i + 1) / len(steps))
            status_text.markdown(f"**{step}**...")
            time.sleep(0.7)
        
        if st.session_state.translation_result:
            st.session_state.translation_state = 'results'
            st.rerun()
        else:
            status_text.markdown("⏳ Finalizing...")
    
    def _render_results(self, project):
        result = st.session_state.translation_result
        if not result:
            st.error("Translation failed")
            st.session_state.translation_state = 'input'
            st.rerun()
            return
        
        # Main results
        st.markdown("### 📝 Translation Result")
        st.text_area(
            "Translated Text",
            value=result['translation'],
            height=300,
            key='result_area'
        )
        
        # Sentiment analysis
        st.markdown("### 🎭 Sentiment Analysis")
        col1, col2 = st.columns(2)
        col1.metric(
            "Source Sentiment", 
            f"{self._get_sentiment_label(result.get('source_sentiment'))}",
            delta=f"Score: {result.get('source_score', 0):.2f}"
        )
        col2.metric(
            "Target Sentiment",
            f"{self._get_sentiment_label(result.get('target_sentiment'))}",
            delta=f"Score: {result.get('target_score', 0):.2f}"
        )
        
        # Process log
        st.markdown("### 📜 Translation Process")
        with st.expander("Show Detailed Process Log"):
            for log in st.session_state.process_log:
                st.markdown(f"- {log}")
        
        # Navigation
        st.markdown("---")
        if st.button("🔄 Translate Another Text"):
            st.session_state.translation_state = 'input'
            st.rerun()
        if st.button("← Back to Project" if project else "← Back to Main"):
            st.session_state.current_step = 'project_select'
            st.rerun()
    
    def _render_debug_panel(self):
        if st.sidebar.checkbox("Show Debug Info"):
            st.sidebar.markdown("### 🐞 Debug Panel")
            
            if st.session_state.get('translation_result'):
                result = st.session_state.translation_result
                st.sidebar.metric(
                    "Processing Time", 
                    f"{result.get('processing_time', 0):.2f}s"
                )
                st.sidebar.json({
                    "from_memory": result.get('from_memory', False),
                    "sentiment_score": result.get('sentiment_score', 0)
                }, expanded=False)
    
    def _get_sentiment_label(self, sentiment_data):
        if not sentiment_data:
            return "N/A"
        return f"{sentiment_data.get('sentiment', 'neutral').title()} ({sentiment_data.get('score', 0):.2f})"

def render_one_go_translator(project=None):
    ui = OneGoTranslatorUI()
    ui.render(project)