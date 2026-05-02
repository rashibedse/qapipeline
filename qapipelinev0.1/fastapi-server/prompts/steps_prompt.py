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
GHERKIN INPUT
-------------------------------------

{gherkin}
"""