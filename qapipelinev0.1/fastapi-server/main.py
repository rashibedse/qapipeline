from fastapi import FastAPI
from pydantic import BaseModel
import requests
import os
from bs4 import BeautifulSoup
from pathlib import Path
from prompts.gherkin_prompt import build_gherkin_prompt
from prompts.steps_prompt import build_steps_prompt

app = FastAPI()

BASE_DIR = Path(__file__).resolve().parents[2]
OUTPUT_DIR = os.getenv("OUTPUT_DIR",str(BASE_DIR/"dummysite/tests/generated"))
STEPS_DIR = os.getenv("STEPS_DIR", str(BASE_DIR / "qapipelinev0.1/cucumber-runner/step-definitions"))
BASE_URL = os.getenv("BASE_URL", "http://localhost:3000/login.html")

class GenerateRequest(BaseModel):
    feature_name: str
    feature_description: str

class GenerateStepsRequest(BaseModel):
    feature_name: str
    gherkin: str
    page_url: str | None = None  # optional — if provided, we scrape it

def call_ollama(prompt: str) -> str:
    response = requests.post(
        "http://localhost:11434/api/generate",
        json={"model": "mistral", "prompt": prompt, "stream": False}
    )
    response.raise_for_status()
    raw = response.json()["response"].strip()

    if raw.startswith("```"):
        parts = raw.split("```")
        raw = parts[1] if len(parts) > 1 else raw
        for prefix in ["javascript", "js", "gherkin"]:
            if raw.startswith(prefix):
                raw = raw[len(prefix):]
        raw = raw.strip()

    return raw

def scrape_page(url: str) -> str | None:
    try:
        res = requests.get(url, timeout=5)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, "html.parser")

        # Remove noise — scripts, styles, metadata
        for tag in soup(["script", "style", "meta", "link", "head"]):
            tag.decompose()

        # Only keep the main content area
        main = soup.find("main") or soup.find("body") or soup
        return str(main)[:3000]  # cap at 3000 chars so we dont blow the context window

    except Exception:
        return None  # if scraping fails, just proceed without HTML

@app.post("/generate-tests")
async def generate_tests(request: GenerateRequest):
    try:
        prompt = build_gherkin_prompt(request.feature_name, request.feature_description)
        raw = call_ollama(prompt)

        os.makedirs(OUTPUT_DIR, exist_ok=True)
        filename = request.feature_name.lower().replace(" ", "_") + ".feature"
        filepath = os.path.join(OUTPUT_DIR, filename)

        with open(filepath, "w") as f:
            f.write(raw)

        return {"status": "success", "file": filepath, "gherkin": raw}

    except requests.RequestException as e:
        return {"status": "error", "message": f"Ollama unreachable: {str(e)}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.post("/generate-steps")
async def generate_steps(request: GenerateStepsRequest):
    try:
        # Scrape the page if URL provided
        page_html = None
        if request.page_url:
            page_html = scrape_page(request.page_url)

        prompt = build_steps_prompt(request.gherkin, BASE_URL, page_html)
        raw = call_ollama(prompt)

        os.makedirs(STEPS_DIR, exist_ok=True)
        filename = request.feature_name.lower().replace(" ", "_") + ".steps.js"
        filepath = os.path.join(STEPS_DIR, filename)

        with open(filepath, "w") as f:
            f.write(raw)

        return {"status": "success", "file": filepath, "steps": raw}

    except requests.RequestException as e:
        return {"status": "error", "message": f"Ollama unreachable: {str(e)}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.get("/health")
async def health():
    return {"status": "ok"}