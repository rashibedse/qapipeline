import streamlit as st
import pandas as pd
import plotly.express as px

from api import get_metrics, get_run_history

st.title("Classifier Analytics")

st.caption(
    "Visualize feature importance, run trends, and healing patterns."
)

# ==========================
# LOAD METRICS
# ==========================

with st.spinner("Loading analytics..."):
    metrics_result = get_metrics()
    history_result = get_run_history()

if metrics_result["status"] == "success":

    importance = metrics_result["feature_importance"]

    df_importance = pd.DataFrame(
        list(importance.items()),
        columns=["Feature", "Importance"]
    ).sort_values(by="Importance", ascending=False)

    # ==========================
    # TOP FEATURE
    # ==========================

    top_feature = df_importance.iloc[0]

    st.metric(
        "Most Influential Feature",
        top_feature["Feature"]
    )

    st.divider()

    # ==========================
    # FEATURE IMPORTANCE CHART
    # ==========================

    st.subheader("Feature Importance")

    fig = px.bar(
        df_importance,
        x="Feature",
        y="Importance",
        title="Feature Importance Analysis"
    )

    fig.update_layout(
        xaxis_title="Feature",
        yaxis_title="Importance Score"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.divider()

    # ==========================
    # FEATURE TABLE
    # ==========================

    st.subheader("Detailed Metrics")

    st.dataframe(
        df_importance,
        use_container_width=True,
        hide_index=True
    )

else:

    st.error(
        metrics_result.get(
            "message",
            "Unable to load analytics."
        )
    )

# ==========================
# RUN HISTORY CHARTS
# ==========================

st.divider()
st.header("Run History Trends")

if history_result["status"] == "success" and history_result.get("runs"):

    df_runs = pd.DataFrame(history_result["runs"])
    df_runs["timestamp"] = pd.to_datetime(df_runs["timestamp"])

    # Extract summary fields
    df_runs["total_tests"] = df_runs["summary"].apply(lambda s: s.get("total_tests", 0))
    df_runs["passed"] = df_runs["summary"].apply(lambda s: s.get("passed", 0))
    df_runs["failed"] = df_runs["summary"].apply(lambda s: s.get("failed", 0))
    df_runs["pass_rate"] = df_runs["summary"].apply(lambda s: s.get("pass_rate", 0))
    df_runs["healed_steps"] = df_runs["summary"].apply(lambda s: s.get("healed_steps", 0))
    df_runs = df_runs.sort_values("timestamp")

    # ==========================
    # SECTION A: PASS RATE TREND
    # ==========================

    st.subheader("Pass Rate Trend")

    fig_pass = px.line(
        df_runs,
        x="timestamp",
        y="pass_rate",
        title="Pass Rate Over Runs",
        markers=True,
    )

    fig_pass.update_layout(
        xaxis_title="Run Timestamp",
        yaxis_title="Pass Rate",
        yaxis_range=[0, 1],
    )

    st.plotly_chart(fig_pass, use_container_width=True)

    st.caption(
        "Tracks the proportion of passing steps across test runs. "
        "A declining trend may indicate regressions."
    )

    st.divider()

    # ==========================
    # SECTION B: FAILURE TYPE TREND
    # ==========================

    st.subheader("Failure Type Trend")

    fig_fail = px.bar(
        df_runs,
        x="timestamp",
        y="failed",
        title="Failures per Run",
        labels={"failed": "Failed Steps"},
    )

    fig_fail.update_layout(
        xaxis_title="Run Timestamp",
        yaxis_title="Failed Steps",
    )

    st.plotly_chart(fig_fail, use_container_width=True)

    st.caption(
        "Number of failed steps per run. Each bar represents a single test execution."
    )

    st.divider()

    # ==========================
    # SECTION C: HEALING TREND
    # ==========================

    st.subheader("Healing Trend")

    fig_heal = px.line(
        df_runs,
        x="timestamp",
        y="healed_steps",
        title="Healed Steps Over Runs",
        markers=True,
    )

    fig_heal.update_layout(
        xaxis_title="Run Timestamp",
        yaxis_title="Healed Steps",
    )

    st.plotly_chart(fig_heal, use_container_width=True)

    st.caption(
        "Number of steps where self-healing (any layer) successfully resolved a selector. "
        "Counted directly from healing_log.json."
    )

else:

    st.info(
        "No run history available. Run tests and classify results to populate trend data."
    )