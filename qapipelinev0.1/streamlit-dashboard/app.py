"""
QA Automation Pipeline — Streamlit Dashboard
Home page: system status + pipeline overview
"""

import streamlit as st
from api import check_health

st.set_page_config(
    page_title="QA Automation Pipeline",
    page_icon="🧪",
    layout="wide"
)

st.title("🧪 QA Automation Pipeline")
st.caption("Sequretek Internship 2026 · Project 5 · QA Automation using AI/ML")

st.divider()

# ─── SYSTEM STATUS ──────────────────────────────────────────────────────────
st.subheader("System Status")

col1, col2, col3 = st.columns(3)

health = check_health()

with col1:
    if health.get("status") == "ok":
        st.success("✅ FastAPI Backend — Online")
    else:
        st.error(f"❌ FastAPI Backend — {health.get('message', 'Offline')}")

with col2:
    model = health.get("ollama_model", "unknown")
    st.info(f"🤖 Ollama Model: **{model}**")

with col3:
    if health.get("model_trained"):
        st.success("✅ Classifier — Trained")
    else:
        st.warning("⚠️ Classifier — Not Trained")

st.divider()

# ─── PIPELINE OVERVIEW ──────────────────────────────────────────────────────
st.subheader("Pipeline Overview")

st.markdown("""
This dashboard provides visibility into an AI-powered QA pipeline that generates,
executes, and analyzes automated UI tests.
""")

stage_col1, stage_col2, stage_col3, stage_col4, stage_col5 = st.columns(5)

stages = [
    ("📝", "Generate", "LLM converts feature description into Gherkin"),
    ("🌐", "Universal Steps", "LLM extracts field data, builds step executor"),
    ("▶️", "Execute", "Cucumber + Playwright run tests against the app"),
    ("🔍", "Classify", "RandomForest labels each failure"),
    ("📊", "Report", "Trends, healing stats, executive summary"),
]

for col, (icon, title, desc) in zip(
    [stage_col1, stage_col2, stage_col3, stage_col4, stage_col5], stages
):
    with col:
        st.markdown(f"### {icon}")
        st.markdown(f"**{title}**")
        st.caption(desc)

st.divider()

# ─── TECH STACK ─────────────────────────────────────────────────────────────
st.subheader("Tech Stack")

tech_col1, tech_col2 = st.columns(2)

with tech_col1:
    st.markdown("""
    - **LLM**: Ollama (qwen2.5-coder)
    - **Backend**: FastAPI + Uvicorn
    - **Test Runner**: Cucumber.js + Playwright
    """)

with tech_col2:
    st.markdown("""
    - **ML**: scikit-learn RandomForestClassifier
    - **Frontend**: Streamlit
    - **SUT**: TechMart (Express.js demo app)
    """)

st.divider()
st.caption("Use the sidebar to navigate to Gherkin Generator, Test Results, Failure Classifier, and Analytics pages.")