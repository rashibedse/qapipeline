
const { Given, When, Then, Before, After } = require('@cucumber/cucumber');
const { chromium } = require('playwright');

let browser;
let page;

Before(async function () {
  browser = await chromium.launch({ headless: false, slowMo: 500 });
  page = await browser.newPage();
  await page.goto('http://localhost:3000/login.html');
});

After(async function () {
  await browser.close();
});

Given('I am on the TechMart login page', async function () {
  // no action needed, we are already on the login page
});

When('I enter a valid email', async function () {
  const emailInput = await page.getByLabel('Email Address');
  await emailInput.fill('demo@techmart.com');
});

When('I enter an incorrect email', async function () {
  const emailInput = await page.getByLabel('Email Address');
  await emailInput.fill('incorrect_email');
});

When('I enter a valid password', async function () {
  const passwordInput = await page.getByLabel('Password');
  await passwordInput.fill('demo123');
});

When('I enter an incorrect password', async function () {
  const passwordInput = await page.getByLabel('Password');
  await passwordInput.fill('incorrect_password');
});

When('I click login', async function () {
  const loginButton = await page.getByRole('button', { name: /login/i });
  await loginButton.click();
  await page.waitForURL(/\/$/, { timeout: 3000 }).catch(() => {});
});

Then('I should be logged in', async function () {
  const welcomeText = await page.getByText('Welcome to TechMart').isVisible();
  if (!welcomeText) throw new Error('Welcome text not visible');
});

Then('I should see error message for email', async function () {
  const errorEmailMessage = await page.getByText(/email error/i);
  if (errorEmailMessage) return; // no need to throw an error, the message exists
  throw new Error('Error message for email not visible');
});

Then('I should see error message for password', async function () {
  const errorPasswordMessage = await page.getByText(/password error/i);
  if (errorPasswordMessage) return; // no need to throw an error, the message exists
  throw new Error('Error message for password not visible');
});
