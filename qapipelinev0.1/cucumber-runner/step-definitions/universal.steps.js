const { Given, When, Then, Before, After } = require('@cucumber/cucumber');
const { chromium } = require('playwright');
const https = require('http'); // for calling FastAPI /heal-selector

const BASE_URL = process.env.BASE_URL || 'http://localhost:3000';
const FASTAPI_URL = process.env.FASTAPI_URL || 'http://localhost:8000';

const HEADLESS = process.env.HEADLESS !== 'false';
const SLOW_MO  = parseInt(process.env.SLOW_MO || '0');


//added timeout
const { setDefaultTimeout } = require('@cucumber/cucumber');
setDefaultTimeout(20000);

// ─── LIFECYCLE ────────────────────────────────────────────────────────────────

Before(async function () {
  this.browser = await chromium.launch({ headless: HEADLESS, slowMo: SLOW_MO });
  this.page = await this.browser.newPage();
});

After(async function () {
  await this.browser.close();
});

// ─── VALUE MAPS ───────────────────────────────────────────────────────────────

const VALID_VALUES = {
  "email": "demo@techmart.com",
  "password": "demo123",   
  "username": "testuser"
};

const INVALID_VALUES = {
  "email": "wrong@example.com",   // was "notanemail" — passes HTML5 format check, fails backend auth
  "password": "x",
  "username": ""
};

// ─── PAGE PATHS ───────────────────────────────────────────────────────────────

const PAGE_PATHS = {
  "login": "login"
};

// ─── GIVEN ────────────────────────────────────────────────────────────────────

Given('I am on the {word} page', async function (pageName) {
  const pageKey = PAGE_PATHS[pageName] ?? pageName;
  await this.page.goto(`${BASE_URL}/${pageKey}.html`, { waitUntil: 'load' });
});

// ─── WHEN ─────────────────────────────────────────────────────────────────────

When('I enter a valid {word}', async function (field) {
  const value = VALID_VALUES[field] ?? 'test_value';
  await fillField(this.page, field, value, `I enter a valid ${field}`);
});

When('I enter an invalid {word}', async function (field) {
  const value = INVALID_VALUES[field] ?? 'invalid_value';
  await fillField(this.page, field, value, `I enter an invalid ${field}`);
});

When('I enter a valid {string}', async function (field) {
  const key = field.toLowerCase().replace(/\s+/g, '');
  const value = VALID_VALUES[key] ?? VALID_VALUES[field] ?? 'test_value';
  await fillField(this.page, field, value, `I enter a valid ${field}`);
});

When('I enter an invalid {string}', async function (field) {
  const key = field.toLowerCase().replace(/\s+/g, '');
  const value = INVALID_VALUES[key] ?? INVALID_VALUES[field] ?? 'invalid_value';
  await fillField(this.page, field, value, `I enter an invalid ${field}`);
});

When('I click {word}', async function (action) {
  const button = this.page.getByRole('button', { name: new RegExp(action, 'i') }).first();
  if (await button.count() > 0) {
    await button.click();
    return;
  }
  await this.page.locator('button[type="submit"]').first().click();
});

When('I click the {string} button', async function (action) {
  const button = this.page.getByRole('button', { name: new RegExp(action, 'i') }).first();
  if (await button.count() > 0) {
    await button.click();
    return;
  }
  await this.page.locator('button[type="submit"]').first().click();
});

// ─── THEN ─────────────────────────────────────────────────────────────────────

Then('I should be logged in', async function () {
  await this.page.waitForURL(/\/((index\.html)?)$/, { timeout: 8000 })
    .catch(async () => {
      const visible = await this.page.getByText(/welcome|logout|my account/i).isVisible();
      if (!visible) throw new Error('Expected to be logged in but no success signal found');
    });
});

Then('I should be logged in and see a success message', async function () {
  await this.page.waitForURL(/\/((index\.html)?)$/, { timeout: 8000 })
    .catch(async () => {
      const visible = await this.page.getByText(/welcome|logout|success|my account/i).isVisible();
      if (!visible) throw new Error('Expected success after login but no signal found');
    });
});

Then('I should see a success message', async function () {
  const visible = await this.page.getByText(/success|confirmed|thank you|order placed/i).isVisible();
  if (!visible) throw new Error('Expected a success message but none was visible');
});

Then('I should not be logged in', async function () {
  const onLoginPage = this.page.url().includes('login');
  if (!onLoginPage) throw new Error('Expected to stay on login page but was redirected');
});

Then('I should see error message for {word}', async function (field) {
  await assertErrorVisible(this.page, field);
});

Then('I should see error message for both email and password', async function () {
  await assertErrorVisible(this.page, 'email and password');
});

Then('I should see an error message for {string}', async function (field) {
  await assertErrorVisible(this.page, field);
});

Then('I should see an error message for {word}', async function (field) {
  await assertErrorVisible(this.page, field);
});

