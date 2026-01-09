"""
EU AI Act RAG Pipeline - Streamlit Interface
Self-Correcting RAG with Multi-Agent Fact-Checking
UI/UX Overhaul: Modern design, improved accessibility, reorganized layout
"""

import streamlit as st
import sys
from pathlib import Path
import time
import json

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from rag_pipeline import RAGPipeline

# ==================== LOCALIZATION ====================
UI_TEXT = {
    "de": {
        "page_title": "EU AI Act Compliance Assistent",
        "language": "Sprache / Language",
        "header_title": "EU AI Act Compliance Assistent",
        "header_subtitle": "KI-gestützte Analyse der EU-KI-Verordnung",
        "model_selection": "Modellauswahl",
        "llm_config": "LLM-Konfiguration",
        "retrieval_presets": "Abruf-Voreinstellungen",
        "quick": "Schnell",
        "balanced": "Ausgewogen",
        "thorough": "Gründlich",
        "advanced_settings": "Erweiterte Einstellungen",
        "enable_fact_check": "Faktenprüfung aktivieren",
        "recent_queries": "Letzte Anfragen",
        "no_recent": "Noch keine Anfragen",
        "example_queries_header": "Beispielanfragen",
        "ask_question": "Stellen Sie eine Frage zur EU-KI-Verordnung:",
        "search_placeholder": "Geben Sie Ihre Frage hier ein... (z.B. Welche Dokumentation wird benötigt?)",
        "search_button": "Suchen",
        "clear_button": "Löschen",
        "init_pipeline": "Initialisiere RAG Pipeline...",
        "pipeline_ready": "Pipeline bereit!",
        "footer_text": "EU AI Act Compliance Assistant © 2026",
        "relevance_agent": "Relevanz-Agent",
        "generator_agent": "Generator-Agent",
        "fact_check_agent": "Faktenprüfungs-Agent",
        "initial_retrieval": "Initialer Abruf (Top-K)",
        "metrics_placeholder": "Stellen Sie eine Frage, um hier Metriken und Details zu sehen.",
        "examples": [
            "Was sind verbotene KI-Praktiken?",
            "Welche Anforderungen gelten für Hochrisiko-KI-Systeme?",
            "Welche Strafen drohen bei Nichteinhaltung?",
            "Wie ist die Definition eines KI-Systems?",
            "Welche Dokumentation müssen KI-Anbieter führen?"
        ],
        "perf_metrics": "Leistungsmetriken",
        "total_time": "Gesamtzeit",
        "confidence": "Konfidenz",
        "retrieved_chunks": "Abgerufene Chunks",
        "relevant_chunks": "Relevante Chunks",
        "time_analysis": "Zeitanalyse",
        "model_config": "Modellkonfiguration",
        "tab_metrics": "Metriken",
        "tab_fc": "Faktenprüfung",
        "tab_src": "Quellen",
        "tab_debug": "Debug",
        "total_claims": "Ansprüche gesamt",
        "verified": "Verifiziert",
        "hallucinations": "Halluzinationen",
        "claim": "Anspruch",
        "reasoning": "Begründung",
        "removed_claims": "Entfernte Ansprüche",
        "fc_disabled": "Faktenprüfung deaktiviert oder nicht abgeschlossen.",
        "yes": "Ja",
        "no": "Nein",
        "type": "Typ",
        "no_relevant_chunks": "Keine relevanten Chunks gefunden.",
        "raw_json": "Roh-JSON"
    },
    "en": {
        "page_title": "EU AI Act Compliance Assistant",
        "language": "Language / Sprache",
        "header_title": "EU AI Act Compliance Assistant",
        "header_subtitle": "AI-powered analysis of the EU AI Act",
        "model_selection": "Model Selection",
        "llm_config": "LLM Configuration",
        "retrieval_presets": "Retrieval Presets",
        "quick": "Quick",
        "balanced": "Balanced",
        "thorough": "Thorough",
        "advanced_settings": "Advanced Settings",
        "enable_fact_check": "Enable Fact-Checking",
        "recent_queries": "Recent Queries",
        "no_recent": "No recent queries yet",
        "example_queries_header": "Example Queries",
        "ask_question": "Ask a question about the EU AI Act:",
        "search_placeholder": "Enter your question here... (e.g. What documentation is required?)",
        "search_button": "Search",
        "clear_button": "Clear",
        "init_pipeline": "Initializing RAG Pipeline...",
        "pipeline_ready": "Pipeline initialized!",
        "footer_text": "EU AI Act Compliance Assistant © 2026",
        "relevance_agent": "Relevance Agent",
        "generator_agent": "Generator Agent",
        "fact_check_agent": "Fact-Check Agent",
        "initial_retrieval": "Initial Retrieval (Top-K)",
        "metrics_placeholder": "Ask a question to see metrics and details here.",
        "examples": [
            "What are the prohibited AI practices?",
            "What are high-risk AI system requirements?",
            "What penalties apply for non-compliance?",
            "What is the definition of an AI system?",
            "What documentation must AI providers maintain?"
        ],
        "perf_metrics": "Performance Metrics",
        "total_time": "Total Time",
        "confidence": "Confidence",
        "retrieved_chunks": "Retrieved Chunks",
        "relevant_chunks": "Relevant Chunks",
        "time_analysis": "Time Analysis",
        "model_config": "Model Configuration",
        "tab_metrics": "Metrics",
        "tab_fc": "Fact-Checking",
        "tab_src": "Sources",
        "tab_debug": "Debug",
        "total_claims": "Total Claims",
        "verified": "Verified",
        "hallucinations": "Hallucinations",
        "claim": "Claim",
        "reasoning": "Reasoning",
        "removed_claims": "Removed Claims",
        "fc_disabled": "Fact-checking disabled or not completed.",
        "yes": "Yes",
        "no": "No",
        "type": "Type",
        "no_relevant_chunks": "No relevant chunks found.",
        "raw_json": "Raw JSON"
    }
}

