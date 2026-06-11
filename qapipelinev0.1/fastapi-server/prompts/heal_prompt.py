"""
prompts/heal_prompt.py

Prompt for Layer 3 self-healing — given a DOM snapshot and a failed
field intent, ask the LLM to return the best CSS/Playwright selector.
"""


def build_heal_prompt(field: str, dom: str) -> str:
    return f"""
You are a Playwright automation expert.

A test step failed because no element was found for the field: "{field}"

Your job: look at the page HTML below and return the SINGLE best Playwright locator to find that field.

-------------------------------------
RULES
-------------------------------------

- Return ONLY the locator string, nothing else
- NO explanation, NO markdown, NO backticks
- Choose from these locator types in order of preference:
  1. getByLabel('...')
  2. getByPlaceholder('...')
  3. locator('[name="..."]')
  4. locator('[id="..."]')
  5. locator('input[type="..."]')

- Use the EXACT attribute values you see in the HTML
- If nothing matches, return: locator('input').first()

-------------------------------------
EXAMPLES
-------------------------------------

Field: email
HTML has: <input type="email" name="email" placeholder="Enter email">
Answer: getByPlaceholder('Enter email')

Field: password
HTML has: <input type="password" id="pwd" name="password">
Answer: locator('[name="password"]')

Field: username
HTML has: <label for="uname">Username</label><input id="uname">
Answer: getByLabel('Username')

-------------------------------------
PAGE HTML
-------------------------------------

{dom}

-------------------------------------
Field to find: {field}
Answer:"""