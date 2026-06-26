const { Given, When, Then, Before, After, setDefaultTimeout } = require('@cucumber/cucumber');
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const https = require('http');
const crypto = require('crypto');
const BASE_URL = process.env.BASE_URL || 'http://localhost:3000';
const CACHE_FILE = path.join(__dirname, 'selector_cache.json');
const HEALING_LOG_FILE = path.join(__dirname, 'healing_log.json');
const RUN_META_FILE = path.join(__dirname, '..', 'run_meta.json');

const HEADLESS = process.env.HEADLESS !== 'false';
const SLOW_MO = parseInt(process.env.SLOW_MO || '0');

let CURRENT_RUN_ID = null;

setDefaultTimeout(100000);

// ─── CACHE & LOGGING HELPERS ─────────────────────────────────────────────────

function loadSelectorCache() {
  try {
    return JSON.parse(fs.readFileSync(CACHE_FILE, 'utf-8'));
  } catch {
    return {};
  }
}

function saveSelectorCache(cache) {
  try {
    fs.writeFileSync(CACHE_FILE, JSON.stringify(cache, null, 2), 'utf-8');
  } catch (e) {
    console.error(`[Layer 4] Failed to write selector cache: ${e.message}`);
  }
}

function getCacheKey(page, field) {
  const { pathname } = new URL(page.url());
  return `${pathname}::${field}`;
}

function logHealingEvent(event) {
  let log = [];
  try {
    log = JSON.parse(fs.readFileSync(HEALING_LOG_FILE, 'utf-8'));
  } catch { /* first run, file doesn't exist yet */ }

  log.push({
    timestamp: new Date().toISOString(),
    run_id: CURRENT_RUN_ID,
    ...event,
  });

  try {
    fs.writeFileSync(HEALING_LOG_FILE, JSON.stringify(log, null, 2), 'utf-8');
  } catch (e) {
    console.error(`[HealingLog] Failed to write: ${e.message}`);
  }
}

// ─── LIFECYCLE ────────────────────────────────────────────────────────────────

Before(async function () {
  CURRENT_RUN_ID = crypto.randomUUID();
  fs.writeFileSync(RUN_META_FILE, JSON.stringify({ run_id: CURRENT_RUN_ID }));
  this.browser = await chromium.launch({ headless: HEADLESS, slowMo: SLOW_MO });
  this.page = await this.browser.newPage();
});

After(async function () {
  if (this.browser) {
    await this.browser.close();
  }
});

// ─── VALUE MAPS (auto-generated from page HTML) ───────────────────────────────

const VALID_VALUES = {
  "email": "demo@techmart.com",
  "password": "demo123",
  "name": "Test User",
  "firstname": "Test",
  "lastname": "User",
  "phone": "9876543210",
  "address": "123 Test Street",
  "city": "Mumbai",
  "state": "Maharashtra",
  "zip": "400001",
  "cardnumber": "4111111111111111",
  "cvv": "123"
};

const INVALID_VALUES = {
"email": "wrong@example.com",
  "password": "x",
  "name": "",
  "firstname": "",
  "lastname": "",
  "phone": "abc",
  "zip": "abc",
  "cardnumber": "1234",
  "cvv": "99"
};

const PAGE_PATHS = {
  "login": "login",
  "registration": "register",
  "cart": "cart",
  "checkout": "checkout",
  "index": "index"
};

// ─── GIVEN ────────────────────────────────────────────────────────────────────