# Page configuration
st.set_page_config(
    page_title="EU AI Act Compliance Assistant",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==================== DESIGN SYSTEM CSS ====================
st.markdown("""
<style>
    /* ===== Design System Tokens ===== */
    :root {
        /* Primary palette */
        --primary: #2563EB;
        --primary-hover: #1D4ED8;
        --primary-light: #DBEAFE;
        
        /* Semantic colors */
        --success: #10B981;
        --success-light: #D1FAE5;
        --warning: #F59E0B;
        --warning-light: #FEF3C7;
        --error: #EF4444;
        --error-light: #FEE2E2;
        
        /* Agent accent colors */
        --agent-retrieval: #3B82F6;
        --agent-relevance: #8B5CF6;
        --agent-generation: #10B981;
        --agent-factcheck: #F59E0B;
        
        /* Neutral palette */
        --bg-primary: #0F172A;
        --bg-secondary: #1E293B;
        --bg-tertiary: #334155;
        --text-primary: #F8FAFC;
        --text-secondary: #CBD5E1;
        --text-muted: #64748B;
        --border: #475569;
        
        /* Spacing */
        --space-xs: 4px;
        --space-sm: 8px;
        --space-md: 16px;
        --space-lg: 24px;
        --space-xl: 32px;
        
        /* Shadows */
        --shadow-sm: 0 1px 2px rgba(0,0,0,0.3);
        --shadow-md: 0 4px 6px rgba(0,0,0,0.3);
        --shadow-lg: 0 8px 16px rgba(0,0,0,0.4);
        
        /* Typography */
        --font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        --font-h1: 2rem;
        --font-h2: 1.5rem;
        --font-h3: 1.125rem;
        --font-body: 1rem;
        --font-caption: 0.875rem;
        --line-height: 1.6;
        
        /* Transitions */
        --transition-fast: 150ms ease;
        --transition-normal: 300ms ease;
    }
    
    /* ===== Global Styles ===== */
    .stApp {
        font-family: var(--font-family);
    }
    
    /* Reduce spacing in main content */
    .stMainBlockContainer {
        padding-top: 3rem !important;
        padding-left: 2rem !important;
        padding-right: 2rem !important;
    }
    
    .block-container {
        padding-top: 3rem !important;
        padding-left: 2rem !important;
        padding-right: 2rem !important;
        max-width: 100% !important;
    }
    
    /* Reduce top spacing in sidebar */
    [data-testid="stSidebar"] > div:first-child {
        padding-top: 0 !important;
    }
    
    [data-testid="stSidebarContent"] {
        padding-top: 0 !important;
    }
    
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
        padding-top: 0 !important;
        gap: 0.5rem !important;
    }
    
    section[data-testid="stSidebar"] > div {
        padding-top: 1rem !important;
    }
    
    /* ===== Header - Compressed 40% ===== */
    .main-header {
        background: linear-gradient(135deg, var(--primary) 0%, #1E40AF 100%);
        padding: 1rem 1.5rem;
        border-radius: 12px;
        color: white;
        margin-bottom: var(--space-lg);
        box-shadow: var(--shadow-md);
    }
    
    .main-header h1 {
        margin: 0;
        font-size: var(--font-h1);
        font-weight: 700;
        letter-spacing: -0.02em;
    }
    
    .main-header p {
        margin: 0.25rem 0 0 0;
        font-size: var(--font-caption);
        opacity: 0.9;
    }
    
    
    /* ===== Agent Status Cards ===== */
    .agent-card {
        background: var(--bg-secondary);
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid var(--border);
        margin: 0.75rem 0;
        box-shadow: var(--shadow-sm);
        transition: transform var(--transition-fast), box-shadow var(--transition-fast);
    }
    
    .agent-card:hover {
        transform: translateX(4px);
        box-shadow: var(--shadow-md);
    }
    
    .agent-card.retrieval { border-left-color: var(--agent-retrieval); }
    .agent-card.relevance { border-left-color: var(--agent-relevance); }
    .agent-card.generation { border-left-color: var(--agent-generation); }
    .agent-card.fact_checking { border-left-color: var(--agent-factcheck); }
    
    .agent-card.active {
        background: var(--bg-tertiary);
        animation: pulse 2s infinite;
    }
    
    .agent-card.completed {
        opacity: 0.9;
    }
    
    .agent-card.error {
        border-left-color: var(--error);
        background: var(--error-light);
    }
    
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.7; }
    }
    
    /* ===== Confidence Indicators ===== */
    .confidence-badge {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 0.5rem 1rem;
        border-radius: 24px;
        font-weight: 600;
        font-size: var(--font-caption);
    }
    
    .confidence-high {
        background: var(--success-light);
        color: #065F46;
    }
    
    .confidence-medium {
        background: var(--warning-light);
        color: #92400E;
    }
    
    .confidence-low {
        background: var(--error-light);
        color: #991B1B;
    }
    
    /* Circular progress indicator */
    .confidence-circle {
        display: inline-flex;
        align-items: center;
        gap: 12px;
    }
    
    .confidence-circle svg {
        width: 48px;
        height: 48px;
    }
    
    .confidence-circle .value {
        font-size: 1.5rem;
        font-weight: 700;
    }
    
    /* ===== Citation Styling ===== */
    .citation {
        display: inline-block;
        background: var(--primary-light);
        padding: 0.25rem 0.5rem;
        border-radius: 4px;
        font-family: 'JetBrains Mono', monospace;
        font-size: var(--font-caption);
        color: var(--primary);
        font-weight: 500;
        margin: 2px;
        cursor: pointer;
        transition: background var(--transition-fast);
    }
    
    .citation:hover {
        background: var(--primary);
        color: white;
    }
    
    /* ===== Source Chunks ===== */
    .source-chunk {
        background: var(--bg-secondary);
        padding: 1rem;
        border-radius: 8px;
        margin: 0.5rem 0;
        border: 1px solid var(--border);
        font-size: var(--font-body);
        line-height: var(--line-height);
    }
    
    /* ===== Metrics Cards ===== */
    .metrics-row {
        display: flex;
        gap: var(--space-md);
        margin: var(--space-lg) 0;
    }
    
    .metric-card {
        background: var(--bg-secondary);
        padding: 1rem 1.5rem;
        border-radius: 12px;
        text-align: center;
        box-shadow: var(--shadow-sm);
        flex: 1;
        min-width: 120px;
    }
    
    .metric-value {
        font-size: 1.75rem;
        font-weight: 700;
        color: var(--primary);
    }
    
    .metric-label {
        font-size: var(--font-caption);
        color: var(--text-muted);
        margin-top: 4px;
    }
    
    /* ===== Example Query Cards ===== */
    .example-card {
        background: var(--bg-secondary);
        padding: 0.875rem 1rem;
        border-radius: 8px;
        border: 1px solid var(--border);
        margin: 0.5rem 0;
        cursor: pointer;
        transition: all var(--transition-fast);
        display: flex;
        align-items: center;
        gap: 10px;
    }
    
    .example-card:hover {
        border-color: var(--primary);
        background: var(--bg-tertiary);
        transform: translateX(4px);
    }
    
    .example-card .icon {
        font-size: 1.25rem;
    }
    
    .example-card .text {
        flex: 1;
        font-size: var(--font-caption);
    }
    
    .example-card .badge {
        background: var(--warning);
        color: #000;
        padding: 2px 8px;
        border-radius: 12px;
        font-size: 0.7rem;
        font-weight: 600;
    }
    
    /* ===== Category Badges ===== */
    .category-badge {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 4px;
        font-size: 0.7rem;
        font-weight: 600;
        text-transform: uppercase;
    }
    
    .category-risk { background: #FEE2E2; color: #991B1B; }
    .category-compliance { background: #DBEAFE; color: #1E40AF; }
    .category-penalties { background: #FEF3C7; color: #92400E; }
    .category-technical { background: #E0E7FF; color: #3730A3; }
    
    /* ===== Claim Verification ===== */
    .claim-verified {
        border-left: 3px solid var(--success);
        padding-left: 1rem;
        margin: 0.75rem 0;
        background: var(--success-light);
        padding: 0.75rem 1rem;
        border-radius: 0 8px 8px 0;
    }
    
    .claim-rejected {
        border-left: 3px solid var(--error);
        padding-left: 1rem;
        margin: 0.75rem 0;
        background: var(--error-light);
        padding: 0.75rem 1rem;
        border-radius: 0 8px 8px 0;
        opacity: 0.8;
    }
    
    /* ===== Answer Section ===== */
    .answer-content {
        max-width: 720px;
        font-size: var(--font-body);
        line-height: var(--line-height);
    }
    
    .reading-time {
        color: var(--text-muted);
        font-size: var(--font-caption);
        margin-bottom: var(--space-md);
    }
    
    /* ===== Copy Button ===== */
    .copy-btn {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 6px 12px;
        border-radius: 6px;
        background: var(--bg-tertiary);
        border: 1px solid var(--border);
        color: var(--text-secondary);
        font-size: var(--font-caption);
        cursor: pointer;
        transition: all var(--transition-fast);
    }
    
    .copy-btn:hover {
        background: var(--primary);
        color: white;
        border-color: var(--primary);
    }
    
    /* ===== Empty State ===== */
    .empty-state {
        text-align: center;
        padding: 3rem;
        color: var(--text-muted);
    }
    
    .empty-state .icon {
        font-size: 3rem;
        opacity: 0.5;
        margin-bottom: 1rem;
    }
    
    .empty-state h3 {
        margin: 0 0 0.5rem 0;
        color: var(--text-secondary);
    }
    
    .empty-state p {
        margin: 0;
        font-size: var(--font-caption);
    }
    
    /* ===== Performance Dashboard ===== */
    .perf-dashboard {
        background: var(--bg-secondary);
        border-radius: 12px;
        padding: 1rem;
        margin: var(--space-md) 0;
    }
    
    .perf-dashboard-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 0.75rem;
    }
    
    .perf-dashboard h4 {
        margin: 0;
        font-size: var(--font-body);
        font-weight: 600;
    }
    
    /* ===== Timeline Visualization ===== */
    .timeline {
        display: flex;
        gap: 2px;
        margin: var(--space-sm) 0;
    }
    
    .timeline-segment {
        height: 8px;
        border-radius: 4px;
        transition: opacity var(--transition-fast);
    }
    
    .timeline-segment:hover {
        opacity: 0.8;
    }
    
    .timeline-segment.retrieval { background: var(--agent-retrieval); }
    .timeline-segment.relevance { background: var(--agent-relevance); }
    .timeline-segment.generation { background: var(--agent-generation); }
    .timeline-segment.fact_checking { background: var(--agent-factcheck); }
    
    /* ===== Button Enhancements ===== */
    .stButton > button {
        transition: all var(--transition-fast) !important;
    }
    
    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: var(--shadow-md);
    }
    
    .stButton > button:active {
        transform: scale(0.98);
    }
    
    /* Search button gradient */
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, var(--primary) 0%, #1E40AF 100%) !important;
        border: none !important;
        font-weight: 600 !important;
    }
    
    /* Equal button sizing */
    .stButton > button {
        padding: 0.75rem 1.5rem !important;
        min-width: 100px !important;
    }
    
    /* ===== Character Counter ===== */
    .char-counter {
        text-align: right;
        font-size: var(--font-caption);
        color: var(--text-muted);
        margin-top: -8px;
        margin-bottom: 8px;
    }
    
    .char-counter.warning { color: var(--warning); }
    .char-counter.error { color: var(--error); }
    
    /* ===== Sidebar Sections ===== */
    .sidebar-section {
        margin-bottom: var(--space-lg);
    }
    
    .sidebar-section-title {
        font-size: var(--font-body);
        font-weight: 600;
        margin-bottom: var(--space-sm);
        display: flex;
        align-items: center;
        gap: 8px;
    }
    
    /* ===== Focus Indicators (Accessibility) ===== */
    *:focus-visible {
        outline: 2px solid var(--primary) !important;
        outline-offset: 2px !important;
    }
    
    /* ===== Toast Notifications ===== */
    .toast {
        position: fixed;
        bottom: 20px;
        right: 20px;
        padding: 1rem 1.5rem;
        border-radius: 8px;
        background: var(--bg-secondary);
        color: var(--text-primary);
        box-shadow: var(--shadow-lg);
        z-index: 1000;
        animation: slideIn 0.3s ease;
    }
    
    .toast.success { border-left: 4px solid var(--success); }
    .toast.error { border-left: 4px solid var(--error); }
    
    @keyframes slideIn {
        from { transform: translateX(100%); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }
    
    /* ===== Scrollbar Styling ===== */
    ::-webkit-scrollbar {
        width: 8px;
        height: 8px;
    }
    
    ::-webkit-scrollbar-track {
        background: var(--bg-secondary);
    }
    
    ::-webkit-scrollbar-thumb {
        background: var(--bg-tertiary);
        border-radius: 4px;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: var(--border);
    }
    
    /* ===== Preset Buttons ===== */
    .preset-buttons {
        display: flex;
        gap: 8px;
        margin-bottom: var(--space-md);
    }
    
    .preset-btn {
        flex: 1;
        padding: 8px 12px;
        border-radius: 6px;
        border: 1px solid var(--border);
        background: var(--bg-secondary);
        color: var(--text-secondary);
        font-size: var(--font-caption);
        cursor: pointer;
        transition: all var(--transition-fast);
        text-align: center;
    }
    
    .preset-btn:hover, .preset-btn.active {
        background: var(--primary);
        color: white;
        border-color: var(--primary);
    }
    
    /* ===== Help Tooltip ===== */
    .help-tooltip {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 18px;
        height: 18px;
        border-radius: 50%;
        background: var(--bg-tertiary);
        color: var(--text-muted);
        font-size: 0.7rem;
        cursor: help;
        margin-left: 4px;
    }
    
    /* ===== Sidebar Metric Overrides ===== */
    [data-testid="stSidebar"] [data-testid="stMetricValue"] {
        font-size: 1.25rem !important;
    }
</style>
""", unsafe_allow_html=True)

# ==================== SESSION STATE INITIALIZATION ====================
if 'pipeline' not in st.session_state:
    with st.spinner('Initializing RAG Pipeline...'):
        st.session_state.pipeline = RAGPipeline()
    st.success('Pipeline initialized!')

if 'query_history' not in st.session_state:
    st.session_state.query_history = []

if 'current_results' not in st.session_state:
    st.session_state.current_results = None

if 'current_query' not in st.session_state:
    st.session_state.current_query = ""

if 'preset_topk' not in st.session_state:
    st.session_state.preset_topk = 10  # Balanced default

if 'language' not in st.session_state:
    st.session_state.language = 'de'  # Default to German

# ==================== HELPER FUNCTIONS ====================
def estimate_reading_time(text):
    """Estimate reading time in minutes (avg 200 words/min)"""
    words = len(text.split())
    minutes = max(1, round(words / 200))
    return f"~{minutes} min read"

def get_confidence_color(confidence):
    """Return color class based on confidence score"""
    if confidence >= 80:
        return "high", "#10B981"
    elif confidence >= 60:
        return "medium", "#F59E0B"
    else:
        return "low", "#EF4444"

def render_circular_confidence(confidence):
    """Render SVG circular progress indicator"""
    level, color = get_confidence_color(confidence)
    circumference = 2 * 3.14159 * 18  # radius = 18
    offset = circumference - (confidence / 100) * circumference
    
    return f"""
    <div class="confidence-circle">
        <svg viewBox="0 0 48 48">
            <circle cx="24" cy="24" r="18" fill="none" stroke="#334155" stroke-width="4"/>
            <circle cx="24" cy="24" r="18" fill="none" stroke="{color}" stroke-width="4"
                stroke-dasharray="{circumference}" stroke-dashoffset="{offset}"
                transform="rotate(-90 24 24)" stroke-linecap="round"/>
        </svg>
        <div>
            <div class="value" style="color: {color}">{confidence}%</div>
            <div style="font-size: 0.75rem; color: #64748B;">Confidence</div>
    </div>
    """

def t(key):
    """Get localized string."""
    lang = st.session_state.get('language', 'de')
    return UI_TEXT.get(lang, UI_TEXT['de']).get(key, key)


# ==================== SIDEBAR (Reorganized) ====================
with st.sidebar:
    # Simple header labels
    st.markdown(f"# {t('header_title')}")
    st.markdown("---")

    # Language Selection
    st.markdown(f"**{t('language')}**")
    language = st.segmented_control(
        "Language",
        options=["de", "en"],
        default=st.session_state.language,
        format_func=lambda x: "Deutsch" if x == 'de' else "English",
        label_visibility="collapsed",
        key="language_selector"
    )
    if language != st.session_state.language:
        st.session_state.language = language
        st.rerun()

    st.markdown("---")
    
    # 0. MODEL SELECTION (New)
    st.markdown(f"**{t('model_selection')}**")
    model_options = [
        "llama-3.1-8b-instant",
        "llama-3.3-70b-versatile",
        "qwen/qwen3-32b",
        "moonshotai/kimi-k2-instruct-0905",
        "openai/gpt-oss-120b",
        "openai/gpt-oss-20b"
    ]
    
    with st.expander(t("llm_config"), expanded=False):
        selected_relevance_model = st.selectbox(
            t("relevance_agent"), 
            options=model_options,
            index=4, # Default to openai/gpt-oss-120b
            key="model_relevance"
        )
        selected_generator_model = st.selectbox(
            t("generator_agent"), 
            options=model_options,
            index=4, # Default to openai/gpt-oss-120b
            key="model_generator"
        )
        selected_fc_model = st.selectbox(
            t("fact_check_agent"), 
            options=model_options,
            index=4, # Default to openai/gpt-oss-120b
            key="model_factcheck"
        )
    
    st.markdown("---")

    # 2. RETRIEVAL PRESETS (Now visible by default)
    st.markdown(f"**{t('retrieval_presets')}**")
    preset_col1, preset_col2, preset_col3 = st.columns(3)
    
    with preset_col1:
        if st.button(t("quick"), key="preset_quick", 
                    type="primary" if st.session_state.preset_topk == 5 else "secondary",
                    use_container_width=True, help="Top-K: 5"):
            st.session_state.preset_topk = 5
            st.rerun()
    with preset_col2:
        if st.button(t("balanced"), key="preset_balanced",
                    type="primary" if st.session_state.preset_topk == 10 else "secondary",
                    use_container_width=True, help="Top-K: 10"):
            st.session_state.preset_topk = 10
            st.rerun()
    with preset_col3:
        if st.button(t("thorough"), key="preset_thorough",
                    type="primary" if st.session_state.preset_topk == 20 else "secondary",
                    use_container_width=True, help="Top-K: 20"):
            st.session_state.preset_topk = 20
            st.rerun()
    
    # 3. ADVANCED SETTINGS (Remaining settings in simplified expander)
    with st.expander(t("advanced_settings"), expanded=False):
        top_k = st.slider(
            t("initial_retrieval"), 
            min_value=5, 
            max_value=20, 
            value=st.session_state.preset_topk,
            help="Number of document chunks to retrieve before relevance filtering."
        )
        if top_k != st.session_state.preset_topk:
            st.session_state.preset_topk = top_k
        
        enable_fact_checking = st.toggle(
            t("enable_fact_check"), 
            value=True,
            help="Verify generated answers against source documents"
        )
        st.markdown(f"*Est. time: ~{2 + top_k * 0.3:.1f}s*")

    st.markdown("---")

    # 4. RECENT QUERIES (Now at the bottom)
    st.markdown(f"### {t('recent_queries')}")
    
    if st.session_state.query_history:
        # Show newest first (reversed order)
        recent_queries = list(reversed(st.session_state.query_history))[:10]
        
        for i, item in enumerate(recent_queries):
            query_text = item['query'][:40] + "..." if len(item['query']) > 40 else item['query']
            if st.button(f"{query_text}", key=f"history_{i}", use_container_width=True):
                st.session_state.current_results = item['results']
                st.session_state.current_query = item['query']
                st.rerun()
    else:
        st.markdown(f'<p style="color: #64748B; font-size: 0.875rem;">{t("no_recent")}</p>', unsafe_allow_html=True)
    
    st.markdown("---")
    
    # 5. EXAMPLE QUERIES
    st.markdown(f"### {t('example_queries_header')}")
    
    example_queries = t("examples")
    
    for i, example in enumerate(example_queries):
        if st.button(example, key=f"example_{i}", use_container_width=True):
            st.session_state.current_query = example
            st.session_state.pending_search = True
            st.rerun()
    
    st.markdown("---")

# ==================== MAIN CONTENT AREA ====================
st.markdown('<div id="main-content"></div>', unsafe_allow_html=True)

# Get settings from sidebar expander (need to handle scope)
if 'enable_fact_checking' not in dir():
    enable_fact_checking = True
if 'top_k' not in dir():
    top_k = st.session_state.preset_topk


# Two-column layout: chat center | details right
center_chat, right_panel = st.columns([4.7, 1.3])

with center_chat:
    st.markdown(f'<p style="font-size: 1.25rem; font-weight: 600; margin-bottom: 0.5rem;">{t("ask_question")}</p>', unsafe_allow_html=True)
    
    # Query input
    query_input = st.text_area(
        "Query input",
        value=st.session_state.get('current_query', ''),
        height=80,
        placeholder=t("search_placeholder"),
        max_chars=500,
        key="query_input_main",
        label_visibility="collapsed"
    )
    
    # Character counter
    char_count = len(query_input)
    char_class = "error" if char_count > 450 else "warning" if char_count > 400 else ""
    st.markdown(f'<div class="char-counter {char_class}">{char_count}/500</div>', unsafe_allow_html=True)
    
    # Action buttons
    btn_col1, btn_col2, spacer_col = st.columns([1, 1, 4])
    with btn_col1:
        search_clicked = st.button(t("search_button"), type="primary", use_container_width=True)
    with btn_col2:
        clear_clicked = st.button(t("clear_button"), use_container_width=True)
    
    if clear_clicked:
        st.session_state.current_query = ''
        st.session_state.current_results = None
        st.rerun()

    # Determine if we are about to search
    pending_search = st.session_state.get('pending_search', False)
    if pending_search:
        # Don't reset here, let the search block handle it or reset if consumed
        # Actually simplest to just read it here for UI logic, and let the block below consume it
        pass
        
    # Logic to prepare query_to_search (moved up)
    if pending_search:
        # We need to not reset it yet because the search block needs to see it?
        # Or we can reset it here and pass a local flag down.
        # Let's just determine intent here.
        is_searching = True
    else:
        is_searching = search_clicked

    # Display Q&A in Center Column if available AND NOT SEARCHING
    if st.session_state.current_results and not is_searching:
        st.markdown("---")
        results = st.session_state.current_results
        
        # Display Question
        st.markdown("**Question:**")
        st.info(st.session_state.current_query)
        
        # Display Answer
        st.markdown("**Answer:**")
        final_answer = results.get('final_answer', 'No answer generated')
        
        st.markdown('<div class="answer-content">', unsafe_allow_html=True)
        st.markdown(final_answer)
        st.markdown('</div>', unsafe_allow_html=True)

# Execute search (triggered by button OR pending example query)


# Execute search (triggered by button OR pending example query)
# logic for pending_search reset
if pending_search:
    st.session_state.pending_search = False
    query_to_search = st.session_state.current_query
else:
    query_to_search = query_input

if (search_clicked or pending_search) and query_to_search:
    st.session_state.current_query = query_to_search
    
    with st.spinner("Processing your query..."):
        try:
            # Update agent models dynamically
            st.session_state.pipeline.relevance_agent.model = selected_relevance_model
            st.session_state.pipeline.generator_agent.model = selected_generator_model
            st.session_state.pipeline.fact_checker_agent.model = selected_fc_model
            
            results = st.session_state.pipeline.query(
                query_to_search,
                top_k=st.session_state.preset_topk,
                enable_fact_checking=enable_fact_checking,
                language=st.session_state.language
            )
            
            # Record used models for display
            results["selected_models"] = {
                "relevance": selected_relevance_model,
                "generation": selected_generator_model,
                "fact_checking": selected_fc_model
            }
            
            st.session_state.current_results = results
            st.session_state.query_history.append({
                'query': query_to_search,
                'timestamp': time.time(),
                'results': results
            })
            
            st.rerun()
            
        except Exception as e:
            st.error(f"Error processing query: {str(e)}")

# Right panel - Metrics and Details
with right_panel:
    if st.session_state.current_results:
        results = st.session_state.current_results
        
        # Tabs for Metrics, Fact-Checking, Sources, Debug
        tab_metrics, tab_fc, tab_src, tab_debug = st.tabs([t("tab_metrics"), t("tab_fc"), t("tab_src"), t("tab_debug")])
        
        with tab_metrics:
            st.markdown(f"### {t('perf_metrics')}")
            m_col1, m_col2 = st.columns(2)
            with m_col1:
                st.metric(t("total_time"), f"{results.get('total_time_seconds', 0):.2f}s")
            with m_col2:
                confidence = results.get('confidence_score', 0) or 0
                st.metric(t("confidence"), f"{confidence}%")
            
            m_col3, m_col4 = st.columns(2)
            with m_col3:
                retrieval_count = results.get('steps', {}).get('retrieval', {}).get('count', 0)
                st.metric(t("retrieved_chunks"), f"{retrieval_count}")
            with m_col4:
                relevant_count = results.get('steps', {}).get('relevance', {}).get('filtered_chunks', [])
                if isinstance(relevant_count, list):
                    relevant_count = len(relevant_count)
                if isinstance(relevant_count, list):
                    relevant_count = len(relevant_count)
                st.metric(t("relevant_chunks"), f"{relevant_count}")
            
            # Time Analysis Visualization
            st.markdown(f"### {t('time_analysis')}")
            steps = results.get('steps', {})
            total_time = results.get('total_time_seconds', 0.001) # Avoid div by zero
            
            t_retrieval = steps.get('retrieval', {}).get('time_seconds', 0)
            t_relevance = steps.get('relevance', {}).get('time_seconds', 0)
            t_generation = steps.get('generation', {}).get('time_seconds', 0)
            t_factcheck = steps.get('fact_checking', {}).get('time_seconds', 0)
            
            # Calculate percentages
            p_retrieval = (t_retrieval / total_time) * 100
            p_relevance = (t_relevance / total_time) * 100
            p_generation = (t_generation / total_time) * 100
            p_factcheck = (t_factcheck / total_time) * 100
            
            # Render Timeline Bar
            st.markdown(f"""
            <div class="timeline">
                <div class="timeline-segment retrieval" style="width: {p_retrieval}%;" title="Retrieval: {t_retrieval:.2f}s"></div>
                <div class="timeline-segment relevance" style="width: {p_relevance}%;" title="Relevance: {t_relevance:.2f}s"></div>
                <div class="timeline-segment generation" style="width: {p_generation}%;" title="Generation: {t_generation:.2f}s"></div>
                <div class="timeline-segment fact_checking" style="width: {p_factcheck}%;" title="Fact-Check: {t_factcheck:.2f}s"></div>
            </div>
            <div style="display: flex; flex-wrap: wrap; gap: 12px; margin-top: 8px; font-size: 0.8rem;">
                <div style="display: flex; align-items: center; gap: 6px;">
                    <span style="width: 8px; height: 8px; border-radius: 50%; background-color: var(--agent-retrieval);"></span>
                    <span>Retrieval ({t_retrieval:.2f}s)</span>
                </div>
                <div style="display: flex; align-items: center; gap: 6px;">
                    <span style="width: 8px; height: 8px; border-radius: 50%; background-color: var(--agent-relevance);"></span>
                    <span>Relevance ({t_relevance:.2f}s)</span>
                </div>
                <div style="display: flex; align-items: center; gap: 6px;">
                    <span style="width: 8px; height: 8px; border-radius: 50%; background-color: var(--agent-generation);"></span>
                    <span>Generation ({t_generation:.2f}s)</span>
                </div>
                <div style="display: flex; align-items: center; gap: 6px;">
                    <span style="width: 8px; height: 8px; border-radius: 50%; background-color: var(--agent-factcheck);"></span>
                    <span>Fact-Check ({t_factcheck:.2f}s)</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            # Display Used Models
            if "selected_models" in results:
                st.markdown(f"### {t('model_config')}")
                models = results["selected_models"]
                st.markdown(f"**Relevance:** `{models.get('relevance', 'default')}`")
                st.markdown(f"**Generation:** `{models.get('generation', 'default')}`")
                if enable_fact_checking:
                    st.markdown(f"**Fact-Check:** `{models.get('fact_checking', 'default')}`")
        
        
        with tab_fc:
            if enable_fact_checking and results.get('steps', {}).get('fact_checking', {}).get('status') == 'completed':
                fact_check = results['steps']['fact_checking']
                assessment = fact_check.get('assessment', {})
                
                st.markdown(f"**{t('total_claims')}:** {assessment.get('total_claims', 0)}")
                st.markdown(f"**{t('verified')}:** {assessment.get('verified_claims', 0)}")
                st.markdown(f"**{t('hallucinations')}:** {assessment.get('hallucination_flags', 0)}")

                
                st.markdown("---")
                
                claims = fact_check.get('claims', [])
                for i, claim in enumerate(claims, 1):
                    verified = claim.get('verified', False)
                    claim_text = claim.get('claim_text', '')
                    status_icon = "✓" if verified else "✗"
                    
                    with st.expander(f"{status_icon} {t('claim')} {i}", expanded=False):
                        st.markdown(f"**{t('claim')}:** {claim_text}")
                        st.markdown(f"**{t('verified')}:** {t('yes') if verified else t('no')}")
                        st.markdown(f"**{t('confidence')}:** {claim.get('confidence_score', 0)}%")
                        if claim.get('reasoning'):
                            st.markdown(f"**{t('reasoning')}:** {claim['reasoning']}")
                
                removed = fact_check.get('removed_claims', [])
                if removed:
                    st.markdown(f"**{t('removed_claims')}:**")
                    for claim in removed:
                        st.markdown(f"- ~~{claim}~~")
            else:
                st.info(t("fc_disabled"))
        
        with tab_src:
            relevant_chunks = results.get('steps', {}).get('relevance', {}).get('filtered_chunks', [])
            
            if relevant_chunks:
                for i, chunk in enumerate(relevant_chunks, 1):
                    chunk_id = chunk.get('chunk_id', 'Unknown')
                    similarity = chunk.get('similarity_score', 0)
                    sim_text = f"{similarity:.3f}" if isinstance(similarity, float) else str(similarity)
                    
                    with st.expander(f"Chunk {chunk_id} ({sim_text})", expanded=False):
                        st.markdown(f"**{t('type')}:** `{chunk.get('chunk_type', 'unknown')}`")
                        st.markdown(chunk.get('content', ''))
            else:
                st.markdown(t("no_relevant_chunks"))
        
        with tab_debug:
            with st.expander(t("raw_json"), expanded=False):
                st.json(results)
            

    else:
        st.markdown(f"""
        <div style="text-align: center; padding: 2rem; color: var(--text-muted);">
            <p>{t('metrics_placeholder')}</p>
        </div>
        """, unsafe_allow_html=True)


