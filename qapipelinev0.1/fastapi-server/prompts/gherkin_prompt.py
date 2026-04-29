def build_gherkin_prompt(feature_name: str, feature_description: str) -> str:
    return f"""
You are a QA engineer writing Gherkin test cases for a shopping cart website called TechMart.

Feature to test: {feature_name}
Description: {feature_description}

Write a Gherkin feature file with:
- 1 Feature block
- 3 to 5 Scenarios covering happy path and edge cases
- Each Scenario using Given, When, Then steps
- Steps in plain English

Rules:
- Output ONLY raw Gherkin text
- No markdown, no code blocks, no explanation
- No triple backticks
- Start directly with the word "Feature:"
"""