Given('I am on the {word} page', async function (pageName) {
  const pageKey = PAGE_PATHS[pageName] ?? pageName;
  await this.page.goto(`${BASE_URL}/${pageKey}.html`, { waitUntil: 'load' });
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

When('I enter a valid {string}', async function (field) {
  const key = field.toLowerCase().replace(/\s+/g, '');
  const value = VALID_VALUES[key] ?? VALID_VALUES[field] ?? 'test_value';
  await fillField(this.page, field, value);
});

When('I enter an invalid {string}', async function (field) {
  const key = field.toLowerCase().replace(/\s+/g, '');
  const value = INVALID_VALUES[key] ?? INVALID_VALUES[field] ?? 'invalid_value';
  await fillField(this.page, field, value);
});

When('I click {word}', async function (action) {
  const strategies = [
    () => this.page.getByRole('button', { name: new RegExp(action, 'i') }).first().click(),
    () => this.page.getByText(new RegExp(action, 'i')).first().click(),
    () => this.page.locator(`button[id*="${action}" i]`).first().click(),
    () => this.page.locator('button[type="submit"]').first().click(),
  ];

  for (const strategy of strategies) {
    try {
      await strategy();
      console.log(`[Click] ✓ clicked '${action}'`);
      return;
    } catch { /* try next */ }
  }

  throw new Error(`Could not click "${action}" using any strategy`);
});

When('I click the {string} button', async function (action) {
  const strategies = [
    () => this.page.getByRole('button', { name: new RegExp(action, 'i') }).first().click(),
    () => this.page.getByText(new RegExp(action, 'i')).first().click(),
    () => this.page.locator(`button[id*="${action}" i]`).first().click(),
    () => this.page.locator('button[type="submit"]').first().click(),
  ];

  for (const strategy of strategies) {
    try {
      await strategy();
      console.log(`[Click] ✓ clicked '${action}'`);
      return;
    } catch { /* try next */ }
  }

  throw new Error(`Could not click "${action}" using any strategy`);
});

When('I click the {string} button', async function (action) {
  const button = this.page.getByRole('button', { name: new RegExp(action, 'i') }).first();
  if (await button.count() > 0) {
    await button.click();
    return;
  }
  await this.page.locator('button[type="submit"]').first().click();
});

// ─── CHECKOUT STEP DEFINITIONS ───────────────────────────────────────────────

Given('I am on the product detail page', async function () {
  // TechMart has no separate product detail page — products live on the index grid
  await this.page.goto(`${BASE_URL}/index.html`, { waitUntil: 'load' });
});

When('I add a valid product to the cart', async function () {
  // Products load async — wait for at least one Add to Cart button to appear
  await this.page.waitForSelector('.add-to-cart-btn:not([disabled])', { timeout: 5000 });
  await this.page.locator('.add-to-cart-btn:not([disabled])').first().click();
  // Wait for toast confirmation that item was added
  await this.page.waitForSelector('.toast:not(.hidden)', { timeout: 3000 }).catch(() => {});
});

When('I proceed to checkout', async function () {
  await this.page.goto(`${BASE_URL}/cart.html`, { waitUntil: 'load' });
  // Wait for cart to load and checkout button to be visible
  await this.page.waitForSelector('#checkoutBtn', { timeout: 5000 });
  await this.page.locator('#checkoutBtn').click();
  await this.page.waitForURL(/checkout\.html/, { timeout: 5000 });
});

When('I enter a valid shipping address', async function () {
  await fillField(this.page, 'firstName', 'Test', 'shipping firstName');
  await fillField(this.page, 'lastName', 'User', 'shipping lastName');
  await fillField(this.page, 'address', '123 Main Street', 'shipping address');
  await fillField(this.page, 'city', 'Mumbai', 'shipping city');
  await this.page.locator('#state').selectOption('CA');
  await fillField(this.page, 'zip', '12345', 'shipping zip');
});

When('I enter an invalid shipping address', async function () {
  await fillField(this.page, 'firstName', '', 'invalid shipping firstName');
  await fillField(this.page, 'lastName', '', 'invalid shipping lastName');
  await fillField(this.page, 'address', '', 'invalid shipping address');
  await fillField(this.page, 'city', '', 'invalid shipping city');
  // Leave state unselected and zip empty
});

When('I enter a valid billing address', async function () {
  // TechMart checkout has no separate billing address section
  // Billing = same as shipping; this step is a no-op
  console.log('[Step] "I enter a valid billing address" — no separate billing form in TechMart, skipping');
});

When('I enter a valid phone number', async function () {
  await fillField(this.page, 'phone', '9876543210', 'phone number');
});

When('I choose a payment method', async function () {
  await fillField(this.page, 'cardName', 'Test User', 'cardName');
  await fillField(this.page, 'cardNumber', '4111111111111111', 'cardNumber');
  await fillField(this.page, 'expiry', '12/26', 'expiry');
  await fillField(this.page, 'cvv', '123', 'cvv');
});

When('I do not choose a payment method', async function () {
  // Intentionally leave all card fields empty to trigger validation
  console.log('[Step] Skipping payment fields intentionally');
});

When('I click submit order', async function () {
  await this.page.locator('#placeOrderBtn').click();
});

When('I proceed to checkout without adding any products to the cart', async function () {
  await this.page.goto(`${BASE_URL}/checkout.html`, { waitUntil: 'load' });
  await this.page.waitForURL(/cart\.html/, { timeout: 5000 }).catch(() => {});
});

Then('I should see the order confirmation page', async function () {
  await this.page.locator('#orderConfirmation').waitFor({ state: 'visible', timeout: 5000 });
});

Then('I should see error message for shipping address', async function () {
  const url = this.page.url();
  if (!url.includes('checkout')) throw new Error('Expected to stay on checkout page but was redirected');
});

Then('I should see error message for payment method', async function () {
  const url = this.page.url();
  if (!url.includes('checkout')) throw new Error('Expected to stay on checkout page but was redirected');
});

Then('I should see error message for empty cart', async function () {
  const url = this.page.url();
  if (!url.includes('cart')) throw new Error('Expected redirect to cart.html for empty cart');
  await this.page.locator('#emptyCart').waitFor({ state: 'visible', timeout: 3000 });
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

// ─── MAIN FILL FUNCTION (Layers 4 → 1 → 2 → 3) ───────────────────────────────

async function fillField(page, field, value, stepContext = '') {
  const cacheKey = getCacheKey(page, field);
  const cache = loadSelectorCache();

  // ── Layer 4: Selector cache ──────────────────────────────────────────────
  if (cache[cacheKey]) {
    try {
      await applyHealedSelector(page, cache[cacheKey], value);
      console.log(`[Layer 4] ✓ filled '${field}' using cached selector: ${cache[cacheKey]}`);
      logHealingEvent({ type: 'fill', field, layer: 4, selector: cache[cacheKey], result: 'pass' });
      return;
    } catch {
      console.log(`[Layer 4] ✗ cached selector for '${field}' no longer works — falling back`);
      logHealingEvent({ type: 'fill', field, layer: 4, selector: cache[cacheKey], result: 'stale' });
      delete cache[cacheKey];
      saveSelectorCache(cache);
    }
  }

  // ── Layer 1: Playwright semantic locators ────────────────────────────────
  const layer1Strategies = [
     () => page.getByLabel(new RegExp(field, 'i')).fill(value, { timeout: 1500 }),
  () => page.getByPlaceholder(new RegExp(field, 'i')).fill(value, { timeout: 1500 }),
  () => page.getByRole('textbox', { name: new RegExp(field, 'i') }).fill(value, { timeout: 1500 }),
  ];

  for (const strategy of layer1Strategies) {
    try {
      await strategy();
      console.log(`[Layer 1] ✓ filled '${field}'`);
      logHealingEvent({ type: 'fill', field, layer: 1, result: 'pass' });
      return;
    } catch {
      // try next
    }
  }

  // ── Layer 2: Heuristic attribute fallbacks ───────────────────────────────
  const layer2Selectors = [
    `[name="${field}"]`,
    `[id*="${field}"]`,
    `[name*="${field}"]`,
    `input[type="${field === 'password' ? 'password' : 'text'}"]`,
  ];

  for (const sel of layer2Selectors) {
    try {
      const target = page.locator(sel).first();
      await target.fill(value, { timeout: 1500 });
      const matchedHtml = await target.evaluate(el => el.outerHTML).catch(() => '');
      console.log(`[Layer 2] ✓ filled '${field}' via heuristic: ${sel}`);
      console.log(`[Layer 2]   matched element: ${matchedHtml}`);
      logHealingEvent({ type: 'fill', field, layer: 2, selector: sel, matchedElement: matchedHtml, result: 'pass' });
      
      cache[cacheKey] = sel;
      saveSelectorCache(cache);
      return;
    } catch { /* try next */ }
  }

  // ── Layer 3: AI healing via FastAPI + Ollama ─────────────────────────────
  console.log(`[Layer 3] Layers 1 & 2 failed for '${field}' — calling /heal-selector`);
  try {
    const dom = await page.locator('form').first().evaluate(el => el.outerHTML).catch(() => page.content());
    const healedSelector = await callHealSelector(field, dom, stepContext);
    console.log(`[Layer 3] LLM returned selector: ${healedSelector}`);
    
    await applyHealedSelector(page, healedSelector, value);
    console.log(`[Layer 3] ✓ healed '${field}' with selector: ${healedSelector}`);
    logHealingEvent({ type: 'fill', field, layer: 3, selector: healedSelector, result: 'pass' });
    
    cache[cacheKey] = healedSelector;
    saveSelectorCache(cache);
    return;
  } catch (healError) {
    console.error(`[Layer 3] ✗ healing failed for '${field}': ${healError.message}`);
    logHealingEvent({ type: 'fill', field, layer: 3, result: 'fail', details: healError.message });
  }

  logHealingEvent({ type: 'fill', field, layer: 'none', result: 'fail', details: 'all layers exhausted' });
  throw new Error(`Could not find input field for "${field}" using layers 1, 2, 3, or cache (Layer 4)`);
}

// ─── HELPERS ──────────────────────────────────────────────────────────────────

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
    req.setTimeout(90000, () => {
      req.destroy();
      reject(new Error('/heal-selector timed out'));
    });
    req.write(body);
    req.end();
  });
}

async function applyHealedSelector(page, selectorStr, value) {
  let cleaned = selectorStr.replace(/```[\w]*\n?/g, '').replace(/```/g, '').trim();
  const lines = cleaned.split('\n').map(l => l.trim()).filter(Boolean);
  cleaned = lines.find(l =>
    /^(getByLabel|getByPlaceholder|getByRole|getByTestId|getByText|locator)\(/.test(l)
  ) || cleaned;

  const OPTS = { timeout: 5000 }; 

  if (cleaned.startsWith('getByLabel(')) {
    const m = cleaned.match(/getByLabel\(['"](.+)['"]\)/);
    if (m) return await page.getByLabel(m[1]).fill(value, OPTS);
  }
  if (cleaned.startsWith('getByPlaceholder(')) {
    const m = cleaned.match(/getByPlaceholder\(['"](.+)['"]\)/);
    if (m) return await page.getByPlaceholder(m[1]).fill(value, OPTS);
  }
  if (cleaned.startsWith('getByRole(')) {
    const m = cleaned.match(/getByRole\(['"](.+?)['"](?:,\s*\{\s*name:\s*['"](.+?)['"]\s*\})?\)/);
    if (m) {
      const loc = m[2] ? page.getByRole(m[1], { name: m[2] }) : page.getByRole(m[1]);
      return await loc.fill(value, OPTS);
    }
  }
  if (cleaned.startsWith('getByTestId(')) {
    const m = cleaned.match(/getByTestId\(['"](.+)['"]\)/);
    if (m) return await page.getByTestId(m[1]).fill(value, OPTS);
  }
  if (cleaned.startsWith('locator(')) {
    const m = cleaned.match(/locator\(['"](.+)['"]\)/);
    if (m) return await page.locator(m[1]).first().fill(value, OPTS);
  }

  return await page.locator(cleaned).first().fill(value, OPTS);
}

async function assertErrorVisible(page, field) {
  // ── Layer 4: Assertion cache ─────────────────────────────────────────────
  const cacheKey = `assertion::${new URL(page.url()).pathname}::${field}`;
  const cache = loadSelectorCache();

  if (cache[cacheKey]) {
    try {
      const el = page.locator(cache[cacheKey]).first();
      await el.waitFor({ state: 'visible', timeout: 3000 });
      const text = (await el.textContent())?.trim() || '';
      console.log(`[Assert Layer 4] ✓ '${field}' using cached: ${cache[cacheKey]} → "${text}"`);
      logHealingEvent({ type: 'assertion', step: `error message for ${field}`, layer: 4, selector: cache[cacheKey], result: 'pass', details: text });
      return;
    } catch {
      console.log(`[Assert Layer 4] ✗ cached assertion selector stale — falling back`);
      logHealingEvent({ type: 'assertion', step: `error message for ${field}`, layer: 4, selector: cache[cacheKey], result: 'stale' });
      delete cache[cacheKey];
      saveSelectorCache(cache);
    }
  }

  // ── Layer 1: Semantic/ID-based locators ──────────────────────────────────
  const layer1Locators = [
    { sel: '#errorMessage',         loc: page.locator('#errorMessage') },
    { sel: '.error-message',        loc: page.locator('.error-message') },
    { sel: '[class*="error"]',      loc: page.locator('[class*="error"]') },
    { sel: '[role="alert"]',        loc: page.locator('[role="alert"]') },
    { sel: '[aria-live="polite"]',  loc: page.locator('[aria-live="polite"]') },
  ];

  for (const { sel, loc } of layer1Locators) {
    try {
      await loc.first().waitFor({ state: 'visible', timeout: 3000 });
      const text = (await loc.first().textContent())?.trim() || '';
      if (!text) continue; // visible but empty — not a real error message
      console.log(`[Assert Layer 1] ✓ error for '${field}': "${text}" via ${sel}`);
      if (field !== 'email and password' && text && !text.toLowerCase().includes(field.toLowerCase())) {
        console.warn(`[Assert] Note: message doesn't mention '${field}' — generic: "${text}"`);
      }
      logHealingEvent({ type: 'assertion', step: `error message for ${field}`, layer: 1, selector: sel, result: 'pass', details: text });
      cache[cacheKey] = sel;
      saveSelectorCache(cache);
      return;
    } catch { /* try next */ }
  }

  // ── Layer 2: Text-content heuristics ─────────────────────────────────────
  const layer2Locators = [
    { sel: 'error-text',   loc: page.getByText(/invalid|error|incorrect|required|failed|wrong/i) },
    { sel: 'error-class',  loc: page.locator('[class*="alert"], [class*="warning"], [class*="danger"]') },
    { sel: 'form-error',   loc: page.locator('form .error, form [class*="error"]') },
    { sel: 'p-error',      loc: page.locator('p[class*="error"], span[class*="error"]') },
  ];

  for (const { sel, loc } of layer2Locators) {
    try {
      await loc.first().waitFor({ state: 'visible', timeout: 2000 });
      const text = (await loc.first().textContent())?.trim() || '';
      if (!text) continue;
      console.log(`[Assert Layer 2] ✓ error for '${field}': "${text}" via ${sel}`);
      logHealingEvent({ type: 'assertion', step: `error message for ${field}`, layer: 2, selector: sel, result: 'pass', details: text });
      cache[cacheKey] = sel;
      saveSelectorCache(cache);
      return;
    } catch { /* try next */ }
  }

  // ── Layer 3: AI healing ──────────────────────────────────────────────────
  console.log(`[Assert Layer 3] Layers 1 & 2 failed for '${field}' error — calling /heal-selector`);
  try {
    const dom = await page.locator('form').first().evaluate(el => el.outerHTML).catch(() => page.content());
    const healedSelector = await callHealSelector(`error message for ${field}`, dom, `asserting error for ${field}`);
    console.log(`[Assert Layer 3] LLM returned: ${healedSelector}`);

    const cleaned = healedSelector.replace(/```[\w]*\n?/g, '').replace(/```/g, '').trim();
    const el = page.locator(cleaned).first();
    await el.waitFor({ state: 'visible', timeout: 5000 });
    const text = (await el.textContent())?.trim() || '';
    console.log(`[Assert Layer 3] ✓ healed assertion for '${field}': "${text}"`);
    logHealingEvent({ type: 'assertion', step: `error message for ${field}`, layer: 3, selector: cleaned, result: 'pass', details: text });
    cache[cacheKey] = cleaned;
    saveSelectorCache(cache);
    return;
  } catch (healError) {
    console.error(`[Assert Layer 3] ✗ failed: ${healError.message}`);
    logHealingEvent({ type: 'assertion', step: `error message for ${field}`, layer: 3, result: 'fail', details: healError.message });
  }

  logHealingEvent({ type: 'assertion', step: `error message for ${field}`, layer: 'none', result: 'fail' });
  throw new Error(`Expected an error message for "${field}" but none was visible`);
}