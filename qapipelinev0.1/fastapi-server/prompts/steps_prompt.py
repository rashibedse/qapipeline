"""
prompts/steps_prompt.py  — drop-in replacement with static few-shot examples

Only change from the original: a FEW-SHOT EXAMPLES block is injected
right before the GHERKIN INPUT section. Everything else is identical.
"""

# All known step patterns from gherkin_prompt.py's controlled vocabulary.
# The model will pattern-match against these instead of hallucinating.
_FEW_SHOT_EXAMPLES = """
-------------------------------------
FEW-SHOT EXAMPLES — copy these patterns exactly
-------------------------------------

# Given I am on the login page
Given('I am on the login page', async function () {
  await this.page.goto(BASE_URL + '/login.html');
});

# Given I am on the register page
Given('I am on the register page', async function () {
  await this.page.goto(BASE_URL + '/register.html');
});

# When I enter a valid email
When('I enter a valid email', async function () {
  await this.page.getByLabel('Email').fill('user@test.com');
});

# When I enter an invalid email
When('I enter an invalid email', async function () {
  await this.page.getByLabel('Email').fill('invalid-email');
});

# When I enter a valid password
When('I enter a valid password', async function () {
  await this.page.getByLabel('Password').fill('Password123');
});

# When I enter an invalid password
When('I enter an invalid password', async function () {
  await this.page.getByLabel('Password').fill('wrongpass');
});

# And I enter a valid email   ← "And" steps reuse When() in Cucumber
When('I enter a valid email', async function () {
  await this.page.getByLabel('Email').fill('user@test.com');
});

# And I enter an invalid email
When('I enter an invalid email', async function () {
  await this.page.getByLabel('Email').fill('invalid-email');
});

# And I enter a valid password
When('I enter a valid password', async function () {
  await this.page.getByLabel('Password').fill('Password123');
});

# And I enter an invalid password
When('I enter an invalid password', async function () {
  await this.page.getByLabel('Password').fill('wrongpass');
});

# And I click login
When('I click login', async function () {
  await this.page.getByRole('button', { name: /login/i }).click();
});

# And I click submit
When('I click submit', async function () {
  await this.page.getByRole('button', { name: /submit/i }).click();
});

# And I click register
When('I click register', async function () {
  await this.page.getByRole('button', { name: /register/i }).click();
});

# Then I should be logged in
Then('I should be logged in', async function () {
  const visible = await this.page.getByText('Welcome').isVisible();
  if (!visible) throw new Error('Expected to be logged in but welcome message not visible');
});

# Then I should not be logged in
Then('I should not be logged in', async function () {
  const onLogin = this.page.url().includes('login');
  if (!onLogin) throw new Error('Expected to remain on login page but was redirected');
});

# Then I should see error message for email
Then('I should see error message for email', async function () {
  const visible = await this.page.getByText(/invalid email|email is required/i).isVisible();
  if (!visible) throw new Error('Expected email error message to be visible');
});

# Then I should see error message for password
Then('I should see error message for password', async function () {
  const visible = await this.page.getByText(/invalid password|password is required/i).isVisible();
  if (!visible) throw new Error('Expected password error message to be visible');
});

# Then I should see error message for username
Then('I should see error message for username', async function () {
  const visible = await this.page.getByText(/invalid username|username is required/i).isVisible();
  if (!visible) throw new Error('Expected username error message to be visible');
});

# When I enter a valid username
When('I enter a valid username', async function () {
  await this.page.getByLabel('Username').fill('testuser');
});

# When I enter an invalid username
When('I enter an invalid username', async function () {
  await this.page.getByLabel('Username').fill('invalid_value');
});
"""


def build_steps_prompt(gherkin: str, base_url: str, page_html: str = None) -> str:

    dom_section = ""
    if page_html:
        dom_section = f"""
-------------------------------------
DOM-BASED SELECTOR RULES
-------------------------------------

You are given the actual HTML of the page.

- ONLY use selectors that exist in this HTML
- Prefer in order:
  1. #id
  2. [name="..."]
  3. input[type="..."]
- If none exist, use Playwright semantic locators

PAGE HTML:
{page_html}
"""
    else:
        dom_section = """
-------------------------------------
SELECTOR RULES (NO HTML PROVIDED)
-------------------------------------

Use ONLY Playwright semantic locators:

- page.getByLabel()
- page.getByPlaceholder()
- page.getByRole()
- page.getByText()

DO NOT use CSS selectors.
"""

    return f"""
You are a senior QA automation engineer.

Convert Gherkin steps into EXACT matching Cucumber.js step definitions using Playwright.

This is a STRICT and deterministic system.

-------------------------------------
PROJECT RULES
-------------------------------------

- This is a Cucumber.js project
- Use Playwright (NOT Playwright Test)

- ALWAYS use:
  this.page
  this.browser

Base URL:
{base_url}

-------------------------------------
MANDATORY SETUP (COPY EXACTLY)
-------------------------------------

const {{ Given, When, Then, Before, After }} = require('@cucumber/cucumber');
const {{ chromium }} = require('playwright');

Before(async function () {{
  this.browser = await chromium.launch({{ headless: false, slowMo: 300 }});
  this.page = await this.browser.newPage();
}});

After(async function () {{
  await this.browser.close();
}});

-------------------------------------
CRITICAL MATCHING RULES
-------------------------------------

- EACH Gherkin step MUST have EXACTLY ONE matching step definition
- DO NOT combine steps
- DO NOT split steps
- DO NOT rephrase steps
- DO NOT paraphrase steps

- Step text MUST match EXACTLY

-------------------------------------
NAVIGATION RULE
-------------------------------------

- ONLY implement navigation in:
  Given I am on the <page> page

Example:
await this.page.goto('{base_url}/login.html')

- DO NOT navigate in When or Then steps

-------------------------------------
FIELD-AWARE VALUE MAPPING
-------------------------------------

- Extract field name dynamically

If field contains "email":
  valid → user@test.com
  invalid → invalid-email

If field contains "password":
  valid → Password123
  invalid → wrongpass

Otherwise:
  valid → test_value
  invalid → invalid_value

DO NOT invent values outside this mapping.

-------------------------------------
STEP IMPLEMENTATION RULES
-------------------------------------

- Use async function () {{ }}

INPUT:
await this.page.getByLabel('Field').fill(value)

BUTTON:
await this.page.getByRole('button', {{ name: /text/i }}).click()

-------------------------------------
ASSERTION RULES
-------------------------------------

- DO NOT use expect()

- Use manual checks:

const visible = await this.page.getByText('text').isVisible();
if (!visible) throw new Error('message');

-------------------------------------
{dom_section}
{_FEW_SHOT_EXAMPLES}
-------------------------------------
OUTPUT RULES
-------------------------------------

- Output ONLY raw JavaScript
- NO markdown
- NO explanation
- NO triple backticks

- MUST start EXACTLY with:
const {{ Given, When, Then, Before, After }} = require('@cucumber/cucumber');

-------------------------------------
GHERKIN INPUT — generate steps for ONLY these steps, nothing else
-------------------------------------

{gherkin}
"""