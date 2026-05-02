def build_gherkin_prompt(feature_name: str, feature_description: str, site_name: str = "the website") -> str:
    return f"""
You are a QA engineer writing STRICT and AUTOMATION-FRIENDLY Gherkin test cases for {site_name}.

Feature to test: {feature_name}
Description: {feature_description}

-------------------------------------
STRUCTURE RULES
-------------------------------------

- Write EXACTLY:
  - 1 Feature block
  - 3 to 5 Scenarios

- Each Scenario MUST:
  - Use Given, When, Then
  - Use ONLY atomic steps (ONE action per step)

-------------------------------------
ATOMICITY RULES
-------------------------------------

- Each step must represent EXACTLY ONE action or ONE assertion
- DO NOT combine multiple actions in one step

BAD:
When I enter email and password and click login

GOOD:
When I enter a valid email
And I enter a valid password
And I click login

-------------------------------------
CONTROLLED STEP VOCABULARY (MANDATORY)
-------------------------------------

You MUST use ONLY these patterns:

GIVEN:
- Given I am on the <page> page

WHEN:
- When I enter a valid <field>
- When I enter an invalid <field>
- And I enter a valid <field>
- And I enter an invalid <field>
- And I click <action>

THEN:
- Then I should be logged in
- Then I should not be logged in
- Then I should see error message for <field>

-------------------------------------
STRICT LANGUAGE RULES
-------------------------------------

- DO NOT invent new phrasing
- DO NOT paraphrase
- DO NOT use synonyms like:
  type, fill, input, press, submit

- ALWAYS reuse EXACT same wording across scenarios

-------------------------------------
REALISM RULES
-------------------------------------

- Scenarios MUST reflect realistic user behavior
- DO NOT invent unsupported features
- DO NOT assume backend behavior beyond description

-------------------------------------
OUTPUT RULES
-------------------------------------

- Output ONLY raw Gherkin
- NO markdown
- NO explanations
- NO triple backticks
- Start EXACTLY with: Feature:
"""