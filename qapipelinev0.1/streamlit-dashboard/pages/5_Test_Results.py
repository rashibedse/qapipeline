import streamlit as st
import json
import pandas as pd

st.set_page_config(page_title="Test Results", layout="wide")
st.title("Test Execution Results")
st.caption("Review automated Cucumber.js execution reports and extract test metrics.")

def load_results():
    try:
        # Looking for results.json in the project root directory
        with open("results.json", "r") as f:
            return json.load(f)
    except FileNotFoundError:
        st.error("The file 'results.json' was not found in the root directory. Please make sure your tests have been executed.")
        return None

data = load_results()

if data:
    # Summary Metrics
    total_scenarios = 0
    passed = 0
    failed = 0
    
    for feature in data:
        for element in feature.get("elements", []):
            if element.get("type") == "scenario":
                total_scenarios += 1
                # Check if any step in the scenario failed
                if any(step.get("result", {}).get("status") == "failed" for step in element.get("steps", [])):
                    failed += 1
                else:
                    passed += 1

    col1, col2, col3 = st.columns(3)
    col1.metric("Total Scenarios", total_scenarios)
    col2.metric("Passed Scenarios", passed)
    col3.metric("Failed Scenarios", failed)

    st.divider()

    # Detailed Feature/Scenario View
    for feature in data:
        feature_name = feature.get("name", "Unnamed Feature")
        with st.expander(f"Feature: {feature_name}", expanded=True):
            for scenario in feature.get("elements", []):
                if scenario.get("type") != "scenario":
                    continue
                    
                is_failed = any(s.get("result", {}).get("status") == "failed" for s in scenario.get("steps", []))
                status_tag = "🔴 Failed" if is_failed else "🟢 Passed"
                
                st.markdown(f"### {status_tag}: {scenario.get('name', 'Unnamed Scenario')}")
                
                # Create a table for steps
                step_details = []
                for step in scenario.get("steps", []):
                    # Skip background hooks if they don't have text names
                    if "name" not in step and step.get("hidden") == True:
                        continue
                        
                    res = step.get("result", {})
                    duration_ns = res.get("duration", 0)
                    duration_ms = round(duration_ns / 1_000_000, 2)
                    
                    step_details.append({
                        "Keyword": step.get("keyword", "").strip(),
                        "Step Name": step.get("name", "Hook/Setup"),
                        "Status": res.get("status", "unknown"),
                        "Duration (ms)": duration_ms
                    })
                
                if step_details:
                    st.dataframe(pd.DataFrame(step_details), use_container_width=True, hide_index=True)
                
                # Extract and highlight exact validation trace if scenario failed
                for step in scenario.get("steps", []):
                    res = step.get("result", {})
                    if res.get("status") == "failed":
                        st.error(f"**Assertion Failure on Step:** \"{step.get('name')}\"\n\n```text\n{res.get('error_message')}\n```")