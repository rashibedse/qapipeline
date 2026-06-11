"""
prompts/gherkin_prompt.py  — drop-in replacement with few-shot examples

Only change from the original: full scenario examples are added so the
7B model copies structure instead of hallucinating step text.
"""

_FEW_SHOT_SCENARIOS = """
-------------------------------------
COMPLETE EXAMPLE — study this output format carefully
-------------------------------------

Feature: User Login

  Scenario: Successful login with valid credentials
    Given I am on the login page
    When I enter a valid email
    And I enter a valid password
    And I click login
    Then I should be logged in

  Scenario: Failed login with invalid email
    Given I am on the login page
    When I enter an invalid email
    And I enter a valid password
    And I click login
    Then I should see error message for email

  Scenario: Failed login with invalid password
    Given I am on the login page
    When I enter a valid email
    And I enter an invalid password
    And I click login
    Then I should see error message for password

  Scenario: Login attempt with both fields invalid
    Given I am on the login page
    When I enter an invalid email
    And I enter an invalid password
    And I click login
    Then I should not be logged in

-------------------------------------
ALLOWED STEP PATTERNS — use ONLY these, word for word
-------------------------------------

GIVEN (pick one per scenario):
  Given I am on the login page
  Given I am on the register page
  Given I am on the dashboard page

WHEN / AND (combine as needed):
  When I enter a valid email
  When I enter an invalid email
  When I enter a valid password
  When I enter an invalid password
  When I enter a valid username
  When I enter an invalid username
  And I enter a valid email
  And I enter an invalid email
  And I enter a valid password
  And I enter an invalid password
  And I enter a valid username
  And I enter an invalid username
  And I click login
  And I click submit
  And I click register

THEN (pick one per scenario):
  Then I should be logged in
  Then I should not be logged in
  Then I should see error message for email
  Then I should see error message for password
  Then I should see error message for username

CRITICAL: every word above is fixed. Do NOT substitute synonyms.
  ✗ When I type a valid email
  ✗ When I fill in the email
  ✗ And I press login
  ✓ When I enter a valid email
  ✓ And I click login
"""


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

{_FEW_SHOT_SCENARIOS}

-------------------------------------
OUTPUT RULES
-------------------------------------

- Output ONLY raw Gherkin
- NO markdown
- NO explanations
- NO triple backticks
- Start EXACTLY with: Feature:

-------------------------------------
NOW generate scenarios for: {feature_name}
-------------------------------------
"""