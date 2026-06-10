"""
Generates universal.steps.js by slotting LLM-extracted data into a
fixed hardcoded template. No LLM code generation — just data extraction.
"""

import json

TEMPLATE = """\
const {{ Given, When, Then, Before, After }} = require('@cucumber/cucumber');
const {{ chromium }} = require('playwright');

const BASE_URL = process.env.BASE_URL || 'http://localhost:3000';

const HEADLESS = process.env.HEADLESS !== 'false';
const SLOW_MO  = parseInt(process.env.SLOW_MO || '0');

// ─── LIFECYCLE ────────────────────────────────────────────────────────────────

Before(async function () {{
  this.browser = await chromium.launch({{ headless: HEADLESS, slowMo: SLOW_MO }});
  this.page = await this.browser.newPage();
}});

After(async function () {{
  await this.browser.close();
}});

// ─── VALUE MAPS (auto-generated from page HTML) ───────────────────────────────

const VALID_VALUES = {valid_values};

const INVALID_VALUES = {invalid_values};

// ─── PAGE PATHS (auto-generated from page HTML) ───────────────────────────────

const PAGE_PATHS = {page_paths};

// ─── GIVEN ────────────────────────────────────────────────────────────────────

Given('I am on the {{word}} page', async function (pageName) {{
  const pageKey = PAGE_PATHS[pageName] ?? pageName;
  await this.page.goto(`${{BASE_URL}}/${{pageKey}}.html`, {{ waitUntil: 'load' }});
}});

// ─── WHEN ─────────────────────────────────────────────────────────────────────

When('I enter a valid {{word}}', async function (field) {{
  const value = VALID_VALUES[field] ?? 'test_value';
  await fillField(this.page, field, value);
}});

When('I enter an invalid {{word}}', async function (field) {{
  const value = INVALID_VALUES[field] ?? 'invalid_value';
  await fillField(this.page, field, value);
}});

When('I enter a valid {{string}}', async function (field) {{
  const key = field.toLowerCase().replace(/\\s+/g, '');
  const value = VALID_VALUES[key] ?? VALID_VALUES[field] ?? 'test_value';
  await fillField(this.page, field, value);
}});

When('I enter an invalid {{string}}', async function (field) {{
  const key = field.toLowerCase().replace(/\\s+/g, '');
  const value = INVALID_VALUES[key] ?? INVALID_VALUES[field] ?? 'invalid_value';
  await fillField(this.page, field, value);
}});

When('I click {{word}}', async function (action) {{
  const button = this.page.getByRole('button', {{ name: new RegExp(action, 'i') }}).first();
  if (await button.count() > 0) {{
    await button.click();
    return;
  }}
  await this.page.locator('button[type="submit"]').first().click();
}});

When('I click the {{string}} button', async function (action) {{
  const button = this.page.getByRole('button', {{ name: new RegExp(action, 'i') }}).first();
  if (await button.count() > 0) {{
    await button.click();
    return;
  }}
  await this.page.locator('button[type="submit"]').first().click();
}});

// ─── THEN ─────────────────────────────────────────────────────────────────────

Then('I should be logged in', async function () {{
  await this.page.waitForURL(/\\/((index\\.html)?)$/, {{ timeout: 8000 }})
    .catch(async () => {{
      const visible = await this.page.getByText(/welcome|logout|my account/i).isVisible();
      if (!visible) throw new Error('Expected to be logged in but no success signal found');
    }});
}});

Then('I should be logged in and see a success message', async function () {{
  await this.page.waitForURL(/\\/((index\\.html)?)$/, {{ timeout: 8000 }})
    .catch(async () => {{
      const visible = await this.page.getByText(/welcome|logout|success|my account/i).isVisible();
      if (!visible) throw new Error('Expected success after login but no signal found');
    }});
}});

Then('I should see a success message', async function () {{
  const visible = await this.page.getByText(/success|confirmed|thank you|order placed/i).isVisible();
  if (!visible) throw new Error('Expected a success message but none was visible');
}});

Then('I should not be logged in', async function () {{
  const onLoginPage = this.page.url().includes('login');
  if (!onLoginPage) throw new Error('Expected to stay on login page but was redirected');
}});

Then('I should see error message for {{word}}', async function (field) {{
  await assertErrorVisible(this.page, field);
}});

Then('I should see error message for both email and password', async function () {{
  await assertErrorVisible(this.page, 'email and password');
}});

Then('I should see an error message for {{string}}', async function (field) {{
  await assertErrorVisible(this.page, field);
}});

Then('I should see an error message for {{word}}', async function (field) {{
  await assertErrorVisible(this.page, field);
}});

// ─── HELPERS ──────────────────────────────────────────────────────────────────

async function fillField(page, field, value) {{
  // Layer 1: Playwright semantic locators
  const strategies = [
    () => page.getByLabel(new RegExp(field, 'i')).fill(value),
    () => page.getByPlaceholder(new RegExp(field, 'i')).fill(value),
    // Layer 2: Heuristic attribute fallbacks
    () => page.locator(`[name="${{field}}"]`).fill(value),
    () => page.locator(`[id*="${{field}}"]`).fill(value),
    () => page.locator(`[name*="${{field}}"]`).fill(value),
    () => page.locator(`input[type="${{field === 'password' ? 'password' : 'text'}}"]`).first().fill(value),
  ];

  for (const strategy of strategies) {{
    try {{
      await strategy();
      return;
    }} catch {{
      // try next
    }}
  }}

  throw new Error(`Could not find input field for "${{field}}" using any locator strategy`);
}}

async function assertErrorVisible(page, field) {{
  const errorLocators = [
    page.locator('#errorMessage'),
    page.locator('.error-message'),
    page.locator('[class*="error"]'),
    page.getByText(/invalid|error|incorrect|required|passwords/i),
  ];

  for (const locator of errorLocators) {{
    const visible = await locator.isVisible().catch(() => false);
    if (visible) return;
  }}

  throw new Error(`Expected an error message for "${{field}}" but none was visible`);
}}
"""

def build_universal_steps(extracted: dict) -> str:
    """Slot LLM-extracted data into the fixed template."""

    valid_values = json.dumps(extracted.get("VALID_VALUES", {}), indent=2)
    invalid_values = json.dumps(extracted.get("INVALID_VALUES", {}), indent=2)
    page_paths = json.dumps(extracted.get("PAGE_PATHS", {}), indent=2)

    return TEMPLATE.format(
        valid_values=valid_values,
        invalid_values=invalid_values,
        page_paths=page_paths,
    )