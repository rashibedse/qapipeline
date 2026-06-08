import streamlit as st
from api import generate_gherkin

st.title("Gherkin Test Case Generator")

st.caption(
    "Generate Gherkin feature files from natural language requirements."
)

# -------------------------
# INPUTS
# -------------------------

feature_name = st.text_input(
    "Feature Name",
    placeholder="Login Functionality"
)

description = st.text_area(
    "Feature Description",
    height=200,
    placeholder="""
User enters a valid username and password
and successfully logs into the application.
"""
)

# -------------------------
# GENERATE
# -------------------------

if st.button("Generate Gherkin", use_container_width=True):

    if not feature_name.strip():
        st.warning("Please enter a feature name.")
        st.stop()

    if not description.strip():
        st.warning("Please enter a feature description.")
        st.stop()

    with st.spinner("Generating Gherkin..."):

        result = generate_gherkin(
            feature_name,
            description
        )

    if result["status"] == "success":

        st.success("Gherkin generated successfully.")

        st.subheader("Generated Gherkin")

        st.code(
            result["gherkin"],
            language="gherkin"
        )

        st.download_button(
            label="Download Feature File",
            data=result["gherkin"],
            file_name=f"{feature_name.lower().replace(' ', '_')}.feature",
            mime="text/plain"
        )

    else:

        st.error(
            result.get(
                "message",
                "Failed to generate Gherkin."
            )
        )