def build_universal_prompt(pages_html: dict) -> str:
    """
    pages_html: dict of { page_name: html_string }
    e.g. { "login": "<html>...", "register": "<html>..." }
    """
    pages_section = ""
    for page_name, html in pages_html.items():
        pages_section += f"""
PAGE: {page_name}
HTML:
{html}
---
"""

    return f"""
You are a data extraction assistant. Extract form field information from HTML pages.

{pages_section}

-------------------------------------
YOUR TASK
-------------------------------------

From the HTML above, extract:

1. PAGE_PATHS — map of friendly name to actual filename (without .html)
2. VALID_VALUES — map of field name to a realistic valid test value
3. INVALID_VALUES — map of field name to a realistic invalid test value

-------------------------------------
FIELD NAME RULES
-------------------------------------

- Use the input's name attribute if present
- Otherwise use the id attribute
- Otherwise use the type attribute
- Lowercase only
- No spaces — use the exact attribute value

-------------------------------------
VALUE RULES
-------------------------------------

For VALID_VALUES:
- email → use "demo@techmart.com"
- password → use "Demo123!"
- name or fullname → use "Test User"
- firstname → use "Test"
- lastname → use "User"
- username → use "testuser"
- phone or tel → use "9876543210"
- address → use "123 Test Street"
- city → use "Mumbai"
- state or province → use "Maharashtra"
- zip or zipcode or postal → use "400001"
- card or cardnumber → use "4111111111111111"
- cvv → use "123"
- Otherwise → use "test_value"

For INVALID_VALUES:
- email → use "notanemail"
- password → use "x"
- name or fullname → use ""
- firstname → use ""
- lastname → use ""
- phone or tel → use "abc"
- zip or zipcode → use "abc"
- card or cardnumber → use "1234"
- cvv → use "99"
- Otherwise → use "invalid_value"

-------------------------------------
PAGE_PATHS RULES
-------------------------------------

- Key is the word used in Gherkin: "login", "registration", "checkout" etc.
- Value is the actual HTML filename without .html
- Example: "registration" → "register" if the file is register.html

-------------------------------------
OUTPUT RULES
-------------------------------------

- Output ONLY a valid JSON object
- NO markdown
- NO explanation  
- NO triple backticks
- Start EXACTLY with: {{

Example output:
{{
  "PAGE_PATHS": {{
    "login": "login",
    "registration": "register"
  }},
  "VALID_VALUES": {{
    "email": "demo@techmart.com",
    "password": "Demo123!",
    "name": "Test User"
  }},
  "INVALID_VALUES": {{
    "email": "notanemail",
    "password": "x",
    "name": ""
  }}
}}
"""