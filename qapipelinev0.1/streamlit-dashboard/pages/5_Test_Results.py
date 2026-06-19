import streamlit as st
import json
import os
import pandas as pd
from io import BytesIO
from pathlib import Path
from api import get_run_history

st.set_page_config(page_title="Test Results", layout="wide")
st.title("Test Execution Results")
st.caption("Review automated Cucumber.js execution reports and extract test metrics.")

RESULTS_PATH = Path(__file__).resolve().parents[2] / "cucumber-runner" / "results.json"

def load_results():
    if RESULTS_PATH.exists():
        with open(RESULTS_PATH) as f:
            return json.load(f)
    st.error(f"results.json not found at {RESULTS_PATH}")
    return None

data = load_results()

if data:
    total_scenarios = 0
    passed = 0
    failed = 0
    step_rows = []

    for feature in data:
        for element in feature.get("elements", []):
            if element.get("type") == "scenario":
                total_scenarios += 1
                scenario_failed = any(
                    step.get("result", {}).get("status") == "failed"
                    for step in element.get("steps", [])
                )
                if scenario_failed:
                    failed += 1
                else:
                    passed += 1

            for step in element.get("steps", []):
                if step.get("hidden"):
                    continue
                res = step.get("result", {})
                step_rows.append({
                    "feature": feature.get("name", "Unnamed"),
                    "scenario": element.get("name", "Unnamed"),
                    "keyword": step.get("keyword", "").strip(),
                    "step": step.get("name", ""),
                    "status": res.get("status", "unknown"),
                    "duration_ms": round(res.get("duration", 0) / 1_000_000, 2),
                    "error": (res.get("error_message", "") or "")[:200],
                })

    col1, col2, col3 = st.columns(3)
    col1.metric("Total Scenarios", total_scenarios)
    col2.metric("Passed", passed)
    col3.metric("Failed", failed)

    st.divider()

    # --- Healing stats from API ---
    healing_data = get_run_history()
    total_healed = 0
    if healing_data.get("status") == "success":
        runs = healing_data.get("runs", [])
        if runs:
            total_healed = sum(r.get("summary", {}).get("healed_steps", 0) for r in runs)
            st.info(f"**Healed steps (all runs):** {total_healed}")

    st.divider()

    # --- Step-level breakdown ---
    st.subheader("Step-Level Breakdown")
    df = pd.DataFrame(step_rows)
    status_order = ["passed", "failed", "skipped", "pending", "undefined", "unknown"]
    df["status"] = pd.Categorical(df["status"], categories=status_order, ordered=True)
    df = df.sort_values(["feature", "scenario", "status"])
    st.dataframe(df, use_container_width=True, hide_index=True)

    st.divider()

    # --- Detailed Feature/Scenario View ---
    st.subheader("Feature / Scenario Details")
    for feature in data:
        feature_name = feature.get("name", "Unnamed Feature")
        with st.expander(f"Feature: {feature_name}", expanded=False):
            for scenario in feature.get("elements", []):
                if scenario.get("type") != "scenario":
                    continue
                is_failed = any(
                    s.get("result", {}).get("status") == "failed"
                    for s in scenario.get("steps", [])
                )
                status_tag = "🔴 Failed" if is_failed else "🟢 Passed"
                st.markdown(f"### {status_tag}: {scenario.get('name', 'Unnamed Scenario')}")

                step_details = []
                for step in scenario.get("steps", []):
                    if step.get("hidden"):
                        continue
                    res = step.get("result", {})
                    duration_ns = res.get("duration", 0)
                    step_details.append({
                        "Keyword": step.get("keyword", "").strip(),
                        "Step Name": step.get("name", "Hook/Setup"),
                        "Status": res.get("status", "unknown"),
                        "Duration (ms)": round(duration_ns / 1_000_000, 2),
                    })

                if step_details:
                    st.dataframe(pd.DataFrame(step_details), use_container_width=True, hide_index=True)

                for step in scenario.get("steps", []):
                    res = step.get("result", {})
                    if res.get("status") == "failed":
                        st.error(
                            f"**Assertion Failure on Step:** \"{step.get('name')}\"\n\n"
                            f"```text\n{res.get('error_message')}\n```"
                        )

    st.divider()

    # --- PDF Report ---
    st.subheader("Download Report")
    if st.button("Generate PDF Report"):
        try:
            from fpdf import FPDF

            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Helvetica", "B", 16)
            pdf.cell(0, 10, "Test Execution Report", new_x="LMARGIN", new_y="NEXT", align="C")
            pdf.ln(5)

            pdf.set_font("Helvetica", "", 11)
            pdf.cell(0, 8, f"Total Scenarios: {total_scenarios}   |   Passed: {passed}   |   Failed: {failed}", new_x="LMARGIN", new_y="NEXT")
            if healing_data.get("status") == "success":
                pdf.cell(0, 8, f"Healed Steps (all runs): {total_healed}", new_x="LMARGIN", new_y="NEXT")
            pdf.ln(5)

            pdf.set_font("Helvetica", "B", 12)
            pdf.cell(0, 10, "Step Details", new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 8)

            col_w = [30, 40, 50, 16, 54]
            headers = ["Feature", "Scenario", "Step", "Status", "Error"]
            for h, w in zip(headers, col_w):
                pdf.cell(w, 8, h, border=1)
            pdf.ln()

            def fit(text, width):
                text = str(text)
                while text and pdf.get_string_width(text) > width:
                    text = text[:-1]
                return text

            pdf.set_font("Helvetica", "", 7)
            shown = 0
            for _, row in df.iterrows():
                if shown >= 100:
                    pdf.cell(0, 8, f"... and {len(df) - 100} more rows", new_x="LMARGIN", new_y="NEXT")
                    break
                err_text = str(row.get("error", ""))[:58]
                vals = [row["feature"], row["scenario"], row["step"], row["status"], err_text]
                for v, w in zip(vals, col_w):
                    pdf.cell(w, 8, fit(v, w), border=1)
                pdf.ln()
                shown += 1

            buf = BytesIO()
            pdf.output(buf)
            st.download_button(
                label="Download PDF",
                data=buf.getvalue(),
                file_name="test_report.pdf",
                mime="application/pdf",
            )
        except Exception as e:
            st.error(f"PDF generation failed: {e}")
