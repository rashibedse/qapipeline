const { Given, When, Then, Before, After } = require('@cucumber/cucumber');
const { chromium } = require('playwright');

const BASE_URL = 'http://localhost:3000';

// ─── LIFECYCLE ────────────────────────────────────────────────────────────────

Before(async function () {
  this.browser = await chromium.launch({ headless: false, slowMo: 300 });
  this.page = await this.browser.newPage();
});

After(async function () {
  await this.browser.close();
});

// ─── VALUE MAPS ───────────────────────────────────────────────────────────────

const VALID_VALUES = {
  email:    'demo@techmart.com',
  password: 'demo123',
  name:     'Test User',
  username: 'testuser',
};

const INVALID_VALUES = {
  email:    'notanemail',
  password: 'wrongpass',
  name:     '',
  username: 'x',
};

// ─── GIVEN ────────────────────────────────────────────────────────────────────

Given('I am on the {word} page', async function (pageName) {
  await this.page.goto(`${BASE_URL}/${pageName}.html`);
});

// ─── WHEN ─────────────────────────────────────────────────────────────────────

When('I enter a valid {word}', async function (field) {
  const value = VALID_VALUES[field] ?? 'test_value';
  await fillField(this.page, field, value);
});

When('I enter an invalid {word}', async function (field) {
  const value = INVALID_VALUES[field] ?? 'invalid_value';
  await fillField(this.page, field, value);
});

When('I click {word}', async function (action) {
  await this.page.getByRole('button', { name: new RegExp(action, 'i') }).click();
});

// ─── THEN ─────────────────────────────────────────────────────────────────────

Then('I should be logged in', async function () {
  await this.page.waitForURL(`${BASE_URL}/index.html`, { timeout: 5000 })
    .catch(async () => {
      const visible = await this.page.getByText(/welcome|logout|my account/i).isVisible();
      if (!visible) throw new Error('Expected to be logged in but no success signal found');
    });
});

Then('I should not be logged in', async function () {
  const onLoginPage = this.page.url().includes('login');
  if (!onLoginPage) throw new Error('Expected to stay on login page but was redirected');
});

Then('I should see error message for {word}', async function (field) {
  const errorLocators = [
    this.page.locator('#errorMessage'),
    this.page.locator('.error-message'),
    this.page.locator('[class*="error"]'),
    this.page.getByText(/invalid|error|incorrect|required/i),
  ];

  for (const locator of errorLocators) {
    const visible = await locator.isVisible().catch(() => false);
    if (visible) return;
  }

  throw new Error(`Expected an error message for "${field}" but none was visible`);
});

// ─── HELPER ───────────────────────────────────────────────────────────────────

async function fillField(page, field, value) {
  const strategies = [
    () => page.getByLabel(new RegExp(field, 'i')).fill(value),
    () => page.getByPlaceholder(new RegExp(field, 'i')).fill(value),
    () => page.locator(`[name="${field}"]`).fill(value),
    () => page.locator(`input[type="${field === 'password' ? 'password' : 'text'}"]`).first().fill(value),
  ];

  for (const strategy of strategies) {
    try {
      await strategy();
      return;
    } catch {
      // try next
    }
  }

  throw new Error(`Could not find input field for "${field}" using any locator strategy`);
}