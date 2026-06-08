import streamlit as st
import pandas as pd
import plotly.express as px

from api import get_metrics

st.title("Classifier Analytics")

st.caption(
    "Visualize feature importance and understand which factors most influence failure classification."
)

# ==========================
# LOAD METRICS
# ==========================

with st.spinner("Loading analytics..."):
    result = get_metrics()

if result["status"] == "success":

    importance = result["feature_importance"]

    df = pd.DataFrame(
        list(importance.items()),
        columns=[
            "Feature",
            "Importance"
        ]
    )

    df = df.sort_values(
        by="Importance",
        ascending=False
    )

    # ==========================
    # TOP FEATURE
    # ==========================

    top_feature = df.iloc[0]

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
        df,
        x="Feature",
        y="Importance",
        title="Feature Importance Analysis"
    )

    fig.update_layout(
        xaxis_title="Feature",
        yaxis_title="Importance Score"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.divider()

    # ==========================
    # FEATURE TABLE
    # ==========================

    st.subheader("Detailed Metrics")

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

else:

    st.error(
        result.get(
            "message",
            "Unable to load analytics."
        )
    )