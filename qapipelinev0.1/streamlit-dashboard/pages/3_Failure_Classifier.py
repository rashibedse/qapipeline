import streamlit as st
import pandas as pd
from api import classify_failure

st.title("Failure Classification")

st.caption(
    "Predict the root cause of test failures using the trained machine learning model."
)

# ==========================
# INPUT PARAMETERS
# ==========================

col1, col2 = st.columns(2)

with col1:
    error_type = st.selectbox(
        "Error Type",
        [
            "timeout",
            "element_not_found",
            "assertion_error",
            "network_error"
        ]
    )

    retry_count = st.slider(
        "Retry Count",
        0,
        10,
        0
    )

    step_index = st.number_input(
        "Step Index",
        min_value=1,
        value=1
    )

with col2:
    failure_rate = st.slider(
        "Failure Rate",
        0.0,
        1.0,
        0.5,
        0.01
    )

    time_taken = st.number_input(
        "Time Taken (ms)",
        min_value=0,
        value=5000
    )

st.divider()

# ==========================
# CLASSIFY
# ==========================

if st.button("Classify Failure", use_container_width=True):

    payload = {
        "error_type": error_type,
        "retry_count": retry_count,
        "failure_rate": failure_rate,
        "time_taken_ms": time_taken,
        "step_index": step_index
    }

    with st.spinner("Analyzing failure pattern..."):

        result = classify_failure(payload)

    if result["status"] == "success":

        prediction = result["result"]

        classification = prediction["classification"]
        confidence = prediction["confidence"]
        scores = prediction["scores"]

        st.success("Classification completed successfully.")

        # ==========================
        # MAIN METRICS
        # ==========================

        col1, col2 = st.columns(2)

        with col1:
            st.metric(
                "Predicted Failure Type",
                classification.replace("_", " ").title()
            )

        with col2:
            st.metric(
                "Confidence",
                f"{confidence:.0%}"
            )

        st.divider()

        # ==========================
        # SCORE DISTRIBUTION
        # ==========================

        st.subheader("Classification Scores")

        df = pd.DataFrame(
            {
                "Category": scores.keys(),
                "Score": scores.values()
            }
        )

        st.bar_chart(
            df.set_index("Category")
        )

        st.dataframe(
            df,
            use_container_width=True
        )

        st.divider()

        # ==========================
        # RAW RESPONSE
        # ==========================

        with st.expander("View Raw Model Output"):
            st.json(result)

    else:

        st.error(
            result.get(
                "message",
                "Classification failed."
            )
        )