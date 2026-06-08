import streamlit as st
import requests

st.set_page_config(
    page_title="QA Automation Pipeline",
    layout="wide"
)

st.title("QA Automation Pipeline")

st.markdown("""
This platform automates the QA workflow by generating Gherkin test cases,
creating Cucumber step definitions, and classifying test failures using
machine learning.
""")

st.divider()

# ==========================
# SYSTEM STATUS
# ==========================

st.subheader("System Status")

col1, col2 = st.columns(2)

with col1:
    try:
        response = requests.get(
            "http://localhost:8000/health",
            timeout=3
        )

        if response.status_code == 200:
            st.success("FastAPI Backend Connected")
        else:
            st.error("Backend Unreachable")

    except Exception:
        st.error("Backend Offline")

with col2:
    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "neural-chat:latest",
                "prompt": "hello",
                "stream": False
            },
            timeout=10
        )

        if response.status_code == 200:
            st.success("Ollama Connected")
        else:
            st.error("Ollama Unreachable")

    except Exception:
        st.error("Ollama Offline")

st.divider()

# ==========================
# PROJECT OVERVIEW
# ==========================

st.subheader("Pipeline Overview")

st.markdown("""
1. Generate Gherkin test cases from requirements.
2. Generate Cucumber step definitions.
3. Execute automated tests.
4.View Test results.
5. Classify failures using machine learning.
6. Analyze model insights and feature importance.
""")

st.divider()

# ==========================
# TECH STACK
# ==========================

st.subheader("Technology Stack")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("LLM", "Neural Chat")

with col2:
    st.metric("Backend", "FastAPI")

with col3:
    st.metric("Classifier", "Random Forest")

st.divider()

# ==========================
# NAVIGATION
# ==========================

st.subheader("Available Modules")

st.markdown("""
- **Gherkin Generator**  
  Generate feature files from natural language requirements.

- **Step Generator**  
  Generate Cucumber step definitions from Gherkin scenarios.

- **Failure Classifier**  
  Predict the root cause of failed test executions.

- **Analytics**  
  Visualize feature importance and model insights.
""")

st.info("Use the sidebar to access each module.")