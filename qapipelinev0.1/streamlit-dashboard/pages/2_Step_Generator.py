import streamlit as st
from api import generate_steps

st.title("Step Definition Generator")

st.caption(
    "Generate Cucumber step definitions from Gherkin scenarios."
)

# -------------------------
# INPUTS
# -------------------------

feature_name = st.text_input(
    "Feature Name",
    placeholder="Login Functionality"
)

gherkin = st.text_area(
    "Gherkin Content",
    height=250,
    placeholder="""
Feature: Login

Scenario: Successful Login
    Given the user is on the login page
    When the user enters valid credentials
    Then the user should be logged in
"""
)

page_url = st.text_input(
    "Application URL (Optional)",
    placeholder="http://localhost:3000/login.html"
)

# -------------------------
# GENERATE
# -------------------------

if st.button("Generate Step Definitions", use_container_width=True):

    if not feature_name.strip():
        st.warning("Please enter a feature name.")
        st.stop()

    if not gherkin.strip():
        st.warning("Please provide Gherkin content.")
        st.stop()

    with st.spinner("Generating step definitions..."):

        result = generate_steps(
            feature_name,
            gherkin,
            page_url
        )

    if result["status"] == "success":

        st.success("Step definitions generated successfully.")

        st.subheader("Generated Step Definitions")

        st.code(
            result["steps"],
            language="javascript"
        )

        st.download_button(
            label="Download Step Definitions",
            data=result["steps"],
            file_name=f"{feature_name.lower().replace(' ', '_')}.steps.js",
            mime="text/plain"
        )

    else:

        st.error(
            result.get(
                "message",
                "Failed to generate step definitions."
            )
        )