// ─── HELPER: call FastAPI /heal-selector ─────────────────────────────────────

function callHealSelector(field, dom, context) {
  return new Promise((resolve, reject) => {
    const body = JSON.stringify({ field, dom, context });
    const options = {
      hostname: 'localhost',
      port: 8000,
      path: '/heal-selector',
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Content-Length': Buffer.byteLength(body),
      },
    };

    const req = https.request(options, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        try {
          const parsed = JSON.parse(data);
          if (parsed.status === 'success') {
            resolve(parsed.selector);
          } else {
            reject(new Error(parsed.message || 'heal-selector failed'));
          }
        } catch {
          reject(new Error('Invalid JSON from /heal-selector'));
        }
      });
    });

    req.on('error', reject);
    req.setTimeout(15000, () => {
      req.destroy();
      reject(new Error('/heal-selector timed out'));
    });
    req.write(body);
    req.end();
  });
}

// ─── HELPER: apply a selector string returned by the LLM ─────────────────────

async function applyHealedSelector(page, selectorStr, value) {
  // The LLM returns strings like:
  //   getByLabel('Email')
  //   getByPlaceholder('Enter email')
  //   locator('[name="email"]')
  // We eval these against the page object safely.

  if (selectorStr.startsWith('getByLabel(')) {
    const match = selectorStr.match(/getByLabel\(['"](.+)['"]\)/);
    if (match) return await page.getByLabel(match[1]).fill(value);
  }
  if (selectorStr.startsWith('getByPlaceholder(')) {
    const match = selectorStr.match(/getByPlaceholder\(['"](.+)['"]\)/);
    if (match) return await page.getByPlaceholder(match[1]).fill(value);
  }
  if (selectorStr.startsWith('locator(')) {
    const match = selectorStr.match(/locator\(['"](.+)['"]\)/);
    if (match) return await page.locator(match[1]).first().fill(value);
  }

  // Last resort: treat it as a raw CSS selector
  return await page.locator(selectorStr).first().fill(value);
}

// ─── MAIN FILL FUNCTION (Layers 1 → 2 → 3) ───────────────────────────────────

// near the top
setDefaultTimeout(30000); // was 20000 — gives room for 6×1.5s fallbacks + 15s heal-selector call

async function fillField(page, field, value, stepContext = '') {
  // ── Layer 1: Playwright semantic locators ────────────────────────────────
  const layer1 = [
    () => page.getByLabel(new RegExp(field, 'i')).fill(value, { timeout: 1500 }),
    () => page.getByPlaceholder(new RegExp(field, 'i')).fill(value, { timeout: 1500 }),
  ];

  for (const strategy of layer1) {
    try {
      await strategy();
      console.log(`[Layer 1] ✓ filled '${field}'`);
      return;
    } catch { /* try next */ }
  }

  // ── Layer 2: Heuristic attribute fallbacks ───────────────────────────────
  const layer2 = [
    () => page.locator(`[name="${field}"]`).fill(value, { timeout: 1500 }),
    () => page.locator(`[id*="${field}"]`).fill(value, { timeout: 1500 }),
    () => page.locator(`[name*="${field}"]`).fill(value, { timeout: 1500 }),
    () => page.locator(`input[type="${field === 'password' ? 'password' : 'text'}"]`).first().fill(value, { timeout: 1500 }),
  ];

  for (const strategy of layer2) {
    try {
      await strategy();
      console.log(`[Layer 2] ✓ filled '${field}' via heuristic`);
      return;
    } catch { /* try next */ }
  }

  // ── Layer 3: AI healing via FastAPI + Ollama (unchanged) ─────────────────
  console.log(`[Layer 3] Layers 1 & 2 failed for '${field}' — calling /heal-selector`);
  try {
    const dom = await page.content();
    const healedSelector = await callHealSelector(field, dom, stepContext);
    console.log(`[Layer 3] LLM returned selector: ${healedSelector}`);
    await applyHealedSelector(page, healedSelector, value);
    console.log(`[Layer 3] ✓ healed '${field}' with selector: ${healedSelector}`);
    return;
  } catch (healError) {
    console.error(`[Layer 3] ✗ healing failed for '${field}': ${healError.message}`);
  }

  throw new Error(`Could not find input field for "${field}" using layers 1, 2, or 3 (AI healing)`);
}

// ─── HELPER: assert error visible ────────────────────────────────────────────

async function assertErrorVisible(page, field) {
  const errorLocators = [
    page.locator('#errorMessage'),
    page.locator('.error-message'),
    page.locator('[class*="error"]'),
    page.getByText(/invalid|error|incorrect|required|passwords/i),
  ];

  for (const locator of errorLocators) {
    try {
      await locator.first().waitFor({ state: 'visible', timeout: 3000 });
      return;
    } catch { /* try next locator */ }
  }

  throw new Error(`Expected an error message for "${field}" but none was visible`);
}